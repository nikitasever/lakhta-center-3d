"""
Lakhta Center - Photorealistic Visitor Route, Public Amenities & MFB/Planetarium Interiors
==========================================================================================
Constructs flagship architectural interiors calibrated against Lakhta Center photography
and engineering section drawings:
1. Visitor Entrance #13 Lobby, Sculptural Ribbon Concourse, Spiral Amphitheater & Public WC
   (inside Eastern Glass Pavilion X~+42..+96m, Y~-33..+46m):
   - Hole-punched pale honed architectural terrazzo floor clipped to pavilion curve with
     stepped oak pit entry & non-overlapping promenade inlay channel
   - Swept double-height GFRC acoustic shell ceiling with charcoal shadow slots & downlights
   - Panoramic structural-glass-fin curtain walls (clamp shoes, wind transoms, spider fittings),
     4 revolving glass airlock door drums & Schindler PORT dispatch pedestal kiosks
   - Sweeping Catmull-Rom S-curve white ribbon benches with warm LED underglow coves
   - Elliptical sunken white podium stage & monolithic solid-soffit spiral 28-tread oak grand
     staircase joining upper mezzanine balcony
   - Cantilevered reception prow, 36-batten oak security rotunda, X-ray baggage scanners,
     speed-gate turnstiles & Luxury Public Visitor WC Restroom Suite
2. 3rd-4th Floor Excursion Hall & Interactive Masterplan Table (L3-L4, Z=8.4..16.8m):
   - Full-height glowing Baltic aqua LED side-skirt table with peninsula/marina/viaduct relief,
     twisted 5-petal Lakhta 1 (462m), MFB+Planetarium+Arch, Lakhta 2 (703m) & Lakhta 3 (555m)
   - Curved brass 4F mezzanine fascia overhang, glazed angled 3F->4F escalator with LED steps
     & yellow tactile warning mats, and panoramic glass-truss excursion elevator bay
   - Black anodized barrier stanchions, 3D faceted pearl-white Voronoi relief wall & lightboxes
3. MFB Central Vaulted Atrium, Suspended Planetarium, 7-Story Transformer Hall & -1 Tunnel:
   - Honed terrazzo Atrium concourse, 5-tier curved mezzanines, 3D folded perforated-silver
     origami overhang wing, structural-glass-fin concave end walls & 2 podium service drums
   - Dual criss-crossing gull-wing white ribbon skybridges with tension hanger rods & warm LEDs
   - Planetarium exterior collar, dual symmetric SE/NW entry portal bridges, outer acoustic
     dome shell, suspended Ø14.1m Ulteria Seam perforated dome with 16 radial hangers, annular
     catwalk grating with 10 SONY GTZ280 projectors, ~110 reclined seats on 6 curved tiers,
     5-petal twisted carpet inlay & Ohira Tech Megastar-IIA optical starball
   - 7-story Transformer Hall ("Зал-трансформер", MFB South Wing): 27 Spiralift tiered hold
     platforms, 494 burgundy velvet seats, 5-platform stage, 4-story media backdrop, fluted
     smoked-walnut acoustic wall baffles, 3 catwalk galleries, flytower & control booth
   - -1 Subterranean Logistics Tunnel & Upper Engineering Utility Mezzanine (Z=-9.20..-0.35m)
     with paired crane-yellow H-posts, semi-truck, HVAC plenums & red water-mist mains
4. Observation Deck (L75-L76 & L83-L86) Visitor Amenities:
   - L75 Panoramic Sky-Restaurant dining tables, curved velvet banquettes, bar counter & pendants
   - L83-L84 viewing benches (Bay 0 split clear of panoramic observation lift), optical
     telescopes, wayfinding lecterns & L86 High-Altitude Russian Post Kiosk.
"""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix


# ==============================================================================
# EXPORTED SAFE WALKABLE FLOOR ZONES FOR @city_life_h (SPRINT 34)
# ==============================================================================
# Exact world (x, y, z) floor coordinates strictly clear of walls, furniture,
# spiral stairs, benches, stanchions, ENT_01 rays, and CAM_03 camera corridors.

LAKHTA_INTERIOR_FLOOR_ZONES = {
    "entrance13": {
        "z_floor": 0.44,
        "description": "Entrance 13 concourse, reception forecourt, phytowall viewing gallery & spiral stair foot (strictly Y <= +4.0m, clear of ENT_01)",
        "bounds_xy": [(48.0, -34.0), (76.0, -34.0), (76.0, -9.5), (48.0, -9.5)],
        "safe_points": [
            (61.5, -24.0, 0.44),
            (66.5, -22.5, 0.44),
            (69.5, -18.0, 0.44),
            (60.5, -13.2, 0.44),
            (65.5, -12.6, 0.44),
            (68.2, -13.4, 0.44),
            (54.2, -28.0, 0.44),
            (59.0, -27.2, 0.44),
            (72.0, -14.8, 0.44),
            (63.8, -11.4, 0.44),
        ],
        "facing_target": (64.0, -8.8, 2.6),
    },
    "excursion_3f": {
        "z_floor": 8.425,
        "description": "3rd Floor Excursion Gallery around Lakhta 1-2-3 model plinth, lace-wall corridor & wave bench lounge (Petal 4, ang=289.6 deg)",
        "bounds_xy": [(1.0, -26.5), (14.5, -26.5), (14.5, -14.0), (1.0, -14.0)],
        "safe_points": [
            (3.2, -19.2, 8.425),
            (4.6, -21.8, 8.425),
            (8.8, -23.5, 8.425),
            (10.8, -20.2, 8.425),
            (9.6, -16.8, 8.425),
            (6.2, -15.6, 8.425),
            (4.2, -16.8, 8.425),
            (11.4, -18.0, 8.425),
        ],
        "facing_target": (7.04, -19.78, 9.8),
    },
    "obs_deck_83f": {
        "z_floor": 344.414,
        "description": "L83 Observation Deck 360-deg panoramic gallery (+344.4m), triangle terrazzo floor, Post counter & binoculars (clear of CAM_03 298..322 deg)",
        "bounds_xy": [(-14.5, -14.5), (14.5, -14.5), (14.5, 14.5), (-14.5, 14.5)],
        "safe_points": [
            (-9.2, 8.4, 344.414),   # Bay k=1 near Russian Post counter (ang ~137.6 deg, r=12.46)
            (-10.6, 7.6, 344.414),  # Bay k=1 panoramic window view (ang ~144.4 deg, r=13.04)
            (-8.5, 9.6, 344.414),   # Bay k=1 near Post mailbox (ang ~131.5 deg, r=12.82)
            (4.8, 11.4, 344.414),   # Bay k=0 NNE panoramic bay (ang ~67.2 deg, r=12.37)
            (6.2, 10.8, 344.414),   # Bay k=0 binoculars vista (ang ~60.1 deg, r=12.45)
            (-10.8, -6.2, 344.414), # Bay k=2 SW Neva Bay view (ang ~209.8 deg, r=12.45)
            (12.2, -1.2, 344.414),  # Bay k=4 East Gazprom Arena vista (ang ~354.4 deg, r=12.26)
            (11.6, 1.4, 344.414),   # Bay k=4 East gallery walk (ang ~6.9 deg, r=11.68)
        ],
        "facing_target": (-14.5, 12.0, 345.6),
    },
    "planetarium": {
        "z_floor": 17.50,
        "description": "Inside 19m Planetarium Auditorium (-89.2, +10.8, Z=17.50m) stage apron & radial aisle (plus MFZ Atrium floor Z=0.10m below sphere)",
        "bounds_xy": [(-96.0, 4.0), (-82.5, 4.0), (-82.5, 17.5), (-96.0, 17.5)],
        "safe_points": [
            (-89.2, 8.8, 17.50),    # Front apron south of Megastar-IIA console
            (-87.4, 9.2, 17.50),    # SE presenter / visitor apron
            (-91.0, 9.2, 17.50),    # SW presenter / visitor apron
            (-89.2, 13.8, 17.88),   # Center radial aisle tier 1
            (-89.2, 15.6, 18.62),   # Center radial aisle tier 3
            # MFZ Atrium floor below the 19m mirrored Planetarium sphere (Z=0.10m)
            (-104.5, 6.2, 0.10),
            (-98.0, 11.5, 0.10),
            (-93.5, 18.8, 0.10),
            (-88.0, 22.5, 0.10),
        ],
        "facing_target": (-89.2, 10.8, 22.5),
    },
}

# Sprint 40 (Block Д.3): 10 verified walkable (x, y, z) 3-tuples inside the
# 2-Story Entrance 13 Passage & "PA PA POWER COFFEE" Lounge (6 GF + 4 2F Balcony).
# Strictly clear of the ovoid cafe pod, tulip tables, chairs, boucle sofas, plants,
# Entrance 13 spiral stair/phytowall, ENT_01 rays, and CAM_01..03 camera corridors.
TOWER_PASSAGE_CAFE_SPOTS = [
    # Ground-floor Cafe & Boucle Lounge Gallery (Z = 0.446m)
    (74.4, -3.55, 0.446),   # Stepping through Entrance 13 doorway portal into 2-story gallery
    (79.8, +0.65, 0.446),   # Ordering at the recessed "PA PA POWER COFFEE" barista alcove
    (77.0, -2.75, 0.446),   # Admiring the sculpted patinated-graphite ovoid flank & lettering
    (71.6, -2.45, 0.446),   # Open gallery concourse west of the ovoid pod & doorway
    (66.2, -1.65, 0.446),   # Beside warm pale-stone modular boucle lounge sofas
    (64.8, +1.25, 0.446),   # Strolling beside the sunlit spider-fitted glass curtain wall
    # 2F Gallery Balcony Overlook behind mirror-silver geometric lace balustrade (Z = 4.65m)
    (63.5, -2.85, 4.650),   # 2F West Balcony overlook
    (69.5, -3.15, 4.650),   # 2F Mid-West Balcony overlooking boucle lounge & ovoid pod
    (76.2, -3.55, 4.650),   # 2F Center Balcony directly overlooking "PA PA POWER COFFEE" pod
    (82.5, -3.25, 4.650),   # 2F East Balcony diagonal vista across 2-story passage
]


def _add_interior_light(
    col, name, loc, energy, color=(1.0, 0.92, 0.80), size=1.4, size_y=None,
    rot_euler=(0.0, 0.0, 0.0), light_type='AREA', spread_deg=115.0,
):
    """
    Creates a restrained architectural interior Cycles light (`visible_camera=False`)
    so ceilings/walls never blow out while delivering crisp warm architectural illumination.
    """
    if name in bpy.data.objects:
        old = bpy.data.objects[name]
        bpy.data.objects.remove(old, do_unlink=True)
    ldata = bpy.data.lights.new(name=name, type=light_type)
    ldata.energy = energy
    ldata.color = color
    if light_type == 'AREA':
        ldata.shape = 'RECTANGLE' if size_y is not None else 'DISK'
        ldata.size = size
        if size_y is not None:
            ldata.size_y = size_y
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(spread_deg)
    elif light_type == 'POINT':
        ldata.shadow_soft_size = size
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = loc
    lobj.rotation_euler = rot_euler
    if hasattr(lobj, "visible_camera"):
        lobj.visible_camera = False
    if hasattr(lobj, "visible_glossy"):
        lobj.visible_glossy = False
    col.objects.link(lobj)
    return lobj


# ==============================================================================
# SHARED PARAMETRIC BMESH, MATERIAL & SPLINE LOFT HELPERS
# ==============================================================================

def _mat(mats, *keys):
    """Fallback-safe material lookup across lakhta_materials & lakhta_interior dicts."""
    for k in keys:
        m = mats.get(k)
        if m is not None:
            return m
    for v in mats.values():
        if v is not None:
            return v
    return None


def _get_or_create_col(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def _new_obj_from_bmesh(name, bm, mat_list, col, smooth=False, face_smooth=None):
    """Finalizes a BMesh into a Blender object with optional per-face smooth shading."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if face_smooth is not None:
        for f in bm.faces:
            if f.material_index < len(face_smooth):
                f.smooth = face_smooth[f.material_index]
            else:
                f.smooth = smooth
    elif smooth:
        for f in bm.faces:
            f.smooth = True
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def _mark_new_faces(bm, vset, mat_idx, smooth=False):
    seen = set()
    for v in vset:
        for f in v.link_faces:
            if f not in seen:
                seen.add(f)
                f.material_index = mat_idx
                f.smooth = smooth


def _bm_box(bm, cx, cy, cz, sx, sy, sz, rot_x=0.0, rot_y=0.0, rot_z=0.0, mat_idx=0, smooth=False):
    m = (
        Matrix.Translation((cx, cy, cz))
        @ Matrix.Rotation(rot_z, 4, 'Z')
        @ Matrix.Rotation(rot_y, 4, 'Y')
        @ Matrix.Rotation(rot_x, 4, 'X')
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    _mark_new_faces(bm, set(ret["verts"]), mat_idx, smooth=smooth)


def _bm_cyl(bm, cx, cy, cz, r1, r2, depth, segs=16, rot_x=0.0, rot_y=0.0, rot_z=0.0, mat_idx=0, smooth=True):
    m = (
        Matrix.Translation((cx, cy, cz))
        @ Matrix.Rotation(rot_z, 4, 'Z')
        @ Matrix.Rotation(rot_y, 4, 'Y')
        @ Matrix.Rotation(rot_x, 4, 'X')
    )
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth, matrix=m
    )
    _mark_new_faces(bm, set(ret["verts"]), mat_idx, smooth=smooth)


def _bm_strut(bm, p0, p1, wx=0.06, wy=0.06, mat_idx=0, smooth=False):
    """Creates an oriented rectangular structural strut/bar between two 3D points."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    ln = dv.length
    if ln < 1e-4:
        return
    mid = (v0 + v1) * 0.5
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized())
    m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((wx, wy, ln, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    _mark_new_faces(bm, set(ret["verts"]), mat_idx, smooth=smooth)


def _bm_quad_strip(bm, ring_a, ring_b, mat_idx, smooth=True, cap_start=False, cap_end=False):
    """Connects two equal-length rings of BMesh verts with quad strips."""
    n = len(ring_a)
    for i in range(n - 1):
        f = bm.faces.new((ring_a[i], ring_b[i], ring_b[i + 1], ring_a[i + 1]))
        f.material_index = mat_idx
        f.smooth = smooth
    if n >= 3:
        f_close = bm.faces.new((ring_a[-1], ring_b[-1], ring_b[0], ring_a[0]))
        f_close.material_index = mat_idx
        f_close.smooth = smooth
    if cap_start and n >= 3:
        fc = bm.faces.new(tuple(reversed(ring_a)))
        fc.material_index = mat_idx
        fc.smooth = False
    if cap_end and n >= 3:
        fe = bm.faces.new(tuple(ring_b))
        fe.material_index = mat_idx
        fe.smooth = False


def _catmull_rom_3d(ctrl_pts, sub_per_seg=8):
    """Evaluates a smooth open Catmull-Rom spline through 3D control points."""
    pts = [Vector(p) for p in ctrl_pts]
    if len(pts) < 2:
        return pts
    ext = [pts[0] - (pts[1] - pts[0])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    n_seg = len(pts) - 1
    for i in range(n_seg):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        steps = sub_per_seg + (1 if i == n_seg - 1 else 0)
        for s in range(steps):
            t = s / sub_per_seg
            t2, t3 = t * t, t * t * t
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(pos)
    return out


def _tangent_and_normal_xy(pts, i):
    p_prev = pts[max(0, i - 1)]
    p_next = pts[min(len(pts) - 1, i + 1)]
    d = Vector((p_next[0] - p_prev[0], p_next[1] - p_prev[1], 0.0))
    if d.length < 1e-6:
        return Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0))
    t = d.normalized()
    n = Vector((-t.y, t.x, 0.0))
    return t, n


def _bm_ribbon_wall(
    bm, pts_3d, half_thick, z_bot, z_top, mat_wall, mat_led=None, led_height=0.06, smooth=True, round_caps=True
):
    """
    Lofts a monolithic double-sided rounded sculptural ribbon wall/bench along `pts_3d`.
    Optional `round_caps` tapers the start/end cross-sections cleanly for smooth prow terminations.
    """
    n = len(pts_3d)
    if n < 2:
        return

    # Build extended point list with smooth rounded prow caps when requested
    work_pts = [Vector((p[0], p[1], p[2])) for p in pts_3d]
    zb_list = [z_bot[i] if isinstance(z_bot, (list, tuple)) else z_bot for i in range(n)]
    zt_list = [z_top[i] if isinstance(z_top, (list, tuple)) else z_top for i in range(n)]
    hw_list = [half_thick[i] if isinstance(half_thick, (list, tuple)) else half_thick for i in range(n)]

    if round_caps and hw_list[0] > 0.12 and hw_list[-1] > 0.12:
        t0, _ = _tangent_and_normal_xy(work_pts, 0)
        t1, _ = _tangent_and_normal_xy(work_pts, len(work_pts) - 1)
        cap_d0 = min(0.45, hw_list[0] * 0.85)
        cap_d1 = min(0.45, hw_list[-1] * 0.85)
        p_pre = work_pts[0] - t0 * cap_d0
        p_post = work_pts[-1] + t1 * cap_d1
        work_pts = [p_pre] + work_pts + [p_post]
        zb_list = [zb_list[0]] + zb_list + [zb_list[-1]]
        zt_list = [max(zb_list[0] + 0.08, zt_list[0] - 0.06)] + zt_list + [max(zb_list[-1] + 0.08, zt_list[-1] - 0.06)]
        hw_list = [hw_list[0] * 0.22] + hw_list + [hw_list[-1] * 0.22]

    nw = len(work_pts)
    rings = []
    for i in range(nw):
        p = work_pts[i]
        _, nxy = _tangent_and_normal_xy(work_pts, i)
        zb = zb_list[i]
        zt = zt_list[i]
        hw = hw_list[i]
        bev = min(0.06, max(0.015, (zt - zb) * 0.18))
        # Beveled top coping (6-point cross section)
        v_bl = bm.verts.new((p.x - nxy.x * hw, p.y - nxy.y * hw, zb))
        v_tl = bm.verts.new((p.x - nxy.x * hw, p.y - nxy.y * hw, zt - bev))
        v_ct1 = bm.verts.new((p.x - nxy.x * (hw * 0.65), p.y - nxy.y * (hw * 0.65), zt))
        v_ct2 = bm.verts.new((p.x + nxy.x * (hw * 0.65), p.y + nxy.y * (hw * 0.65), zt))
        v_tr = bm.verts.new((p.x + nxy.x * hw, p.y + nxy.y * hw, zt - bev))
        v_br = bm.verts.new((p.x + nxy.x * hw, p.y + nxy.y * hw, zb))
        rings.append([v_bl, v_tl, v_ct1, v_ct2, v_tr, v_br])

    for i in range(nw - 1):
        _bm_quad_strip(bm, rings[i], rings[i + 1], mat_wall, smooth=smooth, cap_start=(i == 0), cap_end=(i == nw - 2))

    # Optional recessed LED floor cove along left & right base
    if mat_led is not None:
        for side in (-1.0, +1.0):
            led_rings = []
            for i in range(nw):
                p = work_pts[i]
                _, nxy = _tangent_and_normal_xy(work_pts, i)
                zb = zb_list[i]
                hw = hw_list[i] + 0.022
                off = side * hw
                va = bm.verts.new((p.x + nxy.x * off, p.y + nxy.y * off, zb + 0.01))
                vb = bm.verts.new((p.x + nxy.x * off, p.y + nxy.y * off, zb + 0.01 + led_height))
                led_rings.append((va, vb))
            for i in range(nw - 1):
                f = bm.faces.new((led_rings[i][0], led_rings[i + 1][0], led_rings[i + 1][1], led_rings[i][1]))
                f.material_index = mat_led
                f.smooth = smooth


def _bm_sculpted_skybridge(
    bm, pts_3d, half_w_top, mat_white, mat_glass, mat_steel, mat_led, rail_h=1.12
):
    """
    Lofts a flagship Lakhta MFB sculptural skybridge:
    - Gull-wing V-keel soffit belly (smooth white GFRC) with flared structural end haunches
    - Twin continuous recessed 3000K warm LED soffit light strips along edge reveals
    - Curved tempered-glass balustrades with vertical stainless posts & brushed-steel cap rails
    """
    n = len(pts_3d)
    deck_rings = []
    rail_l_rings, rail_r_rings = [], []
    led_l_rings, led_r_rings = [], []
    cap_l_rings, cap_r_rings = [], []

    for i in range(n):
        p = pts_3d[i]
        u_span = i / max(1, n - 1)
        # Flared haunches where the bridge anchors cleanly into mezzanine decks
        haunch_flare = 1.0 + 0.32 * ((2.0 * u_span - 1.0) ** 4)
        _, nxy = _tangent_and_normal_xy(pts_3d, i)
        base_hw = half_w_top[i] if isinstance(half_w_top, (list, tuple)) else half_w_top
        hw = base_hw * haunch_flare
        hw_belly = hw * 0.36
        keel_depth = 0.72 + 0.24 * ((2.0 * u_span - 1.0) ** 2)

        # 7-point gull-wing V-keel sculpted deck cross section
        d_keel = bm.verts.new((p.x, p.y, p.z - keel_depth))
        d_bl = bm.verts.new((p.x - nxy.x * hw_belly, p.y - nxy.y * hw_belly, p.z - keel_depth * 0.62))
        d_tl = bm.verts.new((p.x - nxy.x * hw, p.y - nxy.y * hw, p.z - 0.08))
        d_dl = bm.verts.new((p.x - nxy.x * (hw - 0.06), p.y - nxy.y * (hw - 0.06), p.z))
        d_dr = bm.verts.new((p.x + nxy.x * (hw - 0.06), p.y + nxy.y * (hw - 0.06), p.z))
        d_tr = bm.verts.new((p.x + nxy.x * hw, p.y + nxy.y * hw, p.z - 0.08))
        d_br = bm.verts.new((p.x + nxy.x * hw_belly, p.y + nxy.y * hw_belly, p.z - keel_depth * 0.62))
        deck_rings.append([d_keel, d_bl, d_tl, d_dl, d_dr, d_tr, d_br])

        # Recessed warm LED edge strips running cleanly along outer soffit chamfer
        for side, rings_led in ((-1.0, led_l_rings), (+1.0, led_r_rings)):
            el = (hw - 0.025) * side
            v0 = bm.verts.new((p.x + nxy.x * el, p.y + nxy.y * el, p.z - 0.16))
            v1 = bm.verts.new((p.x + nxy.x * (el + side * 0.035), p.y + nxy.y * (el + side * 0.035), p.z - 0.08))
            rings_led.append((v0, v1))

        # Tempered glass balustrades & stainless top handrails
        for side, g_rings, c_rings in ((-1.0, rail_l_rings, cap_l_rings), (+1.0, rail_r_rings, cap_r_rings)):
            rg = (hw - 0.10) * side
            g0 = bm.verts.new((p.x + nxy.x * rg, p.y + nxy.y * rg, p.z))
            g1 = bm.verts.new((p.x + nxy.x * rg, p.y + nxy.y * rg, p.z + rail_h))
            g_rings.append((g0, g1))
            c0 = bm.verts.new((p.x + nxy.x * (rg - 0.04), p.y + nxy.y * (rg - 0.04), p.z + rail_h))
            c1 = bm.verts.new((p.x + nxy.x * (rg + 0.04), p.y + nxy.y * (rg + 0.04), p.z + rail_h))
            c2 = bm.verts.new((p.x + nxy.x * (rg + 0.04), p.y + nxy.y * (rg + 0.04), p.z + rail_h + 0.055))
            c3 = bm.verts.new((p.x + nxy.x * (rg - 0.04), p.y + nxy.y * (rg - 0.04), p.z + rail_h + 0.055))
            c_rings.append([c0, c1, c2, c3])

            # Vertical brushed-steel glass-clamp balustrade stanchions every 3rd step
            if i % 3 == 0:
                px_st = p.x + nxy.x * (rg - side * 0.025)
                py_st = p.y + nxy.y * (rg - side * 0.025)
                _bm_box(bm, px_st, py_st, p.z + rail_h * 0.5, 0.035, 0.045, rail_h, mat_idx=mat_steel, smooth=False)

    for i in range(n - 1):
        _bm_quad_strip(bm, deck_rings[i], deck_rings[i + 1], mat_white, smooth=True, cap_start=(i == 0), cap_end=(i == n - 2))
        for lr in (led_l_rings, led_r_rings):
            fl = bm.faces.new((lr[i][0], lr[i + 1][0], lr[i + 1][1], lr[i][1]))
            fl.material_index = mat_led
            fl.smooth = True
        for gr in (rail_l_rings, rail_r_rings):
            fg = bm.faces.new((gr[i][0], gr[i + 1][0], gr[i + 1][1], gr[i][1]))
            fg.material_index = mat_glass
            fg.smooth = True
        for cr in (cap_l_rings, cap_r_rings):
            _bm_quad_strip(bm, cr[i], cr[i + 1], mat_steel, smooth=True)


def _bm_revolving_door(bm, cx, cy, z0, radius, height, rot_z, mat_glass, mat_steel, mat_dark, mat_led):
    """Builds a flagship cylindrical glass revolving airlock door with 4 vanes, canopy & walk-off mat."""
    # Recessed dark entrance walk-off mat & threshold ring
    _bm_cyl(bm, cx, cy, z0 + 0.015, radius + 0.38, radius + 0.38, 0.03, segs=24, mat_idx=mat_dark, smooth=False)
    # Brushed stainless base ring & top canopy drum
    _bm_cyl(bm, cx, cy, z0 + 0.05, radius + 0.08, radius + 0.08, 0.08, segs=24, mat_idx=mat_steel, smooth=True)
    _bm_cyl(bm, cx, cy, z0 + height + 0.16, radius + 0.14, radius + 0.14, 0.32, segs=24, mat_idx=mat_steel, smooth=True)
    # Warm LED soffit halo inside canopy
    _bm_cyl(bm, cx, cy, z0 + height - 0.01, radius - 0.12, radius - 0.12, 0.04, segs=20, mat_idx=mat_led, smooth=True)
    # Center spindle & 4 rotating glass door wings
    _bm_cyl(bm, cx, cy, z0 + height * 0.5, 0.075, 0.075, height, segs=12, mat_idx=mat_steel, smooth=True)
    for w in range(4):
        wa = rot_z + w * (math.pi * 0.5)
        wx = cx + (radius * 0.48) * math.cos(wa)
        wy = cy + (radius * 0.48) * math.sin(wa)
        _bm_box(bm, wx, wy, z0 + height * 0.5, radius * 0.90, 0.03, height - 0.08, rot_z=wa, mat_idx=mat_glass)
        _bm_box(bm, wx, wy, z0 + 0.10, radius * 0.92, 0.05, 0.10, rot_z=wa, mat_idx=mat_steel)
        _bm_box(bm, wx, wy, z0 + height - 0.08, radius * 0.92, 0.05, 0.08, rot_z=wa, mat_idx=mat_steel)
    # Curved outer drum glass arcs (two flanking 115-deg curved enclosures leaving entry/exit open)
    for side_a in (rot_z + math.pi * 0.5, rot_z - math.pi * 0.5):
        n_arc = 7
        for k in range(n_arc):
            a0 = side_a - 0.95 + (k / n_arc) * 1.90
            a1 = side_a - 0.95 + ((k + 1) / n_arc) * 1.90
            am = 0.5 * (a0 + a1)
            seg_len = 2.0 * radius * math.sin(0.5 * (a1 - a0)) + 0.02
            px = cx + radius * math.cos(am)
            py = cy + radius * math.sin(am)
            _bm_box(bm, px, py, z0 + height * 0.5, 0.035, seg_len, height, rot_z=am, mat_idx=mat_glass)
            if k in (0, n_arc - 1):
                _bm_cyl(bm, cx + radius * math.cos(a0), cy + radius * math.sin(a0), z0 + height * 0.5, 0.04, 0.04, height, segs=8, mat_idx=mat_steel)


def _bm_leaf_blade(bm, xform, length, width, droop, mat_idx):
    """Creates a gracefully arched 2-segment lanceolate botanical leaf blade (6 verts, 2 quads)."""
    v0 = bm.verts.new(xform @ Vector((0.0, 0.0, 0.0)))
    v_ml = bm.verts.new(xform @ Vector((length * 0.44, -width * 0.50, length * 0.11)))
    v_mr = bm.verts.new(xform @ Vector((length * 0.44, +width * 0.50, length * 0.11)))
    v_fl = bm.verts.new(xform @ Vector((length * 0.78, -width * 0.28, length * 0.04 - droop * 0.45)))
    v_fr = bm.verts.new(xform @ Vector((length * 0.78, +width * 0.28, length * 0.04 - droop * 0.45)))
    v_tip = bm.verts.new(xform @ Vector((length, 0.0, -droop)))
    f1 = bm.faces.new((v0, v_ml, v_fl, v_fr, v_mr))
    f1.material_index = mat_idx
    f1.smooth = True
    f2 = bm.faces.new((v_fl, v_tip, v_fr))
    f2.material_index = mat_idx
    f2.smooth = True


def _bm_loft_branch(bm, pts, radii, segs, mat_idx, flute_amp=0.0, twist=0.0):
    """Lofts a smooth organically tapered (optionally fluted/twisted) wooden trunk or bough."""
    n_p = len(pts)
    if n_p < 2:
        return
    rings = []
    for i in range(n_p):
        p = Vector(pts[i])
        p_prev = Vector(pts[max(0, i - 1)])
        p_next = Vector(pts[min(n_p - 1, i + 1)])
        tang = (p_next - p_prev)
        if tang.length < 1e-6:
            tang = Vector((0.0, 0.0, 1.0))
        else:
            tang.normalize()
        ref = Vector((1.0, 0.0, 0.0)) if abs(tang.x) < 0.85 else Vector((0.0, 1.0, 0.0))
        u_ax = tang.cross(ref).normalized()
        v_ax = tang.cross(u_ax).normalized()
        rad = radii[i]
        tw = twist * (i / max(1, n_p - 1))
        ring = []
        for s in range(segs):
            a = (s / segs) * 2.0 * math.pi
            flute = 1.0 + flute_amp * math.sin(4.0 * a + tw) + 0.5 * flute_amp * math.cos(7.0 * a - tw * 1.4)
            rr = max(0.006, rad * flute)
            off = u_ax * (rr * math.cos(a)) + v_ax * (rr * math.sin(a))
            ring.append(bm.verts.new(p + off))
        rings.append(ring)
    for i in range(n_p - 1):
        _bm_quad_strip(bm, rings[i], rings[i + 1], mat_idx, smooth=True, cap_start=(i == 0), cap_end=(i == n_p - 2))


def _bm_gnarled_olive_tree(bm, cx, cy, cz, height, bark_idx, olive_leaf_idx, seed=0.0, canopy_spread=1.0):
    """
    Sculpts the iconic Ancient Mediterranean Olive Tree (ref_li_02) crowning Lakhta's phytowall:
    - Multi-ring lofted gnarled, fluted, twisting ancient trunk with flared root buttresses
    - Splits into 6 sculptural twisted primary limbs -> 18 secondary forked branches
    - ~90 fine airy multi-leaf silvery-olive twig sprays (`lakhta_int_olive_foliage`) — ZERO clay/icosphere blobs!
    """
    h = height
    # 1. Gnarled fluted twisting trunk (root flare -> sculptural lean -> crown fork at ~0.39*h)
    trunk_pts = []
    trunk_rads = []
    n_tr = 9
    lean_x = 0.055 * h * math.cos(seed * 1.9 + 0.4)
    lean_y = 0.055 * h * math.sin(seed * 1.9 + 0.4)
    for ti in range(n_tr):
        tf = ti / (n_tr - 1)
        swirl = 0.028 * h * math.sin(tf * math.pi * 1.6 + seed)
        px = cx + lean_x * (tf ** 1.15) + swirl * math.cos(seed + 1.2)
        py = cy + lean_y * (tf ** 1.15) + swirl * math.sin(seed + 1.2)
        pz = cz + tf * (0.40 * h)
        # Broad flared buttress base tapering to thick gnarled mid-trunk, flaring slightly at crown fork
        r_base = 0.095 * h
        r_mid = 0.058 * h
        rad = r_base * ((1.0 - tf) ** 2.2) + r_mid * (1.0 - (1.0 - tf) ** 2.2) + 0.012 * h * (tf ** 3)
        trunk_pts.append((px, py, pz))
        trunk_rads.append(rad)
    _bm_loft_branch(bm, trunk_pts, trunk_rads, segs=12, mat_idx=bark_idx, flute_amp=0.18, twist=1.35)

    # 3 exposed gnarled root buttress ridges gripping the planter terrace
    for rt_i in range(3):
        ra = seed * 2.1 + rt_i * (2.0 * math.pi / 3.0) + 0.35
        r_pts = [
            (cx + math.cos(ra) * 0.05 * h, cy + math.sin(ra) * 0.05 * h, cz + 0.14 * h),
            (cx + math.cos(ra) * 0.10 * h, cy + math.sin(ra) * 0.10 * h, cz + 0.05 * h),
            (cx + math.cos(ra) * 0.16 * h, cy + math.sin(ra) * 0.16 * h, cz - 0.01 * h),
        ]
        _bm_loft_branch(bm, r_pts, [0.042 * h, 0.030 * h, 0.014 * h], segs=7, mat_idx=bark_idx, flute_amp=0.10)

    fork_base = Vector(trunk_pts[-1])
    twig_tips = []

    # 2. 6 sculptural twisted primary olive limbs -> 18 secondary forked branches
    n_limbs = 6
    for k in range(n_limbs):
        ang = seed * 1.1 + k * (2.0 * math.pi / n_limbs) + 0.22 * math.sin(k * 2.3 + seed)
        spread_k = (0.24 + 0.07 * ((k * 5) % 3)) * h * canopy_spread
        rise_k = (0.28 + 0.06 * (k % 3)) * h
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = fork_base + Vector((ca * 0.025 * h, sa * 0.025 * h, -0.02 * h))
        p1 = fork_base + Vector((ca * spread_k * 0.42 - sa * 0.03 * h, sa * spread_k * 0.42 + ca * 0.03 * h, rise_k * 0.48))
        p2 = fork_base + Vector((ca * spread_k * 0.82 + sa * 0.02 * h, sa * spread_k * 0.82 - ca * 0.02 * h, rise_k * 0.86))
        p3 = fork_base + Vector((ca * spread_k, sa * spread_k, rise_k))
        _bm_loft_branch(
            bm, [p0, p1, p2, p3],
            [0.036 * h, 0.027 * h, 0.018 * h, 0.011 * h],
            segs=8, mat_idx=bark_idx, flute_amp=0.12, twist=0.85,
        )
        # Mid-limb interior spray node
        twig_tips.append((p2 + Vector((0.0, 0.0, 0.04 * h)), ang, 0.85))

        # 3 forked secondary branches per primary limb (18 total)
        for fk_i, (d_ang, r_mul, z_mul) in enumerate(((-0.48, 0.14, 0.14), (0.04, 0.16, 0.22), (+0.52, 0.14, 0.13))):
            ang2 = ang + d_ang + 0.10 * math.sin(k * 1.7 + fk_i * 2.1)
            ca2, sa2 = math.cos(ang2), math.sin(ang2)
            base_b = p2 if fk_i == 0 else p3
            b_mid = base_b + Vector((ca2 * r_mul * 0.55 * h * canopy_spread, sa2 * r_mul * 0.55 * h * canopy_spread, z_mul * 0.58 * h))
            b_tip = base_b + Vector((ca2 * r_mul * h * canopy_spread, sa2 * r_mul * h * canopy_spread, z_mul * h))
            _bm_loft_branch(
                bm, [base_b, b_mid, b_tip],
                [0.013 * h, 0.0085 * h, 0.0045 * h],
                segs=5, mat_idx=bark_idx,
            )
            twig_tips.append((b_mid, ang2, 0.90))
            twig_tips.append((b_tip, ang2, 1.05))

    # 3. 3 central apical crown shoots filling the dome top naturally (ref_li_02 airy olive crown)
    for ap_i in range(3):
        aa = seed * 0.7 + ap_i * (2.0 * math.pi / 3.0) + 0.5
        a_mid = fork_base + Vector((math.cos(aa) * 0.07 * h, math.sin(aa) * 0.07 * h, 0.26 * h))
        a_tip = fork_base + Vector((math.cos(aa) * 0.13 * h * canopy_spread, math.sin(aa) * 0.13 * h * canopy_spread, 0.48 * h))
        _bm_loft_branch(bm, [fork_base, a_mid, a_tip], [0.022 * h, 0.013 * h, 0.006 * h], segs=6, mat_idx=bark_idx)
        twig_tips.append((a_mid + Vector((0.0, 0.0, 0.05 * h)), aa, 0.95))
        twig_tips.append((a_tip, aa, 1.12))

    # 4. ~180 fine airy silvery-olive leaf-twig sprays (full Mediterranean Olive crown matching ref_li_02!)
    for t_idx, (tpos, tang, tscale) in enumerate(twig_tips):
        # 4 sub-sprigs per branch tip -> ~184 sprays x 6 slender olive leaves = ~1,104 lacy blades!
        for sub_i in range(4):
            phi = tang + sub_i * 1.57 + t_idx * 1.13 + seed
            rad_off = (0.042 + 0.068 * ((t_idx + sub_i) % 4) / 3.0) * h * canopy_spread * tscale
            sp_pos = tpos + Vector((
                math.cos(phi) * rad_off,
                math.sin(phi) * rad_off,
                (0.055 * math.sin(t_idx * 1.9 + sub_i * 2.3) + 0.018 * (sub_i - 1.5)) * h,
            ))
            if sub_i % 2 == 0:
                _bm_strut(bm, tpos, sp_pos, wx=0.006, wy=0.006, mat_idx=bark_idx, smooth=False)
            # 6 slender silvery-olive lanceolate blades radiating organically around the twig tip
            for lf_i in range(6):
                lyaw = phi + lf_i * (2.0 * math.pi / 6.0) + 0.28 * math.sin(t_idx + lf_i * 1.7)
                lpitch = -0.35 + 0.56 * ((lf_i + t_idx) % 3) / 2.0
                lroll = 0.42 * math.sin(lf_i * 2.1 + t_idx * 0.8)
                lf_len = (0.088 + 0.028 * ((lf_i + t_idx) % 3)) * h * tscale
                lf_wid = lf_len * 0.46
                xf = (
                    Matrix.Translation(sp_pos + Vector((0.0, 0.0, (lf_i - 2.5) * 0.014 * h)))
                    @ Matrix.Rotation(lyaw, 4, 'Z')
                    @ Matrix.Rotation(lpitch, 4, 'Y')
                    @ Matrix.Rotation(lroll, 4, 'X')
                )
                _bm_leaf_blade(bm, xf, lf_len, lf_wid, droop=lf_len * 0.24, mat_idx=olive_leaf_idx)


def _bm_indoor_tree(bm, cx, cy, cz, height, bark_idx, leaf_idx, seed=0, canopy_spread=1.0):
    """
    Builds a lush, airy architectural indoor Ficus Amstel King atrium tree (ref_li_04):
    - Tapered multi-stem trunk splitting into 6 sculptural curved primary boughs & 18 secondary limbs
    - Hundreds of graceful drooping lanceolate leaf-twig sprays (ZERO blocky green icosphere blobs!)
    """
    h = height
    # Flared root collar + graceful slightly curved main trunk + 2 companion stems
    tr_pts = [
        (cx, cy, cz),
        (cx + 0.015 * h * math.cos(seed), cy + 0.015 * h * math.sin(seed), cz + 0.22 * h),
        (cx - 0.010 * h * math.sin(seed), cy + 0.018 * h * math.cos(seed), cz + 0.44 * h),
    ]
    _bm_loft_branch(bm, tr_pts, [0.036 * h, 0.024 * h, 0.016 * h], segs=9, mat_idx=bark_idx, flute_amp=0.08)

    for stem_i in range(2):
        sa = seed * 1.7 + stem_i * 2.6
        s_pts = [
            (cx + math.cos(sa) * 0.018 * h, cy + math.sin(sa) * 0.018 * h, cz),
            (cx + math.cos(sa) * 0.042 * h, cy + math.sin(sa) * 0.042 * h, cz + 0.26 * h),
            (cx + math.cos(sa) * 0.075 * h, cy + math.sin(sa) * 0.075 * h, cz + 0.48 * h),
        ]
        _bm_loft_branch(bm, s_pts, [0.017 * h, 0.012 * h, 0.008 * h], segs=7, mat_idx=bark_idx)

    # 6 primary boughs -> 12 secondary limbs -> apical leader twigs
    foliage_nodes = []
    n_boughs = 6
    trunk_top = Vector(tr_pts[-1])
    for k in range(n_boughs):
        ang = seed * 1.15 + k * (2.0 * math.pi / n_boughs)
        ca, sa = math.cos(ang), math.sin(ang)
        sp_k = (0.19 + 0.05 * ((k + int(seed * 3)) % 3)) * h * canopy_spread
        p0 = trunk_top + Vector((ca * 0.012 * h, sa * 0.012 * h, -0.02 * h))
        p1 = trunk_top + Vector((ca * sp_k * 0.55, sa * sp_k * 0.55, (0.15 + 0.03 * (k % 2)) * h))
        p2 = trunk_top + Vector((ca * sp_k, sa * sp_k, (0.28 + 0.04 * (k % 2)) * h))
        _bm_loft_branch(bm, [p0, p1, p2], [0.013 * h, 0.009 * h, 0.0055 * h], segs=6, mat_idx=bark_idx)
        foliage_nodes.append((p1 + Vector((0.0, 0.0, 0.04 * h)), ang, 0.90))

        for fork_s in (-0.46, +0.48):
            ang2 = ang + fork_s
            ca2, sa2 = math.cos(ang2), math.sin(ang2)
            f_mid = p2 + Vector((ca2 * 0.07 * h * canopy_spread, sa2 * 0.07 * h * canopy_spread, 0.09 * h))
            f_tip = p2 + Vector((ca2 * 0.14 * h * canopy_spread, sa2 * 0.14 * h * canopy_spread, 0.16 * h))
            _bm_loft_branch(bm, [p2, f_mid, f_tip], [0.006 * h, 0.004 * h, 0.0025 * h], segs=5, mat_idx=bark_idx)
            foliage_nodes.append((f_mid, ang2, 0.96))
            foliage_nodes.append((f_tip, ang2, 1.05))

    # 5 upper crown leader twigs & apical dome nodes
    for c_k in range(5):
        ac = seed * 0.9 + c_k * (2.0 * math.pi / 5.0)
        r_c = (0.06 + 0.05 * (c_k % 2)) * h * canopy_spread
        ap0 = trunk_top + Vector((0.0, 0.0, 0.02 * h))
        ap1 = trunk_top + Vector((math.cos(ac) * r_c * 0.6, math.sin(ac) * r_c * 0.6, 0.26 * h))
        ap2 = trunk_top + Vector((math.cos(ac) * r_c, math.sin(ac) * r_c, (0.44 + 0.05 * (c_k % 2)) * h))
        _bm_loft_branch(bm, [ap0, ap1, ap2], [0.009 * h, 0.006 * h, 0.003 * h], segs=5, mat_idx=bark_idx)
        foliage_nodes.append((ap1, ac, 0.95))
        foliage_nodes.append((ap2, ac, 1.08))

    # Dense graceful Ficus Amstel King leaf-twig rosettes (thin arched willow-like broadleaf sprays)
    for tip_idx, (tpos, tang, node_scale) in enumerate(foliage_nodes):
        for s_idx in range(4):
            phi_s = tang + s_idx * 1.57 + tip_idx * 0.73 + seed
            rr_s = (0.032 + 0.036 * ((s_idx + tip_idx) % 3)) * h * canopy_spread * node_scale
            sp_pos = tpos + Vector((
                rr_s * math.cos(phi_s),
                rr_s * math.sin(phi_s),
                (0.035 * math.sin(s_idx * 1.7 + tip_idx)) * h,
            ))
            if s_idx % 2 == 0:
                _bm_strut(bm, tpos, sp_pos, wx=0.006, wy=0.006, mat_idx=bark_idx, smooth=False)
            for lf_i in range(5):
                lyaw = phi_s + lf_i * (2.0 * math.pi / 5.0) + 0.25 * math.cos(tip_idx + lf_i)
                lpitch = -0.18 + 0.36 * ((lf_i + s_idx) % 3) / 2.0
                lroll = 0.32 * math.sin(lf_i * 1.9 + s_idx)
                lf_len = (0.056 + 0.018 * ((lf_i + tip_idx) % 3)) * h * node_scale
                lf_wid = lf_len * 0.38
                xf = (
                    Matrix.Translation(sp_pos + Vector((0.0, 0.0, (lf_i - 2) * 0.009 * h)))
                    @ Matrix.Rotation(lyaw, 4, 'Z')
                    @ Matrix.Rotation(lpitch, 4, 'Y')
                    @ Matrix.Rotation(lroll, 4, 'X')
                )
                _bm_leaf_blade(bm, xf, lf_len, lf_wid, droop=lf_len * 0.34, mat_idx=leaf_idx)


def _bm_teardrop_planter(bm, cx, cy, z0, length, width, rot_z, mat_white, mat_led, mat_moss, mat_leaf, seed=0.0):
    """
    Sculpts a smooth monolithic teardrop white Corian curb planter island (`каплевидная клумба`)
    with warm recessed LED underglow, bevelled top lip, undulating moss hill,
    and dense botanical fern groundcover fronds (ZERO icosphere balls).
    Returns `(tree_x, tree_y, tree_z)` inside the rounded belly.
    """
    n_seg = 36
    cr, sr = math.cos(rot_z), math.sin(rot_z)

    def _td_xy(ang_t, scale_r, z_pt):
        lx = 0.5 * length * math.cos(ang_t) * scale_r
        ly = 0.5 * width * math.sin(ang_t) * ((0.5 * (1.0 + math.cos(ang_t))) ** 0.72) * scale_r
        return Vector((cx + lx * cr - ly * sr, cy + lx * sr + ly * cr, z_pt))

    ring_led_b = [bm.verts.new(_td_xy((i / n_seg) * 2.0 * math.pi, 0.87, z0)) for i in range(n_seg)]
    ring_led_t = [bm.verts.new(_td_xy((i / n_seg) * 2.0 * math.pi, 0.89, z0 + 0.06)) for i in range(n_seg)]
    ring_bot = [bm.verts.new(_td_xy((i / n_seg) * 2.0 * math.pi, 0.91, z0 + 0.06)) for i in range(n_seg)]
    ring_mid = [bm.verts.new(_td_xy((i / n_seg) * 2.0 * math.pi, 1.02, z0 + 0.42)) for i in range(n_seg)]
    ring_out = [bm.verts.new(_td_xy((i / n_seg) * 2.0 * math.pi, 0.98, z0 + 0.78)) for i in range(n_seg)]
    ring_in = [bm.verts.new(_td_xy((i / n_seg) * 2.0 * math.pi, 0.81, z0 + 0.78)) for i in range(n_seg)]
    ring_bed = [bm.verts.new(_td_xy((i / n_seg) * 2.0 * math.pi, 0.79, z0 + 0.65)) for i in range(n_seg)]

    _bm_quad_strip(bm, ring_led_b, ring_led_t, mat_led, smooth=True)
    _bm_quad_strip(bm, ring_bot, ring_mid, mat_white, smooth=True)
    _bm_quad_strip(bm, ring_mid, ring_out, mat_white, smooth=True)
    _bm_quad_strip(bm, ring_out, ring_in, mat_white, smooth=True)
    _bm_quad_strip(bm, ring_in, ring_bed, mat_white, smooth=True)

    belly_shift = 0.14 * length
    tx_b = cx + belly_shift * cr
    ty_b = cy + belly_shift * sr
    moss_rings = []
    for r_frac in (0.79, 0.58, 0.34, 0.14):
        ring_m = []
        for si in range(n_seg):
            ang = (si / n_seg) * 2.0 * math.pi
            p_edge = _td_xy(ang, r_frac, z0 + 0.65)
            p_cent = Vector((tx_b, ty_b, z0 + 0.65))
            mix_f = 1.0 - (r_frac / 0.79)
            px = p_edge.x * (1.0 - 0.35 * mix_f) + p_cent.x * (0.35 * mix_f)
            py = p_edge.y * (1.0 - 0.35 * mix_f) + p_cent.y * (0.35 * mix_f)
            hill = 0.40 * (1.0 - (r_frac / 0.82) ** 2)
            wave = 0.055 * math.sin(3.0 * ang + seed) * (r_frac / 0.79)
            ring_m.append(bm.verts.new((px, py, z0 + 0.66 + max(0.0, hill + wave))))
        moss_rings.append(ring_m)
    for m_i in range(len(moss_rings) - 1):
        _bm_quad_strip(bm, moss_rings[m_i], moss_rings[m_i + 1], mat_moss, smooth=True)
    vc_moss = bm.verts.new((tx_b, ty_b, z0 + 1.04))
    for si in range(n_seg):
        f = bm.faces.new((moss_rings[-1][si], moss_rings[-1][(si + 1) % n_seg], vc_moss))
        f.material_index = mat_moss
        f.smooth = True

    # Lush radiating botanical fern/philodendron groundcover rosettes along the moss bed
    for sh_i in range(28):
        sa = (sh_i / 28.0) * 2.0 * math.pi + seed * 0.4 + 0.14 * math.sin(sh_i * 2.1)
        r_s = 0.24 + 0.42 * ((sh_i * 5) % 7) / 6.0
        p_sh = _td_xy(sa, r_s, z0 + 0.78 + 0.18 * (1.0 - r_s))
        m_sh = mat_leaf if (sh_i % 2 == 0) else mat_moss
        for f_k in range(5):
            fyaw = sa + f_k * (2.0 * math.pi / 5.0) + sh_i * 0.5
            xf = (
                Matrix.Translation(p_sh)
                @ Matrix.Rotation(fyaw, 4, 'Z')
                @ Matrix.Rotation(-0.42 - 0.15 * (f_k % 2), 4, 'Y')
            )
            _bm_leaf_blade(bm, xf, 0.28 + 0.08 * (f_k % 3), 0.13, droop=0.11, mat_idx=m_sh)

    return (tx_b, ty_b, z0 + 0.98)


def _bm_parametric_wave_bench(
    bm, ctrl_pts, n_ribs, mat_white, mat_dark,
    height_base=0.44, height_crest=0.92, depth_min=0.94, depth_max=1.36,
):
    """
    Constructs a sculpted parametric CNC-layered white Corian wave bench (`скамья-волна`) with
    contoured single-piece organic cross-section ribs riding above a dark mirrored shadow plinth.
    """
    dense = _catmull_rom_3d(ctrl_pts, sub_per_seg=10)
    if len(dense) < 2:
        return
    z0 = dense[0].z
    _bm_ribbon_wall(bm, dense, 0.24, z0, z0 + 0.08, mat_wall=mat_dark, smooth=True, round_caps=True)

    for ri in range(n_ribs):
        tf = ri / max(1, n_ribs - 1)
        fidx = tf * (len(dense) - 1)
        i0 = min(len(dense) - 2, int(fidx))
        frac = fidx - i0
        pc = dense[i0].lerp(dense[i0 + 1], frac)
        tang = (dense[i0 + 1] - dense[i0]).normalized()
        nx, ny = -tang.y, tang.x
        half_t = 0.041

        w_rib = depth_min + (depth_max - depth_min) * (0.5 + 0.5 * math.cos(tf * 2.0 * math.pi))
        hw = 0.5 * w_rib
        h_back = height_base + (height_crest - height_base) * (0.5 + 0.5 * math.sin(tf * 2.5 * math.pi - 0.35))
        crest_u = 0.24 * w_rib * math.sin(tf * 1.9 * math.pi)

        u_crest_in = max(-hw * 0.72, min(hw * 0.72, crest_u - 0.14))
        u_crest_out = max(-hw * 0.72, min(hw * 0.72, crest_u + 0.14))
        z_seat = 0.42
        z_dip = z_seat + 0.10 * max(0.0, h_back - height_base)
        profile_uz = [
            (-hw * 0.86, 0.07),
            (-hw, 0.24),
            (-hw * 0.94, z_seat),
            (0.5 * (-hw + u_crest_in), z_dip - 0.02),
            (u_crest_in, max(z_seat + 0.04, h_back - 0.04)),
            (crest_u, h_back),
            (u_crest_out, max(z_seat + 0.04, h_back - 0.05)),
            (0.5 * (u_crest_out + hw), z_dip - 0.03),
            (hw * 0.94, z_seat * 0.96),
            (hw, 0.22),
            (hw * 0.86, 0.07),
        ]

        front_vs, back_vs = [], []
        for uu, zz in profile_uz:
            cx_u = pc.x + uu * nx
            cy_u = pc.y + uu * ny
            front_vs.append(bm.verts.new((cx_u - half_t * tang.x, cy_u - half_t * tang.y, z0 + zz)))
            back_vs.append(bm.verts.new((cx_u + half_t * tang.x, cy_u + half_t * tang.y, z0 + zz)))

        f_front = bm.faces.new(list(reversed(front_vs)))
        f_front.material_index = mat_white
        f_front.smooth = False
        f_back = bm.faces.new(back_vs)
        f_back.material_index = mat_white
        f_back.smooth = False
        n_p = len(profile_uz)
        for pi in range(n_p):
            pn = (pi + 1) % n_p
            f_rim = bm.faces.new((front_vs[pi], front_vs[pn], back_vs[pn], back_vs[pi]))
            f_rim.material_index = mat_white
            f_rim.smooth = False


def _bm_living_green_wall(
    bm, base_pts, z_bot, z_max, mat_wall_foliage, mat_dark_leaf, mat_flower_accent, mat_soil,
    front_sign=1.0, mat_parapet_tri=None, mat_glass_rail=None, mat_steel=None,
    crown_slope=True,
):
    """
    Constructs a 1-to-1 photo-grade Lakhta Center multi-species botanical living vertical garden
    (`фитостена`, ref_li_02 / ref_li_03):
    - Waterproof felt backing + undulating lush mossy foliage cushion (zero bare gaps)
    - Hundreds of layered 2-segment arched fern/pothos/ivy leaf-spray fronds arranged in
      sweeping diagonal living botanical bands (ZERO faceted green stone/icosphere lumps!)
    - Optional gleaming silver-faceted triangular-mirror parapet band (`ref_li_02`) crowning the top lip
    """
    n_u = len(base_pts)
    if n_u < 2:
        return

    # 1. Compute top crest height profile along curve (sweeping architectural arch matching ref_li_02/03)
    v_bot_arr, v_top_arr = [], []
    z_tops = []
    front_normals = []
    tangents = []
    for ui, pt in enumerate(base_pts):
        tu = ui / (n_u - 1)
        if crown_slope:
            zt = z_bot + (z_max - z_bot) * (0.58 + 0.42 * math.sin(math.pi * (0.08 + 0.84 * tu)))
        else:
            zt = z_max
        z_tops.append(zt)
        p_next = base_pts[min(n_u - 1, ui + 1)]
        p_prev = base_pts[max(0, ui - 1)]
        tang = (p_next - p_prev).normalized()
        fn = Vector((tang.y * front_sign, -tang.x * front_sign, 0.0)).normalized()
        tangents.append(tang)
        front_normals.append(fn)
        v_bot_arr.append(bm.verts.new((pt.x, pt.y, z_bot)))
        v_top_arr.append(bm.verts.new((pt.x, pt.y, zt)))

    for ui in range(n_u - 1):
        f = bm.faces.new((v_bot_arr[ui], v_bot_arr[ui + 1], v_top_arr[ui + 1], v_top_arr[ui]))
        f.material_index = mat_soil
        f.smooth = True

    # 2. Undulating living foliage cushion backing (receives lakhta_int_phytowall_leaf diagonal band shader)
    n_z_cush = 8
    cush_grid = []
    for ui in range(n_u):
        p0 = base_pts[ui]
        fn = front_normals[ui]
        zt = z_tops[ui]
        tu = ui / (n_u - 1)
        col_c = []
        for zi in range(n_z_cush + 1):
            tz = zi / n_z_cush
            zz = z_bot + tz * (zt - z_bot)
            # Swirling diagonal botanical relief waves matching ref_li_02
            diag_wave = math.sin((tu * 2.8 - tz * 1.6) * math.pi * 2.0)
            bulge = 0.06 + 0.13 * math.sin(math.pi * max(0.08, min(0.95, tz))) * (0.78 + 0.22 * diag_wave)
            col_c.append(bm.verts.new((p0.x + fn.x * bulge, p0.y + fn.y * bulge, zz)))
        cush_grid.append(col_c)
    for ui in range(n_u - 1):
        for zi in range(n_z_cush):
            fc = bm.faces.new((cush_grid[ui][zi], cush_grid[ui + 1][zi], cush_grid[ui + 1][zi + 1], cush_grid[ui][zi + 1]))
            fc.material_index = mat_wall_foliage
            fc.smooth = True

    # 3. Hundreds of layered cascading botanical leaf-spray fronds in swirling diagonal living bands
    for ui in range(n_u):
        p0 = base_pts[ui]
        tang = tangents[ui]
        fn = front_normals[ui]
        zt = z_tops[ui]
        tu = ui / (n_u - 1)
        base_yaw = math.atan2(fn.y, fn.x)
        n_rows = max(10, int((zt - z_bot) / 0.26))
        for ri in range(n_rows):
            tz = (ri + 0.5) / n_rows
            zz = z_bot + 0.14 + tz * (zt - z_bot - 0.22) + 0.04 * math.sin(ui * 1.9 + ri * 2.3)
            # Diagonal swirling species wave phase (determines frond size & droop)
            band_phase = math.sin((tu * 2.6 - tz * 1.45) * math.pi * 2.0)
            wave_p = 0.13 + 0.10 * (0.5 + 0.5 * band_phase) + 0.04 * math.cos(ui * 1.5 - ri * 0.9)
            px = p0.x + fn.x * wave_p + tang.x * (0.11 * math.sin(ri * 2.1 + ui * 1.3))
            py = p0.y + fn.y * wave_p + tang.y * (0.11 * math.sin(ri * 2.1 + ui * 1.3))

            # Top crest band: lush cascading fern fronds; mid bands: ruffled pothos/philodendron rosettes
            is_top_fern = (tz > 0.78)
            mat_c = mat_wall_foliage if ((ui * 2 + ri) % 5 != 0) else mat_dark_leaf
            n_blades = 6 if is_top_fern else 5
            for lf_i in range(n_blades):
                spread_yaw = (lf_i - 0.5 * (n_blades - 1)) * 0.44 + 0.22 * math.sin(ui * 1.7 + ri * 1.3 + lf_i)
                ang_yaw = base_yaw + spread_yaw
                ang_pitch = (0.18 if is_top_fern else 0.08) + 0.24 * ((ui + ri + lf_i) % 3)
                ang_roll = 0.34 * math.sin(ui * 2.1 + ri * 1.2 + lf_i * 1.6)
                lf_len = (0.28 if is_top_fern else 0.21) + 0.06 * ((ui + lf_i * 2) % 3)
                lf_wid = (0.095 if is_top_fern else 0.115) + 0.025 * ((ri + lf_i) % 2)
                droop_v = lf_len * (0.48 if is_top_fern else 0.34)
                pos_lf = Vector((
                    px + fn.x * (0.025 * (lf_i % 3)),
                    py + fn.y * (0.025 * (lf_i % 3)),
                    zz + (lf_i - 2) * 0.032,
                ))
                xf = (
                    Matrix.Translation(pos_lf)
                    @ Matrix.Rotation(ang_yaw, 4, 'Z')
                    @ Matrix.Rotation(ang_pitch, 4, 'Y')
                    @ Matrix.Rotation(ang_roll, 4, 'X')
                )
                _bm_leaf_blade(bm, xf, lf_len, lf_wid, droop=droop_v, mat_idx=mat_c)

            # Subtle clustered ruffled botanical blossom petal fans (matching ref_li_02 floral ribbons)
            if mat_flower_accent is not None and abs(band_phase) > 0.86 and ((ui + ri) % 2 == 0):
                for fl_i in range(3):
                    fyaw = base_yaw + (fl_i - 1) * 0.52 + 0.18 * math.sin(ui + ri)
                    xf_fl = (
                        Matrix.Translation((px + fn.x * 0.12, py + fn.y * 0.12, zz + (fl_i - 1) * 0.035))
                        @ Matrix.Rotation(fyaw, 4, 'Z')
                        @ Matrix.Rotation(-0.18 + 0.22 * fl_i, 4, 'Y')
                    )
                    _bm_leaf_blade(bm, xf_fl, 0.11, 0.085, droop=0.025, mat_idx=mat_flower_accent)

    # 4. Gleaming Silver-Faceted Triangular-Mirror Parapet Band crowning the phytowall lip (ref_li_02 / ref_li_03)
    if mat_parapet_tri is not None:
        par_pts = [Vector((base_pts[i].x + front_normals[i].x * 0.06, base_pts[i].y + front_normals[i].y * 0.06, z_tops[i])) for i in range(n_u)]
        par_zb = [zt - 0.06 for zt in z_tops]
        par_zt = [zt + 0.44 for zt in z_tops]
        _bm_ribbon_wall(bm, par_pts, 0.16, par_zb, par_zt, mat_wall=mat_parapet_tri, smooth=False, round_caps=False)
        if mat_steel is not None:
            _bm_ribbon_wall(bm, par_pts, 0.18, [zt + 0.44 for zt in z_tops], [zt + 0.485 for zt in z_tops], mat_wall=mat_steel, smooth=True, round_caps=False)
        if mat_glass_rail is not None:
            _bm_ribbon_wall(bm, par_pts, 0.024, [zt + 0.485 for zt in z_tops], [zt + 1.05 for zt in z_tops], mat_wall=mat_glass_rail, smooth=True, round_caps=False)
            if mat_steel is not None:
                _bm_ribbon_wall(bm, par_pts, 0.045, [zt + 1.05 for zt in z_tops], [zt + 1.095 for zt in z_tops], mat_wall=mat_steel, smooth=True, round_caps=False)


# ==============================================================================
# SPRINT 40 (BLOCK D.3): 2-STORY ENTRANCE 13 PASSAGE & "PA PA POWER COFFEE" POD
# ==============================================================================

_S40_STROKE_FONT = {
    "P": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.58, 1.0)), ((0.58, 1.0), (0.72, 0.86)),
          ((0.72, 0.86), (0.72, 0.62)), ((0.72, 0.62), (0.58, 0.48)), ((0.58, 0.48), (0.0, 0.48))],
    "A": [((0.0, 0.0), (0.36, 1.0)), ((0.36, 1.0), (0.72, 0.0)), ((0.14, 0.34), (0.58, 0.34))],
    "O": [((0.18, 0.0), (0.56, 0.0)), ((0.56, 0.0), (0.74, 0.22)), ((0.74, 0.22), (0.74, 0.78)),
          ((0.74, 0.78), (0.56, 1.0)), ((0.56, 1.0), (0.18, 1.0)), ((0.18, 1.0), (0.0, 0.78)),
          ((0.0, 0.78), (0.0, 0.22)), ((0.0, 0.22), (0.18, 0.0))],
    "W": [((0.0, 1.0), (0.20, 0.0)), ((0.20, 0.0), (0.45, 0.64)),
          ((0.45, 0.64), (0.70, 0.0)), ((0.70, 0.0), (0.90, 1.0))],
    "E": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.64, 1.0)),
          ((0.0, 0.52), (0.54, 0.52)), ((0.0, 0.0), (0.66, 0.0))],
    "R": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.56, 1.0)), ((0.56, 1.0), (0.70, 0.86)),
          ((0.70, 0.86), (0.70, 0.62)), ((0.70, 0.62), (0.56, 0.48)), ((0.56, 0.48), (0.0, 0.48)),
          ((0.42, 0.48), (0.72, 0.0))],
    "C": [((0.68, 0.84), (0.52, 1.0)), ((0.52, 1.0), (0.18, 1.0)), ((0.18, 1.0), (0.0, 0.78)),
          ((0.0, 0.78), (0.0, 0.22)), ((0.0, 0.22), (0.18, 0.0)), ((0.18, 0.0), (0.52, 0.0)),
          ((0.52, 0.0), (0.68, 0.16))],
    "F": [((0.0, 0.0), (0.0, 1.0)), ((0.0, 1.0), (0.64, 1.0)), ((0.0, 0.52), (0.52, 0.52))],
    " ": [],
}


def _bm_tulip_cafe_table(bm, cx, cy, z0, mat_white, mat_cup=None, mat_dark=None, seed=0.0):
    """Builds a sleek Saarinen-style matte-white tulip pedestal cafe table (ref_d3_05)."""
    profile = [
        (0.255, 0.000),
        (0.250, 0.022),
        (0.185, 0.055),
        (0.105, 0.145),
        (0.062, 0.285),
        (0.050, 0.430),
        (0.064, 0.565),
        (0.118, 0.655),
        (0.215, 0.708),
        (0.415, 0.716),
        (0.420, 0.738),
        (0.405, 0.744),
    ]
    n_seg = 24
    rings = []
    for rad, zz in profile:
        ring = []
        for s in range(n_seg):
            a = (s / n_seg) * 2.0 * math.pi
            ring.append(bm.verts.new((cx + rad * math.cos(a), cy + rad * math.sin(a), z0 + zz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        _bm_quad_strip(bm, rings[i], rings[i + 1], mat_white, smooth=True, cap_start=(i == 0), cap_end=(i == len(rings) - 2))
    # Subtle ceramic coffee cup + saucer resting off-center on the tabletop
    if mat_cup is not None:
        ca, sa = math.cos(seed * 2.1 + 0.6), math.sin(seed * 2.1 + 0.6)
        ux, uy = cx + 0.14 * ca, cy + 0.14 * sa
        _bm_cyl(bm, ux, uy, z0 + 0.749, 0.068, 0.074, 0.010, segs=14, mat_idx=mat_cup, smooth=True)
        _bm_cyl(bm, ux, uy, z0 + 0.785, 0.032, 0.039, 0.064, segs=14, mat_idx=mat_cup, smooth=True)
        if mat_dark is not None:
            _bm_cyl(bm, ux, uy, z0 + 0.812, 0.033, 0.033, 0.006, segs=12, mat_idx=mat_dark, smooth=True)


def _bm_designer_cafe_chair(bm, cx, cy, z0, rot_z, mat_black):
    """Builds a sculpted matte-black European designer cafe chair w/ curved crescent backrest (ref_d3_05)."""
    cr, sr = math.cos(rot_z), math.sin(rot_z)

    def _wpt(lx, ly, lz):
        return Vector((cx + lx * cr - ly * sr, cy + lx * sr + ly * cr, z0 + lz))

    # 4 subtly splayed tapered tubular legs
    for sx, sy in ((-1.0, -1.0), (+1.0, -1.0), (-1.0, +1.0), (+1.0, +1.0)):
        p_bot = _wpt(sx * 0.215, sy * 0.220, 0.0)
        p_top = _wpt(sx * 0.175, sy * 0.175, 0.445)
        _bm_loft_branch(bm, [p_bot, p_top], [0.014, 0.018], segs=8, mat_idx=mat_black)

    # Cross under-seat frame struts
    _bm_strut(bm, _wpt(-0.17, -0.17, 0.425), _wpt(+0.17, +0.17, 0.425), wx=0.022, wy=0.022, mat_idx=mat_black)
    _bm_strut(bm, _wpt(-0.17, +0.17, 0.425), _wpt(+0.17, -0.17, 0.425), wx=0.022, wy=0.022, mat_idx=mat_black)

    # Sculpted rounded seat pan (z = 0.445..0.480m)
    _bm_cyl(bm, cx, cy, z0 + 0.462, 0.218, 0.212, 0.036, segs=20, mat_idx=mat_black, smooth=True)

    # Twin slender rear backrest uprights rising smoothly behind the seat
    for sy_b in (-0.155, +0.155):
        _bm_loft_branch(
            bm,
            [_wpt(-0.175, sy_b, 0.445), _wpt(-0.205, sy_b * 1.04, 0.620), _wpt(-0.218, sy_b * 1.06, 0.775)],
            [0.017, 0.016, 0.015],
            segs=8,
            mat_idx=mat_black,
        )

    # Sculpted curved crescent/horseshoe wraparound backrest (z = 0.655..0.805m)
    n_arc = 12
    back_rings = []
    for ai in range(n_arc + 1):
        ang = math.radians(102.0 + (ai / n_arc) * 156.0)
        rad_in, rad_out = 0.205, 0.232
        ca, sa = math.cos(ang), math.sin(ang)
        z_bot_b = 0.665 + 0.020 * abs(math.cos(ang - math.pi))
        z_top_b = 0.805 - 0.018 * (1.0 - abs(math.cos(ang - math.pi)))
        ring = [
            bm.verts.new(_wpt(rad_in * ca, rad_in * sa, z_bot_b)),
            bm.verts.new(_wpt(rad_out * ca, rad_out * sa, z_bot_b)),
            bm.verts.new(_wpt(rad_out * ca, rad_out * sa, z_top_b)),
            bm.verts.new(_wpt(rad_in * ca, rad_in * sa, z_top_b)),
        ]
        back_rings.append(ring)
    for ai in range(n_arc):
        _bm_quad_strip(bm, back_rings[ai], back_rings[ai + 1], mat_black, smooth=True, cap_start=(ai == 0), cap_end=(ai == n_arc - 1))


def _bm_rounded_cushion_block(bm, cx, cy, z0, sx, sy, sz, rot_z, mat_idx, bevel_r=0.075):
    """Lofts a plush rounded-edge upholstered architectural cushion volume (no harsh razor corners)."""
    cr, sr = math.cos(rot_z), math.sin(rot_z)
    hx, hy = max(0.08, 0.5 * sx), max(0.08, 0.5 * sy)
    br = min(bevel_r, hx * 0.42, hy * 0.42, sz * 0.34)
    # 16-point rounded rectangle perimeter in XY
    perim = []
    corners = ((+hx - br, +hy - br, 0.0), (-hx + br, +hy - br, 0.5 * math.pi),
               (-hx + br, -hy + br, math.pi), (+hx - br, -hy + br, 1.5 * math.pi))
    for ccx, ccy, a0 in corners:
        for k in range(4):
            a = a0 + (k / 3.0) * (0.5 * math.pi)
            perim.append((ccx + br * math.cos(a), ccy + br * math.sin(a)))
    # Vertical cushion bevel profile (inset_scale, z_frac)
    z_prof = [
        (0.92, 0.00),
        (0.985, 0.08),
        (1.00, 0.24),
        (1.00, 0.76),
        (0.975, 0.91),
        (0.89, 1.00),
    ]
    rings = []
    for sc, zf in z_prof:
        ring = []
        zz = z0 + zf * sz
        for px, py in perim:
            lx, ly = px * sc, py * sc
            ring.append(bm.verts.new((cx + lx * cr - ly * sr, cy + lx * sr + ly * cr, zz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        _bm_quad_strip(bm, rings[i], rings[i + 1], mat_idx, smooth=True, cap_start=(i == 0), cap_end=(i == len(rings) - 2))


def _bm_boucle_lounge_sofa(bm, cx, cy, z0, rot_z, mat_boucle, mat_dark, width=1.78, depth=0.96, arm_side=1):
    """Builds a warm pale-stone modular boucle architectural lounge sofa (ref_d3_05 foreground)."""
    cr, sr = math.cos(rot_z), math.sin(rot_z)

    def _wxy(lx, ly):
        return cx + lx * cr - ly * sr, cy + lx * sr + ly * cr

    # Recessed dark shadow plinth
    _bm_box(bm, cx, cy, z0 + 0.030, depth - 0.14, width - 0.14, 0.060, rot_z=rot_z, mat_idx=mat_dark, smooth=False)
    # Thick rounded monolithic seat cushion (z0 + 0.055..0.445m)
    _bm_rounded_cushion_block(bm, cx, cy, z0 + 0.055, depth, width, 0.390, rot_z, mat_boucle, bevel_r=0.09)
    # Chunky sculpted backrest block along -X edge (z0 + 0.40..0.81m)
    bx, by = _wxy(-0.5 * depth + 0.145, 0.0)
    _bm_rounded_cushion_block(bm, bx, by, z0 + 0.395, 0.275, width, 0.425, rot_z, mat_boucle, bevel_r=0.085)
    # Modular thick side armrest block(s) matching ref_d3_05 chunky pale-stone boucle islands
    arms = (-1.0, +1.0) if arm_side == 2 else ((float(arm_side),) if arm_side in (-1, 1) else ())
    for aside in arms:
        ax_w, ay_w = _wxy(0.06, aside * (0.5 * width - 0.135))
        _bm_rounded_cushion_block(bm, ax_w, ay_w, z0 + 0.385, depth - 0.14, 0.255, 0.385, rot_z, mat_boucle, bevel_r=0.08)


def _bm_potted_gallery_plant(bm, cx, cy, z0, height, mat_pot, mat_soil, mat_bark, mat_leaf, seed=0.0):
    """Builds a delicate indoor potted architectural plant (ZERO icosphere blobs!)."""
    pot_h = 0.64
    _bm_cyl(bm, cx, cy, z0 + pot_h * 0.5, 0.24, 0.295, pot_h, segs=22, mat_idx=mat_pot, smooth=True)
    _bm_cyl(bm, cx, cy, z0 + pot_h - 0.03, 0.265, 0.265, 0.04, segs=18, mat_idx=mat_soil, smooth=True)
    # 4 graceful multi-stem branching shoots w/ airy lanceolate leaf blades
    z_soil = z0 + pot_h - 0.02
    h_plant = max(0.75, height - pot_h)
    for st_i in range(4):
        ang = seed * 1.7 + st_i * (0.5 * math.pi) + 0.25 * math.sin(st_i * 2.1 + seed)
        ca, sa = math.cos(ang), math.sin(ang)
        sp = (0.24 + 0.09 * (st_i % 2)) * h_plant
        p0 = Vector((cx + ca * 0.04, cy + sa * 0.04, z_soil))
        p1 = Vector((cx + ca * sp * 0.48, cy + sa * sp * 0.48, z_soil + 0.52 * h_plant))
        p2 = Vector((cx + ca * sp, cy + sa * sp, z_soil + (0.86 + 0.14 * (st_i % 2)) * h_plant))
        _bm_loft_branch(bm, [p0, p1, p2], [0.018, 0.012, 0.006], segs=6, mat_idx=mat_bark)
        for node_p, node_sc in ((p1, 0.88), (p2, 1.05)):
            for lf_i in range(6):
                lyaw = ang + lf_i * (2.0 * math.pi / 6.0) + 0.3 * math.sin(st_i + lf_i)
                lpitch = -0.22 + 0.42 * ((lf_i + st_i) % 3) / 2.0
                xf = (
                    Matrix.Translation(node_p + Vector((0.0, 0.0, (lf_i - 2.5) * 0.022)))
                    @ Matrix.Rotation(lyaw, 4, 'Z')
                    @ Matrix.Rotation(lpitch, 4, 'Y')
                )
                _bm_leaf_blade(bm, xf, 0.24 * node_sc, 0.095 * node_sc, droop=0.08 * node_sc, mat_idx=mat_leaf)


def _bm_ovoid_cafe_pod(
    bm, cx, cy, z0, rot_z,
    mat_graphite, mat_dark, mat_white, mat_marble, mat_steel, mat_glass, mat_oak, mat_led, mat_ceram,
):
    """
    Constructs the flagship sculptural matte-patinated graphite ovoid "PA PA POWER COFFEE" pod (ref_d3_05):
    - Smooth double-walled asymmetric ovoid shell (~5.8 x 3.8 x 3.4m) with signature recessed diagonal seam
    - Overarching sculptural outer hooded cowl arch framing the recessed curved barista coffee-bar alcove
    - Interior honed-marble barista counter, chrome dual-group espresso machine, warm illuminated pastry vitrine
    - Crisp curved white vector-stroke "PA PA POWER COFFEE" lettering + stylized portrait medallion
    """
    z_mid = z0 + 1.62
    ax, ay, az = 2.76, 1.82, 1.72
    lz_floor = -1.60
    xform = Matrix.Translation((cx, cy, z_mid)) @ Matrix.Rotation(rot_z, 4, 'Z')
    rot_m = Matrix.Rotation(rot_z, 4, 'Z')

    def _ovoid_pt_and_nrm(phi, th, rad_off=0.0):
        c_th, s_th = math.cos(th), math.sin(th)
        c_ph, s_ph = math.cos(phi), math.sin(phi)
        # Subtle organic egg asymmetry: sleeker prow on -X, broad flank facing -Y
        egg_y = 1.0 - 0.06 * c_ph
        lx = (ax + rad_off) * c_th * c_ph
        ly = (ay * egg_y + rad_off) * c_th * s_ph
        lz = max(lz_floor, (az + rad_off) * s_th)
        nx = (c_th * c_ph) / max(0.2, ax)
        ny = (c_th * s_ph) / max(0.2, ay * egg_y)
        nz = s_th / max(0.2, az)
        n_l = Vector((nx, ny, nz)).normalized()
        return Vector((lx, ly, lz)), n_l

    # 1. Recessed dark floor shadow plinth skirt beneath ovoid pod
    _bm_cyl(bm, cx, cy, z0 + 0.032, 2.15, 2.22, 0.064, segs=36, rot_z=rot_z, mat_idx=mat_dark, smooth=True)

    # 2. Smooth double-walled ovoid shell (56 azimuth x 24 elevation) with a RAZOR-SMOOTH curved arch opening
    # (zero grid stair-stepping!): phi sweeps continuously from +26 deg around -180 deg to -42 deg, leaving
    # a clean monolithic curved crescent opening into the warmly lit barista coffee-bar alcove (ref_d3_05!).
    n_ph, n_th = 56, 24
    th_min = math.asin(max(-0.98, lz_floor / az))
    th_max = math.pi * 0.495
    wall_t = 0.16

    out_grid = [[None] * (n_th + 1) for _ in range(n_ph + 1)]
    in_grid = [[None] * (n_th + 1) for _ in range(n_ph + 1)]

    # Smoothly sweep phi from +26 deg -> +318 deg (-42 deg), curving the opening edge gently inward near the crown
    for it in range(n_th + 1):
        tv = it / n_th
        th = th_min + tv * (th_max - th_min)
        # Smoothly close the arch opening cleanly near the top crown (tv >= 0.72 -> full 360 closed dome!)
        open_half = math.radians(34.0) * max(0.0, 1.0 - (tv / 0.78) ** 2.2)
        phi_start = math.radians(-8.0) + open_half
        phi_span = 2.0 * math.pi - 2.0 * open_half
        for ip in range(n_ph + 1):
            phi = phi_start + (ip / n_ph) * phi_span
            p_o, n_o = _ovoid_pt_and_nrm(phi, th, 0.0)
            p_i = Vector((p_o.x - n_o.x * wall_t, p_o.y - n_o.y * wall_t, max(lz_floor, p_o.z - n_o.z * wall_t)))
            out_grid[ip][it] = bm.verts.new(xform @ p_o)
            in_grid[ip][it] = bm.verts.new(xform @ p_i)

    for ip in range(n_ph):
        for it in range(n_th):
            fo = bm.faces.new((out_grid[ip][it], out_grid[ip + 1][it], out_grid[ip + 1][it + 1], out_grid[ip][it + 1]))
            fo.material_index = mat_graphite
            fo.smooth = True
            fi = bm.faces.new((in_grid[ip][it + 1], in_grid[ip + 1][it + 1], in_grid[ip + 1][it], in_grid[ip][it]))
            fi.material_index = mat_dark
            fi.smooth = True

    # Smooth continuous monolithic 16cm wall-return lips framing both sides of the curved barista arch opening!
    for it in range(n_th):
        if (it / n_th) < 0.78:
            fc_l = bm.faces.new((in_grid[0][it], out_grid[0][it], out_grid[0][it + 1], in_grid[0][it + 1]))
            fc_l.material_index = mat_graphite
            fc_l.smooth = True
            fc_r = bm.faces.new((out_grid[n_ph][it], in_grid[n_ph][it], in_grid[n_ph][it + 1], out_grid[n_ph][it + 1]))
            fc_r.material_index = mat_graphite
            fc_r.smooth = True

    # Top pole cap on ovoid crown
    v_top_o = bm.verts.new(xform @ Vector((0.0, 0.0, az)))
    v_top_i = bm.verts.new(xform @ Vector((0.0, 0.0, az - wall_t)))
    for ip in range(n_ph):
        fto = bm.faces.new((out_grid[ip][n_th], out_grid[ip + 1][n_th], v_top_o))
        fto.material_index = mat_graphite
        fto.smooth = True
        fti = bm.faces.new((in_grid[ip + 1][n_th], in_grid[ip][n_th], v_top_i))
        fti.material_index = mat_dark
        fti.smooth = True

    # 3. Signature Diagonal Architectural Shadow Seam sweeping across the graphite ovoid flank (ref_d3_05)
    seam_pts = []
    for si in range(28):
        ts = si / 27.0
        # Sweeps from upper-left (-148 deg, +56 deg) smoothly down to lower-front (-82 deg, -52 deg)
        ph_s = math.radians(-148.0 + ts * 66.0)
        th_s = math.radians(56.0 - ts * 108.0)
        if th_s < th_min + 0.02:
            continue
        p_s, n_s = _ovoid_pt_and_nrm(ph_s, th_s, 0.007)
        seam_pts.append(xform @ p_s)
    for si in range(len(seam_pts) - 1):
        _bm_strut(bm, seam_pts[si], seam_pts[si + 1], wx=0.016, wy=0.016, mat_idx=mat_dark, smooth=False)

    # 4. Overarching Sculptural Outer Hooded Cowl Arch Shell wrapping the right cafe opening (ref_d3_05 right crescent!)
    n_cu, n_cv = 24, 16
    c_out, c_in = [], []
    for iu in range(n_cu + 1):
        tu = iu / n_cu
        # Sweeps around the right crescent from front-right (-12 deg) over +X prow to back (+128 deg),
        # leaving the dark sculptural arch opening clearly visible to the right of PA PA POWER COFFEE!
        phi_c = math.radians(-10.0 + tu * 138.0)
        c_ph, s_ph = math.cos(phi_c), math.sin(phi_c)
        # Dramatic sculptural +0.76m crescent wing overhang on +X side tapering into the upper crown
        bulge = 0.76 * (math.sin(math.pi * max(0.08, min(0.96, tu))) ** 0.52) + 0.16
        row_o, row_i = [], []
        for iv in range(n_cv + 1):
            tv = iv / n_cv
            th_c = th_min + tv * (math.radians(68.0) - th_min)
            c_th, s_th = math.cos(th_c), math.sin(th_c)
            rad_extra = bulge * (1.0 - 0.36 * (tv ** 1.5))
            xo = (ax + rad_extra) * c_th * c_ph + 0.32 * (1.0 - 0.6 * tv)
            yo = (ay + rad_extra * 0.78) * c_th * s_ph
            zo = max(lz_floor, (az + rad_extra * 0.58) * s_th)
            # Thick 0.28m monolithic hooded cowl shell
            xi = (ax + rad_extra - 0.28) * c_th * c_ph + 0.22 * (1.0 - 0.6 * tv)
            yi = (ay + rad_extra * 0.78 - 0.22) * c_th * s_ph
            zi = max(lz_floor, (az + rad_extra * 0.58 - 0.20) * s_th)
            row_o.append(bm.verts.new(xform @ Vector((xo, yo, zo))))
            row_i.append(bm.verts.new(xform @ Vector((xi, yi, zi))))
        c_out.append(row_o)
        c_in.append(row_i)

    for iu in range(n_cu):
        for iv in range(n_cv):
            fo = bm.faces.new((c_out[iu][iv], c_out[iu + 1][iv], c_out[iu + 1][iv + 1], c_out[iu][iv + 1]))
            fo.material_index = mat_graphite
            fo.smooth = True
            fi = bm.faces.new((c_in[iu][iv + 1], c_in[iu + 1][iv + 1], c_in[iu + 1][iv], c_in[iu][iv]))
            fi.material_index = mat_dark
            fi.smooth = True
        # Leading front lip cap & top crest cap of the outer cowl
        ft = bm.faces.new((c_out[iu][n_cv], c_out[iu + 1][n_cv], c_in[iu + 1][n_cv], c_in[iu][n_cv]))
        ft.material_index = mat_graphite
        ft.smooth = True
    for iv in range(n_cv):
        # Dramatic thick sculpted front crescent arch lip facing the camera (ref_d3_05 right edge!)
        fl = bm.faces.new((c_in[0][iv], c_out[0][iv], c_out[0][iv + 1], c_in[0][iv + 1]))
        fl.material_index = mat_graphite
        fl.smooth = True
        fr = bm.faces.new((c_out[n_cu][iv], c_in[n_cu][iv], c_in[n_cu][iv + 1], c_out[n_cu][iv + 1]))
        fr.material_index = mat_graphite
        fr.smooth = True

    # 5. Recessed Curved Barista Coffee-Bar Interior (honed marble counter, chrome espresso machine, pastry vitrine)
    def _pod_w(lx, ly, lz_from_floor):
        return xform @ Vector((lx, ly, lz_floor + lz_from_floor))

    # Warm interior terrazzo floor pad (tucked strictly inside ovoid footprint!) + fluted oak back-bar wall + shelving
    p_fl = _pod_w(0.15, 0.0, 0.015)
    _bm_cyl(bm, p_fl.x, p_fl.y, p_fl.z, 1.55, 1.55, 0.03, segs=24, mat_idx=mat_dark, smooth=True)
    # Fluted oak back-bar panel inside pod behind barista counter
    for sl_i in range(11):
        ly_sl = -0.78 + sl_i * 0.155
        p_sl = _pod_w(0.18, ly_sl, 1.32)
        _bm_box(bm, p_sl.x, p_sl.y, p_sl.z, 0.06, 0.10, 2.30, rot_z=rot_z, mat_idx=mat_oak, smooth=False)
    # Floating dark coffee-bar wall shelves + stacked white ceramic espresso cups
    for z_sh in (1.50, 1.96):
        p_sh = _pod_w(0.36, 0.0, z_sh)
        _bm_box(bm, p_sh.x, p_sh.y, p_sh.z, 0.28, 1.55, 0.035, rot_z=rot_z, mat_idx=mat_dark, smooth=False)
        for ci in range(5):
            p_cup = _pod_w(0.38, -0.56 + ci * 0.28, z_sh + 0.062)
            _bm_cyl(bm, p_cup.x, p_cup.y, p_cup.z, 0.036, 0.042, 0.082, segs=10, mat_idx=mat_ceram, smooth=True)
    # Concealed warm 3000K interior ceiling cove strip illuminating the coffee-bar alcove
    p_cl = _pod_w(1.05, -0.10, 2.58)
    _bm_box(bm, p_cl.x, p_cl.y, p_cl.z, 0.85, 1.15, 0.032, rot_z=rot_z, mat_idx=mat_led, smooth=False)

    # Curved Honed White-Ivory Marble Barista Counter tucked cleanly inside the arched right opening (zero poke-through!)
    bar_ang = rot_z + math.radians(-10.0)
    p_bar = _pod_w(1.12, -0.10, 0.49)
    _bm_box(bm, p_bar.x, p_bar.y, p_bar.z, 0.64, 1.56, 0.96, rot_z=bar_ang, mat_idx=mat_graphite, smooth=False)
    p_top = _pod_w(1.14, -0.10, 1.00)
    _bm_box(bm, p_top.x, p_top.y, p_top.z, 0.72, 1.64, 0.062, rot_z=bar_ang, mat_idx=mat_marble, smooth=False)

    # Professional Brushed-Stainless Dual-Group Espresso Machine + Espresso Grinder
    p_esp = _pod_w(1.08, +0.26, 1.25)
    _bm_box(bm, p_esp.x, p_esp.y, p_esp.z, 0.44, 0.64, 0.44, rot_z=bar_ang, mat_idx=mat_steel, smooth=False)
    p_drip = _pod_w(1.26, +0.24, 1.05)
    _bm_box(bm, p_drip.x, p_drip.y, p_drip.z, 0.14, 0.60, 0.04, rot_z=bar_ang, mat_idx=mat_dark, smooth=False)
    for gy_off in (-0.15, +0.15):
        p_grp = _pod_w(1.24, +0.26 + gy_off, 1.32)
        _bm_cyl(bm, p_grp.x, p_grp.y, p_grp.z, 0.052, 0.048, 0.10, segs=12, mat_idx=mat_steel, smooth=True)
    # Espresso bean grinder hopper
    p_grn = _pod_w(1.08, +0.62, 1.22)
    _bm_box(bm, p_grn.x, p_grn.y, p_grn.z, 0.18, 0.18, 0.34, rot_z=bar_ang, mat_idx=mat_dark, smooth=False)
    p_hop = _pod_w(1.08, +0.62, 1.50)
    _bm_cyl(bm, p_hop.x, p_hop.y, p_hop.z, 0.048, 0.10, 0.22, segs=14, mat_idx=mat_glass, smooth=True)

    # Warm-Illuminated Glass Pastry Display Vitrine (right-front of counter)
    p_vit = _pod_w(1.16, -0.46, 1.25)
    _bm_box(bm, p_vit.x, p_vit.y, p_vit.z, 0.50, 0.66, 0.44, rot_z=bar_ang, mat_idx=mat_glass, smooth=False)
    p_vled = _pod_w(1.16, -0.46, 1.46)
    _bm_box(bm, p_vled.x, p_vled.y, p_vled.z, 0.42, 0.60, 0.022, rot_z=bar_ang, mat_idx=mat_led, smooth=False)
    for z_tr in (1.08, 1.25):
        p_tr = _pod_w(1.16, -0.46, z_tr)
        _bm_box(bm, p_tr.x, p_tr.y, p_tr.z, 0.40, 0.56, 0.020, rot_z=bar_ang, mat_idx=mat_dark, smooth=False)
        for pi_p in range(3):
            p_cro = _pod_w(1.16, -0.62 + pi_p * 0.16, z_tr + 0.040)
            _bm_cyl(bm, p_cro.x, p_cro.y, p_cro.z, 0.052, 0.040, 0.052, segs=10, mat_idx=mat_oak, smooth=True)

    # 6. Crisp Curved 3D White Vector-Stroke "PA PA POWER" + "COFFEE" + Stylized Portrait Emblem (ref_d3_05)
    # Mapped mathematically onto the front ovoid flank (phi around -86..-50 deg, z around 2.02..2.36m)
    def _add_curved_stroke(phi0, th0, phi1, th1, half_w_rad_ph, half_w_rad_th, proud_in=0.002, proud_out=0.018, mat_i=mat_white):
        dp = phi1 - phi0
        dt = th1 - th0
        ln = math.hypot(dp, dt)
        if ln < 1e-6:
            return
        # Perpendicular offset in (phi, theta) space
        perp_p = -dt / ln * half_w_rad_ph
        perp_t = dp / ln * half_w_rad_th
        # Sample 3 steps along stroke so even long diagonals hug the ovoid shell cleanly
        n_sub = 3
        rings_st = []
        for si in range(n_sub + 1):
            tf = si / n_sub
            ph_c = phi0 + tf * dp
            th_c = th0 + tf * dt
            p_a, n_a = _ovoid_pt_and_nrm(ph_c - perp_p, th_c - perp_t, 0.0)
            p_b, n_b = _ovoid_pt_and_nrm(ph_c + perp_p, th_c + perp_t, 0.0)
            va_in = bm.verts.new(xform @ (p_a + n_a * proud_in))
            vb_in = bm.verts.new(xform @ (p_b + n_b * proud_in))
            vb_out = bm.verts.new(xform @ (p_b + n_b * proud_out))
            va_out = bm.verts.new(xform @ (p_a + n_a * proud_out))
            rings_st.append([va_in, vb_in, vb_out, va_out])
        for si in range(n_sub):
            _bm_quad_strip(bm, rings_st[si], rings_st[si + 1], mat_i, smooth=False, cap_start=(si == 0), cap_end=(si == n_sub - 1))

    def _draw_curved_text(text, phi_start_deg, th_base_deg, char_h_deg, char_w_deg, stroke_deg, mat_i=mat_white):
        cur_ph = math.radians(phi_start_deg)
        th_b = math.radians(th_base_deg)
        ch_h = math.radians(char_h_deg)
        ch_w = math.radians(char_w_deg)
        hw = math.radians(stroke_deg)
        for ch in text:
            if ch == " ":
                cur_ph += ch_w * 0.52
                continue
            segs = _S40_STROKE_FONT.get(ch, [])
            w_mul = 1.22 if ch == "W" else 1.0
            for (u0, v0), (u1, v1) in segs:
                _add_curved_stroke(
                    cur_ph + u0 * ch_w, th_b + v0 * ch_h,
                    cur_ph + u1 * ch_w, th_b + v1 * ch_h,
                    hw * 1.12, hw, mat_i=mat_i,
                )
            cur_ph += ch_w * (0.98 * w_mul)

    # Upper bold line "PA PA POWER" & right-aligned subtitle "COFFEE" (ref_d3_05 exact proportions!)
    _draw_curved_text("PA PA POWER", phi_start_deg=-86.5, th_base_deg=8.8, char_h_deg=5.2, char_w_deg=3.0, stroke_deg=0.44, mat_i=mat_white)
    _draw_curved_text("COFFEE", phi_start_deg=-67.5, th_base_deg=2.8, char_h_deg=3.0, char_w_deg=1.85, stroke_deg=0.28, mat_i=mat_white)

    # Stylized upright monochrome geometric portrait emblem right beside "PA PA POWER" (ref_d3_05)
    emb_ph = math.radians(-50.5)
    emb_th = math.radians(8.2)
    p_em, n_em = _ovoid_pt_and_nrm(emb_ph, emb_th, 0.010)
    w_em = xform @ p_em
    wn_em = (rot_m @ n_em).normalized()
    # Build exact upright orthonormal tangent basis (u_right, u_up, wn_em) so portrait stands vertically!
    u_right = Vector((0.0, 0.0, 1.0)).cross(wn_em)
    if u_right.length < 1e-5:
        u_right = Vector((1.0, 0.0, 0.0))
    else:
        u_right.normalize()
    u_up = wn_em.cross(u_right).normalized()
    m_em = Matrix((
        (u_right.x, u_up.x, wn_em.x, w_em.x),
        (u_right.y, u_up.y, wn_em.y, w_em.y),
        (u_right.z, u_up.z, wn_em.z, w_em.z),
        (0.0,       0.0,    0.0,     1.0),
    ))
    # Dark obsidian portrait oval backing + bright white faceted geometric portrait strokes (upright!)
    ret_ed = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.145, radius2=0.140, depth=0.014,
        matrix=m_em @ Matrix.Diagonal((0.78, 1.18, 1.0, 1.0)),
    )
    _mark_new_faces(bm, set(ret_ed["verts"]), mat_dark, smooth=False)
    for (fx, fy, fw, fh) in ((-0.036, 0.055, 0.044, 0.050), (0.036, 0.055, 0.044, 0.050),
                             (0.0, -0.005, 0.032, 0.072), (-0.038, -0.068, 0.048, 0.028), (0.038, -0.068, 0.048, 0.028)):
        ret_ep = bmesh.ops.create_cube(
            bm, size=1.0,
            matrix=m_em @ Matrix.Translation((fx, fy, 0.009)) @ Matrix.Diagonal((fw, fh, 0.008, 1.0)),
        )
        _mark_new_faces(bm, set(ret_ep["verts"]), mat_white, smooth=False)


def _bm_2f_lace_balcony(
    bm, x0, x1, y_back, z_deck,
    mat_marble, mat_champagne, mat_mirror, mat_dark, mat_led, mat_lace, mat_glass, mat_steel, mat_phyto, mat_leaf_dk,
):
    """
    Constructs the 2F Gallery Balcony Overlook (Z_deck=4.65m, ref_d3_04 & ref_d3_06):
    - Mirror-polished Emperador dark-marble balcony deck
    - Faceted champagne-bronze sloped under-soffit w/ recessed mirror-triangle facets & warm 3000K downlights
    - Curved laser-cut mirror-silver Voronoi/geometric lace balustrade framed in brushed brass
    - Cascading botanical fern/ivy greenery strip along the balcony soffit edge + stainless gallery column
    """
    n_bays = 28
    xs = [x0 + (i / n_bays) * (x1 - x0) for i in range(n_bays + 1)]

    def _y_edge(xv):
        # Sweeps forward over West lounge (Y~-1.48) and curves gracefully behind the ovoid pod (Y~-2.35)
        t_x = (xv - x0) / max(1e-6, x1 - x0)
        pod_notch = 0.56 * math.exp(-((xv - 76.2) / 6.2) ** 2)
        wave = 0.28 * math.sin(t_x * math.pi * 2.0)
        return -1.78 - pod_notch + wave

    edge_pts = [Vector((xv, _y_edge(xv), z_deck)) for xv in xs]

    # 1. Mirror-polished Emperador dark-marble 2F walkable deck (Z = z_deck) + thin fascia edge
    v_top_b, v_top_f = [], []
    v_bot_b, v_bot_f = [], []
    for i, ep in enumerate(edge_pts):
        v_top_b.append(bm.verts.new((ep.x, y_back, z_deck)))
        v_top_f.append(bm.verts.new((ep.x, ep.y, z_deck)))
        v_bot_b.append(bm.verts.new((ep.x, y_back, z_deck - 0.82)))
        v_bot_f.append(bm.verts.new((ep.x, ep.y, z_deck - 0.14)))

    for i in range(n_bays):
        # Walkable 2F dark marble top floor
        ft = bm.faces.new((v_top_b[i], v_top_b[i + 1], v_top_f[i + 1], v_top_f[i]))
        ft.material_index = mat_marble
        ft.smooth = False
        # Outer balcony nose fascia
        ff = bm.faces.new((v_bot_f[i], v_bot_f[i + 1], v_top_f[i + 1], v_top_f[i]))
        ff.material_index = mat_champagne
        ff.smooth = False
    # West & East deck end caps
    for idx_cap, rev in ((0, True), (n_bays, False)):
        q = (v_bot_b[idx_cap], v_bot_f[idx_cap], v_top_f[idx_cap], v_top_b[idx_cap])
        fc = bm.faces.new(tuple(reversed(q)) if rev else q)
        fc.material_index = mat_champagne
        fc.smooth = False

    # 2. Faceted Champagne-Bronze Sloped Under-Soffit w/ ~24% Mirror-Triangle Facets & Warm 3000K Downlights (ref_d3_04)
    n_rows_s = 3
    sof_grid = []
    for i, ep in enumerate(edge_pts):
        col_s = []
        for r in range(n_rows_s + 1):
            tr = r / n_rows_s
            yy = y_back + tr * (ep.y - y_back)
            zz = (z_deck - 0.82) + tr * (0.68)
            col_s.append(bm.verts.new((ep.x, yy, zz)))
        sof_grid.append(col_s)

    for i in range(n_bays):
        for r in range(n_rows_s):
            p00 = sof_grid[i][r]
            p10 = sof_grid[i + 1][r]
            p11 = sof_grid[i + 1][r + 1]
            p01 = sof_grid[i][r + 1]
            # Split every quad into 2 crisp architectural triangles with deterministic mirror & dark-acoustic inlays
            h1 = (i * 7 + r * 5) % 11
            h2 = (i * 5 + r * 9 + 3) % 11
            m1 = mat_mirror if h1 in (1, 6) else (mat_dark if h1 == 9 else mat_champagne)
            m2 = mat_mirror if h2 in (2, 8) else (mat_dark if h2 == 4 else mat_champagne)
            t1 = bm.faces.new((p00, p01, p10))
            t1.material_index = m1
            t1.smooth = False
            t2 = bm.faces.new((p10, p01, p11))
            t2.material_index = m2
            t2.smooth = False
            # Recessed circular warm 3000K downlight cans matching ref_d3_04 ceiling sparkles
            if (i % 2 == 0) and (r == 1):
                mc = (p00.co + p10.co + p11.co + p01.co) * 0.25
                _bm_cyl(bm, mc.x, mc.y, mc.z - 0.015, 0.062, 0.062, 0.032, segs=10, mat_idx=mat_dark, smooth=False)
                _bm_cyl(bm, mc.x, mc.y, mc.z - 0.028, 0.040, 0.040, 0.014, segs=10, mat_idx=mat_led, smooth=False)

    # Cascading greenery lip along the West-side balcony soffit edge (ref_d3_04 top-right accent!)
    for i in range(2, 13):
        ep = edge_pts[i]
        for fk in range(4):
            fyaw = math.pi * 0.5 + (fk - 1.5) * 0.45 + 0.15 * math.sin(i * 1.9)
            xf = (
                Matrix.Translation((ep.x + (fk - 1.5) * 0.24, ep.y + 0.06, z_deck - 0.14))
                @ Matrix.Rotation(fyaw, 4, 'Z')
                @ Matrix.Rotation(0.35 + 0.18 * (fk % 2), 4, 'Y')
            )
            _bm_leaf_blade(bm, xf, 0.34, 0.10, droop=0.18, mat_idx=mat_phyto if (fk % 2 == 0) else mat_leaf_dk)

    # 3. Curved Laser-Cut Mirror-Silver Voronoi / Geometric Lace Balustrade Framed in Brushed Brass (ref_d3_06!)
    rail_pts = [Vector((ep.x, ep.y - 0.08, z_deck)) for ep in edge_pts]
    # Brushed-brass bottom base channel (Z = z_deck..z_deck+0.075) & chamfered top coping handrail (Z = z_deck+1.07..1.135)
    _bm_ribbon_wall(bm, rail_pts, 0.052, z_deck, z_deck + 0.075, mat_wall=mat_champagne, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm, rail_pts, 0.060, z_deck + 1.070, z_deck + 1.135, mat_wall=mat_champagne, smooth=True, round_caps=False)
    # Slim outer safety glass sheet tucked behind the lace filigree (never hides the silver lace from 2F viewers!)
    glass_pts = [Vector((ep.x, ep.y - 0.045, z_deck)) for ep in edge_pts]
    _bm_ribbon_wall(bm, glass_pts, 0.008, z_deck + 0.072, z_deck + 1.072, mat_wall=mat_glass, smooth=True, round_caps=False)

    # True 3D laser-cut mirror-silver Voronoi / geometric triangular-star lace filigree across all 28 curved bays!
    z_l0, z_l1 = z_deck + 0.075, z_deck + 1.070
    # Dense architectural Voronoi-star lace topology (u, v in [0,1]) matching ref_d3_06 lace density
    lace_nodes_base = [
        (0.00, 0.00), (0.33, 0.00), (0.67, 0.00), (1.00, 0.00),
        (0.00, 0.50), (1.00, 0.50),
        (0.00, 1.00), (0.33, 1.00), (0.67, 1.00), (1.00, 1.00),
        # Interior irregular Voronoi/star hub vertices
        (0.18, 0.24), (0.50, 0.18), (0.82, 0.26),
        (0.28, 0.52), (0.72, 0.48),
        (0.16, 0.78), (0.50, 0.82), (0.84, 0.76),
        (0.50, 0.50),
    ]
    lace_edges = [
        (0, 10), (1, 10), (1, 11), (2, 11), (2, 12), (3, 12),
        (4, 10), (4, 13), (4, 15), (5, 12), (5, 14), (5, 17),
        (6, 15), (7, 15), (7, 16), (8, 16), (8, 17), (9, 17),
        (10, 11), (11, 12), (10, 13), (11, 13), (11, 18), (11, 14), (12, 14),
        (13, 18), (18, 14), (13, 15), (13, 16), (18, 16), (14, 16), (14, 17), (15, 16), (16, 17),
    ]
    # Gleaming laser-cut mirror-silver micro-triangles (authentic solid/void architectural lace contrast!)
    lace_tris = [
        (0, 1, 10), (2, 3, 12), (6, 7, 15), (8, 9, 17),
        (11, 13, 18), (14, 16, 18), (10, 13, 4), (12, 14, 5),
        (1, 10, 11), (7, 15, 16),
    ]

    for bi in range(n_bays):
        pA = rail_pts[bi]
        pB = rail_pts[bi + 1]
        pts_3d = []
        for ni, (nu, nv) in enumerate(lace_nodes_base):
            uu, vv = nu, nv
            if ni >= 10:
                uu = max(0.08, min(0.92, nu + 0.055 * math.sin(bi * 2.3 + ni * 1.7)))
                vv = max(0.08, min(0.92, nv + 0.050 * math.cos(bi * 1.9 + ni * 2.1)))
            px = pA.x + uu * (pB.x - pA.x)
            py = pA.y + uu * (pB.y - pA.y)
            pz = z_l0 + vv * (z_l1 - z_l0)
            pts_3d.append(Vector((px, py, pz)))

        # Slim vertical brass seam post every 4 bays
        if bi % 4 == 0:
            _bm_box(bm, pA.x, pA.y, 0.5 * (z_l0 + z_l1), 0.028, 0.044, z_l1 - z_l0, mat_idx=mat_champagne, smooth=False)

        for ei, (ea, eb) in enumerate(lace_edges):
            _bm_strut(
                bm, pts_3d[ea], pts_3d[eb],
                wx=0.026, wy=0.016,
                mat_idx=mat_steel if (ei % 3 == 0) else mat_lace,
                smooth=False,
            )

        # Double-sided gleaming silver/mirror laser-cut micro-triangle inlays catching gallery light (ref_d3_06)
        for ti, (ta, tb, tc) in enumerate(lace_tris):
            if (bi + ti) % 2 == 0:
                m_tri = mat_mirror if ((bi * 3 + ti) % 3 == 0) else mat_steel
                for dy_s in (-0.008, +0.008):
                    v0 = bm.verts.new(pts_3d[ta] + Vector((0.0, dy_s, 0.0)))
                    v1 = bm.verts.new(pts_3d[tb] + Vector((0.0, dy_s, 0.0)))
                    v2 = bm.verts.new(pts_3d[tc] + Vector((0.0, dy_s, 0.0)))
                    try:
                        ft_l = bm.faces.new((v0, v1, v2) if dy_s > 0 else (v0, v2, v1))
                        ft_l.material_index = m_tri
                        ft_l.smooth = False
                    except ValueError:
                        pass

    # 4. Sleek Brushed-Stainless 2F Structural Gallery Column w/ Panel Reveals (ref_d3_06 left!)
    col_x, col_y = 61.2, -3.78
    _bm_box(bm, col_x, col_y, 0.5 * (z_deck + 8.95), 0.64, 0.54, 8.95 - z_deck, mat_idx=mat_steel, smooth=False)
    for z_rv in (5.65, 6.75, 7.85):
        _bm_box(bm, col_x, col_y, z_rv, 0.66, 0.56, 0.025, mat_idx=mat_dark, smooth=False)


def _build_passage_cafe_and_2f_gallery_into_bm(bm, fz):
    """
    Populates the 2-story Entrance 13 Passage Gallery (X=56.0..87.2, Y=-4.6..+3.85, Z=0.44..9.02m)
    inside `Lakhta_Visitor_Entrance13_And_WC` (100% clear of ENT_01, CAM_01..03, spiral stair & phytowall):
    - Tall spider-fitted glass curtain-wall fins w/ stainless clamp plates, twin wind tie-rods & roller blinds
    - Sculptural matte-patinated graphite ovoid "PA PA POWER COFFEE" cafe pod (passage_patina_graphite)
    - 6 white tulip pedestal cafe tables + 14 sculpted matte-black designer cafe chairs
    - 4 warm pale-stone modular boucle lounge sofas (passage_boucle_stone) + 3 low stone coffee tables + 4 potted plants
    - 2F Gallery Balcony Overlook w/ faceted champagne-bronze soffit, recessed mirror triangles & laser-cut lace balustrade
    Material indices match `build_visitor_entrance13_and_wc` `m_list`:
      0=terrazzo, 2=wood, 3=steel, 4=glass, 5=led, 8=ceramic, 10=mirror, 11=marble, 12=oak,
      13=dark_slot, 15=glass_fin, 17=phyto, 19=bark, 20=leaf_dk, 23=ivory_marble, 28=ceil_ivory,
      29=patina_graphite, 30=boucle_stone, 31=champagne_brz, 32=lace_chrome, 33=corian_white
    """
    z_fl = fz + 0.006  # 0.446m flush micro-terrazzo gallery finish

    # 1. Seamless honed micro-terrazzo gallery floor + matte-ivory 2-story ceiling w/ curved 3500K LED coves
    _bm_box(bm, 71.6, -0.38, fz + 0.003, 31.2, 8.40, 0.006, mat_idx=0, smooth=False)
    # 2-story acoustic ceiling at Z=8.95m (strictly < 10.75m & > 2.6m below Kalzip roof -> 0 roof penetrations!)
    _bm_box(bm, 71.6, -0.38, 8.98, 31.2, 8.45, 0.08, mat_idx=28, smooth=False)
    # 3 sweeping curved linear warm 3500K recessed ceiling coves (glowing downward cleanly, ref_d3_06 top!)
    for cove_y_off, cove_amp in ((-2.4, +0.45), (+0.2, -0.55), (+2.1, +0.35)):
        cove_pts = _catmull_rom_3d([
            (57.8, cove_y_off, 8.93),
            (65.5, cove_y_off + cove_amp, 8.93),
            (74.5, cove_y_off - cove_amp * 0.7, 8.93),
            (85.2, cove_y_off + cove_amp * 0.4, 8.93),
        ], sub_per_seg=8)
        _bm_ribbon_wall(bm, cove_pts, 0.16, 8.92, 8.96, mat_wall=13, smooth=True, round_caps=True)
        _bm_ribbon_wall(bm, cove_pts, 0.11, 8.88, 8.92, mat_wall=5, smooth=True, round_caps=True)

    # 2. Tall Spider-Fitted Glass Curtain-Wall Fins, Brushed-Stainless Clamps & Wind Tie-Rods (ref_d3_05 right!)
    # North Glazed Gallery Wall (Y=+3.76, X=56.2..86.8, Z=0.44..8.88m)
    x_gw0, x_gw1 = 56.2, 86.8
    n_gbays = 14
    dx_gb = (x_gw1 - x_gw0) / n_gbays
    _bm_box(bm, 0.5 * (x_gw0 + x_gw1), 3.78, 4.66, x_gw1 - x_gw0, 0.032, 8.44, mat_idx=4, smooth=False)
    # Base & head anodized glazing channels + charcoal roller-blind valances along upper glass (ref_d3_06)
    _bm_box(bm, 0.5 * (x_gw0 + x_gw1), 3.74, fz + 0.06, x_gw1 - x_gw0, 0.14, 0.12, mat_idx=13, smooth=False)
    _bm_box(bm, 0.5 * (x_gw0 + x_gw1), 3.68, 8.48, x_gw1 - x_gw0, 0.24, 0.72, mat_idx=13, smooth=False)
    for gi in range(n_gbays + 1):
        gx = x_gw0 + gi * dx_gb
        # Tall structural glass wind fin projecting inward
        _bm_box(bm, gx, 3.52, 4.66, 0.038, 0.46, 8.38, mat_idx=15, smooth=False)
        # Base & top stainless fin clamp shoes
        for z_sh in (fz + 0.11, 8.76):
            _bm_box(bm, gx, 3.52, z_sh, 0.085, 0.50, 0.20, mat_idx=3, smooth=False)
        # Horizontal stainless spider clamp plates & bolted buttons at 3 heights (ref_d3_05 right!)
        for z_sp in (2.55, 5.10, 7.20):
            _bm_box(bm, gx, 3.68, z_sp, 0.42, 0.045, 0.095, mat_idx=3, smooth=False)
            _bm_box(bm, gx, 3.46, z_sp, 0.075, 0.44, 0.075, mat_idx=3, smooth=False)
            for bx_s in (-0.14, +0.14):
                _bm_cyl(bm, gx + bx_s, 3.72, z_sp, 0.022, 0.022, 0.05, segs=8, rot_x=math.pi * 0.5, mat_idx=3, smooth=True)
    # Twin horizontal brushed-stainless tubular wind-bracing tie-rods across upper glazing (ref_d3_05 top-right!)
    for z_rod in (6.92, 7.46):
        _bm_cyl(bm, 0.5 * (x_gw0 + x_gw1), 3.32, z_rod, 0.022, 0.022, x_gw1 - x_gw0, segs=10, rot_y=math.pi * 0.5, mat_idx=3, smooth=True)
        for gi in range(n_gbays + 1):
            gx = x_gw0 + gi * dx_gb
            _bm_strut(bm, (gx, 3.32, z_rod), (gx, 3.66, z_rod + 0.08), wx=0.024, wy=0.024, mat_idx=3, smooth=False)

    # West Glazed Return Wall (X=56.2, Y=-4.5..+3.78) + East Architectural Matte-Ivory Feature Wall (X=87.1, Y=-4.5..+3.78)
    _bm_box(bm, 56.2, -0.36, 4.66, 0.035, 8.28, 8.44, mat_idx=4, smooth=False)
    for wy in (-3.2, -1.2, +0.8, +2.8):
        _bm_box(bm, 56.44, wy, 4.66, 0.44, 0.036, 8.38, mat_idx=15, smooth=False)
        for z_sp in (2.55, 5.10, 7.20):
            _bm_box(bm, 56.28, wy, z_sp, 0.045, 0.40, 0.090, mat_idx=3, smooth=False)
    _bm_box(bm, 87.1, -0.36, 4.68, 0.24, 8.35, 8.50, mat_idx=28, smooth=False)
    for ey_r in (-3.0, -1.2, +0.6, +2.4):
        _bm_box(bm, 86.96, ey_r, 4.68, 0.04, 0.04, 8.40, mat_idx=13, smooth=False)

    # 3. Hero Sculptural Matte-Patinated Graphite Ovoid Cafe Pod ("PA PA POWER COFFEE", ref_d3_05)
    # Oriented at +48 deg so the smooth ovoid flank + diagonal seam + "PA PA POWER COFFEE" face SE
    # toward the boucle lounge & Entrance 13 doorway, while the hooded cowl & glowing barista bar open
    # on the right right in front of the sunlit spider-fitted glass curtain wall (1-to-1 ref_d3_05!).
    _bm_ovoid_cafe_pod(
        bm, cx=75.6, cy=+0.25, z0=z_fl, rot_z=math.radians(+48.0),
        mat_graphite=29, mat_dark=13, mat_white=33, mat_marble=23,
        mat_steel=3, mat_glass=4, mat_oak=12, mat_led=5, mat_ceram=8,
    )

    # 4. 6 Sleek White Tulip Pedestal Cafe Tables + 14 Sculpted Matte-Black Designer Cafe Chairs (ref_d3_05)
    table_specs = [
        # (tx, ty, chair_angles_deg_list, seed)
        (77.4, -1.65, [195.0, -35.0], 1.1),          # Left-front right beneath PA PA POWER flank (ref_d3_05 left!)
        (79.2, -0.75, [210.0, -15.0], 2.3),          # Center-front beside hooded cowl opening (ref_d3_05 center!)
        (80.8, +2.05, [155.0, -45.0], 3.5),          # Right-front beside sunlit spider-glass curtain wall (ref_d3_05 right!)
        (70.5, -0.75, [145.0, -40.0], 4.7),          # West-side cafe bay beside pod left flank
        (61.8, +2.05, [190.0, 290.0, 40.0], 5.9),    # Far-west sunlit window bay (3 chairs)
        (66.4, +2.25, [175.0, 275.0, 25.0], 7.1),    # Mid-west sunlit window bay (3 chairs)
    ]
    for tx, ty, c_angs, tseed in table_specs:
        _bm_tulip_cafe_table(bm, tx, ty, z_fl, mat_white=33, mat_cup=8, mat_dark=13, seed=tseed)
        for ca_deg in c_angs:
            ca_rad = math.radians(ca_deg)
            ch_x = tx + 0.64 * math.cos(ca_rad)
            ch_y = ty + 0.64 * math.sin(ca_rad)
            _bm_designer_cafe_chair(bm, ch_x, ch_y, z_fl, rot_z=ca_rad + math.pi, mat_black=13)

    # 5. 4 Warm Pale-Stone Modular Boucle Lounge Sofas (passage_boucle_stone) + 3 Low Stone Coffee Tables (ref_d3_05 foreground!)
    # East foreground lounge pair right in front of the "PA PA POWER COFFEE" pod (matches ref_d3_05 bottom foreground!)
    _bm_boucle_lounge_sofa(bm, 81.4, -2.05, z_fl, rot_z=math.radians(+135.0), mat_boucle=30, mat_dark=13, width=1.82, depth=0.96, arm_side=1)
    _bm_boucle_lounge_sofa(bm, 83.2, -0.75, z_fl, rot_z=math.radians(+156.0), mat_boucle=30, mat_dark=13, width=1.74, depth=0.94, arm_side=-1)
    # West gallery lounge pair
    _bm_boucle_lounge_sofa(bm, 67.4, -0.95, z_fl, rot_z=math.radians(+18.0),  mat_boucle=30, mat_dark=13, width=1.78, depth=0.94, arm_side=2)
    _bm_boucle_lounge_sofa(bm, 63.6, -0.32, z_fl, rot_z=math.radians(+4.0),   mat_boucle=30, mat_dark=13, width=1.82, depth=0.96, arm_side=2)

    # 3 Low Architectural Stone Coffee Tables / Monolithic Plinths (ref_d3_05)
    for (kx, ky, kw, kd, kz_h, kr) in (
        (80.6, -1.15, 0.92, 0.66, 0.34, 0.65),
        (65.5, -0.55, 0.88, 0.64, 0.34, 0.12),
        (84.4, +2.35, 1.35, 0.58, 0.44, -0.10),  # Low concrete/stone architectural block near far-right glass (ref_d3_05!)
    ):
        _bm_box(bm, kx, ky, z_fl + 0.03, kw - 0.14, kd - 0.14, 0.06, rot_z=kr, mat_idx=13, smooth=False)
        _bm_rounded_cushion_block(bm, kx, ky, z_fl + 0.055, kw, kd, kz_h, kr, mat_idx=23, bevel_r=0.04)

    # 6. 4 Delicate Architectural Potted Indoor Plants (ZERO icosphere blobs!)
    for px_p, py_p, ph_p, ps_p in (
        (59.0, +2.65, 1.75, 1.2),
        (70.6, +2.85, 1.85, 2.7),
        (85.2, +0.95, 1.70, 4.1),
        (85.2, -2.75, 1.80, 5.4),
    ):
        _bm_potted_gallery_plant(bm, px_p, py_p, z_fl, height=ph_p, mat_pot=33, mat_soil=13, mat_bark=19, mat_leaf=17, seed=ps_p)

    # 7. 2F Gallery Balcony Overlook w/ Faceted Champagne-Bronze Soffit & Mirror-Silver Lace Balustrade (ref_d3_04 & ref_d3_06)
    _bm_2f_lace_balcony(
        bm, x0=56.8, x1=86.8, y_back=-4.52, z_deck=4.65,
        mat_marble=11, mat_champagne=31, mat_mirror=10, mat_dark=13, mat_led=5,
        mat_lace=32, mat_glass=4, mat_steel=3, mat_phyto=17, mat_leaf_dk=20,
    )


# ==============================================================================
# 1. ENTRANCE #13, RIBBON CONCOURSE, SPIRAL AMPHITHEATER & PUBLIC WC
# ==============================================================================

def build_visitor_entrance13_and_wc(parent_col, mats):
    """
    Builds the Eastern Glass Pavilion Public Interior (`Lakhta_Visitor_Entrance_WC`):
    - Hole-punched terrazzo floor clipped strictly inside the curved glass pavilion
    - Swept double-height GFRC acoustic shell ceiling with 9 dark slots + pinpoint LED pairs
    - Panoramic structural glass fins, transoms, spider brackets & 4 revolving glass airlocks
    - Undulating S-curve white GFRC ribbon benches with oak seat inlays & warm LED coves
    - Elliptical spiral white Amphitheater & monolithic solid-soffit 28-tread oak staircase
    - Sculpted reception prow, 36-batten oak security rotunda, X-ray scanners & turnstiles
    - Luxury Public Visitor WC Restroom Suite
    """
    col = _get_or_create_col("Lakhta_Visitor_Entrance_WC", parent_col)

    mat_terrazzo = _mat(mats, "visitor_light_terrazzo", "lobby_floor", "concrete_slab")
    mat_white = _mat(mats, "visitor_white_sculpt", "podium")
    mat_wood = _mat(mats, "visitor_wood_slat", "visitor_oak_treads")
    mat_steel = _mat(mats, "brushed_stainless", "elevator_stainless", "steel_columns")
    mat_glass = _mat(mats, "interior_glass", "atrium_clear_glass", "glass")
    mat_led = _mat(mats, "interior_lighting", "skybridge_warm_led")
    mat_tile = _mat(mats, "visitor_wc_tile", "visitor_white_sculpt")
    mat_frost = _mat(mats, "visitor_frosted_glass", "interior_glass", "glass")
    mat_ceram = _mat(mats, "visitor_ceramic", "visitor_white_sculpt")
    mat_mullion = _mat(mats, "mullion", "crane_dark")
    mat_mirror = _mat(mats, "visitor_mirror", "elevator_stainless")
    mat_marble = _mat(mats, "lakhta_int_emperador_marble", "visitor_dark_marble", "mullion")
    mat_oak = _mat(mats, "visitor_oak_treads", "visitor_wood_slat")
    mat_slot = _mat(mats, "visitor_dark_slot", "mullion")
    mat_port = _mat(mats, "schindler_port_panel", "interior_lighting")
    mat_fin = _mat(mats, "structural_glass_fin", "interior_glass", "glass")
    mat_lawn = _mat(mats, "promenade_lawn", "visitor_moss_emerald", "visitor_foliage_canopy")
    mat_phyto = _mat(mats, "lakhta_int_phytowall_leaf", "phytowall_living_green", "visitor_living_wall", "visitor_foliage_canopy")
    mat_olive = _mat(mats, "lakhta_int_olive_foliage", "visitor_foliage_canopy", "phytowall_living_green")
    mat_bark = _mat(mats, "visitor_tree_bark", "visitor_wood_slat")
    mat_leaf_dk = _mat(mats, "visitor_foliage_canopy", "visitor_moss_emerald", "lakhta_int_phytowall_leaf")
    mat_tri_wall = _mat(mats, "lakhta_int_obs_core_tri", "perforated_champagne_triangle", "visitor_silver_origami")
    mat_corian = _mat(mats, "lakhta_int_corian_white", "visitor_white_sculpt", "podium")
    mat_ivory_fl = _mat(mats, "lakhta_int_ivory_marble", "visitor_light_terrazzo", "lobby_floor")
    mat_brass = _mat(mats, "brass_stanchion", "brushed_stainless")
    mat_rope = _mat(mats, "stanchion_navy_rope", "mullion")
    mat_smoked = _mat(mats, "lakhta_int_smoked_glass", "interior_glass", "glass")
    mat_exit = _mat(mats, "exit_sign_green", "schindler_port_panel")
    # Sprint 40 (Block Д.3): 2-story Passage Cafe Pod, Boucle Lounge & 2F Lace Balcony shaders
    mat_patina_graphite = _mat(mats, "passage_patina_graphite", "mullion", "visitor_dark_slot")
    mat_boucle_stone = _mat(mats, "passage_boucle_stone", "visitor_light_terrazzo", "visitor_white_sculpt")
    mat_champagne_brz = _mat(mats, "lakhta_int_champagne_bronze", "brass_stanchion", "brushed_stainless")
    mat_lace_chrome = _mat(mats, "lakhta_int_lace_chrome", "visitor_mirror", "brushed_stainless")
    mat_corian_matte = _mat(mats, "atrium_corian_white", "lakhta_int_corian_white", "visitor_white_sculpt")

    # Dedicated matte-ivory non-emissive acoustic ceiling material (ref_li_01: #E6E4DE, Roughness 0.55 — zero ceiling blowout!)
    mat_ceil_ivory = bpy.data.materials.get("Mat_Lakhta_Int_Ent13_Ceil_Ivory")
    if mat_ceil_ivory is None:
        mat_ceil_ivory = bpy.data.materials.new("Mat_Lakhta_Int_Ent13_Ceil_Ivory")
        mat_ceil_ivory.use_nodes = True
        bsdf_ci = mat_ceil_ivory.node_tree.nodes.get("Principled BSDF")
        if bsdf_ci:
            bsdf_ci.inputs["Base Color"].default_value = (0.76, 0.74, 0.70, 1.0)
            bsdf_ci.inputs["Roughness"].default_value = 0.58
            bsdf_ci.inputs["Metallic"].default_value = 0.0
            if "Emission Strength" in bsdf_ci.inputs:
                bsdf_ci.inputs["Emission Strength"].default_value = 0.0

    m_list = [
        mat_terrazzo,        # 0 pale honed terrazzo floor
        mat_white,           # 1 smooth sculpted white ribbons & spiral walls
        mat_wood,            # 2 oak vertical-slat security rotunda & lockers
        mat_steel,           # 3 turnstiles / hardware / structural fins / handrails
        mat_glass,           # 4 curtain glass / glass balustrades
        mat_led,             # 5 restrained recessed LED accents (never full ceiling slabs!)
        mat_tile,            # 6 beige ceramic WC wall tiles
        mat_frost,           # 7 WC frosted divider
        mat_ceram,           # 8 sanitary urinals, vessel sinks & cafe porcelain cups
        mat_mullion,         # 9 dark frames / structural trim
        mat_mirror,          # 10 real vanity & triangular ceiling/soffit mirror accents
        mat_marble,          # 11 dark Emperador marble floor, accents & WC floor
        mat_oak,             # 12 warm oak spiral amphitheater treads & cafe bar slats
        mat_slot,            # 13 deep matte charcoal ceiling reveal slots & black cafe chairs
        mat_port,            # 14 Schindler PORT cyan-backlit glass terminal displays
        mat_fin,             # 15 laminated multi-ply structural glass fin mullions
        mat_lawn,            # 16 emerald lawn planter turf
        mat_phyto,           # 17 Sprint 34 multi-species botanical phytowall leaf bands
        mat_olive,           # 18 Sprint 34 silvery-olive Mediterranean Olive foliage
        mat_bark,            # 19 gnarled Olive trunk & branch bark
        mat_leaf_dk,         # 20 deep emerald fern shadow frond accent
        mat_tri_wall,        # 21 triangular mirror-inlaid champagne/silver acoustic panels & parapet
        mat_corian,          # 22 glossy sculpted white Corian reception desk & wave bench
        mat_ivory_fl,        # 23 mirror-polished ivory terrazzo/marble island & barista counter
        mat_brass,           # 24 champagne brass stanchion posts
        mat_rope,            # 25 navy velvet stanchion ropes
        mat_smoked,          # 26 architectural smoked glass
        mat_exit,            # 27 glowing green ВЫХОД exit signs
        mat_ceil_ivory,      # 28 matte ivory acoustic shell ceiling (Roughness 0.58, zero blowout!)
        mat_patina_graphite, # 29 Sprint 40 hand-patinated graphite ovoid cafe pod
        mat_boucle_stone,    # 30 Sprint 40 warm pale-stone modular boucle lounge sofas
        mat_champagne_brz,   # 31 Sprint 40 faceted champagne-bronze 2F soffit & brass balustrade rails
        mat_lace_chrome,     # 32 Sprint 40 laser-cut mirror-silver Voronoi geometric lace balustrade
        mat_corian_matte,    # 33 Sprint 40 matte white tulip tables, planters & PA PA POWER COFFEE lettering
    ]

    bm = bmesh.new()

    def _ep_x_in(y):
        t = max(0.0, min(1.0, (y + 64.0) / 182.0))
        return 41.0 + 11.0 * (t ** 1.3)

    def _ep_x_out(y):
        t = max(0.0, min(1.0, (y + 64.0) / 182.0))
        return 72.0 + 32.0 * (math.sin(math.pi * 0.5 * t) ** 1.15)

    # --- A. ZERO-OVERLAP HOLE-PUNCHED CONCOURSE TERRAZZO FLOOR (Z=+0.44m) ---
    # Shifted to Y=[-38.0, +4.0] ("1 Вход" Arch Interior, strictly Y <= +4.5m, >= 2m clear of Y=+6.5m passage!)
    acx, acy = 64.0, -15.5
    fz = 0.44
    z_slab_bot = 0.08
    pit_rx, pit_ry = 6.80, 8.00
    y_min_f, y_max_f = -38.0, 4.0

    def _facade_x_at_y(y_val):
        # Linearized SE facade envelope from unified_ctrl (104.5,+5.8)->(86.0,-9.5)->(53.5,-38.5)
        if y_val >= -9.5:
            tf = max(0.0, min(1.0, (y_val + 9.5) / 15.3))
            return 86.0 + tf * (104.5 - 86.0)
        tf = max(0.0, min(1.0, (y_val + 38.5) / 29.0))
        return 53.5 + tf * (86.0 - 53.5)

    def _clip_ray_to_pavilion(ang):
        dx, dy = math.cos(ang), math.sin(ang)
        t_best = 40.0
        # 1. Y bounds
        if dy > 1e-6:
            t_best = min(t_best, (y_max_f - acy) / dy)
        elif dy < -1e-6:
            t_best = min(t_best, (y_min_f - acy) / dy)
        # 2. Curved X bounds (clipped inside _ep_x_in and unified_ctrl facade)
        for _ in range(4):
            yt = acy + t_best * dy
            yt_c = max(y_min_f, min(y_max_f, yt))
            x_lo = _ep_x_in(yt_c) + 0.35
            x_hi = min(_ep_x_out(yt_c), _facade_x_at_y(yt_c)) - 0.35
            if dx > 1e-6:
                t_best = min(t_best, (x_hi - acx) / dx)
            elif dx < -1e-6:
                t_best = min(t_best, (x_lo - acx) / dx)
        px = acx + t_best * dx
        py = max(y_min_f, min(y_max_f, acy + t_best * dy))
        px = max(_ep_x_in(py) + 0.35, min(min(_ep_x_out(py), _facade_x_at_y(py)) - 0.35, px))
        return px, py

    n_floor_segs = 56
    pit_top_ring, pit_bot_ring = [], []
    out_top_ring, out_bot_ring = [], []
    for i in range(n_floor_segs):
        ang = -math.pi + i * (2.0 * math.pi / n_floor_segs)
        ix = acx + pit_rx * math.cos(ang)
        iy = acy + pit_ry * math.sin(ang)
        ox, oy = _clip_ray_to_pavilion(ang)
        pit_top_ring.append(bm.verts.new((ix, iy, fz)))
        pit_bot_ring.append(bm.verts.new((ix, iy, z_slab_bot)))
        out_top_ring.append(bm.verts.new((ox, oy, fz)))
        out_bot_ring.append(bm.verts.new((ox, oy, z_slab_bot)))

    for i in range(n_floor_segs):
        inext = (i + 1) % n_floor_segs
        # Top terrazzo surface
        ft = bm.faces.new((pit_top_ring[i], out_top_ring[i], out_top_ring[inext], pit_top_ring[inext]))
        ft.material_index = 0
        # Outer slab skirt
        fo = bm.faces.new((out_bot_ring[i], out_bot_ring[inext], out_top_ring[inext], out_top_ring[i]))
        fo.material_index = 0
        # Inner pit vertical curb wall (visible at open SE entry mouth)
        fi = bm.faces.new((pit_bot_ring[inext], pit_bot_ring[i], pit_top_ring[i], pit_top_ring[inext]))
        fi.material_index = 1

    # Sunken dark oak amphitheater pit floor well (Z = +0.08..+0.12m, strictly inside pit_rx/pit_ry)
    _bm_cyl(bm, acx, acy, 0.10, 8.20, 8.20, 0.04, segs=48, mat_idx=12, smooth=True)
    # 3 curved amphitheater pit entry steps on the SE open mouth (-108 deg..-56 deg)
    # Lofted continuously per step tier so adjacent segments never overlap coplanarly
    n_step_segs = 12
    for st_i in range(3):
        z_top_st = 0.18 + st_i * 0.09
        z_bot_st = 0.09 + st_i * 0.09
        r_st_in = 5.45 + st_i * 0.45
        r_st_out = r_st_in + 0.45
        ring_bi, ring_bo, ring_ti, ring_to = [], [], [], []
        for seg_s in range(n_step_segs + 1):
            am = math.radians(-108.0 + (seg_s / n_step_segs) * 52.0)
            ca, sa = math.cos(am), math.sin(am)
            xi, yi = acx + r_st_in * ca, acy + (r_st_in + 0.95) * sa
            xo, yo = acx + r_st_out * ca, acy + (r_st_out + 0.95) * sa
            ring_bi.append(bm.verts.new((xi, yi, z_bot_st)))
            ring_bo.append(bm.verts.new((xo, yo, z_bot_st)))
            ring_ti.append(bm.verts.new((xi, yi, z_top_st)))
            ring_to.append(bm.verts.new((xo, yo, z_top_st)))
        for seg_s in range(n_step_segs):
            for quad in (
                (ring_ti[seg_s], ring_to[seg_s], ring_to[seg_s + 1], ring_ti[seg_s + 1]),
                (ring_bi[seg_s], ring_ti[seg_s], ring_ti[seg_s + 1], ring_bi[seg_s + 1]),
                (ring_to[seg_s], ring_bo[seg_s], ring_bo[seg_s + 1], ring_to[seg_s + 1]),
            ):
                fc = bm.faces.new(quad)
                fc.material_index = 12
        for end_quad in (
            (ring_bi[0], ring_bo[0], ring_to[0], ring_ti[0]),
            (ring_ti[-1], ring_to[-1], ring_bo[-1], ring_bi[-1]),
        ):
            fc = bm.faces.new(end_quad)
            fc.material_index = 12

    # Chamfered smooth pearl-white elliptical central podium island inside pit (matching photo 3)
    _bm_cyl(bm, acx, acy + 0.3, 0.19, 3.6, 3.4, 0.14, segs=40, mat_idx=1, smooth=True)
    _bm_cyl(bm, acx, acy + 0.4, 0.31, 2.5, 2.3, 0.12, segs=36, mat_idx=1, smooth=True)
    # Recessed warm LED halo beneath upper podium tier
    _bm_cyl(bm, acx, acy + 0.4, 0.255, 2.56, 2.56, 0.03, segs=36, mat_idx=5, smooth=True)

    # --- B. SCULPTURAL ELLIPTICAL SPIRAL WHITE AMPHITHEATER & MONOLITHIC 28-TREAD OAK STAIRCASE ---
    n_arc = 48
    inner_pts, outer_pts = [], []
    inner_zt, outer_zt = [], []
    inner_zb, outer_zb = [], []
    for k in range(n_arc + 1):
        tk = k / n_arc
        ang = math.radians(-55.0 + tk * 305.0)
        rx_i, ry_i = 4.35 + 0.5 * tk, 5.45 + 0.5 * tk
        rx_o, ry_o = 6.55 + 0.5 * tk, 7.75 + 0.5 * tk
        inner_pts.append(Vector((acx + rx_i * math.cos(ang), acy + ry_i * math.sin(ang), fz)))
        outer_pts.append(Vector((acx + rx_o * math.cos(ang), acy + ry_o * math.sin(ang), fz)))
        z_stair = fz + 3.80 * tk
        inner_zb.append(0.10)
        inner_zt.append(max(fz + 1.12, z_stair + 1.08))
        outer_zb.append(0.10 if tk < 0.25 else fz)
        outer_zt.append(max(fz + 1.15, z_stair + 1.12))

    _bm_ribbon_wall(bm, inner_pts, 0.22, inner_zb, inner_zt, mat_wall=1, mat_led=5, led_height=0.05, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm, outer_pts, 0.24, outer_zb, outer_zt, mat_wall=1, mat_led=5, led_height=0.05, smooth=True, round_caps=False)

    # Continuous brushed stainless cap rail along inner & outer spiral wall rims + tempered glass inner rail
    for pts_r, zt_r, hw_r in ((inner_pts, inner_zt, 0.07), (outer_pts, outer_zt, 0.08)):
        _bm_ribbon_wall(bm, pts_r, hw_r, [z + 0.01 for z in zt_r], [z + 0.06 for z in zt_r], mat_wall=3, smooth=True, round_caps=False)

    # 28 Sweeping Monolithic Honed Oak Stair Treads Lofted Cleanly Between Inner & Outer Ellipse Curves
    n_treads = 28
    for s in range(n_treads):
        t0 = 0.02 + (s / n_treads) * 0.94
        t1 = 0.02 + ((s + 1) / n_treads) * 0.94
        ang0 = math.radians(-55.0 + t0 * 305.0)
        ang1 = math.radians(-55.0 + t1 * 305.0)

        rx_i0, ry_i0 = 4.35 + 0.5 * t0 + 0.20, 5.45 + 0.5 * t0 + 0.20
        rx_o0, ry_o0 = 6.55 + 0.5 * t0 - 0.22, 7.75 + 0.5 * t0 - 0.22
        rx_i1, ry_i1 = 4.35 + 0.5 * t1 + 0.20, 5.45 + 0.5 * t1 + 0.20
        rx_o1, ry_o1 = 6.55 + 0.5 * t1 - 0.22, 7.75 + 0.5 * t1 - 0.22

        zt = fz + (s + 1) * (3.80 / n_treads)
        zt_prev = fz + s * (3.80 / n_treads)
        zb_tread = zt - 0.14
        z_soffit = max(0.14, zt_prev - 0.26)

        p_i0 = (acx + rx_i0 * math.cos(ang0), acy + ry_i0 * math.sin(ang0))
        p_o0 = (acx + rx_o0 * math.cos(ang0), acy + ry_o0 * math.sin(ang0))
        p_i1 = (acx + rx_i1 * math.cos(ang1), acy + ry_i1 * math.sin(ang1))
        p_o1 = (acx + rx_o1 * math.cos(ang1), acy + ry_o1 * math.sin(ang1))

        # Oak tread top & closed oak riser block
        vt_i0 = bm.verts.new((p_i0[0], p_i0[1], zt))
        vt_o0 = bm.verts.new((p_o0[0], p_o0[1], zt))
        vt_o1 = bm.verts.new((p_o1[0], p_o1[1], zt))
        vt_i1 = bm.verts.new((p_i1[0], p_i1[1], zt))
        vb_i0 = bm.verts.new((p_i0[0], p_i0[1], z_soffit))
        vb_o0 = bm.verts.new((p_o0[0], p_o0[1], z_soffit))
        vb_o1 = bm.verts.new((p_o1[0], p_o1[1], zb_tread))
        vb_i1 = bm.verts.new((p_i1[0], p_i1[1], zb_tread))

        f_top = bm.faces.new((vt_i0, vt_o0, vt_o1, vt_i1)); f_top.material_index = 12
        f_riser = bm.faces.new((vb_i0, vb_o0, vt_o0, vt_i0)); f_riser.material_index = 12
        f_back = bm.faces.new((vt_o1, vb_o1, vb_i1, vt_i1)); f_back.material_index = 12
        f_sof = bm.faces.new((vb_i1, vb_o1, vb_o0, vb_i0)); f_sof.material_index = 1

        # Warm recessed LED under-nose highlight along leading edge
        nose_mid_x = 0.5 * (p_i0[0] + p_o0[0])
        nose_mid_y = 0.5 * (p_i0[1] + p_o0[1])
        span_nose = math.hypot(p_o0[0] - p_i0[0], p_o0[1] - p_i0[1]) - 0.16
        ang_nose = math.atan2(p_o0[1] - p_i0[1], p_o0[0] - p_i0[0])
        _bm_box(bm, nose_mid_x, nose_mid_y, zt - 0.165, span_nose, 0.05, 0.028, rot_z=ang_nose, mat_idx=5, smooth=False)

    # Upper Sculptural White Balcony & Cantilevered Gallery Prow overlooking Concourse
    # Connects seamlessly from the spiral top (~245 deg -> acx-3.5, acy-8.8? wait: cos(250)=-0.34, sin(250)=-0.94)
    balc_pts = _catmull_rom_3d([
        (acx - 7.4, acy + 0.4, fz + 3.80),
        (acx - 7.8, acy - 5.2, fz + 3.80),
        (acx - 4.2, acy - 10.6, fz + 3.80),
        (acx + 2.4, acy - 11.4, fz + 3.85),
    ], sub_per_seg=8)
    _bm_ribbon_wall(bm, balc_pts, 1.38, fz + 3.15, fz + 3.80, mat_wall=1, mat_led=5, led_height=0.05, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, balc_pts, 0.032, fz + 3.80, fz + 4.90, mat_wall=4, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm, balc_pts, 0.065, fz + 4.90, fz + 4.96, mat_wall=3, smooth=True, round_caps=False)

    # --- C. SWEEPING S-CURVE WHITE RIBBON SEATING (Inside "1 Вход" Y=-34..-22m) ---
    rib1 = _catmull_rom_3d([
        (56.6, -29.8, fz),
        (55.4, -27.2, fz),
        (54.8, -24.4, fz),
    ], sub_per_seg=8)
    _bm_ribbon_wall(bm, rib1, 0.58, fz, fz + 1.02, mat_wall=1, mat_led=5, led_height=0.05, smooth=True, round_caps=True)

    rib2 = _catmull_rom_3d([
        (61.5, -29.8, fz),
        (62.5, -27.2, fz),
        (63.2, -24.4, fz),
    ], sub_per_seg=8)
    _bm_ribbon_wall(bm, rib2, 0.72, fz, fz + 0.84, mat_wall=1, mat_led=5, led_height=0.05, smooth=True, round_caps=True)

    # Integrated warm oak bench seat pads inlaid on top of rib2 mid-curve
    for i_b in range(4, len(rib2) - 3, 2):
        p_b = rib2[i_b]
        p_bn = rib2[i_b + 1]
        ang_b = math.atan2(p_bn.y - p_b.y, p_bn.x - p_b.x)
        seg_l = (p_bn - p_b).length * 1.95
        _bm_box(bm, 0.5 * (p_b.x + p_bn.x), 0.5 * (p_b.y + p_bn.y), fz + 0.855, seg_l, 0.92, 0.045, rot_z=ang_b, mat_idx=12, smooth=False)

    # Dark honed oak/basalt contrast walkway infill strip between the two undulating white ribbons
    for i in range(len(rib1) - 1):
        p0, p1 = rib1[i], rib2[min(i, len(rib2) - 1)]
        p0n, p1n = rib1[i + 1], rib2[min(i + 1, len(rib2) - 1)]
        v0 = bm.verts.new((p0.x, p0.y, fz + 0.012))
        v1 = bm.verts.new((p1.x, p1.y, fz + 0.012))
        v2 = bm.verts.new((p1n.x, p1n.y, fz + 0.012))
        v3 = bm.verts.new((p0n.x, p0n.y, fz + 0.012))
        fw = bm.faces.new((v0, v1, v2, v3))
        fw.material_index = 12

    # --- D. SWEPT DOUBLE-HEIGHT MATTE-IVORY SHELL CEILING WITH 9 CHARCOAL ACOUSTIC SLOTS (ref_li_01/02, strictly Z <= 10.3m!) ---
    ny_ceil = 20
    nu_ribs = 9
    for rib_i in range(nu_ribs):
        u0 = rib_i / nu_ribs
        u1 = (rib_i + 0.88) / nu_ribs
        u_slot = (rib_i + 1.0) / nu_ribs
        panel_rows = []
        slot_rows = []
        slot_mids = []
        for j in range(ny_ceil + 1):
            ty = j / ny_ceil
            yy = -36.0 + ty * 38.0
            xa = max(45.6, _ep_x_in(yy) + 0.75) if (-22.5 <= yy <= -5.5) else (_ep_x_in(yy) + 0.75)
            xb = min(_ep_x_out(yy) - 0.85, _facade_x_at_y(yy) - 1.40)
            sway = 0.045 * math.sin(math.pi * 1.4 * ty + rib_i * 0.25)
            ua = min(0.99, max(0.0, u0 + sway))
            ub = min(0.995, max(ua + 0.02, u1 + sway))
            us = min(1.0, max(ub + 0.005, u_slot + sway))

            def _shell_pt(u_frac):
                xx = xa + u_frac * (xb - xa)
                arch = 0.80 * math.sin(math.pi * u_frac)
                pitch_x = 0.70 * (1.0 - u_frac)
                zz = 8.0 + arch + pitch_x + 0.40 * math.sin(math.pi * ty)
                return (xx, yy, zz)

            pa = _shell_pt(ua)
            pb = _shell_pt(ub)
            ps = _shell_pt(us)
            panel_rows.append((bm.verts.new(pa), bm.verts.new(pb)))
            if rib_i < nu_ribs - 1:
                slot_rows.append((
                    bm.verts.new(pb),
                    bm.verts.new((pb[0], pb[1], pb[2] + 0.36)),
                    bm.verts.new((ps[0], ps[1], ps[2] + 0.36)),
                    bm.verts.new(ps),
                ))
                slot_mids.append((0.5 * (pb[0] + ps[0]), 0.5 * (pb[1] + ps[1]), 0.5 * (pb[2] + ps[2]) + 0.30))
        for j in range(ny_ceil):
            # Matte ivory acoustic ceiling (`mat_idx=28`, Roughness=0.58, ZERO blowout!)
            fp = bm.faces.new((panel_rows[j][0], panel_rows[j + 1][0], panel_rows[j + 1][1], panel_rows[j][1]))
            fp.material_index = 28
            fp.smooth = True
            if slot_rows:
                s0, s1 = slot_rows[j], slot_rows[j + 1]
                for idx_a, idx_b in ((0, 1), (1, 2), (2, 3)):
                    fs = bm.faces.new((s0[idx_a], s1[idx_a], s1[idx_b], s0[idx_b]))
                    fs.material_index = 13
                    fs.smooth = False
                # Tiny recessed dark-baffle mini-downlight pairs inside charcoal acoustic slots (ref_li_01)
                if j % 2 == 0:
                    mx, my, mz = slot_mids[j]
                    _bm_cyl(bm, mx, my - 0.12, mz, 0.055, 0.055, 0.04, segs=8, mat_idx=13, smooth=False)
                    _bm_cyl(bm, mx, my - 0.12, mz - 0.015, 0.038, 0.038, 0.02, segs=8, mat_idx=5, smooth=False)
                    _bm_cyl(bm, mx, my + 0.12, mz, 0.055, 0.055, 0.04, segs=8, mat_idx=13, smooth=False)
                    _bm_cyl(bm, mx, my + 0.12, mz - 0.015, 0.038, 0.038, 0.02, segs=8, mat_idx=5, smooth=False)

    # Triangular-Mirror-Inlaid Acoustic Ceiling Soffit Canopy above Phytowall & Spiral Staircase (ref_li_02 / ref_li_03)
    # Strictly Z=8.65..9.35m (well below low Kalzip roof)
    tri_cx0, tri_cx1 = 55.5, 72.5
    tri_cy0, tri_cy1 = -16.5, -6.5
    n_tcx, n_tcy = 12, 7
    dx_tc = (tri_cx1 - tri_cx0) / n_tcx
    dy_tc = (tri_cy1 - tri_cy0) / n_tcy
    for ix in range(n_tcx):
        for iy in range(n_tcy):
            x0c = tri_cx0 + ix * dx_tc
            y0c = tri_cy0 + iy * dy_tc
            x1c = x0c + dx_tc - 0.015
            y1c = y0c + dy_tc - 0.015
            zc_pt = 8.72 + 0.24 * math.sin(math.pi * (ix / n_tcx)) - 0.18 * (iy / n_tcy)
            # Scattered equilateral/isosceles mirror-chrome ceiling inlays (~22% mirror, matching ref_li_02)
            if (ix * 5 + iy * 3) % 9 in (1, 4):
                vc0 = bm.verts.new((x0c, y0c, zc_pt))
                vc1 = bm.verts.new((x1c, y0c, zc_pt))
                vc2 = bm.verts.new((0.5 * (x0c + x1c), y1c, zc_pt))
                f_cm = bm.faces.new((vc0, vc2, vc1))
                f_cm.material_index = 10
                f_cm.smooth = False
            if (ix + iy) % 2 == 0 and iy % 2 == 1:
                _bm_cyl(bm, 0.5 * (x0c + x1c), 0.5 * (y0c + y1c), zc_pt - 0.02, 0.055, 0.055, 0.03, segs=10, mat_idx=13, smooth=False)
                _bm_cyl(bm, 0.5 * (x0c + x1c), 0.5 * (y0c + y1c), zc_pt - 0.032, 0.034, 0.034, 0.016, segs=8, mat_idx=5, smooth=False)

    # Amphitheater North Curved Acoustic Backdrop Shell & Triangular-Mirror-Inlaid Upper Wall (ref_li_02 / ref_li_03)
    # Encloses rear NW/N arc behind the spiral stairs (strictly Y <= +4.5m, 2m gap to Y=+6.5m passage wall!)
    shell_arc_pts = _catmull_rom_3d([
        (53.0, -7.2, fz),
        (56.5, -5.2, fz),
        (62.5, -4.2, fz),
        (70.5, -4.8, fz),
    ], sub_per_seg=6)
    n_arc_w = len(shell_arc_pts)
    n_z_sh = 8
    wall_grid = []
    for wi, wp in enumerate(shell_arc_pts):
        col_v = []
        for zi in range(n_z_sh + 1):
            tz = zi / n_z_sh
            zz = fz + tz * 9.20
            inward = 1.25 * (tz ** 1.65)
            col_v.append(bm.verts.new((wp.x + 0.15 * inward, wp.y - inward, zz)))
        wall_grid.append(col_v)
    for wi in range(n_arc_w - 1):
        for zi in range(n_z_sh):
            f_sh = bm.faces.new((wall_grid[wi][zi], wall_grid[wi + 1][zi], wall_grid[wi + 1][zi + 1], wall_grid[wi][zi + 1]))
            f_sh.material_index = 21 if zi >= 3 else 28
            f_sh.smooth = False if zi >= 3 else True

    # Fine Equilateral Triangular-Mirror Acoustic Wall Mosaic behind Olive Tree (X=55.8..71.8, Y=-7.55, Z=4.65..9.05m, ref_li_03)
    # Matte ivory-champagne acoustic triangle grid (mat_idx=28) + ~22% gleaming mirror-chrome triangles (mat_idx=10) + fine dark seam backing
    _bm_box(bm, 63.8, -7.42, 6.80, 16.2, 0.06, 4.60, mat_idx=13, smooth=False)
    tri_dx_w, tri_dz_w = 1.00, 0.86
    n_tx_w, n_tz_w = 16, 5
    for iz_w in range(n_tz_w):
        z0_t = 4.65 + iz_w * tri_dz_w
        z1_t = z0_t + tri_dz_w - 0.018
        for ix_w in range(n_tx_w):
            x0_t = 55.8 + ix_w * tri_dx_w
            x1_t = x0_t + tri_dx_w - 0.018
            xm_t = 0.5 * (x0_t + x1_t)
            y_w = -7.52 - 0.06 * math.sin(math.pi * (ix_w / n_tx_w)) - 0.08 * ((iz_w / n_tz_w) ** 1.3)
            is_mir_up = ((ix_w * 7 + iz_w * 5) % 11 in (1, 6))
            m_up = 10 if is_mir_up else 28
            v_bl = bm.verts.new((x0_t, y_w, z0_t))
            v_br = bm.verts.new((x1_t, y_w, z0_t))
            v_tm = bm.verts.new((xm_t, y_w - 0.006, z1_t))
            f_up = bm.faces.new((v_bl, v_br, v_tm))
            f_up.material_index = m_up
            f_up.smooth = False
            if ix_w + 1 < n_tx_w:
                is_mir_dn = ((ix_w * 3 + iz_w * 9) % 13 in (2, 8))
                m_dn = 10 if is_mir_dn else 28
                v_tl = bm.verts.new((xm_t + 0.016, y_w - 0.005, z1_t))
                v_tr = bm.verts.new((xm_t + tri_dx_w - 0.016, y_w - 0.005, z1_t))
                v_bm = bm.verts.new((x1_t + 0.010, y_w, z0_t))
                f_dn = bm.faces.new((v_tl, v_bm, v_tr))
                f_dn.material_index = m_dn
                f_dn.smooth = False
            if iz_w in (1, 3) and ix_w % 3 == 1:
                _bm_cyl(bm, xm_t, y_w - 0.03, z0_t + 0.22, 0.042, 0.042, 0.025, segs=8, rot_x=math.pi * 0.5, mat_idx=13, smooth=False)
                _bm_cyl(bm, xm_t, y_w - 0.042, z0_t + 0.22, 0.026, 0.026, 0.012, segs=8, rot_x=math.pi * 0.5, mat_idx=5, smooth=False)

    # --- D1. HERO ENTRANCE 13 LIVING BOTANICAL PHYTOWALL, SILVER-FACETED PARAPET, ANCIENT OLIVE TREE & WAVE BENCH (ref_li_02 / ref_li_03) ---
    # Sweeps behind the spiral staircase (X=56.4..71.2, Y=-8.9..-8.2, strictly clear of ENT_01 & low Kalzip roof)
    e13_pw_pts = _catmull_rom_3d([
        (56.4, -8.35, fz),
        (61.2, -8.92, fz),
        (66.4, -8.88, fz),
        (71.2, -8.25, fz),
    ], sub_per_seg=8)
    _bm_living_green_wall(
        bm, e13_pw_pts, z_bot=fz, z_max=4.74,
        mat_wall_foliage=17, mat_dark_leaf=20, mat_flower_accent=17, mat_soil=11,
        front_sign=1.0, mat_parapet_tri=10, mat_glass_rail=4, mat_steel=3,
        crown_slope=True,
    )
    # Recessed warm floor trough LED along the base of the phytowall (ref_li_03 right bottom!)
    _bm_ribbon_wall(
        bm, [Vector((p.x, p.y - 0.28, fz)) for p in e13_pw_pts],
        0.045, fz + 0.005, fz + 0.028, mat_wall=5, smooth=True, round_caps=False,
    )
    # Lush low terrace fern border along the top planter shelf behind the silver-faceted parapet (ref_li_02)
    for tf_i, tp_pw in enumerate(e13_pw_pts[3:-3:2]):
        tu_f = (tf_i * 2 + 3) / max(1, len(e13_pw_pts) - 1)
        z_ledge = fz + (4.74 - fz) * (0.58 + 0.42 * math.sin(math.pi * (0.08 + 0.84 * tu_f))) + 0.28
        for bl_k in range(5):
            byaw = -math.pi * 0.5 + (bl_k - 2) * 0.55 + 0.2 * math.sin(tf_i * 1.7)
            xf_t = (
                Matrix.Translation((tp_pw.x, tp_pw.y + 0.24, z_ledge))
                @ Matrix.Rotation(byaw, 4, 'Z')
                @ Matrix.Rotation(-0.35 - 0.15 * (bl_k % 2), 4, 'Y')
            )
            _bm_leaf_blade(bm, xf_t, 0.36, 0.12, droop=0.14, mat_idx=17 if (bl_k % 2 == 0) else 20)

    # Flagship Gnarled Ancient Mediterranean Olive Tree standing proudly atop the staircase terrace (ref_li_02)
    # Base Z=4.88m, height=3.45m -> crown top Z ~ 8.42m (strictly < 9.5m ceiling & low Kalzip roof!)
    _bm_gnarled_olive_tree(bm, 64.0, -8.35, 4.88, height=3.45, bark_idx=19, olive_leaf_idx=18, seed=2.4, canopy_spread=1.12)

    # Twin parallel brushed-stainless tubular handrails sweeping up beside the spiral staircase (ref_li_02 right!)
    for hr_z_off in (0.76, 0.96):
        hr_pts_e = []
        for s_h in range(15):
            t_h = 0.02 + (s_h / 14.0) * 0.46
            ang_h = math.radians(-55.0 + t_h * 305.0)
            rx_h = 6.32 + 0.5 * t_h
            ry_h = 7.52 + 0.5 * t_h
            hr_pts_e.append(Vector((acx + rx_h * math.cos(ang_h), acy + ry_h * math.sin(ang_h), fz + 3.80 * t_h + hr_z_off)))
        for s_h in range(len(hr_pts_e) - 1):
            _bm_strut(bm, hr_pts_e[s_h], hr_pts_e[s_h + 1], wx=0.036, wy=0.036, mat_idx=3, smooth=True)
        if hr_z_off > 0.90:
            for s_h in range(0, len(hr_pts_e), 3):
                p_st = hr_pts_e[s_h]
                _bm_cyl(bm, p_st.x, p_st.y, p_st.z - 0.48, 0.018, 0.018, 0.96, segs=8, mat_idx=3, smooth=True)

    # Sculpted glossy white tapered Corian wave bench in front of phytowall + two-tone ivory terrazzo floor island (ref_li_03)
    wb_e13_pts = _catmull_rom_3d([
        (59.2, -10.45, fz),
        (61.8, -10.95, fz),
        (64.6, -10.88, fz),
        (67.2, -10.35, fz),
    ], sub_per_seg=8)
    n_wb = len(wb_e13_pts)
    wb_hw = [0.46 * (0.28 + 0.72 * math.sin(math.pi * (i / max(1, n_wb - 1))) ** 0.65) for i in range(n_wb)]
    wb_zt = [fz + 0.14 + 0.36 * (math.sin(math.pi * (i / max(1, n_wb - 1))) ** 0.55) for i in range(n_wb)]
    _bm_ribbon_wall(bm, wb_e13_pts, [w * 0.78 for w in wb_hw], fz, fz + 0.08, mat_wall=13, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, wb_e13_pts, wb_hw, fz + 0.08, wb_zt, mat_wall=22, smooth=True, round_caps=True)
    # Smooth two-tone ivory terrazzo organic floor island curving in front of the wave bench (ref_li_03 foreground!)
    _bm_cyl(bm, 63.0, -13.0, fz + 0.006, 3.85, 3.85, 0.012, segs=36, mat_idx=23, smooth=True)
    # Sleek brass stanchions & navy velvet barrier ropes curving cleanly in front of phytowall
    e13_st_pts = [(57.8 + i * 2.45, -9.75 - 0.28 * math.sin(math.pi * i / 5.0), fz) for i in range(6)]
    for si_e, sp_e in enumerate(e13_st_pts):
        _bm_cyl(bm, sp_e[0], sp_e[1], fz + 0.02, 0.15, 0.13, 0.035, segs=14, mat_idx=24, smooth=True)
        _bm_cyl(bm, sp_e[0], sp_e[1], fz + 0.49, 0.024, 0.024, 0.90, segs=10, mat_idx=24, smooth=True)
        _bm_cyl(bm, sp_e[0], sp_e[1], fz + 0.96, 0.036, 0.028, 0.045, segs=12, mat_idx=24, smooth=True)
        if si_e + 1 < len(e13_st_pts):
            p0_r, p1_r = Vector(sp_e), Vector(e13_st_pts[si_e + 1])
            for seg_r in range(6):
                t0_r, t1_r = seg_r / 6.0, (seg_r + 1) / 6.0
                q0_r = p0_r.lerp(p1_r, t0_r)
                q1_r = p0_r.lerp(p1_r, t1_r)
                _bm_strut(
                    bm,
                    (q0_r.x, q0_r.y, fz + 0.90 - 0.13 * math.sin(math.pi * t0_r)),
                    (q1_r.x, q1_r.y, fz + 0.90 - 0.13 * math.sin(math.pi * t1_r)),
                    wx=0.024, wy=0.024, mat_idx=25, smooth=True,
                )

    # 5 slender architectural dark radial reveal ribs sweeping up the curved shell
    for wi_rib in (3, 6, 9, 12, 15):
        if wi_rib < n_arc_w:
            wp = shell_arc_pts[wi_rib]
            for zi in range(n_z_sh):
                tz0, tz1 = zi / n_z_sh, (zi + 1) / n_z_sh
                in0, in1 = 1.25 * (tz0 ** 1.65), 1.25 * (tz1 ** 1.65)
                p0 = (wp.x + 0.15 * in0 + 0.04, wp.y - in0 - 0.08, fz + tz0 * 9.20)
                p1 = (wp.x + 0.15 * in1 + 0.04, wp.y - in1 - 0.08, fz + tz1 * 9.20)
                _bm_strut(bm, p0, p1, wx=0.26, wy=0.14, mat_idx=13, smooth=False)

    # Right-hand flat white concourse partition wall + framed architectural gallery corridor portal (Y=-4.8..-1.2m, Z<=9.8m)
    x_port_l, x_port_r = 72.4, 76.6
    x_wall_r = min(_ep_x_out(-4.8), _facade_x_at_y(-4.8)) - 0.55
    _bm_box(bm, 0.5 * (70.5 + x_port_l), -4.8, 5.10, max(0.4, x_port_l - 70.5), 0.36, 9.40, mat_idx=1, smooth=False)
    _bm_box(bm, 0.5 * (x_port_r + x_wall_r), -4.8, 5.10, max(0.4, x_wall_r - x_port_r), 0.36, 9.40, mat_idx=1, smooth=False)
    _bm_box(bm, 0.5 * (x_port_l + x_port_r), -4.8, 6.65, x_port_r - x_port_l, 0.36, 6.30, mat_idx=1, smooth=False)
    # Clean dark-anodized architectural portal frame (jambs, deep transom header, brushed stainless threshold & warm lintel LED)
    # Opens straight into the Sprint 40 2-Story Entrance 13 Passage & "PA PA POWER COFFEE" Lounge (X=56.0..87.2, Y=-4.6..+3.85)!
    _bm_box(bm, x_port_l + 0.09, -4.88, 1.75, 0.18, 0.48, 3.50, mat_idx=13, smooth=False)
    _bm_box(bm, x_port_r - 0.09, -4.88, 1.75, 0.18, 0.48, 3.50, mat_idx=13, smooth=False)
    _bm_box(bm, 0.5 * (x_port_l + x_port_r), -4.88, 3.54, x_port_r - x_port_l + 0.24, 0.50, 0.24, mat_idx=13, smooth=False)
    _bm_box(bm, 0.5 * (x_port_l + x_port_r), -4.96, 3.38, x_port_r - x_port_l - 0.18, 0.08, 0.04, mat_idx=7, smooth=False)
    _bm_box(bm, 0.5 * (x_port_l + x_port_r), -4.80, fz + 0.015, x_port_r - x_port_l, 0.42, 0.03, mat_idx=3, smooth=False)

    # --- D1B. SPRINT 40 (BLOCK D.3): 2-STORY PASSAGE GALLERY, "PA PA POWER COFFEE" POD & 2F LACE BALCONY ---
    _build_passage_cafe_and_2f_gallery_into_bm(bm, fz)

    # Interior Multi-Ply Laminated Structural Glass Curtain Fins, Clamp Shoes & Spider Brackets (inside "1 Вход" Z<=9.8m)
    for yy in range(-34, 4, 4):
        yf = float(yy)
        if -22.5 <= yf <= -5.5:
            continue
        xa = _ep_x_in(yf) + 0.35
        _bm_box(bm, xa, yf, 4.9, 0.52, 0.055, 9.0, mat_idx=15, smooth=False)
        for z_shoe in (0.54, 9.50):
            _bm_box(bm, xa, yf, z_shoe, 0.58, 0.10, 0.22, mat_idx=3, smooth=False)
        for z_sp in (2.8, 5.6, 8.2):
            _bm_box(bm, xa - 0.20, yf, z_sp, 0.32, 0.14, 0.06, mat_idx=3, smooth=False)

    for z_tr in (3.6, 6.8, 9.2):
        pts_tr_in = [(_ep_x_in(float(y)) + 0.30, float(y), z_tr) for y in range(-34, -22, 4)]
        for k in range(len(pts_tr_in) - 1):
            _bm_strut(bm, pts_tr_in[k], pts_tr_in[k + 1], wx=0.07, wy=0.07, mat_idx=9)

    # --- D2 & G. UNIFIED SWEPT CONCAVE FACADE: [G-FLAME] ГАЗПРОМ STONE WALL (Y=-9.5..+5.8) -> PANORAMIC GLASS CURTAIN & 1 ВХОД (Y=-38.5..-9.5) ---
    # Single continuous smooth spline + ONE unbroken rectangular-cassette titanium overhanging soffit (fcdeab48.jpg, 174130.jpg, 174208.jpg)
    unified_ctrl = [
        (104.5, +5.8, 0.42),
        (95.0, -2.0, 0.42),
        (86.0, -9.5, 0.42),
        (74.0, -18.5, 0.42),
        (62.0, -28.5, 0.42),
        (53.5, -38.5, 0.42),
    ]
    uni_pts = _catmull_rom_3d(unified_ctrl, sub_per_seg=8)
    n_uni = len(uni_pts)

    # 1) Thin flush cassette soffit trim (Z=6.95..7.35m) strictly under the unified low Kalzip roof (no duplicate balustrade!)
    bm_gz = bmesh.new()
    n_proj = 4
    can_grid_b = []
    for ui, gp in enumerate(uni_pts):
        tu = ui / max(1, n_uni - 1)
        p_prev = uni_pts[max(0, ui - 1)]
        p_next = uni_pts[min(n_uni - 1, ui + 1)]
        tang_c = (p_next - p_prev).normalized()
        out_c = Vector((-tang_c.y, tang_c.x, 0.0)).normalized()
        z_sof = 7.35 - 0.45 * (tu ** 0.85)  # 7.35m (NE ГАЗПРОМ) -> 6.90m (SW 1 Вход), sealing flush to Kalzip soffit
        proj_d = 3.20 - 0.40 * tu
        row_b = []
        for pi in range(n_proj + 1):
            tp = pi / n_proj
            dd = 0.20 + tp * proj_d
            zz = z_sof + 0.28 * (tp ** 1.1)
            row_b.append(bm_gz.verts.new((gp.x + out_c.x * dd, gp.y + out_c.y * dd, zz)))
        can_grid_b.append(row_b)
    for ui in range(n_uni - 1):
        for pi in range(n_proj):
            fb = bm_gz.faces.new((can_grid_b[ui][pi], can_grid_b[ui][pi + 1], can_grid_b[ui + 1][pi + 1], can_grid_b[ui + 1][pi]))
            fb.material_index = 3; fb.smooth = True
        if ui % 2 == 0:
            for pi in range(n_proj):
                _bm_strut(bm_gz, can_grid_b[ui][pi].co - Vector((0, 0, 0.015)), can_grid_b[ui][pi + 1].co - Vector((0, 0, 0.015)), wx=0.035, wy=0.035, mat_idx=9)
        for pi in range(1, n_proj):
            _bm_strut(bm_gz, can_grid_b[ui][pi].co - Vector((0, 0, 0.015)), can_grid_b[ui + 1][pi].co - Vector((0, 0, 0.015)), wx=0.035, wy=0.035, mat_idx=9)

    # 2) North/Right Half (Y=-9.5..+5.8): Grey architectural travertine/limestone slab cladding (1.8x3.4m grid) + 3 flush service doors + stainless guardrail
    east_pts = [p for p in uni_pts if p.y >= -9.8]
    if len(east_pts) >= 2:
        _bm_ribbon_wall(bm_gz, east_pts, 0.42, 0.38, 0.58, mat_wall=9, smooth=False, round_caps=False)
        _bm_ribbon_wall(bm_gz, east_pts, 0.38, 0.56, 7.65, mat_wall=0, smooth=True, round_caps=False)
        n_gz_cols = 14
        z_tiers_gz = [0.56, 3.96, 7.36]
        prev_rail_pt = None
        for ci in range(n_gz_cols):
            t0 = ci / n_gz_cols
            t1 = (ci + 1) / n_gz_cols
            i0 = min(len(east_pts) - 2, int(t0 * (len(east_pts) - 1)))
            i1 = min(len(east_pts) - 1, max(i0 + 1, int(t1 * (len(east_pts) - 1))))
            p0, p1 = east_pts[i0], east_pts[i1]
            tang_g = (p1 - p0).normalized()
            out_n = Vector((-tang_g.y, tang_g.x, 0.0)).normalized()
            mid_g = (p0 + p1) * 0.5
            seg_w = (p1 - p0).length
            ang_g = math.atan2(tang_g.y, tang_g.x)
            _bm_box(bm_gz, p0.x + out_n.x * 0.39, p0.y + out_n.y * 0.39, 4.10, 0.025, 0.03, 7.08, rot_z=ang_g, mat_idx=9)
            for zi in range(len(z_tiers_gz) - 1):
                zb_t, zt_t = z_tiers_gz[zi], z_tiers_gz[zi + 1]
                _bm_box(bm_gz, mid_g.x + out_n.x * 0.40, mid_g.y + out_n.y * 0.40, 0.5 * (zb_t + zt_t), seg_w - 0.025, 0.04, (zt_t - zb_t) - 0.025, rot_z=ang_g, mat_idx=0)
                _bm_box(bm_gz, mid_g.x + out_n.x * 0.39, mid_g.y + out_n.y * 0.39, zb_t, seg_w, 0.03, 0.025, rot_z=ang_g, mat_idx=9)
            if ci in (3, 6, 9):
                _bm_box(bm_gz, mid_g.x + out_n.x * 0.425, mid_g.y + out_n.y * 0.425, 1.70, 1.18, 0.03, 2.26, rot_z=ang_g, mat_idx=9)
                _bm_box(bm_gz, mid_g.x + out_n.x * 0.435, mid_g.y + out_n.y * 0.435, 1.70, 1.10, 0.03, 2.20, rot_z=ang_g, mat_idx=1)
                _bm_box(bm_gz, mid_g.x + out_n.x * 0.46 + tang_g.x * 0.40, mid_g.y + out_n.y * 0.46 + tang_g.y * 0.40, 1.56, 0.14, 0.04, 0.04, rot_z=ang_g, mat_idx=3)
            # Slim tubular stainless pedestrian guardrail 1.0m off [G] ГАЗПРОМ wall face (435fb5a9.jpg)
            if 1 <= ci <= 12:
                rp_cur = Vector((mid_g.x + out_n.x * 1.05, mid_g.y + out_n.y * 1.05, 0.43))
                _bm_cyl(bm_gz, rp_cur.x, rp_cur.y, 0.45, 0.06, 0.06, 0.03, segs=10, mat_idx=3, smooth=True)
                _bm_cyl(bm_gz, rp_cur.x, rp_cur.y, 0.96, 0.024, 0.024, 1.04, segs=10, mat_idx=3, smooth=True)
                if prev_rail_pt is not None:
                    _bm_strut(bm_gz, prev_rail_pt + Vector((0, 0, 1.02)), rp_cur + Vector((0, 0, 1.02)), wx=0.04, wy=0.04, mat_idx=3)
                    _bm_strut(bm_gz, prev_rail_pt + Vector((0, 0, 0.62)), rp_cur + Vector((0, 0, 0.62)), wx=0.028, wy=0.028, mat_idx=3)
                prev_rail_pt = rp_cur

    obj_gz_wall = _new_obj_from_bmesh("Lakhta_Gazprom_Arch_Entrance_Wall", bm_gz, m_list, col, smooth=False)
    obj_gz_wall["zone"] = "GAZPROM_ARCH_WALL"

    # 3) South/Left Half (Y=-38.5..-9.5): Smooth Flush Concave Panoramic Structural-Glass-Fin Curtain Wall & "1 Вход"
    west_pts = [p for p in uni_pts if p.y <= -9.2]
    if len(west_pts) >= 2:
        _bm_ribbon_wall(bm, west_pts, 0.04, 3.85, 6.80, mat_wall=4, smooth=True, round_caps=False)
        _bm_ribbon_wall(bm, west_pts, 0.12, 3.78, 3.96, mat_wall=9, smooth=True, round_caps=False)
        for wi_g, wp_g in enumerate(west_pts):
            p_pr = west_pts[max(0, wi_g - 1)]
            p_nx = west_pts[min(len(west_pts) - 1, wi_g + 1)]
            tg_w = (p_nx - p_pr).normalized()
            ang_w = math.atan2(tg_w.y, tg_w.x)
            out_w = Vector((-tg_w.y, tg_w.x, 0.0)).normalized()
            if wi_g % 2 == 0:
                _bm_box(bm, wp_g.x, wp_g.y, 3.60, 0.12, 0.24, 6.36, rot_z=ang_w, mat_idx=9, smooth=False)
                _bm_box(bm, wp_g.x + out_w.x * 0.25, wp_g.y + out_w.y * 0.25, 3.60, 0.05, 0.42, 6.30, rot_z=ang_w, mat_idx=15, smooth=False)
        # 4 Flush Crystal Revolving Entrance Doors along curved "1 Вход" facade (Y=-14.0, -20.5, -27.0, -33.5)
        for ry_d1 in (-14.0, -20.5, -27.0, -33.5):
            best_p = min(west_pts, key=lambda p: abs(p.y - ry_d1))
            idx_b = west_pts.index(best_p)
            p_pr = west_pts[max(0, idx_b - 1)]
            p_nx = west_pts[min(len(west_pts) - 1, idx_b + 1)]
            ang_d = math.atan2(p_nx.y - p_pr.y, p_nx.x - p_pr.x)
            _bm_revolving_door(bm, best_p.x, best_p.y, fz, radius=1.65, height=3.25, rot_z=ang_d,
                               mat_glass=4, mat_steel=3, mat_dark=9, mat_led=5)
        # NOTE (Sprint 34): Removed legacy 22m x 2.8m emissive ceiling slab at (64.5,-21.0,4.25) that blew out p2_06!
        # Rectangular granite curb + emerald lawn planter in front of "1 Вход" glazing
        _bm_box(bm, 79.2, -26.5, 0.49, 6.2, 2.8, 0.14, rot_z=math.radians(41.7), mat_idx=0, smooth=False)
        _bm_box(bm, 79.2, -26.5, 0.54, 5.8, 2.4, 0.08, rot_z=math.radians(41.7), mat_idx=16, smooth=False)

    # --- D3. TOWER BASE DUAL PORTALS: MAIN "13 ВХОД" RIGHT (ang=+12 deg) + SECONDARY LEFT (ang=-7 deg) (be6b690e.jpg, abd784fb.jpg) ---
    bm_main = bmesh.new()
    n_tb = 14
    ang_tb0, ang_tb1 = math.radians(-16.0), math.radians(+32.0)
    tb_pts = [Vector((28.5 * math.cos(ang_tb0 + (i / n_tb) * (ang_tb1 - ang_tb0)),
                      28.5 * math.sin(ang_tb0 + (i / n_tb) * (ang_tb1 - ang_tb0)), fz)) for i in range(n_tb + 1)]
    # Curved low-iron crystal glass curtain bays (Z=0.42..5.4m) + threshold + warm recessed lobby ceiling glow
    _bm_ribbon_wall(bm_main, tb_pts, 0.05, fz, 5.40, mat_wall=4, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm_main, tb_pts, 0.72, 5.25, 5.68, mat_wall=3, mat_led=5, led_height=0.04, smooth=True, round_caps=True)
    tb_in = [Vector((26.2 * math.cos(ang_tb0 + (i / n_tb) * (ang_tb1 - ang_tb0)),
                     26.2 * math.sin(ang_tb0 + (i / n_tb) * (ang_tb1 - ang_tb0)), fz)) for i in range(n_tb + 1)]
    _bm_ribbon_wall(bm_main, tb_in, 1.40, 0.40, 0.44, mat_wall=0, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm_main, tb_in, 1.20, 5.10, 5.18, mat_wall=5, smooth=True, round_caps=False)
    for ti, tp in enumerate(tb_pts):
        ang_t = math.atan2(tp.y, tp.x)
        if ti % 2 == 0:
            _bm_box(bm_main, tp.x, tp.y, 2.90, 0.14, 0.12, 4.95, rot_z=ang_t, mat_idx=9, smooth=False)

    # Left Secondary Portal (ang_p_sec = -7 deg -> (28.29, -3.47, fz)): 3.4m x 3.1m stainless-framed double doors (no 13 Вход sign)
    ang_p_sec = math.radians(-7.0)
    ux_s, uy_s = math.cos(ang_p_sec), math.sin(ang_p_sec)
    tx_s, ty_s = -uy_s, ux_s
    pc_sec = Vector((28.5 * ux_s, 28.5 * uy_s, fz))
    _bm_box(bm_main, pc_sec.x, pc_sec.y, fz + 3.06, 0.34, 3.40, 0.16, rot_z=ang_p_sec, mat_idx=3)
    for t_js in (-1.62, 0.0, +1.62):
        _bm_box(bm_main, pc_sec.x + t_js * tx_s, pc_sec.y + t_js * ty_s, fz + 1.55, 0.30, 0.12, 3.10, rot_z=ang_p_sec, mat_idx=3)
    _bm_box(bm_main, pc_sec.x, pc_sec.y, fz + 1.50, 0.05, 3.05, 2.95, rot_z=ang_p_sec, mat_idx=4)
    for h_off in (-0.18, +0.18):
        _bm_box(bm_main, pc_sec.x + ux_s * 0.08 + h_off * tx_s, pc_sec.y + uy_s * 0.08 + h_off * ty_s, fz + 1.25, 0.05, 0.035, 0.85, rot_z=ang_p_sec, mat_idx=3)

    # Right Main Portal ("13 Вход / Entrance" at ang_p13 = +12 deg -> pc_13 = (27.88, +5.93, fz))
    ang_p13 = math.radians(+12.0)
    ux_p, uy_p = math.cos(ang_p13), math.sin(ang_p13)
    tx_p, ty_p = -uy_p, ux_p
    pc_13 = Vector((28.5 * ux_p, 28.5 * uy_p, fz))
    # Brushed-stainless portal frame: lintel + left/mid/right jambs + angled flanking mullions
    _bm_box(bm_main, pc_13.x, pc_13.y, fz + 3.46, 0.42, 5.60, 0.20, rot_z=ang_p13, mat_idx=3)
    for t_j in (-2.72, +0.90, +2.72):
        _bm_box(bm_main, pc_13.x + t_j * tx_p, pc_13.y + t_j * ty_p, fz + 1.78, 0.38, 0.16, 3.55, rot_z=ang_p13, mat_idx=3)
    # 1 Cylindrical Revolving Glass Door (r=1.50m) on left half with brushed-stainless header drum collar
    p_rev = pc_13 - Vector((tx_p * 0.95, ty_p * 0.95, 0.0))
    _bm_revolving_door(bm_main, p_rev.x, p_rev.y, fz, radius=1.50, height=3.15, rot_z=ang_p13,
                       mat_glass=4, mat_steel=3, mat_dark=9, mat_led=5)
    _bm_cyl(bm_main, p_rev.x, p_rev.y, fz + 3.30, 1.54, 1.54, 0.36, segs=28, mat_idx=3, smooth=True)
    # 1 Glazed Stainless Swing Door on right half + pull handle + green ВЫХОД sign + white interior placard
    p_sw = pc_13 + Vector((tx_p * 1.81, ty_p * 1.81, 0.0))
    _bm_box(bm_main, p_sw.x, p_sw.y, fz + 1.65, 0.05, 1.56, 3.10, rot_z=ang_p13, mat_idx=4)
    _bm_box(bm_main, p_sw.x + ux_p * 0.08 - tx_p * 0.55, p_sw.y + uy_p * 0.08 - ty_p * 0.55, fz + 1.25, 0.06, 0.04, 0.92, rot_z=ang_p13, mat_idx=3)
    _bm_box(bm_main, p_sw.x - ux_p * 0.05, p_sw.y - uy_p * 0.05, fz + 1.65, 0.02, 0.58, 0.72, rot_z=ang_p13, mat_idx=1)
    _bm_box(bm_main, p_sw.x + ux_p * 0.04, p_sw.y + uy_p * 0.04, fz + 3.05, 0.03, 0.36, 0.14, rot_z=ang_p13, mat_idx=14)
    # Waist-high brushed-stainless card/ticket reader bollard (h=1.08m) right outside on granite terrace
    p_bol = pc_13 + Vector((ux_p * 1.10 + tx_p * 0.95, uy_p * 1.10 + ty_p * 0.95, 0.0))
    _bm_box(bm_main, p_bol.x, p_bol.y, fz + 0.54, 0.14, 0.18, 1.08, rot_z=ang_p13, mat_idx=3)
    _bm_box(bm_main, p_bol.x + ux_p * 0.075, p_bol.y + uy_p * 0.075, fz + 0.88, 0.02, 0.08, 0.08, rot_z=ang_p13, mat_idx=14)
    # Steel floor grating to the right of "13 Вход" portal beside the Tower rib (abd784fb.jpg bottom-right)
    ang_gr = math.radians(+19.0)
    _bm_box(bm_main, 29.3 * math.cos(ang_gr), 29.3 * math.sin(ang_gr), fz - 0.01, 2.2, 2.8, 0.04, rot_z=ang_gr, mat_idx=9)
    for gi_gr in range(7):
        _bm_box(bm_main, 29.3 * math.cos(ang_gr) + (-0.9 + gi_gr * 0.30) * math.cos(ang_gr),
                29.3 * math.sin(ang_gr) + (-0.9 + gi_gr * 0.30) * math.sin(ang_gr),
                fz + 0.012, 0.03, 2.7, 0.015, rot_z=ang_gr, mat_idx=3)
    face_smooth_main = [False, True, False, False, False, False, False, False, True, False, False, False, False, True, False, False]
    obj_main = _new_obj_from_bmesh("Lakhta_Tower_Main_Entrance", bm_main, m_list, col, face_smooth=face_smooth_main)
    obj_main["zone"] = "TOWER_MAIN_ENTRANCE"

    # --- E. ENTRANCE 13 SCULPTED CORIAN RECEPTION DESK, 48-BATTEN OAK SECURITY ENCLOSURE, SCANNERS & SPEEDGATES (ref_li_01) ---
    # Strictly inside Y=-28.5..-16.0m, X >= 46.5m (100% clear of ENT_01 rays & shack_intruders!)
    desk_pts = _catmull_rom_3d([
        (49.7, -28.5, fz),
        (47.3, -25.5, fz),
        (46.7, -22.2, fz),
        (47.9, -18.8, fz),
        (50.5, -16.2, fz),
    ], sub_per_seg=8)
    # Recessed dark kick-base + cantilevered glossy white Corian curved bullnose belly (ref_li_01 left!)
    _bm_ribbon_wall(bm, desk_pts, 0.44, fz, fz + 0.14, mat_wall=13, mat_led=5, led_height=0.04, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, desk_pts, 0.64, fz + 0.14, fz + 0.66, mat_wall=22, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, desk_pts, 0.84, fz + 0.66, fz + 1.04, mat_wall=22, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, desk_pts[3:-3], 0.88, fz + 0.96, fz + 1.08, mat_wall=22, smooth=True, round_caps=True)
    for m_idx in (10, 17, 24):
        mp = desk_pts[m_idx]
        _, mn = _tangent_and_normal_xy(desk_pts, m_idx)
        ang_m = math.atan2(mn.y, mn.x)
        _bm_box(bm, mp.x + mn.x * 0.25, mp.y + mn.y * 0.25, fz + 1.24, 0.04, 0.56, 0.34, rot_z=ang_m, mat_idx=9)
        _bm_box(bm, mp.x + mn.x * 0.23, mp.y + mn.y * 0.25, fz + 1.24, 0.02, 0.50, 0.28, rot_z=ang_m, mat_idx=14)

    # 48-Batten Curved Vertical Light-Oak Slatted Security Enclosure with dark recessed plinth & stainless top cap (ref_li_01 right-center!)
    rot_pts = []
    for si in range(48):
        ang_s = math.radians(-70.0 + (si / 47.0) * 140.0)
        rx = 52.8 + 3.85 * math.cos(ang_s)
        ry = -22.2 + 5.05 * math.sin(ang_s)
        _bm_box(bm, rx, ry, fz + 1.04, 0.08, 0.16, 1.98, rot_z=ang_s, mat_idx=2, smooth=False)
        rot_pts.append(Vector((52.8 + 3.68 * math.cos(ang_s), -22.2 + 4.88 * math.sin(ang_s), fz)))
    _bm_ribbon_wall(bm, rot_pts, 0.12, fz, fz + 0.08, mat_wall=13, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm, rot_pts, 0.08, fz + 0.08, fz + 1.96, mat_wall=9, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm, rot_pts, 0.14, fz + 1.98, fz + 2.04, mat_wall=3, smooth=True, round_caps=False)

    # Walk-through stainless metal detector arches + detailed X-ray baggage introscopes + glass speed-gates (ref_li_01)
    for gi in range(4):
        gy = -26.5 + gi * 2.5
        # Brushed-stainless metal detector portal arch with recessed dark side sensor pads & glowing green status bar
        _bm_box(bm, 56.2, gy - 0.54, fz + 1.15, 0.72, 0.11, 2.30, mat_idx=3)
        _bm_box(bm, 56.2, gy + 0.54, fz + 1.15, 0.72, 0.11, 2.30, mat_idx=3)
        _bm_box(bm, 56.2, gy - 0.48, fz + 1.15, 0.46, 0.02, 1.95, mat_idx=13)
        _bm_box(bm, 56.2, gy + 0.48, fz + 1.15, 0.46, 0.02, 1.95, mat_idx=13)
        _bm_box(bm, 56.2, gy, fz + 2.28, 0.74, 1.20, 0.14, mat_idx=3)
        _bm_box(bm, 56.58, gy, fz + 2.28, 0.02, 0.84, 0.055, mat_idx=27)
        # Detailed X-ray baggage introscope scanner beside portals 0 & 2 (hood, lead curtains, conveyor belt, roller tables & monitor)
        if gi in (0, 2):
            _bm_box(bm, 56.2, gy + 1.25, fz + 0.44, 2.45, 0.82, 0.88, mat_idx=9)
            _bm_box(bm, 56.2, gy + 1.25, fz + 1.18, 1.12, 0.80, 0.64, mat_idx=3)
            _bm_box(bm, 56.2, gy + 1.25, fz + 0.90, 2.50, 0.66, 0.04, mat_idx=11)
            # Entry/exit stainless roller tables + dark lead-strip tunnel curtains + operator screen
            for x_cur in (55.64, 56.76):
                _bm_box(bm, x_cur, gy + 1.25, fz + 1.16, 0.03, 0.64, 0.52, mat_idx=13)
            for r_i in range(4):
                for x_tbl in (54.65 + r_i * 0.16, 57.25 + r_i * 0.16):
                    _bm_cyl(bm, x_tbl, gy + 1.25, fz + 0.88, 0.024, 0.024, 0.64, segs=8, rot_x=math.pi * 0.5, mat_idx=3, smooth=True)
            _bm_cyl(bm, 55.35, gy + 1.72, fz + 0.82, 0.035, 0.035, 0.78, segs=8, mat_idx=9)
            _bm_box(bm, 55.35, gy + 1.72, fz + 1.32, 0.05, 0.54, 0.34, rot_z=0.35, mat_idx=9)
            _bm_box(bm, 55.37, gy + 1.72, fz + 1.32, 0.02, 0.48, 0.28, rot_z=0.35, mat_idx=14)
        # Sleek brushed-stainless speed-gate turnstiles with Schindler PORT display & glass paddles
        _bm_box(bm, 51.6, gy - 0.45, fz + 0.49, 1.44, 0.16, 0.98, mat_idx=3)
        _bm_box(bm, 51.6, gy - 0.45, fz + 0.99, 1.46, 0.18, 0.03, mat_idx=11)
        _bm_box(bm, 50.90, gy - 0.45, fz + 0.98, 0.12, 0.12, 0.04, mat_idx=14)
        _bm_box(bm, 51.6, gy, fz + 0.54, 0.035, 0.72, 0.86, mat_idx=4)

    # Secondary Entrance 13 Concourse Speed-Gate Turnstiles (X=62.8..67.0, Y=-18.4, framed in p2_06 foreground!)
    for sg_i in range(4):
        sg_x = 62.8 + sg_i * 1.38
        _bm_box(bm, sg_x, -18.4, fz + 0.49, 0.16, 1.44, 0.98, mat_idx=3)
        _bm_box(bm, sg_x, -18.4, fz + 0.99, 0.18, 1.46, 0.03, mat_idx=11)
        _bm_box(bm, sg_x, -19.08, fz + 0.96, 0.12, 0.14, 0.045, mat_idx=14)
        if sg_i < 3:
            _bm_box(bm, sg_x + 0.69, -18.4, fz + 0.56, 0.80, 0.032, 0.88, mat_idx=4)

    # Free-standing Schindler PORT destination-dispatch lobby pedestals flanking turnstile entry
    for py_port in (-27.8, -17.6):
        _bm_box(bm, 50.4, py_port, fz + 0.62, 0.10, 0.24, 1.24, mat_idx=3)
        _bm_box(bm, 50.34, py_port, fz + 1.22, 0.05, 0.28, 0.38, rot_y=0.38, mat_idx=14)

    for li in range(6):
        ly = -33.5 + li * 1.25
        _bm_box(bm, 44.5, ly, fz + 1.10, 0.65, 1.15, 2.20, mat_idx=9)
        _bm_box(bm, 44.85, ly, fz + 1.10, 0.04, 1.05, 2.05, mat_idx=2)
        _bm_box(bm, 44.88, ly - 0.38, fz + 1.12, 0.03, 0.03, 0.18, mat_idx=3)

    # --- F. LUXURY PUBLIC VISITOR WC RESTROOM SUITE (Enclosed Northern Wing X=72.0..81.0, Y=+23.5..+32.5m) ---
    wc_dx = 28.5
    wc_dy = 56.0
    _bm_box(bm, 48.0 + wc_dx, -28.0 + wc_dy, 0.06, 9.0, 9.0, 0.08, mat_idx=11)
    _bm_box(bm, 48.0 + wc_dx, -28.0 + wc_dy, 3.60, 9.0, 9.0, 0.16, mat_idx=1)
    # Recessed ceiling linear coves + perimeter shadow-gap trim
    _bm_box(bm, 45.2 + wc_dx, -28.0 + wc_dy, 3.48, 0.32, 7.6, 0.06, mat_idx=5)
    _bm_box(bm, 50.8 + wc_dx, -28.0 + wc_dy, 3.48, 0.32, 7.6, 0.06, mat_idx=5)
    _bm_box(bm, 48.0 + wc_dx, -28.0 + wc_dy, 3.51, 8.6, 8.6, 0.02, mat_idx=13)

    _bm_box(bm, 43.5 + wc_dx, -28.0 + wc_dy, 1.80, 0.24, 9.0, 3.60, mat_idx=6)
    _bm_box(bm, 52.5 + wc_dx, -28.0 + wc_dy, 1.80, 0.24, 9.0, 3.60, mat_idx=6)
    _bm_box(bm, 48.0 + wc_dx, -32.5 + wc_dy, 1.80, 9.0, 0.24, 3.60, mat_idx=6)
    _bm_box(bm, 46.2 + wc_dx, -23.5 + wc_dy, 1.80, 5.4, 0.24, 3.60, mat_idx=6)

    # Sculpted curved-profile ceramic urinals with stainless sensor flush plates
    for uy in (-30.0 + wc_dy, -27.8 + wc_dy, -25.6 + wc_dy):
        _bm_cyl(bm, 43.88 + wc_dx, uy, 0.88, 0.22, 0.18, 0.56, segs=20, mat_idx=8, smooth=True)
        _bm_cyl(bm, 43.92 + wc_dx, uy, 0.62, 0.20, 0.10, 0.16, segs=20, mat_idx=8, smooth=True)
        _bm_box(bm, 43.76 + wc_dx, uy, 0.98, 0.14, 0.34, 0.72, mat_idx=8, smooth=True)
        _bm_box(bm, 43.65 + wc_dx, uy, 1.56, 0.04, 0.22, 0.15, mat_idx=3)

    # Frosted glass privacy dividers with brushed stainless wall-mount spider clamps
    for dy in (-28.9 + wc_dy, -26.7 + wc_dy):
        _bm_box(bm, 44.08 + wc_dx, dy, 1.15, 0.78, 0.035, 1.38, mat_idx=7)
        for z_cl in (0.68, 1.62):
            _bm_box(bm, 43.72 + wc_dx, dy, z_cl, 0.08, 0.07, 0.07, mat_idx=3)

    # Floating dark-marble vanity counter with warm underglow + 3 lathe-profile ceramic vessel sinks + faucets
    _bm_box(bm, 47.5 + wc_dx, -31.9 + wc_dy, 0.64, 4.4, 0.68, 0.44, mat_idx=11)
    _bm_box(bm, 47.5 + wc_dx, -31.9 + wc_dy, 0.41, 4.3, 0.60, 0.03, mat_idx=5)
    for sx in (46.0 + wc_dx, 47.5 + wc_dx, 49.0 + wc_dx):
        # Tapered curved ceramic vessel basin (2-tier ring profile)
        _bm_cyl(bm, sx, -31.85 + wc_dy, 0.90, 0.18, 0.26, 0.10, segs=24, mat_idx=8, smooth=True)
        _bm_cyl(bm, sx, -31.85 + wc_dy, 0.98, 0.26, 0.27, 0.07, segs=24, mat_idx=8, smooth=True)
        # Gooseneck brushed-stainless sensor faucet + soap dispenser
        _bm_cyl(bm, sx, -32.16 + wc_dy, 1.02, 0.024, 0.020, 0.26, segs=12, mat_idx=3, smooth=True)
        _bm_box(bm, sx, -32.04 + wc_dy, 1.14, 0.035, 0.22, 0.035, rot_x=0.18, mat_idx=3)
        _bm_cyl(bm, sx + 0.30, -32.14 + wc_dy, 0.96, 0.018, 0.016, 0.14, segs=10, mat_idx=3, smooth=True)

    # Backlit mirror with slim dark anodized frame bezel
    _bm_box(bm, 47.5 + wc_dx, -32.30 + wc_dy, 1.85, 4.10, 0.03, 1.32, mat_idx=10)
    _bm_box(bm, 47.5 + wc_dx, -32.32 + wc_dy, 1.85, 4.18, 0.02, 1.40, mat_idx=9)
    _bm_box(bm, 47.5 + wc_dx, -32.34 + wc_dy, 2.54, 4.22, 0.03, 0.05, mat_idx=5)
    _bm_box(bm, 47.5 + wc_dx, -32.34 + wc_dy, 1.16, 4.22, 0.03, 0.05, mat_idx=5)
    _bm_box(bm, 45.40 + wc_dx, -32.34 + wc_dy, 1.85, 0.05, 0.03, 1.40, mat_idx=5)
    _bm_box(bm, 49.60 + wc_dx, -32.34 + wc_dy, 1.85, 0.05, 0.03, 1.40, mat_idx=5)

    # Full-height WC stalls with brushed stainless pulls & wall-hung toilets
    for cy in (-31.6 + wc_dy, -29.8 + wc_dy, -28.0 + wc_dy):
        _bm_box(bm, 51.3 + wc_dx, cy, 1.15, 2.1, 0.05, 2.25, mat_idx=9)
    for cy_d in (-30.7 + wc_dy, -28.9 + wc_dy):
        _bm_box(bm, 50.25 + wc_dx, cy_d, 1.15, 0.05, 0.92, 2.15, mat_idx=2)
        _bm_box(bm, 50.20 + wc_dx, cy_d + 0.35, 1.05, 0.08, 0.04, 0.18, mat_idx=3)
        _bm_cyl(bm, 51.95 + wc_dx, cy_d, 0.42, 0.19, 0.22, 0.34, segs=18, mat_idx=8, smooth=True)

    face_smooth = [
        False, True, False, False, False, False, False, False, True, False,
        False, False, False, True, False, False, False,
        True, True, True, True, False, True, True, True, True, False, False, True,
        True, True, False, False, True,
    ]
    obj = _new_obj_from_bmesh("Lakhta_Visitor_Entrance13_And_WC", bm, m_list, col, face_smooth=face_smooth)
    obj["zone"] = "VISITOR_ENTRANCE13_WC"

    # Restrained 3500K architectural recessed AREA downlights (visible_camera=False -> rich light, ZERO ceiling blowout!)
    _add_interior_light(col, "Lakhta_IntLight_Ent13_PhytoWash", (64.0, -11.8, 7.8), energy=950.0, color=(1.0, 0.94, 0.84), size=5.5, size_y=2.2, rot_euler=(math.radians(24.0), 0.0, 0.0), spread_deg=110.0)
    _add_interior_light(col, "Lakhta_IntLight_Ent13_SpiralFill", (64.0, -18.5, 7.6), energy=850.0, color=(1.0, 0.93, 0.82), size=4.8, size_y=4.2, rot_euler=(0.0, 0.0, 0.0), spread_deg=120.0)
    _add_interior_light(col, "Lakhta_IntLight_Ent13_Reception", (52.5, -22.5, 7.6), energy=750.0, color=(1.0, 0.93, 0.83), size=4.2, size_y=5.5, rot_euler=(0.0, 0.0, 0.0), spread_deg=115.0)
    # Sprint 40 (Block Д.3): Cool Nordic skylight curtain-wall wash + warm gallery fill for 2-story Passage & Cafe Pod
    _add_interior_light(col, "Lakhta_IntLight_PassageCafe_WindowDaylight", (74.5, +4.45, 5.2), energy=2200.0, color=(0.91, 0.96, 1.0), size=20.0, size_y=4.8, rot_euler=(math.radians(78.0), 0.0, 0.0), spread_deg=110.0)
    _add_interior_light(col, "Lakhta_IntLight_PassageCafe_PodHero", (77.5, -0.6, 8.1), energy=980.0, color=(1.0, 0.95, 0.88), size=7.5, size_y=3.5, rot_euler=(0.0, 0.0, 0.0), spread_deg=115.0)
    _add_interior_light(col, "Lakhta_IntLight_PassageCafe_2FBalcony", (71.5, -2.8, 8.3), energy=880.0, color=(1.0, 0.96, 0.90), size=14.0, size_y=2.4, rot_euler=(0.0, 0.0, 0.0), spread_deg=115.0)

    # Crisp architectural signage: "1 Вход" on Arch transom + blue street pylon-totem + "13 Вход" proud at r=1.61m on Tower Petal drum
    mat_hdr_sign = bpy.data.materials.get("Mat_Entrance_Header_Sign")
    if mat_hdr_sign is None:
        mat_hdr_sign = bpy.data.materials.new("Mat_Entrance_Header_Sign")
        mat_hdr_sign.use_nodes = True
        bsdf_hs = mat_hdr_sign.node_tree.nodes.get("Principled BSDF")
        if bsdf_hs:
            bsdf_hs.inputs["Base Color"].default_value = (0.94, 0.96, 0.98, 1.0)
            bsdf_hs.inputs["Metallic"].default_value = 0.25
            bsdf_hs.inputs["Roughness"].default_value = 0.22
            if "Emission Color" in bsdf_hs.inputs:
                bsdf_hs.inputs["Emission Color"].default_value = (0.94, 0.96, 1.0, 1.0)
                bsdf_hs.inputs["Emission Strength"].default_value = 0.9

    mat_blue_sign = bpy.data.materials.get("Mat_Tower_Portal_Blue_Text")
    if mat_blue_sign is None:
        mat_blue_sign = bpy.data.materials.new("Mat_Tower_Portal_Blue_Text")
        mat_blue_sign.use_nodes = True
        bsdf_bt = mat_blue_sign.node_tree.nodes.get("Principled BSDF")
        if bsdf_bt:
            bsdf_bt.inputs["Base Color"].default_value = (0.04, 0.22, 0.54, 1.0)
            bsdf_bt.inputs["Metallic"].default_value = 0.25
            bsdf_bt.inputs["Roughness"].default_value = 0.20

    # Blue street pylon-totem "1 Вход" (174208.jpg) + Blue street pylon-totem "13 Вход" at ang=+26 deg (be6b690e.jpg right corner)
    bm_totem = bmesh.new()
    _bm_box(bm_totem, 80.5, -23.0, 0.432 + 1.60, 0.26, 0.72, 3.20, rot_z=math.radians(-40.0), mat_idx=0)
    _bm_box(bm_totem, 25.6, +12.5, 0.432 + 1.50, 0.24, 0.68, 3.00, rot_z=math.radians(+26.0), mat_idx=0)
    _new_obj_from_bmesh("Lakhta_Entrance1_Totem_Pylon", bm_totem, [mat_blue_sign], col, smooth=False)

    # "1 Вход" sign on Arch facade transom + "1 Вход" on blue totem + "13 Вход" & "Entrance" proud at r=1.61m on Tower Petal drum
    p_ent1_mid = min(west_pts, key=lambda p: abs(p.y - (-22.0)))
    idx_e1 = west_pts.index(p_ent1_mid)
    t_e1 = (west_pts[min(len(west_pts) - 1, idx_e1 + 1)] - west_pts[max(0, idx_e1 - 1)]).normalized()
    n_e1 = Vector((-t_e1.y, t_e1.x, 0.0)).normalized()
    ang_e1 = math.atan2(-t_e1.y, -t_e1.x)

    p_drum_sign = p_rev + Vector((ux_p * 1.61, uy_p * 1.61, 3.30))
    p_ent_sub = p_drum_sign + Vector((tx_p * 0.28, ty_p * 0.28, -0.22))
    for sign_name, sign_txt, loc, rot_eul, sz, s_mat in (
        ("Lakhta_Entrance1_Header_Sign", "1 Вход", (p_ent1_mid.x + n_e1.x * 0.32, p_ent1_mid.y + n_e1.y * 0.32, 4.35), (math.pi * 0.5, 0.0, ang_e1), 0.75, mat_hdr_sign),
        ("Lakhta_Entrance1_Totem_Sign", "1 Вход", (80.5 + 0.14 * math.cos(math.radians(-40.0)), -23.0 + 0.14 * math.sin(math.radians(-40.0)), 3.15), (math.pi * 0.5, 0.0, math.radians(50.0)), 0.24, mat_hdr_sign),
        ("Lakhta_Tower_Main_Entrance_Sign", "13 Вход", (p_drum_sign.x, p_drum_sign.y, p_drum_sign.z), (math.pi * 0.5, 0.0, ang_p13 + math.pi * 0.5), 0.40, mat_blue_sign),
        ("Lakhta_Tower_Main_Entrance_SubSign", "Entrance", (p_ent_sub.x, p_ent_sub.y, p_ent_sub.z), (math.pi * 0.5, 0.0, ang_p13 + math.pi * 0.5), 0.15, mat_blue_sign),
    ):
        txt_curve = bpy.data.curves.new(name=sign_name, type='FONT')
        txt_curve.body = sign_txt
        txt_curve.align_x = 'CENTER'
        txt_curve.align_y = 'CENTER'
        txt_curve.size = sz
        txt_curve.extrude = 0.035
        txt_curve.bevel_depth = 0.006
        txt_obj = bpy.data.objects.new(sign_name, txt_curve)
        txt_obj.location = loc
        txt_obj.rotation_euler = rot_eul
        txt_obj.data.materials.append(s_mat)
        col.objects.link(txt_obj)

    # --- G2. CORPORATE VECTOR SPLINE 3D "[G-FLAME] ГАЗПРОМ" SIGNAGE ON CONCAVE STONE WALL (435fb5a9.jpg) ---
    # Positioned centrally on open travertine wall Y=-4.6..+4.3m, Z_base=3.20m (flame tip Z=6.35m), +0.035m standoff
    mat_gz_sign = bpy.data.materials.get("Mat_Gazprom_Arch_Sign_White")
    if mat_gz_sign is None:
        mat_gz_sign = bpy.data.materials.new("Mat_Gazprom_Arch_Sign_White")
    mat_gz_sign.use_nodes = True
    bsdf_gz = mat_gz_sign.node_tree.nodes.get("Principled BSDF")
    if bsdf_gz:
        bsdf_gz.inputs["Base Color"].default_value = (0.84, 0.86, 0.88, 1.0)
        bsdf_gz.inputs["Metallic"].default_value = 0.88
        bsdf_gz.inputs["Roughness"].default_value = 0.20
        if "Emission Strength" in bsdf_gz.inputs:
            bsdf_gz.inputs["Emission Strength"].default_value = 0.0

    mat_gz_halo = bpy.data.materials.get("Mat_Gazprom_Arch_Sign_Halo")
    if mat_gz_halo is None:
        mat_gz_halo = bpy.data.materials.new("Mat_Gazprom_Arch_Sign_Halo")
    mat_gz_halo.use_nodes = True
    bsdf_gh = mat_gz_halo.node_tree.nodes.get("Principled BSDF")
    if bsdf_gh:
        bsdf_gh.inputs["Base Color"].default_value = (1.0, 0.94, 0.84, 1.0)
        bsdf_gh.inputs["Roughness"].default_value = 0.35
        if "Emission Color" in bsdf_gh.inputs:
            bsdf_gh.inputs["Emission Color"].default_value = (1.0, 0.94, 0.84, 1.0)
            bsdf_gh.inputs["Emission Strength"].default_value = 1.8

    # Build arc-length parameterization of east_pts (SW->NE so u_m increases with Y from -4.6 to +4.3)
    ep_sw_ne = list(reversed(east_pts))
    ep_cum_s = [0.0]
    for i_e in range(1, len(ep_sw_ne)):
        ep_cum_s.append(ep_cum_s[-1] + (ep_sw_ne[i_e] - ep_sw_ne[i_e - 1]).length)

    def _wall_frame_at_u(u_m):
        # u_m=0 corresponds to Y=-4.6m on ep_sw_ne
        s0 = 0.0
        for i_e in range(len(ep_sw_ne) - 1):
            if ep_sw_ne[i_e].y <= -4.6 <= ep_sw_ne[i_e + 1].y:
                tf_y = (-4.6 - ep_sw_ne[i_e].y) / max(1e-6, ep_sw_ne[i_e + 1].y - ep_sw_ne[i_e].y)
                s0 = ep_cum_s[i_e] + tf_y * (ep_cum_s[i_e + 1] - ep_cum_s[i_e])
                break
        s_t = max(0.0, min(ep_cum_s[-1], s0 + u_m))
        idx_s = 0
        for i_e in range(len(ep_cum_s) - 1):
            if ep_cum_s[i_e] <= s_t <= ep_cum_s[i_e + 1]:
                idx_s = i_e
                break
        seg_l = max(1e-6, ep_cum_s[idx_s + 1] - ep_cum_s[idx_s])
        tf_s = (s_t - ep_cum_s[idx_s]) / seg_l
        pw = ep_sw_ne[idx_s].lerp(ep_sw_ne[idx_s + 1], tf_s)
        tg = (ep_sw_ne[idx_s + 1] - ep_sw_ne[idx_s]).normalized()
        # ep_sw_ne goes SW->NE (+X,+Y), so outward SE normal is (+tg.y, -tg.x, 0)
        on = Vector((tg.y, -tg.x, 0.0)).normalized()
        return pw, on

    def _add_2d_curve_shape(bm_dst, spline_defs, extrude_half=0.07, bevel=0.012, mat_idx_dst=0, z_off_wall=0.035):
        c_data = bpy.data.curves.new(name="_tmp_gz_vec", type='CURVE')
        c_data.dimensions = '2D'
        c_data.fill_mode = 'BOTH'
        c_data.extrude = extrude_half
        c_data.bevel_depth = bevel
        c_data.bevel_resolution = 2
        c_data.resolution_u = 14
        for pts_list, h_type in spline_defs:
            sp = c_data.splines.new('BEZIER')
            sp.bezier_points.add(len(pts_list) - 1)
            for pi_s, (px_s, pz_s) in enumerate(pts_list):
                bp = sp.bezier_points[pi_s]
                bp.co = (px_s, pz_s, 0.0)
                bp.handle_left_type = h_type
                bp.handle_right_type = h_type
            sp.use_cyclic_u = True
        c_obj = bpy.data.objects.new("_tmp_gz_vec", c_data)
        col.objects.link(c_obj)
        bpy.context.view_layer.update()
        deps_v = bpy.context.evaluated_depsgraph_get()
        m_eval = bpy.data.meshes.new_from_object(c_obj.evaluated_get(deps_v))
        col.objects.unlink(c_obj)
        bpy.data.objects.remove(c_obj)
        bpy.data.curves.remove(c_data)
        bm_v = bmesh.new()
        bm_v.from_mesh(m_eval)
        bpy.data.meshes.remove(m_eval)
        v_map_v = {}
        for v_e in bm_v.verts:
            pw, on = _wall_frame_at_u(v_e.co.x)
            d_out = 0.42 + z_off_wall + (v_e.co.z + extrude_half)
            w_co = Vector((pw.x + on.x * d_out, pw.y + on.y * d_out, v_e.co.y))
            v_map_v[v_e.index] = bm_dst.verts.new(w_co)
        for f_e in bm_v.faces:
            try:
                nf = bm_dst.faces.new([v_map_v[v.index] for v in f_e.verts])
                nf.material_index = mat_idx_dst
                nf.smooth = False
            except ValueError:
                pass
        bm_v.free()

    bm_sign = bmesh.new()

    # 1) Official Corporate Gazprom [G] + 3-Part Flame (Z_G=3.08..5.08m, Flame Z=4.40..6.45m, u_off=1.0m -> center_y ~ -1.3m)
    uo = 1.00
    # G silhouette: left crescent up to 12 o'clock (u=1.22+uo, z=5.08) -> crisp vertical drop -> stepped nose crossbar (z_top=4.34)
    g_pts = []
    for ai in range(17):
        a_g = math.radians(90.0 + (ai / 16.0) * 180.0)  # 12 o'clock -> 9 -> 6 o'clock
        g_pts.append((uo + 1.22 + 0.98 * math.cos(a_g), 4.08 + 1.00 * math.sin(a_g)))
    # Bottom right sweep up to crossbar top (z=4.34 flush with ГАЗПРОМ)
    g_pts.extend([
        (uo + 1.68, 3.16), (uo + 2.04, 3.42), (uo + 2.08, 4.34),
        (uo + 1.36, 4.34), (uo + 1.32, 4.18), (uo + 1.54, 4.16),
        (uo + 1.62, 3.98), (uo + 1.48, 3.92), (uo + 1.26, 3.96),
        (uo + 1.22, 3.44),
    ])
    for ai in range(16, -1, -1):
        a_g = math.radians(90.0 + (ai / 16.0) * 180.0)
        g_pts.append((uo + 1.22 + 0.62 * math.cos(a_g), 4.08 + 0.64 * math.sin(a_g)))
    g_pts.extend([(uo + 1.22, 4.36), (uo + 1.22, 5.08)])

    # Outer almond flame (Z=4.40..6.45m, sharp bottom & top tips, 6cm clear gap above G crossbar) + dark cutout hole
    flame_outer = [
        (uo + 1.54, 4.40), (uo + 1.78, 4.82), (uo + 1.88, 5.38), (uo + 1.74, 5.98), (uo + 1.56, 6.45),
        (uo + 1.34, 5.96), (uo + 1.20, 5.38), (uo + 1.30, 4.80),
    ]
    flame_hole = [
        (uo + 1.54, 4.62), (uo + 1.70, 4.98), (uo + 1.72, 5.42), (uo + 1.56, 6.02),
        (uo + 1.36, 5.44), (uo + 1.38, 4.98),
    ]
    # Inner solid flame tongue sitting inside the dark horseshoe gap (1b9a3b99.jpg)
    flame_inner = [
        (uo + 1.53, 4.74), (uo + 1.64, 5.06), (uo + 1.64, 5.44), (uo + 1.55, 5.82),
        (uo + 1.43, 5.42), (uo + 1.43, 5.06),
    ]
    _add_2d_curve_shape(bm_sign, [(g_pts, 'AUTO')], extrude_half=0.07, bevel=0.012, mat_idx_dst=0, z_off_wall=0.035)
    _add_2d_curve_shape(bm_sign, [(flame_outer, 'AUTO'), (flame_hole, 'AUTO')], extrude_half=0.07, bevel=0.012, mat_idx_dst=0, z_off_wall=0.035)
    _add_2d_curve_shape(bm_sign, [(flame_inner, 'AUTO')], extrude_half=0.07, bevel=0.010, mat_idx_dst=0, z_off_wall=0.035)

    # 2) Corporate Condensed Architectural Grotesque "ГАЗПРОМ" (zb=3.22, zt=4.34m flush with G crossbar, h=1.12m)
    zb, zt, sw = 3.22, 4.34, 0.145
    zm = 0.5 * (zb + zt)
    x0 = uo + 2.34
    # Г (0.56m wide)
    g_cy = [([(x0, zb), (x0 + sw, zb), (x0 + sw, zt - sw), (x0 + 0.56, zt - sw), (x0 + 0.56, zt), (x0, zt)], 'VECTOR')]
    # А (0.64m wide, nearly vertical legs + flat top bar + narrow inner hole)
    x1 = x0 + 0.68
    a_cy = [
        ([(x1, zb), (x1 + 0.15, zb), (x1 + 0.21, zb + 0.28), (x1 + 0.43, zb + 0.28), (x1 + 0.49, zb), (x1 + 0.64, zb), (x1 + 0.44, zt), (x1 + 0.20, zt)], 'VECTOR'),
        ([(x1 + 0.24, zb + 0.42), (x1 + 0.40, zb + 0.42), (x1 + 0.36, zt - 0.16), (x1 + 0.28, zt - 0.16)], 'VECTOR'),
    ]
    # З (0.58m wide, condensed vertical-sided Cyrillic Z)
    x2 = x1 + 0.78
    z_cy = [([
        (x2, zb + 0.18), (x2 + 0.14, zb + 0.18), (x2 + 0.17, zb + 0.12), (x2 + 0.38, zb + 0.12), (x2 + 0.43, zb + 0.22),
        (x2 + 0.43, zm - 0.06), (x2 + 0.36, zm - 0.03), (x2 + 0.16, zm - 0.03), (x2 + 0.16, zm + 0.09), (x2 + 0.35, zm + 0.09),
        (x2 + 0.42, zm + 0.14), (x2 + 0.42, zt - 0.22), (x2 + 0.37, zt - 0.12), (x2 + 0.17, zt - 0.12), (x2 + 0.14, zt - 0.18),
        (x2, zt - 0.18), (x2 + 0.04, zt), (x2 + 0.46, zt), (x2 + 0.58, zt - 0.18), (x2 + 0.58, zm + 0.10),
        (x2 + 0.48, zm + 0.02), (x2 + 0.59, zm - 0.07), (x2 + 0.59, zb + 0.18), (x2 + 0.46, zb), (x2 + 0.04, zb),
    ], 'AUTO')]
    # П (0.62m wide)
    x3 = x2 + 0.74
    p_cy = [([(x3, zb), (x3 + sw, zb), (x3 + sw, zt - sw), (x3 + 0.62 - sw, zt - sw), (x3 + 0.62 - sw, zb), (x3 + 0.62, zb), (x3 + 0.62, zt), (x3, zt)], 'VECTOR')]
    # Р (0.60m wide)
    x4 = x3 + 0.78
    r_cy = [
        ([(x4, zb), (x4 + sw, zb), (x4 + sw, zm - 0.04), (x4 + 0.44, zm - 0.04), (x4 + 0.60, zm + 0.10), (x4 + 0.60, zt - 0.14), (x4 + 0.44, zt), (x4, zt)], 'AUTO'),
        ([(x4 + sw, zm + 0.10), (x4 + 0.41, zm + 0.10), (x4 + 0.45, zt - 0.14), (x4 + sw, zt - 0.14)], 'AUTO'),
    ]
    # О (0.62m wide, tall vertical elongated rectangular-oval O)
    x5 = x4 + 0.75
    o_cy = [
        ([(x5 + 0.12, zb), (x5 + 0.50, zb), (x5 + 0.62, zb + 0.18), (x5 + 0.62, zt - 0.18), (x5 + 0.50, zt), (x5 + 0.12, zt), (x5, zt - 0.18), (x5, zb + 0.18)], 'AUTO'),
        ([(x5 + 0.15, zb + 0.15), (x5 + 0.47, zb + 0.15), (x5 + 0.47, zt - 0.15), (x5 + 0.15, zt - 0.15)], 'AUTO'),
    ]
    # М (0.78m wide, vertical outer legs + sharp central V-wedge)
    x6 = x5 + 0.78
    m_cy = [([(x6, zb), (x6 + sw, zb), (x6 + sw, zt - 0.28), (x6 + 0.33, zb), (x6 + 0.45, zb), (x6 + 0.78 - sw, zt - 0.28), (x6 + 0.78 - sw, zb), (x6 + 0.78, zb), (x6 + 0.78, zt), (x6 + 0.60, zt), (x6 + 0.39, zb + 0.24), (x6 + 0.18, zt), (x6, zt)], 'VECTOR')]

    for glyph_defs in (g_cy, a_cy, z_cy, p_cy, r_cy, o_cy, m_cy):
        _add_2d_curve_shape(bm_sign, glyph_defs, extrude_half=0.07, bevel=0.012, mat_idx_dst=0, z_off_wall=0.035)

    # Dark spacer standoffs (0.035m) + subtle warm-white backlit halo rim strips behind emblem & letters
    for u_st, z_st in ((uo + 1.20, 3.24), (uo + 1.20, 4.65), (uo + 1.54, 5.45), (x0 + 0.25, 3.78), (x1 + 0.32, 3.78), (x2 + 0.30, 3.78), (x3 + 0.31, 3.78), (x4 + 0.28, 3.78), (x5 + 0.31, 3.78), (x6 + 0.39, 3.78)):
        pw_s, on_s = _wall_frame_at_u(u_st)
        _bm_cyl(bm_sign, pw_s.x + on_s.x * 0.438, pw_s.y + on_s.y * 0.438, z_st, 0.022, 0.022, 0.04, segs=8, rot_x=math.pi * 0.5, rot_z=math.atan2(on_s.y, on_s.x) - math.pi * 0.5, mat_idx=1, smooth=False)
        _bm_box(bm_sign, pw_s.x + on_s.x * 0.445, pw_s.y + on_s.y * 0.445, z_st, 0.26, 0.012, 0.12, rot_z=math.atan2(-on_s.x, on_s.y), mat_idx=2)

    obj_gz_sign = _new_obj_from_bmesh("Lakhta_Gazprom_Arch_Sign", bm_sign, [mat_gz_sign, mat_steel, mat_gz_halo], col, smooth=False)
    obj_gz_sign["zone"] = "GAZPROM_ARCH_SIGN"

    return obj


# ==============================================================================
# 2. 3RD-4TH FLOOR EXCURSION HALL & MASTERPLAN TABLE
# ==============================================================================

def build_excursion_hall_3f_4f(parent_col, mats):
    """
    Builds 1-to-1 Photo-Grade 3rd-4th Floor Excursion Gallery in Tower South Petal 4 (Z=8.4m..16.8m, ref_li_05..08):
    - Split mirror-polished Emperador dark-brown marble vs glossy ivory marble floor divided by a
      flowing white Corian parametric wave bench on mirrored kick-base (ref_li_06 / ref_li_07)
    - Curved laser-cut geometric mirror-stainless lace screen (`lakhta_int_lace_chrome`) over warm dark
      bronze wall + glowing green ВЫХОД exit signs + satin champagne-bronze columns (ref_li_05 / ref_li_07)
    - Illuminated cobalt-cyan St. Petersburg waterfront map glass plinth (`lakhta_int_model_map_glow`)
      with sculpted 3D peninsula/cloverleafs/marina, retractable belt stanchions, and museum-grade
      twisted chrome/diagrid Lakhta 1 (462m), Lakhta 2 (703m), Lakhta 3 (555m) & MFB models (ref_li_05)
    - Curved mirror-chrome 3F->4F escalator balustrades w/ smoked glass & warm LED step nosing (ref_li_08)
    """
    col = _get_or_create_col("Lakhta_Visitor_Excursion_3F_4F", parent_col)
    m_list = [
        _mat(mats, "lakhta_int_emperador_marble", "visitor_dark_marble", "mullion"),         # 0 mirror-polished Emperador dark-brown marble
        _mat(mats, "lakhta_int_corian_white", "visitor_white_sculpt", "podium"),             # 1 glossy sculpted white Corian bench & peninsula relief
        _mat(mats, "lakhta_int_model_map_glow", "visitor_table_led", "interior_lighting"),   # 2 luminous cobalt-cyan St. Petersburg map glass plinth
        _mat(mats, "lakhta_int_lace_chrome", "visitor_voronoi_wall", "visitor_white_sculpt"),# 3 laser-cut mirror-stainless geometric lace screen
        _mat(mats, "brushed_stainless", "elevator_stainless", "steel_columns"),              # 4 mirror/brushed stainless trim, escalators & model lattice
        _mat(mats, "planetarium", "steel_spire"),                                            # 5 gleaming chrome twisted mini-skyscrapers
        _mat(mats, "visitor_tactile_yellow", "crane_yellow"),                                # 6 tactile yellow safety strip
        _mat(mats, "interior_lighting", "skybridge_warm_led"),                               # 7 restrained warm 3800K linear cove & step LEDs
        _mat(mats, "lakhta_int_smoked_glass", "interior_glass", "glass"),                    # 8 smoked-glass escalator & mezzanine balustrades
        _mat(mats, "mullion", "crane_dark"),                                                 # 9 dark anodized stanchions, frames & bronze backing
        _mat(mats, "lakhta_int_ivory_marble", "visitor_light_terrazzo", "lobby_floor"),      # 10 mirror-polished ivory marble split floor
        _mat(mats, "lakhta_int_champagne_bronze", "brass_stanchion", "brushed_stainless"),   # 11 satin champagne-bronze architectural columns & soffit
        _mat(mats, "structural_glass_fin", "interior_glass"),                                # 12 multi-ply glass lift shaft fins
        _mat(mats, "schindler_port_panel", "interior_lighting"),                             # 13 Schindler PORT call pedestal screen
        _mat(mats, "visitor_oak_treads", "visitor_wood_slat"),                               # 14 warm oak trim
        _mat(mats, "exit_sign_green", "schindler_port_panel"),                               # 15 glowing green ВЫХОД exit signs (ref_li_07)
        _mat(mats, "visitor_mirror", "elevator_stainless"),                                  # 16 dark/mirror kick-base & ceiling mirror accents
    ]

    bm = bmesh.new()

    ang_bay = math.radians(289.6)
    ux, uy = math.cos(ang_bay), math.sin(ang_bay)
    tcx, tcy = 21.0 * ux, 21.0 * uy
    tz0 = 8.40

    def _tbl_pt(local_r_off, local_t_off):
        tx_t, ty_t = -uy, ux
        return (tcx + local_r_off * ux + local_t_off * tx_t, tcy + local_r_off * uy + local_t_off * ty_t)

    # 0. SPLIT MIRROR-POLISHED EMPERADOR DARK-BROWN MARBLE vs GLOSSY IVORY MARBLE FLOOR (ref_li_06 / ref_li_07)
    # Continuous curved floor finish at Z=8.425m sweeping Petal 4 (r=14.40..27.40m, ang_bay +/- 0.42 rad)
    n_fl_a = 28
    a_fl0, a_fl1 = ang_bay - 0.42, ang_bay + 0.42
    r_in_fl, r_out_fl = 14.38, 27.35
    fl_in_v, fl_mid_v, fl_out_v = [], [], []
    div_pts = []
    for fi in range(n_fl_a + 1):
        tf = fi / n_fl_a
        aa = a_fl0 + tf * (a_fl1 - a_fl0)
        ca, sa = math.cos(aa), math.sin(aa)
        # Sinuous organic boundary curving cleanly between Emperador inner gallery & Ivory outer promenade (ref_li_06)
        r_div = 22.85 + 1.35 * math.sin(tf * math.pi * 2.0 - 0.55)
        fl_in_v.append(bm.verts.new((r_in_fl * ca, r_in_fl * sa, tz0 + 0.024)))
        fl_mid_v.append(bm.verts.new((r_div * ca, r_div * sa, tz0 + 0.024)))
        fl_out_v.append(bm.verts.new((r_out_fl * ca, r_out_fl * sa, tz0 + 0.024)))
        div_pts.append(Vector((r_div * ca, r_div * sa, tz0 + 0.024)))
    for fi in range(n_fl_a):
        f_emp = bm.faces.new((fl_in_v[fi], fl_mid_v[fi], fl_mid_v[fi + 1], fl_in_v[fi + 1]))
        f_emp.material_index = 0
        f_emp.smooth = False
        f_ivo = bm.faces.new((fl_mid_v[fi], fl_out_v[fi], fl_out_v[fi + 1], fl_mid_v[fi + 1]))
        f_ivo.material_index = 10
        f_ivo.smooth = False
    # Brushed stainless floor divider strip tracing the curved Emperador/Ivory boundary
    _bm_ribbon_wall(bm, div_pts, 0.032, tz0 + 0.022, tz0 + 0.028, mat_wall=4, smooth=True, round_caps=False)

    # 1. «ЛАХТА 1–2–3» ILLUMINATED COBALT-CYAN WATERFRONT MAP GLASS PLINTH (ref_li_05)
    # Recessed dark kick-base + satin champagne-bronze pedestal apron + mirror-bevel glass cobalt-cyan map
    _bm_box(bm, tcx, tcy, tz0 + 0.08, 3.88, 5.10, 0.14, rot_z=ang_bay, mat_idx=9)
    _bm_box(bm, tcx, tcy, tz0 + 0.48, 4.06, 5.28, 0.68, rot_z=ang_bay, mat_idx=11)
    # Crisp chamfered brushed-stainless & dark-anodized perimeter bezel framing the luminous glass map
    _bm_box(bm, tcx, tcy, tz0 + 0.86, 4.18, 5.40, 0.08, rot_z=ang_bay, mat_idx=4)
    _bm_box(bm, tcx, tcy, tz0 + 0.895, 4.04, 5.26, 0.035, rot_z=ang_bay, mat_idx=2)
    # Sculpted 3D Lakhta peninsula shoreline terrace, Park 300 coast, highway cloverleafs & marina (ref_li_05!)
    # Sculpted irregular ivory-satin peninsula relief (leaves rich cobalt-blue sea open on bay side!)
    pen_r_c, pen_t_c = _tbl_pt(-0.68, -0.05)
    _bm_box(bm, pen_r_c, pen_t_c, tz0 + 0.925, 1.55, 3.85, 0.036, rot_z=ang_bay + 0.03, mat_idx=10)
    # Tapered Lakhta cape tip extending cleanly under Lakhta 1 & 2
    cape_x, cape_y = _tbl_pt(-0.22, +0.42)
    _bm_box(bm, cape_x, cape_y, tz0 + 0.922, 0.85, 2.25, 0.032, rot_z=ang_bay - 0.14, mat_idx=10)
    # Curved Primorsky highway + interchange cloverleaf viaduct ribbons (dark grey/chrome over white shoreline)
    hx, hy = _tbl_pt(-1.38, 0.0)
    _bm_box(bm, hx, hy, tz0 + 0.946, 0.16, 4.90, 0.018, rot_z=ang_bay + 0.04, mat_idx=9)
    _bm_box(bm, hx + 0.10 * ux, hy + 0.10 * uy, tz0 + 0.948, 0.04, 4.88, 0.018, rot_z=ang_bay + 0.04, mat_idx=4)
    # Cloverleaf ramp loop at south/north ends of peninsula
    for cl_t in (-1.45, +1.55):
        clx, cly = _tbl_pt(-1.05, cl_t)
        _bm_cyl(bm, clx, cly, tz0 + 0.942, 0.34, 0.34, 0.014, segs=18, mat_idx=9, smooth=True)
        _bm_cyl(bm, clx, cly, tz0 + 0.944, 0.24, 0.24, 0.016, segs=18, mat_idx=1, smooth=True)
    # Marina breakwater & yacht harbor basin protruding into cobalt water (ref_li_05 right!)
    mx_mar, my_mar = _tbl_pt(+0.88, -0.45)
    _bm_box(bm, mx_mar, my_mar, tz0 + 0.916, 0.92, 0.08, 0.022, rot_z=ang_bay, mat_idx=1)
    _bm_box(bm, mx_mar + 0.44 * ux, my_mar + 0.44 * uy, tz0 + 0.916, 0.08, 1.38, 0.022, rot_z=ang_bay, mat_idx=1)
    for pier_i in range(5):
        px_p, py_p = _tbl_pt(+0.86, -0.95 + pier_i * 0.24)
        _bm_box(bm, px_p, py_p, tz0 + 0.928, 0.56, 0.032, 0.016, rot_z=ang_bay, mat_idx=4)

    # 2. THREE MUSEUM-GRADE TWISTED CHROME/DIAGRID SPIRE SCALE MODELS: LAKHTA 1, 2, 3 (ref_li_05!)
    # 2A. Lakhta Center 1 (462m): twisted 5-petal chrome/glass spire + 5 helical steel edge ribs + MFB + Planetarium
    lx, ly = _tbl_pt(-0.56, -1.25)
    _bm_cyl(bm, lx, ly, tz0 + 0.948, 0.22, 0.20, 0.028, segs=20, mat_idx=4, smooth=True)
    prev_ring = None
    rib_pts_mini = [[] for _ in range(5)]
    for lv in range(21):
        tf = lv / 20.0
        zz = tz0 + 0.96 + tf * 1.66
        rot = tf * math.radians(90.0)
        r_tip = 0.145 * (1.0 - 0.90 * (tf ** 1.15))
        r_val = r_tip * 0.72
        ring = []
        for s in range(25):
            ang = rot + s * (2.0 * math.pi / 25.0)
            rr = r_val + (r_tip - r_val) * (0.5 + 0.5 * math.cos(5.0 * (ang - rot)))
            ring.append(bm.verts.new((lx + rr * math.cos(ang), ly + rr * math.sin(ang), zz)))
        for k_p in range(5):
            ang_p = rot + k_p * (2.0 * math.pi / 5.0)
            rib_pts_mini[k_p].append((lx + (r_tip + 0.005) * math.cos(ang_p), ly + (r_tip + 0.005) * math.sin(ang_p), zz))
        if prev_ring is not None:
            for s in range(25):
                sn = (s + 1) % 25
                f = bm.faces.new((prev_ring[s], prev_ring[sn], ring[sn], ring[s]))
                f.material_index = 5
                f.smooth = True
        prev_ring = ring
    for k_p in range(5):
        for lv in range(len(rib_pts_mini[k_p]) - 1):
            _bm_strut(bm, rib_pts_mini[k_p][lv], rib_pts_mini[k_p][lv + 1], wx=0.008, wy=0.008, mat_idx=4)

    # MFB boomerang + chrome mini-Planetarium sphere + Eastern Arch
    mx, my = _tbl_pt(-0.68, -1.68)
    _bm_box(bm, mx - 0.14 * uy, my + 0.14 * ux, tz0 + 1.03, 0.24, 0.42, 0.16, rot_z=ang_bay + 0.28, mat_idx=5)
    _bm_box(bm, mx + 0.14 * uy, my - 0.14 * ux, tz0 + 1.03, 0.24, 0.40, 0.18, rot_z=ang_bay - 0.25, mat_idx=5)
    ret_sp = bmesh.ops.create_uvsphere(
        bm, u_segments=16, v_segments=12, radius=0.08,
        matrix=Matrix.Translation((mx, my, tz0 + 1.09)),
    )
    _mark_new_faces(bm, set(ret_sp["verts"]), 5, smooth=True)
    ax_m, ay_m = _tbl_pt(-0.38, -1.25)
    _bm_box(bm, ax_m, ay_m, tz0 + 1.01, 0.06, 0.26, 0.09, rot_z=ang_bay, mat_idx=4)

    # 2B. Lakhta Center 2 (703m, ref_li_05 right foreground!): circular terraced podium + 8-strand helical diagrid exoskeleton + horizontal belt rings
    l2x, l2y = _tbl_pt(-0.42, +0.86)
    _bm_cyl(bm, l2x, l2y, tz0 + 0.96, 0.32, 0.28, 0.055, segs=24, mat_idx=4, smooth=True)
    _bm_cyl(bm, l2x, l2y, tz0 + 0.99, 0.24, 0.22, 0.04, segs=24, mat_idx=5, smooth=True)
    _bm_cyl(bm, l2x, l2y, tz0 + 0.96 + 1.04, 0.135, 0.014, 2.08, segs=22, mat_idx=5, smooth=True)
    n_exo = 26
    for strand in range(8):
        ang_base = strand * (2.0 * math.pi / 8.0)
        for sign_h in (-1.0, +1.0):
            pts_h = []
            for st_i in range(n_exo + 1):
                tf = st_i / n_exo
                zz = tz0 + 0.98 + tf * 2.02
                rr = 0.145 * (1.0 - 0.87 * (tf ** 1.05))
                ah = ang_base + sign_h * tf * math.radians(340.0)
                pts_h.append((l2x + rr * math.cos(ah), l2y + rr * math.sin(ah), zz))
            for st_i in range(n_exo):
                _bm_strut(bm, pts_h[st_i], pts_h[st_i + 1], wx=0.0085, wy=0.0085, mat_idx=4)
    # 7 crisp horizontal circular structural belt rings wrapping Lakhta 2 (ref_li_05!)
    for rg_i in range(7):
        tf_r = 0.10 + rg_i * 0.125
        rr_b = 0.148 * (1.0 - 0.87 * (tf_r ** 1.05))
        _bm_cyl(bm, l2x, l2y, tz0 + 0.98 + tf_r * 2.02, rr_b, rr_b, 0.012, segs=22, mat_idx=4, smooth=True)

    # 2C. Lakhta Center 3 (555m, ref_li_05 left!): twin interlocking helical chrome/diagrid ribbons around tapered spire
    l3x, l3y = _tbl_pt(-0.34, +1.68)
    _bm_cyl(bm, l3x, l3y, tz0 + 0.955, 0.24, 0.22, 0.04, segs=20, mat_idx=4, smooth=True)
    _bm_cyl(bm, l3x, l3y, tz0 + 0.96 + 0.84, 0.125, 0.014, 1.68, segs=18, rot_z=0.5, mat_idx=5, smooth=True)
    for strand in range(4):
        ang_b3 = strand * (2.0 * math.pi / 4.0)
        pts_3 = []
        for st_i in range(22):
            tf = st_i / 21.0
            zz = tz0 + 0.98 + tf * 1.64
            rr = 0.132 * (1.0 - 0.86 * tf)
            ah = ang_b3 + tf * math.radians(260.0)
            pts_3.append((l3x + rr * math.cos(ah), l3y + rr * math.sin(ah), zz))
        for st_i in range(21):
            _bm_strut(bm, pts_3[st_i], pts_3[st_i + 1], wx=0.010, wy=0.010, mat_idx=4)

    # Sleek Dark-Anodized Retractable Barrier Stanchions & Taut Webbing Belts (ref_li_05)
    for sr in (-2.62, +2.62):
        for st in (-3.18, 0.0, +3.18):
            px, py = _tbl_pt(sr, st)
            _bm_cyl(bm, px, py, tz0 + 0.04, 0.14, 0.13, 0.036, segs=14, mat_idx=9, smooth=True)
            _bm_cyl(bm, px, py, tz0 + 0.49, 0.030, 0.028, 0.92, segs=10, mat_idx=9, smooth=True)
            _bm_cyl(bm, px, py, tz0 + 0.94, 0.036, 0.036, 0.05, segs=10, mat_idx=4, smooth=True)
    for sr in (-2.62, +2.62):
        px, py = _tbl_pt(sr, 0.0)
        _bm_box(bm, px, py, tz0 + 0.89, 0.012, 6.36, 0.048, rot_z=ang_bay, mat_idx=9)
    for st in (-3.18, +3.18):
        px, py = _tbl_pt(0.0, st)
        _bm_box(bm, px, py, tz0 + 0.89, 5.24, 0.012, 0.048, rot_z=ang_bay, mat_idx=9)

    # 3. CURVED LASER-CUT GEOMETRIC MIRROR-STAINLESS LACE WALL OVER DARK BRONZE + CHAMPAGNE COLUMNS + ВЫХОД (ref_li_05 / ref_li_07)
    # Segmented into crisp flat-faceted vertical architectural glass-jointed panels (`smooth=False`, pure horizontal
    # chord normals so `lakhta_int_lace_chrome` tangent projection `dot(P, cross(N, Z))` renders 100% undistorted!)
    n_lace = 14
    lace_back_pts = [
        Vector((14.24 * math.cos(ang_bay - 0.40 + (i / n_lace) * 0.80),
                14.24 * math.sin(ang_bay - 0.40 + (i / n_lace) * 0.80),
                tz0))
        for i in range(n_lace + 1)
    ]
    lace_scr_pts = [
        Vector((14.42 * math.cos(ang_bay - 0.40 + (i / n_lace) * 0.80),
                14.42 * math.sin(ang_bay - 0.40 + (i / n_lace) * 0.80),
                tz0))
        for i in range(n_lace + 1)
    ]
    # Warm dark-bronze architectural backing wall behind the crystalline lace screen
    _bm_ribbon_wall(bm, lace_back_pts, 0.06, tz0 + 0.02, tz0 + 3.82, mat_wall=9, smooth=False, round_caps=False)
    # Bottom dark recessed skirting + top satin-bronze shadow channel
    _bm_ribbon_wall(bm, lace_scr_pts, 0.055, tz0 + 0.02, tz0 + 0.08, mat_wall=9, smooth=False, round_caps=False)
    _bm_ribbon_wall(bm, lace_scr_pts, 0.065, tz0 + 3.68, tz0 + 3.84, mat_wall=11, smooth=False, round_caps=False)
    for seg_i in range(n_lace):
        a0_s = ang_bay - 0.40 + (seg_i / n_lace) * 0.80
        a1_s = ang_bay - 0.40 + ((seg_i + 1) / n_lace) * 0.80
        am_s = 0.5 * (a0_s + a1_s)
        p0_s = lace_scr_pts[seg_i]
        p1_s = lace_scr_pts[seg_i + 1]
        mid_s = 0.5 * (p0_s + p1_s)
        panel_w = (p1_s - p0_s).length - 0.024
        # Flat architectural vertical panel (pure horizontal normal -> zero stretching on Voronoi mirror lace!)
        _bm_box(bm, mid_s.x, mid_s.y, tz0 + 1.88, 0.024, panel_w, 3.60, rot_z=am_s, mat_idx=3, smooth=False)
        # Sleek brushed-stainless vertical architectural panel joint seam (ref_li_07!)
        _bm_box(bm, p0_s.x, p0_s.y, tz0 + 1.88, 0.042, 0.026, 3.66, rot_z=a0_s, mat_idx=4, smooth=False)
        # Overhead brushed champagne-bronze & metallic curved ceiling soffit with recessed dark spotlight slot (ref_li_07!)
        cx_c, cy_c = 17.6 * math.cos(am_s), 17.6 * math.sin(am_s)
        _bm_box(bm, cx_c, cy_c, tz0 + 3.74, 4.80, 1.25, 0.14, rot_z=am_s, mat_idx=11)
        ch_x, ch_y = 16.5 * math.cos(am_s), 16.5 * math.sin(am_s)
        _bm_box(bm, ch_x, ch_y, tz0 + 3.66, 0.28, 1.25, 0.06, rot_z=am_s, mat_idx=9)
        _bm_cyl(bm, ch_x, ch_y, tz0 + 3.64, 0.055, 0.055, 0.03, segs=8, mat_idx=7, smooth=False)

    # Glowing green architectural «ВЫХОД» exit signs mounted cleanly below ceiling soffit (ref_li_07!)
    for a_ex in (ang_bay - 0.28, ang_bay + 0.16):
        ex_x, ex_y = 14.68 * math.cos(a_ex), 14.68 * math.sin(a_ex)
        _bm_box(bm, ex_x, ex_y, tz0 + 3.36, 0.05, 0.42, 0.17, rot_z=a_ex, mat_idx=4)
        _bm_box(bm, ex_x + 0.03 * math.cos(a_ex), ex_y + 0.03 * math.sin(a_ex), tz0 + 3.36, 0.02, 0.36, 0.13, rot_z=a_ex, mat_idx=15)

    # Tall Chamfered Satin Champagne-Bronze Architectural Columns flanking 3F Hall & Model Plinth (ref_li_05 / ref_li_06)
    for col_a, col_r in ((ang_bay - 0.25, 25.0), (ang_bay + 0.24, 24.8), (ang_bay - 0.39, 18.8)):
        cx_cb, cy_cb = col_r * math.cos(col_a), col_r * math.sin(col_a)
        _bm_box(bm, cx_cb, cy_cb, tz0 + 2.08, 0.84, 0.84, 4.16, rot_z=col_a, mat_idx=11)
        _bm_box(bm, cx_cb, cy_cb, tz0 + 0.06, 0.88, 0.88, 0.08, rot_z=col_a, mat_idx=9)
        for z_seam in (1.35, 2.70):
            _bm_box(bm, cx_cb, cy_cb, tz0 + z_seam, 0.855, 0.855, 0.018, rot_z=col_a, mat_idx=9)

    # Framed Dark-Bezel Illuminated Exhibition Displays flanking Lace Wall (replacing blank pale-blue screens in p2_08!)
    for a_lb in (ang_bay - 0.23, ang_bay - 0.11):
        lx_b, ly_b = 14.64 * math.cos(a_lb), 14.64 * math.sin(a_lb)
        # Deep dark-anodized outer architectural bezel + brushed champagne side trim + rich cobalt-cyan illuminated graphic panel
        _bm_box(bm, lx_b, ly_b, tz0 + 1.88, 0.14, 1.24, 2.86, rot_z=a_lb, mat_idx=9)
        _bm_box(bm, lx_b + 0.055 * math.cos(a_lb), ly_b + 0.055 * math.sin(a_lb), tz0 + 1.88, 0.03, 1.06, 2.28, rot_z=a_lb, mat_idx=2)
        # Crisp dark header & footer architectural graphic bands (zero blank screen box!)
        _bm_box(bm, lx_b + 0.065 * math.cos(a_lb), ly_b + 0.065 * math.sin(a_lb), tz0 + 3.12, 0.03, 1.08, 0.22, rot_z=a_lb, mat_idx=9)
        _bm_box(bm, lx_b + 0.065 * math.cos(a_lb), ly_b + 0.065 * math.sin(a_lb), tz0 + 0.62, 0.03, 1.08, 0.22, rot_z=a_lb, mat_idx=9)
        _bm_box(bm, lx_b + 0.072 * math.cos(a_lb), ly_b + 0.072 * math.sin(a_lb), tz0 + 1.88, 0.018, 1.06, 0.035, rot_z=a_lb, mat_idx=11)

    # Flowing Sculpted White Corian Gallery Bench along curved Lace Corridor on dark mirrored kick-base (ref_li_07!)
    corr_bench_pts = _catmull_rom_3d([
        (16.05 * math.cos(ang_bay - 0.05), 16.05 * math.sin(ang_bay - 0.05), tz0 + 0.025),
        (15.90 * math.cos(ang_bay + 0.06), 15.90 * math.sin(ang_bay + 0.06), tz0 + 0.025),
        (16.10 * math.cos(ang_bay + 0.18), 16.10 * math.sin(ang_bay + 0.18), tz0 + 0.025),
    ], sub_per_seg=8)
    _bm_ribbon_wall(bm, corr_bench_pts, 0.44, tz0 + 0.025, tz0 + 0.34, mat_wall=16, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, corr_bench_pts, 0.56, tz0 + 0.34, tz0 + 0.48, mat_wall=1, smooth=True, round_caps=True)

    # 4. South Petal 4 Outer Perimeter Promenade: Sculpted Flowing White Corian Wave Bench on mirrored kick-base (ref_li_06)
    exc_wave_ctrl = _catmull_rom_3d([
        (25.8 * math.cos(ang_bay - 0.10), 25.8 * math.sin(ang_bay - 0.10), tz0 + 0.025),
        (26.6 * math.cos(ang_bay - 0.03), 26.6 * math.sin(ang_bay - 0.03), tz0 + 0.025),
        (25.9 * math.cos(ang_bay + 0.03), 25.9 * math.sin(ang_bay + 0.03), tz0 + 0.025),
        (26.6 * math.cos(ang_bay + 0.10), 26.6 * math.sin(ang_bay + 0.10), tz0 + 0.025),
    ], sub_per_seg=6)
    _bm_parametric_wave_bench(
        bm, exc_wave_ctrl, n_ribs=46,
        mat_white=1, mat_dark=16,
        height_base=0.44, height_crest=0.90, depth_min=0.92, depth_max=1.34,
    )

    # 5. Curved Satin Champagne-Bronze 4F Mezzanine Overhang Fascia + Smoked-Glass Balustrade (ref_li_06)
    fascia_pts = [
        Vector((17.4 * math.cos(ang_bay - 0.38 + (i / 20.0) * 0.76),
                17.4 * math.sin(ang_bay - 0.38 + (i / 20.0) * 0.76),
                tz0 + 4.20))
        for i in range(21)
    ]
    _bm_ribbon_wall(bm, fascia_pts, 0.92, tz0 + 4.22, tz0 + 5.12, mat_wall=11, mat_led=7, led_height=0.04, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, fascia_pts, 0.036, tz0 + 5.12, tz0 + 6.18, mat_wall=8, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm, fascia_pts, 0.06, tz0 + 6.18, tz0 + 6.24, mat_wall=4, smooth=True, round_caps=False)

    # 6. 3F->4F Curved Mirror-Chrome Escalator Balustrades w/ Smoked Glass & Warm LED Step Nosing (ref_li_08!)
    ang_esc = ang_bay - 0.34
    ex_u, ey_u = math.cos(ang_esc), math.sin(ang_esc)
    ex_t, ey_t = -ey_u, ex_u
    r_esc_0, r_esc_1 = 23.6, 16.4
    z_esc_0, z_esc_1 = tz0 + 0.02, tz0 + 4.20
    # Curved brushed mirror-chrome side truss skirts + smoked-glass balustrades + dark rubber handrail
    for s_off in (-0.66, +0.66):
        p_bot = Vector((r_esc_0 * ex_u + s_off * ex_t, r_esc_0 * ey_u + s_off * ey_t, z_esc_0))
        p_mid0 = Vector(((r_esc_0 - 0.9) * ex_u + s_off * ex_t, (r_esc_0 - 0.9) * ey_u + s_off * ey_t, z_esc_0 + 0.42))
        p_mid1 = Vector(((r_esc_1 + 0.9) * ex_u + s_off * ex_t, (r_esc_1 + 0.9) * ey_u + s_off * ey_t, z_esc_1 - 0.42))
        p_top = Vector((r_esc_1 * ex_u + s_off * ex_t, r_esc_1 * ey_u + s_off * ey_t, z_esc_1))
        e_pts = _catmull_rom_3d([p_bot, p_mid0, p_mid1, p_top], sub_per_seg=5)
        ez_b = [p.z for p in e_pts]
        ez_m = [p.z + 0.68 for p in e_pts]
        ez_g = [p.z + 1.54 for p in e_pts]
        ez_h = [p.z + 1.61 for p in e_pts]
        _bm_ribbon_wall(bm, e_pts, 0.085, ez_b, ez_m, mat_wall=4, smooth=True, round_caps=True)
        _bm_ribbon_wall(bm, e_pts, 0.024, ez_m, ez_g, mat_wall=8, smooth=True, round_caps=False)
        _bm_ribbon_wall(bm, e_pts, 0.048, ez_g, ez_h, mat_wall=9, smooth=True, round_caps=True)
    # 20 escalator steps with warm 3000K recessed LED under-step nosing & yellow safety comb (ref_li_08!)
    for st_i in range(20):
        ft = (st_i + 0.5) / 20.0
        rr_st = r_esc_0 + ft * (r_esc_1 - r_esc_0)
        zz_st = z_esc_0 + ft * (z_esc_1 - z_esc_0)
        _bm_box(bm, rr_st * ex_u, rr_st * ey_u, zz_st + 0.08, 0.36, 1.18, 0.16, rot_z=ang_esc, mat_idx=9)
        _bm_box(bm, (rr_st + 0.175) * ex_u, (rr_st + 0.175) * ey_u, zz_st + 0.015, 0.028, 1.14, 0.028, rot_z=ang_esc, mat_idx=7)
        if st_i == 0:
            _bm_box(bm, (rr_st + 0.15) * ex_u, (rr_st + 0.15) * ey_u, zz_st + 0.165, 0.055, 1.14, 0.014, rot_z=ang_esc, mat_idx=6)
    _bm_box(bm, (r_esc_0 + 0.45) * ex_u, (r_esc_0 + 0.45) * ey_u, z_esc_0 + 0.015, 0.65, 1.38, 0.024, rot_z=ang_esc, mat_idx=6)
    _bm_box(bm, (r_esc_1 - 0.45) * ex_u, (r_esc_1 - 0.45) * ey_u, z_esc_1 + 0.015, 0.65, 1.38, 0.024, rot_z=ang_esc, mat_idx=6)

    # 7. Panoramic Glass-Truss Excursion Elevator Bay flanking NE Lace Wall
    ang_lift = ang_bay + 0.35
    lx_u, ly_u = math.cos(ang_lift), math.sin(ang_lift)
    lx_t, ly_t = -ly_u, lx_u
    r_lc = 14.80
    lcx, lcy = r_lc * lx_u, r_lc * ly_u
    for dr, dt in ((-0.92, -0.95), (-0.92, +0.95), (+0.92, -0.95), (+0.92, +0.95)):
        px_l = lcx + dr * lx_u + dt * lx_t
        py_l = lcy + dr * ly_u + dt * ly_t
        _bm_box(bm, px_l, py_l, tz0 + 4.20, 0.28, 0.055, 8.40, rot_z=ang_lift, mat_idx=12)
        _bm_box(bm, px_l, py_l, tz0 + 0.12, 0.32, 0.10, 0.24, rot_z=ang_lift, mat_idx=4)
        _bm_box(bm, px_l, py_l, tz0 + 4.20, 0.10, 0.10, 8.20, rot_z=ang_lift, mat_idx=4)
    for dt_rail in (-0.86, +0.86):
        _bm_box(bm, lcx + dt_rail * lx_t, lcy + dt_rail * ly_t, tz0 + 4.20, 0.09, 0.09, 8.30, rot_z=ang_lift, mat_idx=4)
    for z_tr_l in (tz0 + 2.8, tz0 + 5.6, tz0 + 8.3):
        _bm_box(bm, lcx, lcy, z_tr_l, 1.88, 1.94, 0.08, rot_z=ang_lift, mat_idx=4)
    _bm_box(bm, lcx, lcy, tz0 + 0.88, 1.56, 1.62, 0.12, rot_z=ang_lift, mat_idx=4)
    _bm_box(bm, lcx, lcy, tz0 + 2.18, 1.54, 1.60, 2.48, rot_z=ang_lift, mat_idx=8)
    _bm_box(bm, lcx, lcy, tz0 + 3.44, 1.56, 1.62, 0.10, rot_z=ang_lift, mat_idx=7)
    px_pt = lcx + 1.35 * lx_u - 1.25 * lx_t
    py_pt = lcy + 1.35 * ly_u - 1.25 * ly_t
    _bm_box(bm, px_pt, py_pt, tz0 + 0.62, 0.08, 0.18, 1.24, rot_z=ang_lift, mat_idx=4)
    _bm_box(bm, px_pt + 0.05 * lx_u, py_pt + 0.05 * ly_u, tz0 + 1.20, 0.04, 0.24, 0.34, rot_y=0.35, rot_z=ang_lift, mat_idx=13)

    face_smooth = [
        False, True, False, False, True, True, False, False, True, False,
        False, False, False, False, False, False, True,
    ]
    obj = _new_obj_from_bmesh("Lakhta_Visitor_Excursion_3F_4F", bm, m_list, col, face_smooth=face_smooth)
    obj["zone"] = "EXCURSION_3F_4F"

    # Balanced warm 3800K recessed architectural spotlights over 3F model plinth & lace corridor (visible_camera=False)
    _add_interior_light(col, "Lakhta_IntLight_3F_ModelSpot", (tcx, tcy, tz0 + 3.45), energy=520.0, color=(1.0, 0.95, 0.88), size=3.4, size_y=4.4, spread_deg=95.0)
    _add_interior_light(col, "Lakhta_IntLight_3F_LaceWash", (16.4 * ux, 16.4 * uy, tz0 + 3.40), energy=420.0, color=(1.0, 0.94, 0.86), size=4.5, size_y=1.8, spread_deg=110.0)
    return obj


# ==============================================================================
# 3. MFB CENTRAL VAULTED ATRIUM & PLANETARIUM AUDITORIUM (Photos 2 & 4!)
# ==============================================================================

def build_mfb_atrium_and_planetarium_interior(parent_col, mats):
    """
    Constructs flagship photoreal MFB Central Atrium & Ø19m Planetarium Auditorium:
    - Pale honed terrazzo Atrium floor with swept dark expansion inlays & NE revolving airlocks
    - 5-tier curved glazed mezzanine galleries with vertical stainless posts & steel cap rails
    - 3D folded perforated-silver origami overhang wing with shadow reveals & pinpoint downlights
    - Silver metallic mosaic feature wall, cantilevered reception prow & faceted origami bench
    - Two criss-crossing gull-wing white ribbon skybridges with warm 3000K recessed LED soffits
    - Planetarium structural mounting collar & SE glazed portal bridge (zero skybridge collision)
    - Sculpted polygonal white planter islands with low shrubs & airy branching Ficus trees
    - Inside Ø19m Planetarium (-89.2, +10.8, +21): continuous curved risers, LED aisle steps,
      floral carpet inlay, backlit oak dado with curved steel rails, 58 seats & Zeiss Starball
    """
    col = _get_or_create_col("Lakhta_MFB_Atrium_Planetarium_Interior", parent_col)
    mat_carpet = _mat(mats, "planetarium_carpet", "visitor_dark_marble")
    mat_seat = _mat(mats, "lakhta_int_planetarium_seat", "planetarium_seat", "mullion")
    mat_wood = _mat(mats, "visitor_wood_slat", "visitor_oak_treads")
    mat_steel = _mat(mats, "brushed_stainless", "elevator_stainless", "steel_columns")
    mat_light = _mat(mats, "interior_lighting", "skybridge_warm_led")
    mat_white = _mat(mats, "lakhta_int_corian_white", "visitor_white_sculpt", "podium")
    mat_terrazzo = _mat(mats, "lakhta_int_ivory_marble", "visitor_light_terrazzo", "lobby_floor", "concrete_slab")
    mat_glass = _mat(mats, "interior_glass", "atrium_clear_glass", "glass")
    mat_silver = _mat(mats, "visitor_silver_origami", "elevator_stainless")
    mat_mullion = _mat(mats, "mullion", "crane_dark")
    mat_bark = _mat(mats, "visitor_tree_bark", "visitor_wood_slat")
    mat_leaf = _mat(mats, "visitor_foliage_canopy", "lakhta_int_phytowall_leaf", "promenade_lawn")
    mat_sky_led = _mat(mats, "skybridge_warm_led", "interior_lighting")
    mat_ex_blue = _mat(mats, "exhibition_cobalt_blue", "acs_blue")
    mat_moss = _mat(mats, "visitor_moss_emerald", "visitor_foliage_canopy")
    mat_live_wall = _mat(mats, "lakhta_int_phytowall_leaf", "phytowall_living_green", "visitor_living_wall", "visitor_foliage_canopy")
    mat_brass = _mat(mats, "brass_stanchion", "brushed_stainless")
    mat_navy_rope = _mat(mats, "stanchion_navy_rope", "mullion")
    mat_fin = _mat(mats, "structural_glass_fin", "interior_glass", "glass")
    mat_dome_scr = _mat(mats, "lakhta_int_planetarium_cosmos", "planetarium_dome_screen", "visitor_white_sculpt")
    mat_grating = _mat(mats, "catwalk_grating_steel", "brushed_stainless")
    mat_hall_panel = _mat(mats, "hall_acoustic_panel", "visitor_wood_slat")
    mat_hall_velvet = _mat(mats, "hall_velvet_seat", "planetarium_seat")
    mat_hall_oak = _mat(mats, "hall_stage_podium", "visitor_oak_treads")
    mat_hall_rig = _mat(mats, "hall_rigging_steel", "mullion")
    mat_tunnel_conc = _mat(mats, "tunnel_concrete", "concrete_slab")
    mat_watermist = _mat(mats, "watermist_pipe_red", "crane_dark")
    mat_yellow_st = _mat(mats, "crane_yellow", "visitor_tactile_yellow")
    mat_port = _mat(mats, "schindler_port_panel", "interior_lighting")
    mat_tbl_led = _mat(mats, "lakhta_int_model_map_glow", "visitor_table_led", "interior_lighting")
    mat_tactile = _mat(mats, "visitor_tactile_yellow", "crane_yellow")
    mat_exit = _mat(mats, "exit_sign_green", "interior_lighting")
    mat_champagne_tri = _mat(mats, "lakhta_int_obs_core_tri", "perforated_champagne_triangle", "visitor_silver_origami", "elevator_stainless")
    mat_olive = _mat(mats, "lakhta_int_olive_foliage", "visitor_foliage_canopy")
    mat_smoked = _mat(mats, "lakhta_int_smoked_glass", "interior_glass", "glass")
    mat_pebble = _mat(mats, "visitor_wc_tile", "visitor_light_terrazzo", "concrete_slab")

    m_list = [
        mat_carpet,    # 0 dark auditorium carpet & soil beds
        mat_seat,      # 1 deep royal-navy velvet reclining planetarium seating
        mat_wood,      # 2 acoustic wood walls
        mat_steel,     # 3 projector chrome / handrails / mullions / posts
        mat_light,     # 4 restrained cove & projector optics
        mat_white,     # 5 glossy white Corian skybridges, reception & wave benches
        mat_terrazzo,  # 6 atrium polished light terrazzo/ivory floor
        mat_glass,     # 7 atrium mezzanine & skybridge balustrades
        mat_silver,    # 8 perforated silver origami overhang & mosaic wall
        mat_mullion,   # 9 dark steel spandrels & window mullions
        mat_bark,      # 10 indoor tree trunks/branches
        mat_leaf,      # 11 indoor Ficus Amstel King canopies
        mat_sky_led,   # 12 warm 3000K continuous skybridge LED edge strips
        mat_ex_blue,   # 13 tilted cobalt-blue exhibition pylons
        mat_moss,      # 14 teardrop planter emerald moss mounds
        mat_live_wall, # 15 variegated vertical green wall botanical clusters
        mat_brass,     # 16 champagne brass stanchion posts
        mat_navy_rope, # 17 navy velvet stanchion barrier ropes
        mat_fin,       # 18 multi-ply laminated structural glass fin columns
        mat_dome_scr,  # 19 Sprint 34 16m Cosmic Starfield & Milky Way projection dome
        mat_grating,   # 20 galvanized steel bar-grate catwalk decking
        mat_hall_panel,# 21 smoked-walnut acoustic fluted hall panels
        mat_hall_velvet,# 22 deep burgundy Transformer Hall velvet seats
        mat_hall_oak,  # 23 smoked-oak stage & Spiralift platform planks
        mat_hall_rig,  # 24 matte-black flytower rigging & Ohira Tech Megastar-IIA housing
        mat_tunnel_conc,# 25 power-troweled subterranean tunnel concrete
        mat_watermist, # 26 red high-pressure watermist fire piping
        mat_yellow_st, # 27 safety-yellow tunnel H-post colonnade
        mat_port,      # 28 cool blue-white 4500K planetarium step-nosing LEDs & console glow
        mat_tbl_led,   # 29 backlit media backdrop & graphic accent
        mat_tactile,   # 30 yellow tunnel lane & tactile safety markings
        mat_exit,      # 31 illuminated green tunnel/hall exit signs
        mat_champagne_tri, # 32 triangular champagne/mirror acoustic cladding
        mat_olive,     # 33 silvery-olive Mediterranean Olive foliage
        mat_smoked,    # 34 architectural smoked glass
        mat_pebble,    # 35 warm pebble gravel island (MFZ Atrium ref_li_04)
    ]

    bm = bmesh.new()

    # Canyon local basis: origin A0=(-98.0, +17.0), U=(0.749, 0.663) SW->NE, N=(-0.663, 0.749) SE->NW
    ax0, ay0 = -98.0, 17.0
    u_dx, u_dy = 52.0, 46.0
    u_len = math.hypot(u_dx, u_dy)
    ux_a, uy_a = u_dx / u_len, u_dy / u_len
    nx_a, ny_a = -uy_a, ux_a
    ang_atr = math.atan2(uy_a, ux_a)

    def _atr(s, u, z):
        """Maps (s longitudinal -34..+34, u transverse -22..+22, z) -> world XYZ."""
        return Vector((ax0 + s * ux_a + u * nx_a, ay0 + s * uy_a + u * ny_a, z))

    # --- 1. POLISHED PALE TERRAZZO ATRIUM FLOOR, SWEEPING GRAPHITE INLAYS & NE REVOLVING DOORS ---
    _bm_box(bm, ax0, ay0, 0.05, 68.0, 45.0, 0.10, rot_z=ang_atr, mat_idx=6)
    for u_off, w_band, phase in ((-5.8, 0.92, -1.0), (-0.6, 0.76, +1.0), (+5.4, 0.85, +0.4)):
        inlay_pts = _catmull_rom_3d([
            _atr(-28.0, u_off - 2.2 * phase, 0.105),
            _atr(-12.0, u_off + 2.4 * phase, 0.105),
            _atr(+6.0, u_off - 1.8 * phase, 0.105),
            _atr(+26.0, u_off + 2.6 * phase, 0.105),
        ], sub_per_seg=10)
        _bm_ribbon_wall(bm, inlay_pts, w_band * 0.5, 0.101, 0.108, mat_wall=9, smooth=True, round_caps=False)

    # Far NE glass curtain wall revolving entrance airlocks & dark steel portal canopy surround
    for u_door in (-3.2, +3.2):
        pd = _atr(+27.2, u_door, 0.10)
        _bm_revolving_door(bm, pd.x, pd.y, 0.10, radius=1.65, height=3.35, rot_z=ang_atr,
                           mat_glass=7, mat_steel=3, mat_dark=9, mat_led=12)
        _bm_box(bm, pd.x, pd.y, 3.55, 1.85, 4.10, 0.28, rot_z=ang_atr, mat_idx=9)
    pc_vest = _atr(+27.2, 0.0, 0.10)
    _bm_box(bm, pc_vest.x, pc_vest.y, 3.55, 1.75, 11.4, 0.26, rot_z=ang_atr, mat_idx=9)
    for u_vp in (-5.6, -0.4, +0.4, +5.6):
        vp = _atr(+27.2, u_vp, 0.10)
        _bm_box(bm, vp.x, vp.y, 1.80, 0.28, 0.18, 3.50, rot_z=ang_atr, mat_idx=9)

    # --- 2. 5-TIER CURVED GLAZED MEZZANINE GALLERIES ON BOTH NW (+u) & SE (-u) FLANKS ---
    for side_u in (-1.0, +1.0):
        for z_tier in (5.2, 10.4, 15.6, 20.8, 26.0):
            pts_tier = _catmull_rom_3d([
                _atr(-30.0, side_u * 21.6, z_tier),
                _atr(-12.0, side_u * (19.6 + 0.8 * math.sin(z_tier * 0.2)), z_tier),
                _atr(+8.0, side_u * (19.4 - 0.6 * math.sin(z_tier * 0.18)), z_tier),
                _atr(+28.0, side_u * 21.8, z_tier),
            ], sub_per_seg=6)
            _bm_ribbon_wall(bm, pts_tier, 0.34, z_tier - 0.42, z_tier + 0.10, mat_wall=9, mat_led=12, led_height=0.05, smooth=True, round_caps=False)
            _bm_ribbon_wall(bm, pts_tier, 0.032, z_tier + 0.10, z_tier + 1.16, mat_wall=7, smooth=True, round_caps=False)
            # Brushed stainless top cap rail & vertical stanchion posts
            _bm_ribbon_wall(bm, pts_tier, 0.055, z_tier + 1.16, z_tier + 1.22, mat_wall=3, smooth=True, round_caps=False)
            for p_post in pts_tier[::2]:
                _bm_box(bm, p_post.x, p_post.y, z_tier + 0.63, 0.04, 0.04, 1.06, rot_z=ang_atr, mat_idx=3)
            # Dark behind-balcony office curtain glazing & vertical mullions
            pts_wall = [Vector((p.x + nx_a * side_u * 1.4, p.y + ny_a * side_u * 1.4, p.z)) for p in pts_tier]
            _bm_ribbon_wall(bm, pts_wall, 0.06, z_tier - 0.4, z_tier + 4.8, mat_wall=7, smooth=True, round_caps=False)
            for p_w in pts_wall[::3]:
                _bm_box(bm, p_w.x, p_w.y, z_tier + 2.2, 0.22, 0.18, 5.1, rot_z=ang_atr, mat_idx=9)

    # --- 3. 3D FINE TRIANGULAR CHAMPAGNE-ANODIZED PERFORATED ORIGAMI CANOPY ON NW WING (Z >= 4.85m) ---
    n_orig_s, n_orig_u = 36, 12
    orig_grid = []
    for si in range(n_orig_s + 1):
        ss = -24.0 + (si / n_orig_s) * 44.0
        row = []
        for ui in range(n_orig_u + 1):
            tu = ui / n_orig_u
            uu = +12.6 + tu * 9.1
            # Fine faceted triangular champagne acoustic cladding with subtle origami undulation
            fold = 0.22 * math.sin(si * 0.65 + ui * 0.55) + 0.055 * (((si + ui) % 2) * 2 - 1) * (0.15 < tu < 0.92)
            zz = 4.85 + tu * 13.4 + fold
            row.append(bm.verts.new(_atr(ss, uu, zz)))
        orig_grid.append(row)
    for si in range(n_orig_s):
        for ui in range(n_orig_u):
            v0, v1 = orig_grid[si][ui], orig_grid[si + 1][ui]
            v2, v3 = orig_grid[si + 1][ui + 1], orig_grid[si][ui + 1]
            if (si + ui) % 2 == 0:
                f1 = bm.faces.new((v0, v1, v2)); f1.material_index = 32; f1.smooth = False
                f2 = bm.faces.new((v0, v2, v3)); f2.material_index = 32; f2.smooth = False
            else:
                f1 = bm.faces.new((v0, v1, v3)); f1.material_index = 32; f1.smooth = False
                f2 = bm.faces.new((v1, v2, v3)); f2.material_index = 32; f2.smooth = False
            if si % 4 == 0 and ui in (2, 5, 8):
                pm = _atr(-24.0 + (si + 0.5) * (44.0 / n_orig_s), +12.6 + (ui + 0.4) * (9.1 / n_orig_u), 4.78 + (ui + 0.4) * (13.4 / n_orig_u))
                _bm_cyl(bm, pm.x, pm.y, pm.z - 0.04, 0.11, 0.11, 0.04, segs=10, mat_idx=12, smooth=False)

    # Glass balustrade on NE end mezzanine approach only (leaving Living Green Wall s=-22..+4 concourse completely unobstructed)
    orig_edge = [_atr(s_e, +11.6, 0.12) for s_e in (+6.5, +12.0, +18.0)]
    _bm_ribbon_wall(bm, orig_edge, 0.16, 0.10, 0.42, mat_wall=5, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, orig_edge, 0.03, 0.42, 1.48, mat_wall=7, smooth=True, round_caps=False)
    _bm_ribbon_wall(bm, orig_edge, 0.055, 1.48, 1.54, mat_wall=3, smooth=True, round_caps=False)

    # --- 4. TRIANGULAR CHAMPAGNE ACOUSTIC WALL, LIVING GREEN WALL + OLIVE TREE, STANCHIONS, RECEPTION & BLUE PYLON EXHIBITION ---
    mosaic_pts = [_atr(-22.0, +15.2, 0.1), _atr(+4.5, +15.5, 0.1)]
    _bm_ribbon_wall(bm, mosaic_pts, 0.28, 0.1, 11.2, mat_wall=32, smooth=False, round_caps=False)
    for mw_i in range(9):
        pmw = _atr(-19.5 + mw_i * 2.8, +14.95, 10.6)
        _bm_box(bm, pmw.x, pmw.y, pmw.z, 0.28, 0.16, 0.06, rot_z=ang_atr, mat_idx=12)

    # Lush multi-species Living Green Wall (Фитостена) along NW Acoustic Wall + Silver-Faceted Parapet & Ancient Olive Tree Crown
    gw_pts = _catmull_rom_3d([
        _atr(-13.5, +14.6, 0.10),
        _atr(-8.0, +14.1, 0.10),
        _atr(-2.0, +14.0, 0.10),
        _atr(+4.0, +14.5, 0.10),
    ], sub_per_seg=8)
    _bm_living_green_wall(
        bm, gw_pts, z_bot=0.12, z_max=4.55,
        mat_wall_foliage=15, mat_dark_leaf=11, mat_flower_accent=15, mat_soil=0,
        front_sign=1.0, mat_parapet_tri=32, mat_glass_rail=7, mat_steel=3,
    )
    p_olive = _atr(-5.5, +14.6, 4.55)
    _bm_gnarled_olive_tree(bm, p_olive.x, p_olive.y, p_olive.z, height=4.4, bark_idx=10, olive_leaf_idx=33, seed=7.3, canopy_spread=0.96)

    # Brass Stanchions with stepped dome bases, finials & smooth catenary Navy Velvet Ropes
    stanchion_pts = _catmull_rom_3d([
        _atr(-13.0, +12.5, 0.10),
        _atr(-7.5, +12.0, 0.10),
        _atr(-1.5, +12.0, 0.10),
        _atr(+3.8, +12.5, 0.10),
    ], sub_per_seg=3)
    for st_i, pst in enumerate(stanchion_pts):
        _bm_cyl(bm, pst.x, pst.y, 0.115, 0.16, 0.13, 0.03, segs=14, mat_idx=16, smooth=True)
        _bm_cyl(bm, pst.x, pst.y, 0.145, 0.08, 0.04, 0.03, segs=14, mat_idx=16, smooth=True)
        _bm_cyl(bm, pst.x, pst.y, 0.57, 0.026, 0.026, 0.86, segs=10, mat_idx=16, smooth=True)
        _bm_cyl(bm, pst.x, pst.y, 1.02, 0.038, 0.026, 0.045, segs=12, mat_idx=16, smooth=True)
        if st_i + 1 < len(stanchion_pts):
            pnext = stanchion_pts[st_i + 1]
            n_rope_seg = 8
            for r_k in range(n_rope_seg):
                t0 = r_k / n_rope_seg
                t1 = (r_k + 1) / n_rope_seg
                q0 = pst.lerp(pnext, t0)
                q1 = pst.lerp(pnext, t1)
                z0_r = 0.96 - 0.13 * math.sin(math.pi * t0)
                z1_r = 0.96 - 0.13 * math.sin(math.pi * t1)
                _bm_strut(bm, Vector((q0.x, q0.y, z0_r)), Vector((q1.x, q1.y, z1_r)), wx=0.024, wy=0.024, mat_idx=17, smooth=True)

    # Low curved sculptural white bench in front of living green wall (with recessed dark shadow plinth)
    gw_bench_pts = _catmull_rom_3d([
        _atr(-10.2, +9.9, 0.10),
        _atr(-7.2, +9.4, 0.10),
        _atr(-4.2, +9.8, 0.10),
    ], sub_per_seg=8)
    _bm_ribbon_wall(bm, gw_bench_pts, 0.54, 0.10, 0.16, mat_wall=9, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, gw_bench_pts, 0.72, 0.16, 0.52, mat_wall=5, mat_led=12, led_height=0.03, smooth=True, round_caps=True)

    # Cantilevered Reception Prow shifted neatly SW beside mosaic start
    rec_pts = _catmull_rom_3d([
        _atr(-21.2, +11.6, 0.10),
        _atr(-18.2, +10.2, 0.10),
        _atr(-15.0, +10.5, 0.10),
        _atr(-12.8, +12.2, 0.10),
    ], sub_per_seg=6)
    _bm_ribbon_wall(bm, rec_pts, 0.65, 0.10, 1.08, mat_wall=5, mat_led=12, led_height=0.05, smooth=True, round_caps=True)
    for r_idx in (6, 13):
        rp = rec_pts[r_idx]
        _bm_box(bm, rp.x, rp.y, 1.24, 0.52, 0.04, 0.32, rot_z=ang_atr + 0.3, mat_idx=9)
        _bm_box(bm, rp.x, rp.y, 1.24, 0.46, 0.02, 0.26, rot_z=ang_atr + 0.3, mat_idx=28)

    # Sculptural angular white foreground bench/island + exhibition easel stand (clear of center sightline)
    bench_pts = _catmull_rom_3d([
        _atr(-22.5, -2.8, 0.10),
        _atr(-18.5, -1.6, 0.10),
        _atr(-14.5, -3.6, 0.10),
    ], sub_per_seg=8)
    _bm_ribbon_wall(bm, bench_pts, 0.64, 0.10, 0.58, mat_wall=5, mat_led=12, led_height=0.05, smooth=True, round_caps=True)
    pe = _atr(-19.5, -4.6, 0.10)
    _bm_box(bm, pe.x, pe.y, 0.92, 0.04, 0.95, 1.45, rot_y=-0.22, rot_z=ang_atr - 0.35, mat_idx=9)
    _bm_box(bm, pe.x, pe.y, 0.92, 0.02, 0.88, 1.36, rot_y=-0.22, rot_z=ang_atr - 0.35, mat_idx=5)

    # Exhibition Zone (SE Midground s=-1..+16, u=-9..-14): White Glass Vitrine Tables, Tilted Cobalt-Blue Pylon Blades & Media Kiosk
    ex_arc = _catmull_rom_3d([
        _atr(-1.5, -9.6, 0.10),
        _atr(+4.0, -11.2, 0.10),
        _atr(+10.0, -12.6, 0.10),
        _atr(+16.2, -13.4, 0.10),
    ], sub_per_seg=6)
    # Continuous curved white display table apron & clear glass vitrine hood
    _bm_ribbon_wall(bm, ex_arc, 0.92, 0.74, 0.88, mat_wall=5, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, ex_arc, 0.76, 0.88, 1.06, mat_wall=7, smooth=True, round_caps=False)
    for leg_i, pt_ex in enumerate(ex_arc[::2]):
        _bm_box(bm, pt_ex.x, pt_ex.y, 0.42, 0.08, 0.78, 0.64, rot_z=ang_atr - 0.18, mat_idx=5)
    # 20 Tilted Royal-Blue Pylon Blades with brushed stainless mounting shoes & bolted base flanges (Photo f4ed245e)
    n_pylons = 20
    for py_i in range(n_pylons):
        fp = py_i / max(1, n_pylons - 1)
        idx_f = fp * (len(ex_arc) - 1)
        i0 = min(len(ex_arc) - 2, int(idx_f))
        t_seg = idx_f - i0
        pp = ex_arc[i0].lerp(ex_arc[i0 + 1], t_seg)
        tang = (ex_arc[i0 + 1] - ex_arc[i0]).normalized()
        rot_tang = math.atan2(tang.y, tang.x)
        # Skip kiosk doorway gap in center
        if 7 <= py_i <= 10:
            continue
        _bm_box(bm, pp.x, pp.y, 0.89, 0.20, 0.20, 0.03, rot_z=rot_tang, mat_idx=3)
        _bm_cyl(bm, pp.x, pp.y, 1.01, 0.055, 0.055, 0.22, segs=12, mat_idx=3, smooth=True)
        _bm_box(bm, pp.x, pp.y, 1.98, 0.085, 0.34, 2.02, rot_x=0.0, rot_y=0.22, rot_z=rot_tang + math.pi * 0.5, mat_idx=13)
        _bm_cyl(bm, pp.x, pp.y, 1.38, 0.018, 0.018, 0.11, segs=8, rot_x=math.pi * 0.5, rot_z=rot_tang + math.pi * 0.5, mat_idx=3, smooth=True)
    # Central White Media Kiosk Wall with framed softly-lit display & matte info plaques + Glass Vitrine Table
    pk = _atr(+6.5, -10.4, 0.10)
    _bm_box(bm, pk.x, pk.y, 1.30, 0.24, 2.65, 2.40, rot_z=ang_atr - 0.22, mat_idx=5)
    _bm_box(bm, pk.x - 0.13 * math.sin(ang_atr - 0.22), pk.y + 0.13 * math.cos(ang_atr - 0.22), 1.48, 0.05, 1.25, 0.78, rot_z=ang_atr - 0.22, mat_idx=9)
    _bm_box(bm, pk.x - 0.14 * math.sin(ang_atr - 0.22), pk.y + 0.14 * math.cos(ang_atr - 0.22), 1.48, 0.02, 1.16, 0.68, rot_z=ang_atr - 0.22, mat_idx=28)
    pvt = _atr(+6.0, -8.5, 0.10)
    _bm_box(bm, pvt.x, pvt.y, 0.82, 0.82, 2.15, 0.09, rot_z=ang_atr - 0.22, mat_idx=5)
    _bm_box(bm, pvt.x, pvt.y, 0.94, 0.74, 2.04, 0.16, rot_z=ang_atr - 0.22, mat_idx=7)
    _bm_box(bm, pvt.x, pvt.y, 0.90, 0.42, 0.90, 0.06, rot_z=ang_atr - 0.22, mat_idx=5)
    for leg_off in (-0.88, 0.0, +0.88):
        _bm_box(bm, pvt.x - leg_off * math.sin(ang_atr - 0.22), pvt.y + leg_off * math.cos(ang_atr - 0.22),
                0.44, 0.66, 0.08, 0.68, rot_z=ang_atr - 0.22, mat_idx=5)

    # --- 5. TWO CRISS-CROSSING GULL-WING WHITE RIBBON SKYBRIDGES WITH WARM LED SOFFITS ---
    sky1_ctrl = [
        _atr(-18.5, +18.2, 14.2),
        _atr(-13.5, +7.5, 15.2),
        _atr(-10.2, -2.5, 16.0),
        _atr(-9.2, -10.5, 16.6),
        _atr(-10.8, -18.8, 17.0),
    ]
    sky1_pts = _catmull_rom_3d(sky1_ctrl, sub_per_seg=8)
    sky1_widths = [1.85 - 0.35 * math.sin(math.pi * (i / max(1, len(sky1_pts) - 1))) for i in range(len(sky1_pts))]
    _bm_sculpted_skybridge(bm, sky1_pts, sky1_widths, mat_white=5, mat_glass=7, mat_steel=3, mat_led=12, rail_h=1.12)

    sky2_ctrl = [
        _atr(-15.5, -18.5, 19.6),
        _atr(-9.0, -3.5, 20.6),
        _atr(-4.5, +5.5, 21.4),
        _atr(+2.5, +12.5, 22.0),
        _atr(+11.0, +18.5, 22.6),
    ]
    sky2_pts = _catmull_rom_3d(sky2_ctrl, sub_per_seg=8)
    sky2_widths = [1.75 - 0.30 * math.sin(math.pi * (i / max(1, len(sky2_pts) - 1))) for i in range(len(sky2_pts))]
    _bm_sculpted_skybridge(bm, sky2_pts, sky2_widths, mat_white=5, mat_glass=7, mat_steel=3, mat_led=12, rail_h=1.12)

    # Vertical stainless tension hanger rods anchoring gull-wing skybridges to ETFE roof arches (Photo bd5c04dd)
    for sb_pts in (sky1_pts, sky2_pts):
        for p_rod in sb_pts[6:-5:7]:
            rod_len = max(2.0, 34.0 - (p_rod.z + 0.1))
            _bm_cyl(bm, p_rod.x, p_rod.y, p_rod.z + 0.1 + rod_len * 0.5, 0.024, 0.024, rod_len, segs=6, mat_idx=3, smooth=False)

    # Full-height 850mm Multi-Ply Structural Glass Fin Curtain End Walls & Wind Girders (Photo mfz_structural_glass_fins)
    for s_fin in (-29.5, +29.0):
        for u_fin in range(-15, 16, 3):
            pf = _atr(s_fin, float(u_fin), 0.10)
            _bm_box(bm, pf.x, pf.y, 16.10, 0.85, 0.055, 31.8, rot_z=ang_atr, mat_idx=18)
            for z_sh in (0.28, 16.0, 31.8):
                _bm_box(bm, pf.x, pf.y, z_sh, 0.92, 0.11, 0.24, rot_z=ang_atr, mat_idx=3)
        for z_wg in (8.0, 16.0, 24.0):
            pw0, pw1 = _atr(s_fin, -15.5, z_wg), _atr(s_fin, +15.5, z_wg)
            _bm_strut(bm, pw0, pw1, wx=0.06, wy=0.06, mat_idx=3)

    # Planetarium Dual Symmetric Glazed Entry Portal Bridges (habr_447764_planetarium_floor_plan_cad)
    for s_port in (-2.7, +7.7):
        portal_pts = _catmull_rom_3d([
            _atr(s_port, -14.2, 17.4),
            _atr(s_port, -17.2, 17.4),
            _atr(s_port, -20.2, 17.4),
        ], sub_per_seg=4)
        _bm_sculpted_skybridge(bm, portal_pts, 1.48, mat_white=5, mat_glass=7, mat_steel=3, mat_led=12, rail_h=1.10)

    # Twin Circular Podium Service / Stair / WC Drum Enclosures East of Planetarium (habr_447764 CAD axes 2.27-2.30)
    for cs_d, cu_d, rad_d in ((+11.8, -18.4, 2.05), (+16.8, -18.8, 3.05)):
        pcd = _atr(cs_d, cu_d, 15.6)
        _bm_cyl(bm, pcd.x, pcd.y, 18.2, rad_d, rad_d, 5.10, segs=24, mat_idx=5, smooth=True)
        _bm_cyl(bm, pcd.x, pcd.y, 15.65, rad_d + 0.08, rad_d + 0.08, 0.12, segs=24, mat_idx=9, smooth=True)
        _bm_cyl(bm, pcd.x, pcd.y, 20.75, rad_d + 0.08, rad_d + 0.08, 0.12, segs=24, mat_idx=12, smooth=True)

    # --- 6. SCULPTED ORGANIC WHITE WAVE BENCH-PLANTER ISLANDS, PEBBLE COURT & LUSH INDOOR FICUS TREES (ref_li_04) ---
    # Multi-piece sculpted white Corian wave bench-planter ring framing a pebble court under the 19m Planetarium sphere
    # Strictly at Z=0.10..0.64m (100% clear of CAM_03 canyon flythrough Z=4.2..7.0m!)
    peb_c = _atr(-2.5, +0.2, 0.115)
    _bm_cyl(bm, peb_c.x, peb_c.y, 0.112, 3.8, 3.8, 0.025, segs=32, mat_idx=35, smooth=True)
    for arc_idx, (a0_w, a1_w, rad_w) in enumerate(((-20.0, 82.0, 4.7), (102.0, 212.0, 5.1), (235.0, 330.0, 4.8))):
        w_arc_pts = [
            _atr(-2.5 + rad_w * math.cos(math.radians(a0_w + (k / 10.0) * (a1_w - a0_w))),
                 +0.2 + rad_w * 0.78 * math.sin(math.radians(a0_w + (k / 10.0) * (a1_w - a0_w))),
                 0.10)
            for k in range(11)
        ]
        hw_w = [0.22 + 0.34 * math.sin(math.pi * (k / 10.0)) for k in range(11)]
        _bm_ribbon_wall(bm, w_arc_pts, [w * 0.78 for w in hw_w], 0.10, 0.16, mat_wall=9, smooth=True, round_caps=True)
        _bm_ribbon_wall(bm, w_arc_pts, hw_w, 0.16, 0.56, mat_wall=5, smooth=True, round_caps=True)
        # Lush low botanical foliage nestled along each white wave bench-planter pocket (ref_li_04 foreground!)
        for k_f in range(2, 9):
            pf_w = w_arc_pts[k_f]
            for bl_i in range(4):
                xf_w = (
                    Matrix.Translation((pf_w.x, pf_w.y, 0.56))
                    @ Matrix.Rotation(arc_idx * 1.4 + k_f * 0.9 + bl_i * 1.55, 4, 'Z')
                    @ Matrix.Rotation(-0.45 - 0.15 * (bl_i % 2), 4, 'Y')
                )
                _bm_leaf_blade(bm, xf_w, 0.30, 0.12, droop=0.12, mat_idx=15 if (bl_i % 2 == 0) else 11)

    planters = [
        (-16.2, +5.8, 5.2, 3.4, 0.15, 7.2, 0.4),   # Left-mid foreground teardrop curb
        (-6.2, -5.8, 5.8, 3.6, -0.18, 6.8, 1.9),   # Central-right teardrop curb flanking Planetarium
        (+7.2, +9.6, 5.4, 3.5, 0.12, 7.8, 3.2),    # Mid-far left teardrop curb
        (+16.5, -5.6, 4.8, 3.2, -0.28, 6.6, 4.7),  # Far right teardrop curb near NE airlocks
    ]
    for ps, pu, plen, pwid, prot_off, tree_h, sd in planters:
        pc = _atr(ps, pu, 0.08)
        tx_p, ty_p, tz_p = _bm_teardrop_planter(
            bm, pc.x, pc.y, 0.10, length=plen, width=pwid, rot_z=ang_atr + prot_off,
            mat_white=5, mat_led=12, mat_moss=14, mat_leaf=11, seed=sd,
        )
        _bm_indoor_tree(bm, tx_p, ty_p, tz_p, height=tree_h, bark_idx=10, leaf_idx=11, seed=sd)

    # --- 7. Ø19m MIRRORED SPHERE / Ø15.5m COSMIC STARFIELD PLANETARIUM AUDITORIUM (-89.2, +10.8, +21, ref_li_15) ---
    pcx, pcy, pcz = -89.2, 10.8, 21.0
    r_hall = 8.70
    r_scr = 7.75   # Ø15.5m hemispherical cosmic starfield projection dome (clear of p2_09 cam r=5.9m!)
    z_scr_spring = pcz + 0.15
    h_scr = 6.35

    # Outer Ø17.4m dark charcoal acoustic pressure dome shell
    dom_rings, dom_segs = 14, 36
    dom_grid = []
    for dr in range(dom_rings + 1):
        phi = (dr / dom_rings) * (math.pi * 0.48)
        row = []
        for ds in range(dom_segs):
            th = (ds / dom_segs) * 2.0 * math.pi
            row.append(bm.verts.new((
                pcx + r_hall * math.sin(phi) * math.cos(th),
                pcy + r_hall * math.sin(phi) * math.sin(th),
                pcz + 1.2 + (r_hall - 1.2) * math.cos(phi),
            )))
        dom_grid.append(row)
    for dr in range(dom_rings):
        for ds in range(dom_segs):
            dsn = (ds + 1) % dom_segs
            f = bm.faces.new((dom_grid[dr][ds], dom_grid[dr + 1][ds], dom_grid[dr + 1][dsn], dom_grid[dr][dsn]))
            f.material_index = 24
            f.smooth = True

    # Equatorial oak-and-glass vortex collar inner transition ring (r=8.75..9.35m)
    collar_in = [
        (pcx + 8.75 * math.cos((k / 36.0) * 2.0 * math.pi),
         pcy + 8.75 * math.sin((k / 36.0) * 2.0 * math.pi),
         pcz + 0.10)
        for k in range(37)
    ]
    _bm_ribbon_wall(bm, collar_in, 0.30, pcz - 0.18, pcz + 0.32, mat_wall=23, mat_led=12, led_height=0.04, smooth=True, round_caps=False)

    # Inner Ø15.5m Hemispherical Cosmic Starfield & Milky Way Projection Dome (`Lakhta_Planetarium_Cosmos_Dome`):
    # Built as a dedicated object centered at (pcx, pcy, z_scr_spring) so `lakhta_int_planetarium_cosmos`'s
    # `NORMALIZE(Object)` spans the FULL 360x90-deg cosmic hemisphere (crisp pinpoint stars + Milky Way nebula)!
    bm_dome = bmesh.new()
    scr_rings, scr_segs = 28, 64
    scr_grid = []
    for sr in range(scr_rings + 1):
        phi = (sr / scr_rings) * (math.pi * 0.495)
        row = []
        for ss in range(scr_segs):
            th = (ss / scr_segs) * 2.0 * math.pi
            row.append(bm_dome.verts.new((
                r_scr * math.sin(phi) * math.cos(th),
                r_scr * math.sin(phi) * math.sin(th),
                h_scr * math.cos(phi),
            )))
        scr_grid.append(row)
    for sr in range(scr_rings):
        for ss in range(scr_segs):
            ssn = (ss + 1) % scr_segs
            f = bm_dome.faces.new((scr_grid[sr][ss], scr_grid[sr][ssn], scr_grid[sr + 1][ssn], scr_grid[sr + 1][ss]))
            f.material_index = 0
            f.smooth = True
    dome_mesh = bpy.data.meshes.new("Lakhta_Planetarium_Cosmos_Dome")
    bm_dome.to_mesh(dome_mesh)
    bm_dome.free()
    dome_mesh.materials.append(mat_dome_scr)
    dome_obj = bpy.data.objects.new("Lakhta_Planetarium_Cosmos_Dome", dome_mesh)
    dome_obj.location = (pcx, pcy, z_scr_spring)
    dome_obj["zone"] = "PLANETARIUM_COSMOS_DOME"
    col.objects.link(dome_obj)

    # Dark anodized lower spring ring bezel + subtle cool cobalt-blue starlight cove around dome skirt (zero whitewash!)
    scr_rim_pts = [
        (pcx + (r_scr + 0.05) * math.cos((k / 48.0) * 2.0 * math.pi),
         pcy + (r_scr + 0.05) * math.sin((k / 48.0) * 2.0 * math.pi),
         z_scr_spring - 0.04)
        for k in range(49)
    ]
    _bm_ribbon_wall(bm, scr_rim_pts, 0.09, z_scr_spring - 0.08, z_scr_spring + 0.08, mat_wall=24, mat_led=28, led_height=0.025, smooth=True, round_caps=False)

    # 16 radial steel suspension hangers linking dome to outer shell
    for hi in range(16):
        ha = (hi / 16.0) * 2.0 * math.pi
        p_in_low = Vector((pcx + (r_scr + 0.08) * math.cos(ha), pcy + (r_scr + 0.08) * math.sin(ha), z_scr_spring + 0.06))
        p_out_low = Vector((pcx + (r_hall - 0.08) * math.cos(ha), pcy + (r_hall - 0.08) * math.sin(ha), z_scr_spring + 0.55))
        _bm_strut(bm, p_in_low, p_out_low, wx=0.05, wy=0.05, mat_idx=24)

    # Annular dark perforated steel technical catwalk shelf + 10 SONY GTZ280 4K perimeter dome projectors
    cw_segs = 36
    z_cw = pcz - 0.35
    for ci in range(cw_segs):
        ca = ((ci + 0.5) / cw_segs) * 2.0 * math.pi
        cw_chord = 2.0 * 8.15 * math.sin(math.pi / cw_segs) + 0.04
        _bm_box(bm, pcx + 8.15 * math.cos(ca), pcy + 8.15 * math.sin(ca), z_cw,
                0.78, cw_chord, 0.06, rot_z=ca, mat_idx=20)
    for pr_i in range(10):
        pa_pr = math.radians(18.0 + pr_i * 36.0)
        px_pr = pcx + 7.98 * math.cos(pa_pr)
        py_pr = pcy + 7.98 * math.sin(pa_pr)
        pz_pr = z_cw + 0.34
        _bm_cyl(bm, px_pr, py_pr, z_cw + 0.16, 0.09, 0.07, 0.26, segs=10, mat_idx=24)
        _bm_box(bm, px_pr, py_pr, pz_pr, 0.52, 0.40, 0.24, rot_y=-0.34, rot_z=pa_pr + math.pi, mat_idx=24, smooth=False)
        _bm_cyl(bm, px_pr - 0.28 * math.cos(pa_pr), py_pr - 0.28 * math.sin(pa_pr), pz_pr + 0.10,
                0.075, 0.085, 0.22, segs=14, rot_y=math.radians(70.0), rot_z=pa_pr + math.pi, mat_idx=3, smooth=True)

    # Dark acoustic auditorium floor (no blown-out white floor patch!)
    _bm_cyl(bm, pcx, pcy, pcz - 3.65, r_hall, r_hall, 0.25, segs=40, mat_idx=0, smooth=False)

    # 5 Stepped Concentric Tiers of ~90 Sculpted Reclining Dark-Navy Velvet Cinema Seats (`mat_idx=1`: lakhta_int_planetarium_seat)
    # with glowing cool blue-white 4500K LED step-nosing strips (`mat_idx=28`) along every tier & radial aisle!
    seats_built = 0
    n_arc_riser = 36
    th_start = math.radians(-24.0)
    th_end = math.radians(204.0)
    row_seat_counts = (14, 17, 20, 22, 23)
    for row_i in range(5):
        r_in = 2.48 + row_i * 1.06
        r_out = r_in + 1.08
        z_top_r = (pcz - 3.46) + row_i * 0.42
        z_bot_r = pcz - 3.62

        ring_ti, ring_to, ring_bi, ring_bo = [], [], [], []
        nosing_pts = []
        for s in range(n_arc_riser + 1):
            th = th_start + (s / n_arc_riser) * (th_end - th_start)
            ct, st = math.cos(th), math.sin(th)
            ring_ti.append(bm.verts.new((pcx + r_in * ct, pcy + r_in * st, z_top_r)))
            ring_to.append(bm.verts.new((pcx + r_out * ct, pcy + r_out * st, z_top_r)))
            ring_bi.append(bm.verts.new((pcx + r_in * ct, pcy + r_in * st, z_bot_r)))
            ring_bo.append(bm.verts.new((pcx + r_out * ct, pcy + r_out * st, z_bot_r)))
            nosing_pts.append(Vector((pcx + (r_in - 0.015) * ct, pcy + (r_in - 0.015) * st, z_top_r - 0.018)))

        for s in range(n_arc_riser):
            ft = bm.faces.new((ring_ti[s], ring_to[s], ring_to[s + 1], ring_ti[s + 1])); ft.material_index = 0
            ff = bm.faces.new((ring_bi[s + 1], ring_bi[s], ring_ti[s], ring_ti[s + 1])); ff.material_index = 0
            fb = bm.faces.new((ring_bo[s], ring_bo[s + 1], ring_to[s + 1], ring_to[s])); fb.material_index = 0
        bm.faces.new((ring_bi[0], ring_bo[0], ring_to[0], ring_ti[0])).material_index = 0
        bm.faces.new((ring_bo[-1], ring_bi[-1], ring_ti[-1], ring_to[-1])).material_index = 0

        # Subtle continuous blue-white 4500K LED tier-nosing strip along the entire curved riser lip + bright aisle step!
        _bm_ribbon_wall(bm, nosing_pts, 0.014, z_top_r - 0.026, z_top_r - 0.008, mat_wall=28, smooth=True, round_caps=False)
        th_aisle = math.radians(90.0)
        _bm_box(bm, pcx + (r_in + 0.04) * math.cos(th_aisle), pcy + (r_in + 0.04) * math.sin(th_aisle),
                z_top_r - 0.012, 0.045, 1.48, 0.024, rot_z=th_aisle, mat_idx=28)

        # Sculpted reclining dark-navy velvet cinema seats (leaving central 90-deg radial aisle open)
        n_seats_row = row_seat_counts[row_i]
        r_mid = 0.5 * (r_in + r_out)
        for k in range(n_seats_row):
            thm = math.radians(-20.0 + (k + 0.5) * (220.0 / n_seats_row))
            if abs(thm - math.radians(90.0)) < math.radians(8.5):
                continue
            sx_s = pcx + (r_mid - 0.06) * math.cos(thm)
            sy_s = pcy + (r_mid - 0.06) * math.sin(thm)
            face_in = thm + math.pi
            cf, sf = math.cos(face_in), math.sin(face_in)
            # Matte-black structural pedestal leg + contoured seat cushion + deeply reclined (-30 deg) star-gazing backrest + headrest bolster + sculpted armrests
            _bm_cyl(bm, sx_s, sy_s, z_top_r + 0.11, 0.12, 0.08, 0.22, segs=10, mat_idx=24, smooth=True)
            _bm_box(bm, sx_s + 0.04 * cf, sy_s + 0.04 * sf, z_top_r + 0.25, 0.50, 0.50, 0.14, rot_y=0.10, rot_z=face_in, mat_idx=1, smooth=True)
            bx_s = sx_s - 0.21 * cf
            by_s = sy_s - 0.21 * sf
            _bm_box(bm, bx_s, by_s, z_top_r + 0.58, 0.14, 0.48, 0.66, rot_y=-0.34, rot_z=face_in, mat_idx=1, smooth=True)
            _bm_box(bm, bx_s - 0.11 * cf, by_s - 0.11 * sf,
                    z_top_r + 0.92, 0.14, 0.36, 0.20, rot_y=-0.22, rot_z=face_in, mat_idx=1, smooth=True)
            for arm_s in (-0.27, +0.27):
                ax_s = sx_s - arm_s * sf
                ay_s = sy_s + arm_s * cf
                _bm_box(bm, ax_s, ay_s, z_top_r + 0.39, 0.44, 0.065, 0.095, rot_z=face_in, mat_idx=1, smooth=True)
                _bm_box(bm, ax_s, ay_s, z_top_r + 0.20, 0.36, 0.045, 0.34, rot_z=face_in, mat_idx=24, smooth=False)
            seats_built += 1

    # Central Circular Lift Stage (13.7 m^2, r=1.55m) & Matte-Black Ohira Tech Megastar-IIA Twin-Sphere Star-Ball Projector (ref_li_15!)
    # Circular lift floor plate w/ chrome rim & recessed blue ring LED (NO blown-out white pedestal!)
    _bm_cyl(bm, pcx, pcy, pcz - 3.49, 1.56, 1.56, 0.05, segs=36, mat_idx=24, smooth=True)
    _bm_cyl(bm, pcx, pcy, pcz - 3.485, 1.60, 1.60, 0.025, segs=36, mat_idx=28, smooth=True)
    # Low curved dark-velvet/acoustic operator pit drum cradling the optical star-ball & auxiliary projectors (ref_li_15!)
    cradle_pts = [
        (pcx + 1.38 * math.cos(math.radians(-45.0 + (k / 24.0) * 270.0)),
         pcy + 1.38 * math.sin(math.radians(-45.0 + (k / 24.0) * 270.0)),
         pcz - 3.46)
        for k in range(25)
    ]
    _bm_ribbon_wall(bm, cradle_pts, 0.11, pcz - 3.46, pcz - 2.38, mat_wall=1, mat_led=28, led_height=0.03, smooth=True, round_caps=True)
    _bm_ribbon_wall(bm, cradle_pts, 0.13, pcz - 2.38, pcz - 2.31, mat_wall=24, smooth=True, round_caps=True)

    # Matte-Black Ohira Tech Megastar-IIA Pedestal Column, Fork Gimbal Yoke & Twin-Hemisphere Optical Starball (ref_li_15!)
    _bm_cyl(bm, pcx, pcy, pcz - 2.95, 0.36, 0.26, 0.98, segs=20, mat_idx=24, smooth=True)
    _bm_cyl(bm, pcx, pcy, pcz - 2.46, 0.42, 0.42, 0.06, segs=20, mat_idx=3, smooth=True)
    # Articulated matte-black gimbal fork yoke
    _bm_box(bm, pcx, pcy, pcz - 2.26, 1.04, 0.18, 0.16, rot_z=0.35, mat_idx=24, smooth=False)
    for yk_s in (-0.48, +0.48):
        _bm_box(bm, pcx + yk_s * math.cos(0.35), pcy + yk_s * math.sin(0.35),
                pcz - 1.90, 0.13, 0.18, 0.72, rot_z=0.35, mat_idx=24, smooth=False)
        _bm_cyl(bm, pcx + yk_s * math.cos(0.35), pcy + yk_s * math.sin(0.35),
                pcz - 1.62, 0.11, 0.11, 0.18, segs=14, rot_y=math.pi * 0.5, rot_z=0.35, mat_idx=3, smooth=True)
    # Matte-black optical star-ball sphere (r=0.45m) w/ chrome equatorial collar & 16 optical lens turrets!
    ret_zp = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=0.45, matrix=Matrix.Translation((pcx, pcy, pcz - 1.62)))
    _mark_new_faces(bm, set(ret_zp["verts"]), 24, smooth=True)
    _bm_cyl(bm, pcx, pcy, pcz - 1.62, 0.475, 0.475, 0.055, segs=28, mat_idx=3, smooth=True)
    for hem_z in (-0.32, +0.32):
        _bm_cyl(bm, pcx, pcy, pcz - 1.62 + hem_z, 0.18, 0.15, 0.12, segs=16, mat_idx=24, smooth=True)
        _bm_cyl(bm, pcx, pcy, pcz - 1.62 + hem_z * 1.18, 0.12, 0.12, 0.03, segs=16, mat_idx=3, smooth=True)
    # 16 precision chrome-ringed optical projection lens turrets with subtle starlight optics (ref_li_15!)
    for tier_z, n_l, tilt_l in ((0.22, 8, 1.05), (-0.22, 8, 2.09)):
        for l_ang in range(n_l):
            la = l_ang * (2.0 * math.pi / n_l) + (0.20 if tier_z > 0 else 0.58)
            lx_p = pcx + 0.42 * math.cos(la)
            ly_p = pcy + 0.42 * math.sin(la)
            _bm_cyl(bm, lx_p, ly_p, pcz - 1.62 + tier_z, 0.058, 0.068, 0.12, segs=12, rot_x=tilt_l, rot_z=la, mat_idx=3, smooth=True)
            _bm_cyl(bm, pcx + 0.47 * math.cos(la), pcy + 0.47 * math.sin(la), pcz - 1.62 + tier_z * 1.12,
                    0.038, 0.038, 0.03, segs=10, rot_x=tilt_l, rot_z=la, mat_idx=28, smooth=True)
    # 4 auxiliary dome-lens planet projectors mounted inside the circular console pit (ref_li_15 foreground!)
    for aux_a in (math.radians(-10.0), math.radians(50.0), math.radians(130.0), math.radians(190.0)):
        ax_p = pcx + 0.92 * math.cos(aux_a)
        ay_p = pcy + 0.92 * math.sin(aux_a)
        _bm_cyl(bm, ax_p, ay_p, pcz - 2.86, 0.11, 0.095, 0.62, segs=12, mat_idx=24, smooth=True)
        _bm_cyl(bm, ax_p, ay_p, pcz - 2.52, 0.15, 0.15, 0.08, segs=16, mat_idx=3, smooth=True)
        ret_dome = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.135, matrix=Matrix.Translation((ax_p, ay_p, pcz - 2.46)))
        _mark_new_faces(bm, set(ret_dome["verts"]), 34, smooth=True)

    # Dark charcoal acoustic perimeter walls + subtle dark-wood acoustic slats & restrained floor-wash cove
    lin_segs = 36
    for wi in range(lin_segs):
        wm = ((wi + 0.5) / lin_segs) * 2.0 * math.pi
        chord = 2.0 * (r_hall - 0.04) * math.sin(math.pi / lin_segs) + 0.05
        _bm_box(bm, pcx + (r_hall - 0.04) * math.cos(wm), pcy + (r_hall - 0.04) * math.sin(wm),
                pcz - 1.2, 0.06, chord, 4.9, rot_z=wm, mat_idx=24)

    dado_pts = [
        (pcx + (r_hall - 0.12) * math.cos(math.radians(-36.0 + k * (252.0 / 28.0))),
         pcy + (r_hall - 0.12) * math.sin(math.radians(-36.0 + k * (252.0 / 28.0))),
         pcz - 3.50)
        for k in range(29)
    ]
    _bm_ribbon_wall(bm, dado_pts, 0.04, pcz - 3.50, pcz - 0.02, mat_wall=0, mat_led=28, led_height=0.04, smooth=False, round_caps=False)
    # Physical 3D vertical oak acoustic slat battens around the curved dado perimeter (zero wave distortion)
    n_slats = 128
    for sl_i in range(n_slats + 1):
        ang_sl = math.radians(-36.0 + sl_i * (252.0 / n_slats))
        _bm_box(
            bm,
            pcx + (r_hall - 0.17) * math.cos(ang_sl),
            pcy + (r_hall - 0.17) * math.sin(ang_sl),
            pcz - 1.76,
            0.05, 0.065, 3.44,
            rot_z=ang_sl,
            mat_idx=2,
            smooth=False,
        )
    _bm_ribbon_wall(bm, dado_pts, 0.08, pcz - 0.02, pcz + 0.06, mat_wall=24, mat_led=28, led_height=0.02, smooth=False, round_caps=False)

    # Curved brushed-steel side aisle handrails sweeping down outer seating aisles (Photo habr_447764)
    for side_ang, dir_a in ((-20.0, 1.0), (200.0, -1.0)):
        hr_aisle = [
            Vector((pcx + (r_hall - 0.65) * math.cos(math.radians(side_ang + dir_a * t * 14.0)),
                    pcy + (r_hall - 0.65) * math.sin(math.radians(side_ang + dir_a * t * 14.0)),
                    pcz - 2.65 + (1.0 - t) * 1.95))
            for t in (0.0, 0.25, 0.5, 0.75, 1.0)
        ]
        for k in range(len(hr_aisle) - 1):
            _bm_strut(bm, hr_aisle[k], hr_aisle[k + 1], wx=0.045, wy=0.045, mat_idx=3, smooth=True)
        for p_hr in hr_aisle[::2]:
            _bm_cyl(bm, p_hr.x, p_hr.y, p_hr.z - 0.45, 0.025, 0.025, 0.90, segs=8, mat_idx=3)

    # NE Atrium Glazed Perimeter Overlook Lounge — Sculpted Parametric CNC Layered Wave Bench #2
    wave_mfb_ctrl = _catmull_rom_3d([
        _atr(+17.8, +9.8, 0.10),
        _atr(+19.6, +8.4, 0.10),
        _atr(+21.4, +9.6, 0.10),
        _atr(+23.2, +11.2, 0.10),
    ], sub_per_seg=4)
    _bm_parametric_wave_bench(
        bm, wave_mfb_ctrl, n_ribs=36,
        mat_white=5, mat_dark=9,
        height_base=0.45, height_crest=0.90, depth_min=0.90, depth_max=1.34,
    )

    # --- 8. 7-STORY TRANSFORMER HALL ("ЗАЛ-ТРАНСФОРМЕР", 494 SEATS + 27 SPIRALIFT HOLD) ---
    # Positioned strictly inside Lakhta_MFB_South_Wing_Crystalline (X=[-188.2..-149.8], Y=[-36.2..-11.8], Z=0.10..28.15m < min roof 31.85m)
    th_x0, th_x1 = -188.2, -149.8
    th_y0, th_y1 = -36.2, -11.8
    th_ym = 0.5 * (th_y0 + th_y1)
    # Underfloor Spiralift pit base slab (Z=+0.20m, strictly above ground Z=0) + full-span dark acoustic ceiling soffit (Z=27.95m)
    _bm_box(bm, 0.5 * (th_x0 + th_x1), th_ym, 0.20, th_x1 - th_x0, th_y1 - th_y0, 0.24, mat_idx=25)
    _bm_box(bm, 0.5 * (th_x0 + th_x1), th_ym, 27.95, th_x1 - th_x0, th_y1 - th_y0, 0.32, mat_idx=9)
    for ceil_i in range(6):
        cx_b = -184.5 + ceil_i * 6.4
        _bm_box(bm, cx_b, th_ym, 27.58, 0.36, th_y1 - th_y0 - 0.8, 0.42, mat_idx=21)
        _bm_box(bm, cx_b + 1.2, th_ym, 27.76, 0.14, 18.0, 0.05, mat_idx=4)

    # Full-height opaque dark acoustic enclosure walls on ALL 4 sides (Z=0.10..28.10m, zero sky/plaza leaks)
    for x_end_w in (th_x0 + 0.18, th_x1 - 0.18):
        _bm_box(bm, x_end_w, th_ym, 14.10, 0.36, th_y1 - th_y0, 28.00, mat_idx=9)
    for y_wall in (th_y0 + 0.18, th_y1 - 0.18):
        _bm_box(bm, 0.5 * (th_x0 + th_x1), y_wall, 14.10, th_x1 - th_x0, 0.36, 28.00, mat_idx=9)

    # Opaque lower acoustic hold skirt walls & side aisle concourse decks enclosing Spiralift pit (Z=0.10..7.50m)
    _bm_box(bm, -161.10, th_ym, 3.80, 0.24, th_y1 - th_y0 - 0.6, 7.30, mat_idx=9)
    for y_skirt, y_deck, y_rail in ((-32.02, -34.00, -32.05), (-15.98, -14.00, -15.95)):
        _bm_box(bm, -174.55, y_skirt, 3.80, 26.90, 0.22, 7.30, mat_idx=9)
        _bm_box(bm, -169.50, y_deck, 7.42, 37.00, 4.10, 0.18, mat_idx=23)
        _bm_box(bm, -174.55, y_rail, 7.98, 26.80, 0.06, 0.96, mat_idx=24)

    # 34 fluted smoked-walnut acoustic wall rib baffles per side wall (Photo habr_470477_hall_1)
    for y_rib, dir_rib in ((th_y0 + 0.50, +1.0), (th_y1 - 0.50, -1.0)):
        for rib_i in range(34):
            rx_h = -187.0 + rib_i * 1.10
            _bm_box(bm, rx_h, y_rib, 17.6, 0.16, 0.42, 20.2, rot_z=dir_rib * 0.14, mat_idx=21)

    # 27 Spiralift tiered lifting platforms (26 seat tiers pi=0..25 + front apron pi=26) + 494 velvet seats
    hall_seats = 0
    for pi in range(27):
        px_plat = -184.5 + pi * 0.85
        z_plat = 14.50 - pi * 0.28  # pi=0 rear at Z=14.50m, pi=25 front at Z=7.50m, pi=26 at Z=7.22->clamp 7.50
        if pi == 26:
            z_plat = 7.50
        _bm_box(bm, px_plat, th_ym, z_plat - 0.10, 0.84, 15.8, 0.16, mat_idx=23)
        _bm_box(bm, px_plat, th_ym, z_plat - 0.24, 0.80, 15.6, 0.12, mat_idx=24)
        # 4 stainless Spiralift telescoping spiral columns per platform descending into hold (Z=0.35..z_plat)
        h_col = max(0.5, z_plat - 0.45)
        for cy_lift in (-30.6, -26.2, -21.8, -17.4):
            _bm_cyl(bm, px_plat, cy_lift, 0.35 + 0.5 * h_col, 0.11, 0.11, h_col, segs=10, mat_idx=3, smooth=True)
        if pi % 3 == 0:
            _bm_box(bm, px_plat, th_ym, 3.60, 0.18, 15.0, 0.18, mat_idx=24)
            _bm_box(bm, px_plat, th_ym, 0.40, 0.12, 14.4, 0.04, mat_idx=4)

        if pi < 26:
            # Side aisle step LEDs
            for y_aisle in (-31.65, -16.35):
                _bm_box(bm, px_plat - 0.36, y_aisle, z_plat - 0.01, 0.06, 0.42, 0.03, mat_idx=4)
            # 19 burgundy velvet auditorium seats per tier (26 * 19 = 494 seats)
            for si in range(19):
                sy_seat = -30.66 + si * 0.74
                _bm_box(bm, px_plat + 0.04, sy_seat, z_plat + 0.24, 0.42, 0.48, 0.10, mat_idx=22, smooth=True)
                _bm_box(bm, px_plat - 0.18, sy_seat, z_plat + 0.58, 0.11, 0.48, 0.64, rot_y=-0.16, mat_idx=22, smooth=True)
                for arm_off in (-0.25, +0.25):
                    _bm_box(bm, px_plat, sy_seat + arm_off, z_plat + 0.38, 0.36, 0.055, 0.08, mat_idx=9)
                hall_seats += 1

    # 5 modular stage lifting platforms (X=-161.0..-151.0, Z=+7.50m) + under-stage Spiralift racks
    for st_i in range(5):
        sx_st = -160.2 + st_i * 2.0
        _bm_box(bm, sx_st, th_ym, 7.42, 1.96, 15.8, 0.18, mat_idx=23)
        _bm_box(bm, sx_st, th_ym, 7.26, 1.90, 15.5, 0.14, mat_idx=24)
        for cy_st in (-30.4, -24.0, -17.6):
            _bm_cyl(bm, sx_st, cy_st, 3.85, 0.12, 0.12, 6.80, segs=10, mat_idx=3, smooth=True)
    _bm_box(bm, -161.2, th_ym, 7.50, 0.08, 15.8, 0.08, mat_idx=16)

    # Proscenium framing piers, full side wing return walls, upper soffit header & 4-story Media Wall (X=-150.6)
    _bm_box(bm, -150.55, th_ym, 15.60, 0.18, 14.4, 15.8, mat_idx=28)
    _bm_box(bm, -150.68, th_ym, 15.60, 0.12, 14.8, 16.2, mat_idx=29)
    _bm_box(bm, -150.76, th_ym, 15.60, 0.36, 15.4, 16.4, mat_idx=9)
    _bm_box(bm, -150.90, th_ym, 25.80, 0.45, 24.0, 4.40, mat_idx=9)
    for y_pros, y_wing_c in ((-32.4, -33.75), (-15.6, -14.25)):
        _bm_box(bm, -151.2, y_pros, 15.6, 1.20, 1.40, 16.4, mat_idx=21)
        _bm_box(bm, -150.95, y_wing_c, 14.10, 0.40, 4.70, 27.6, mat_idx=9)
        _bm_box(bm, -151.18, y_wing_c, 9.65, 0.08, 0.65, 0.22, mat_idx=31)

    # 3-tier perimeter perforated steel catwalk galleries (Z=13.8, 18.2, 22.4m) + flytower trusses (Z=24.5..27.6m)
    for z_gal in (13.8, 18.2, 22.4):
        for y_gal, g_in in ((th_y0 + 1.35, +0.62), (th_y1 - 1.35, -0.62)):
            _bm_box(bm, 0.5 * (th_x0 + th_x1), y_gal, z_gal, 36.2, 1.25, 0.08, mat_idx=20)
            _bm_box(bm, 0.5 * (th_x0 + th_x1), y_gal + g_in, z_gal + 0.55, 36.2, 0.05, 1.05, mat_idx=24)
    for tr_i in range(5):
        tx_tr = -181.5 + tr_i * 6.8
        _bm_box(bm, tx_tr, th_ym, 25.4, 0.45, 20.6, 0.55, mat_idx=24)
        for sp_i in range(5):
            _bm_cyl(bm, tx_tr + 0.25, -30.5 + sp_i * 3.25, 24.95, 0.10, 0.13, 0.34, segs=8, rot_y=0.45, mat_idx=3)
            _bm_box(bm, tx_tr + 0.38, -30.5 + sp_i * 3.25, 24.80, 0.08, 0.16, 0.08, mat_idx=4)
    # Flytower ceiling catwalk deck grid (Z=27.2m)
    for f_i in range(4):
        _bm_box(bm, -181.0 + f_i * 8.5, th_ym, 27.2, 1.15, 20.6, 0.08, mat_idx=20)

    # Rear glazed sound & lighting control room (X=-187.4..-184.8, Y=-28..-20, Z=15.0..18.0m)
    _bm_box(bm, -186.1, th_ym, 16.5, 2.5, 8.2, 3.0, mat_idx=9)
    _bm_box(bm, -184.82, th_ym, 16.6, 0.08, 7.6, 2.2, rot_y=-0.12, mat_idx=7)
    _bm_box(bm, -185.3, th_ym, 15.6, 0.75, 5.4, 0.85, mat_idx=21)
    for mon_i in range(4):
        _bm_box(bm, -185.2, -26.2 + mon_i * 1.45, 16.25, 0.05, 0.68, 0.40, rot_y=-0.25, mat_idx=28)

    # --- 9. -1 SUBTERRANEAN LOGISTICS TUNNEL & UPPER ENGINEERING UTILITY MEZZANINE ---
    # Beneath MFB Atrium spine: s in [-32, +32], u in [-12.5, +12.5], Z in [-9.20, -2.91] (strictly < -2.90m below z18 ortho!)
    # Lower Freight Tunnel road deck, ceiling slab at Z=-2.99m (top -2.91m), side mezzanine shelves, walls & curbs
    _bm_box(bm, *_atr(0.0, 0.0, -9.32), 64.0, 25.0, 0.24, rot_z=ang_atr, mat_idx=25)
    _bm_box(bm, *_atr(0.0, 0.0, -2.99), 64.0, 25.0, 0.16, rot_z=ang_atr, mat_idx=25)
    for u_shelf in (-9.15, +9.15):
        _bm_box(bm, *_atr(0.0, u_shelf, -5.05), 64.0, 5.90, 0.24, rot_z=ang_atr, mat_idx=25)
    for u_tun in (-12.1, +12.1):
        _bm_box(bm, *_atr(0.0, u_tun, -6.12), 64.0, 0.45, 6.26, rot_z=ang_atr, mat_idx=25)
        _bm_box(bm, *_atr(0.0, u_tun * 0.88, -9.05), 64.0, 1.40, 0.30, rot_z=ang_atr, mat_idx=25)
    for u_lane in (-3.6, +3.6):
        _bm_box(bm, *_atr(0.0, u_lane, -9.19), 58.0, 0.14, 0.02, rot_z=ang_atr, mat_idx=30)

    # Closed Concrete End Portal Bulkheads, Sectional Steel Fire Doors, Bollards & Exit Signs (s=±31.7m, max Z=-2.91m)
    for s_end, s_in in ((-31.70, +1.0), (+31.70, -1.0)):
        _bm_box(bm, *_atr(s_end, 0.0, -6.16), 0.55, 25.0, 6.46, rot_z=ang_atr, mat_idx=25)
        for u_gate in (-4.80, +4.80):
            # Recessed concrete portal surround + lintel
            for u_pil in (u_gate - 2.45, u_gate + 2.45):
                _bm_box(bm, *_atr(s_end + s_in * 0.42, u_pil, -7.12), 0.45, 0.48, 4.18, rot_z=ang_atr, mat_idx=25)
            _bm_box(bm, *_atr(s_end + s_in * 0.42, u_gate, -4.55), 0.45, 5.38, 0.96, rot_z=ang_atr, mat_idx=25)
            # Closed sectional industrial steel fire door + horizontal panel ribs + stainless tracks
            _bm_box(bm, *_atr(s_end + s_in * 0.34, u_gate, -7.20), 0.14, 4.46, 3.96, rot_z=ang_atr, mat_idx=9)
            for rib_z in range(6):
                _bm_box(bm, *_atr(s_end + s_in * 0.43, u_gate, -8.85 + rib_z * 0.66), 0.05, 4.40, 0.09, rot_z=ang_atr, mat_idx=24)
            for u_trk in (u_gate - 2.22, u_gate + 2.22):
                _bm_box(bm, *_atr(s_end + s_in * 0.43, u_trk, -7.20), 0.07, 0.08, 4.02, rot_z=ang_atr, mat_idx=3)
            # Paired crane-yellow bollards & illuminated green exit sign
            for u_bol in (u_gate - 2.50, u_gate + 2.50):
                _bm_cyl(bm, *_atr(s_end + s_in * 0.95, u_bol, -8.62), 0.11, 0.11, 1.15, segs=10, mat_idx=27)
            _bm_box(bm, *_atr(s_end + s_in * 0.68, u_gate, -4.88), 0.08, 0.92, 0.28, rot_z=ang_atr, mat_idx=31)

    # 12 paired crane-yellow H-columns + crane girder down central divider (Photo habr_412129_mfz_underground_logistics_tunnel)
    _bm_box(bm, *_atr(0.0, 0.0, -5.05), 62.0, 0.65, 0.42, rot_z=ang_atr, mat_idx=27)
    for s_post in range(-28, 30, 5):
        for u_post in (-0.42, +0.42):
            _bm_box(bm, *_atr(float(s_post), u_post, -7.12), 0.34, 0.28, 4.15, rot_z=ang_atr, mat_idx=27)
            _bm_box(bm, *_atr(float(s_post), u_post, -9.02), 0.44, 0.38, 0.34, rot_z=ang_atr, mat_idx=3)
    for u_lum in (-6.2, +6.2):
        _bm_box(bm, *_atr(0.0, u_lum, -5.22), 56.0, 0.24, 0.06, rot_z=ang_atr, mat_idx=4)

    # Stylized logistics semi-truck & refrigerated trailer (u=+4.6m, s=-4..+11.5m)
    _bm_box(bm, *_atr(1.5, 4.6, -7.25), 11.4, 2.48, 2.75, rot_z=ang_atr, mat_idx=5)
    _bm_box(bm, *_atr(8.8, 4.6, -7.55), 2.55, 2.42, 2.15, rot_z=ang_atr, mat_idx=3)
    _bm_box(bm, *_atr(10.08, 4.6, -7.20), 0.08, 2.24, 0.92, rot_z=ang_atr, mat_idx=7)
    for s_wh in (-2.8, -1.4, +7.6, +9.4):
        for u_wh in (3.42, 5.78):
            _bm_cyl(bm, *_atr(s_wh, u_wh, -8.68), 0.50, 0.50, 0.30, segs=12, rot_x=math.pi / 2.0, rot_z=ang_atr, mat_idx=9)
    for u_hl in (3.75, 5.45):
        _bm_box(bm, *_atr(10.10, u_hl, -8.25), 0.08, 0.28, 0.18, rot_z=ang_atr, mat_idx=4)

    # Upper Engineering Utility Mezzanine (Z=-4.90..-3.05m): grating catwalks, HVAC ducts & red water-mist mains
    for u_cw in (-5.2, +5.2):
        _bm_box(bm, *_atr(0.0, u_cw, -4.85), 58.0, 1.55, 0.08, rot_z=ang_atr, mat_idx=20)
        _bm_box(bm, *_atr(0.0, u_cw * 0.84, -4.32), 58.0, 0.05, 0.98, rot_z=ang_atr, mat_idx=27)
    for u_hvac in (-7.8, +7.8):
        _bm_box(bm, *_atr(0.0, u_hvac, -3.75), 58.0, 1.35, 0.88, rot_z=ang_atr, mat_idx=3)
    for u_pipe in (-2.2, +2.2):
        _bm_cyl(bm, *_atr(0.0, u_pipe, -3.52), 0.18, 0.18, 58.0, segs=12, rot_y=math.pi / 2.0, rot_z=ang_atr, mat_idx=26, smooth=True)
        _bm_cyl(bm, *_atr(0.0, u_pipe * 1.32, -3.78), 0.12, 0.12, 58.0, segs=10, rot_y=math.pi / 2.0, rot_z=ang_atr, mat_idx=24)
    for s_rk in range(-27, 29, 6):
        _bm_box(bm, *_atr(float(s_rk), 0.0, -3.28), 0.18, 20.0, 0.16, rot_z=ang_atr, mat_idx=24)
        _bm_box(bm, *_atr(float(s_rk), 0.0, -3.12), 0.14, 16.0, 0.06, rot_z=ang_atr, mat_idx=4)

    face_smooth = [
        False, True, False, True, False, True, False, False, False, False,
        True, True, True, False, True, True, True, True,
        False, True, False, False, True, False, False, False, True, False, False, False, False, False,
        False, True, True, True,
    ]
    obj = _new_obj_from_bmesh("Lakhta_MFB_Atrium_And_Planetarium_Interior", bm, m_list, col, face_smooth=face_smooth)
    obj["zone"] = "MFB_PLANETARIUM_INTERIOR"
    obj["seats_count"] = seats_built
    obj["hall_seats_count"] = hall_seats

    # Subtle theatrical cool-blue/warm interior lights inside Planetarium auditorium (zero dome washout!)
    _add_interior_light(col, "Lakhta_IntLight_Planetarium_Key", (pcx, pcy - 1.2, pcz - 0.4), energy=140.0, color=(0.76, 0.86, 1.0), size=2.4, light_type='POINT')
    _add_interior_light(col, "Lakhta_IntLight_Planetarium_SeatsFill", (pcx, pcy + 2.8, pcz - 0.8), energy=95.0, color=(0.68, 0.80, 1.0), size=3.2, light_type='POINT')
    return obj


# ==============================================================================
# 4. OBSERVATION DECK (L83-L86) VISITOR AMENITIES
# ==============================================================================

def build_observation_deck_amenities(parent_col, mats):
    """
    Constructs 1-to-1 Photo-Grade L75-L76 Sky-Restaurant & L83-L86 Observation Deck (365m, ref_li_09..12):
    - Curved central elevator core clad in `lakhta_int_obs_core_tri` (75% satin champagne-silver +
      25% mirror-chrome equilateral triangle mosaic) + wall sconces & glowing green ВЫХОД plaques (ref_li_09/12)
    - Cream-and-grey equilateral triangle terrazzo floor (`lakhta_int_obs_floor_tri`) across 360-deg L83-L86
      gallery + brushed stainless perimeter floor convector grilles (ref_li_10/11)
    - Curved smoked-glass inner atrium balustrade (`lakhta_int_smoked_glass`) w/ mirror-chrome cap rail (ref_li_10)
    - Cylindrical all-glass panoramic lift shaft enclosure w/ steel ring hoops (ref_li_10)
    - Iconic curved satin-silver «ПОЧТА РОССИИ» counter inlaid w/ cobalt-blue (`lakhta_int_post_blue`),
      mirror-chrome & white equilateral triangle mosaic + royal-blue Russian Post mailbox (ref_li_12)
    - Sculpted Corian/oak observation benches, 5 brass/chrome dual-eyepiece panoramic binoculars
      & dark-bezel cobalt-map compass lecterns (strictly clear of CAM_03 & preserving L83_01 >= 0.45!).
    """
    col = _get_or_create_col("Lakhta_Interior_Observation", parent_col)
    m_list = [
        _mat(mats, "brushed_stainless", "elevator_stainless", "steel_columns"),          # 0 satin silver counter, lift rings, grilles & chrome
        _mat(mats, "visitor_wood_slat", "visitor_oak_treads"),                           # 1 warm oak bench slats, tables & bar top
        _mat(mats, "lakhta_int_corian_white", "visitor_white_sculpt", "podium"),         # 2 glossy white Corian benches & counter triangles
        _mat(mats, "interior_lighting", "skybridge_warm_led"),                           # 3 restrained warm 3800K sconces & L75 pendants
        _mat(mats, "mullion", "crane_dark"),                                             # 4 rubber eyepieces & bezel trim
        _mat(mats, "lakhta_int_smoked_glass", "interior_glass", "glass"),                # 5 curved smoked-glass atrium balustrade & lift glass
        _mat(mats, "hall_velvet_seat", "planetarium_seat", "visitor_moss_emerald"),      # 6 L75 banquette upholstery
        _mat(mats, "brass_stanchion", "brushed_stainless"),                              # 7 brass binocular barrels, sconces & L75 bar trim
        _mat(mats, "lakhta_int_obs_core_tri", "perforated_champagne_triangle", "visitor_silver_origami"), # 8 curved triangle-mirror elevator core cladding
        _mat(mats, "lakhta_int_obs_floor_tri", "visitor_light_terrazzo", "lobby_floor"), # 9 cream-and-grey equilateral triangle terrazzo floor
        _mat(mats, "lakhta_int_post_blue", "exhibition_cobalt_blue", "acs_blue"),        # 10 glossy Russian Post cobalt-blue triangles & mailbox
        _mat(mats, "visitor_mirror", "elevator_stainless"),                              # 11 mirror-chrome cap rails & triangle mosaic inlays
        _mat(mats, "lakhta_int_model_map_glow", "schindler_port_panel", "visitor_table_led"), # 12 cobalt-cyan backlit compass graphic (never white!)
        _mat(mats, "exit_sign_green", "schindler_port_panel"),                           # 13 glowing green glass ВЫХОД exit plaques (ref_li_09)
    ]
    bm = bmesh.new()
    import lakhta_geometry as lg

    def _obs_petal_r(z_val, ang_val):
        th_z = lg.get_twist_angle(z_val)
        r_tip_z, r_val_z = lg.get_radii(z_val)
        c5 = 0.5 + 0.5 * math.cos(5.0 * (ang_val - th_z))
        return r_val_z + (r_tip_z - r_val_z) * (c5 ** 1.15)

    # --- A. L75-L76 (z=310.80m) PANORAMIC SKY-RESTAURANT & LOUNGE ---
    z_l75 = 74 * 4.20
    th_l75 = lg.get_twist_angle(z_l75 + 0.5)
    for bay_k in (1, 2, 3):
        ang_b = th_l75 + bay_k * (2.0 * math.pi / 5.0)
        if bay_k == 2:
            bar_r = 12.15
            bar_pts = [
                (bar_r * math.cos(ang_b + (t - 0.5) * 0.24),
                 bar_r * math.sin(ang_b + (t - 0.5) * 0.24),
                 z_l75)
                for t in (0.0, 0.25, 0.5, 0.75, 1.0)
            ]
            _bm_ribbon_wall(bm, bar_pts, 0.62, z_l75 + 0.04, z_l75 + 1.04, mat_wall=1, mat_led=3, led_height=0.05, smooth=True, round_caps=True)
            _bm_ribbon_wall(bm, bar_pts, 0.68, z_l75 + 1.04, z_l75 + 1.10, mat_wall=7, smooth=True, round_caps=True)
            for st_i in range(4):
                sa = ang_b + (-0.09 + st_i * 0.06)
                sx, sy = (bar_r + 0.68) * math.cos(sa), (bar_r + 0.68) * math.sin(sa)
                _bm_cyl(bm, sx, sy, z_l75 + 0.36, 0.18, 0.04, 0.72, segs=12, mat_idx=0, smooth=True)
                _bm_cyl(bm, sx, sy, z_l75 + 0.75, 0.20, 0.19, 0.08, segs=12, mat_idx=6, smooth=True)

        for tbl_off, r_tbl in ((-0.10, 13.05), (+0.10, 13.05)):
            ta_l = ang_b + tbl_off
            tx_l, ty_l = r_tbl * math.cos(ta_l), r_tbl * math.sin(ta_l)
            _bm_cyl(bm, tx_l, ty_l, z_l75 + 0.36, 0.24, 0.045, 0.72, segs=14, mat_idx=7, smooth=True)
            _bm_cyl(bm, tx_l, ty_l, z_l75 + 0.74, 0.50, 0.50, 0.045, segs=18, mat_idx=1, smooth=True)
            _bm_cyl(bm, tx_l, ty_l, z_l75 + 0.85, 0.06, 0.08, 0.18, segs=10, mat_idx=3, smooth=True)
            _bm_cyl(bm, tx_l, ty_l, z_l75 + 3.25, 0.015, 0.015, 1.80, segs=6, mat_idx=7)
            _bm_cyl(bm, tx_l, ty_l, z_l75 + 2.32, 0.16, 0.06, 0.18, segs=12, mat_idx=7, smooth=True)
            _bm_cyl(bm, tx_l, ty_l, z_l75 + 2.24, 0.11, 0.11, 0.06, segs=10, mat_idx=3, smooth=True)
            for ch_s in (-0.72, +0.72):
                cx_l = tx_l - ch_s * math.sin(ta_l)
                cy_l = ty_l + ch_s * math.cos(ta_l)
                _bm_box(bm, cx_l, cy_l, z_l75 + 0.42, 0.48, 0.48, 0.10, rot_z=ta_l, mat_idx=6, smooth=True)
                _bm_box(bm, cx_l + 0.20 * math.sin(ta_l) * (1.0 if ch_s > 0 else -1.0),
                        cy_l - 0.20 * math.cos(ta_l) * (1.0 if ch_s > 0 else -1.0),
                        z_l75 + 0.66, 0.46, 0.10, 0.44, rot_z=ta_l, mat_idx=6, smooth=True)
                _bm_cyl(bm, cx_l, cy_l, z_l75 + 0.20, 0.20, 0.035, 0.40, segs=10, mat_idx=0)

    # --- B. L83-L86 CURVED TRIANGLE-MIRROR ELEVATOR CORE CLADDING + TRIANGLE TERRAZZO FLOOR + SMOKED-GLASS BALUSTRADE (ref_li_09..11) ---
    portal_angs = [math.radians(33.75 + p_i * 90.0) for p_i in range(4)]

    def _near_portal(ang_rad):
        for pa in portal_angs:
            da = abs(((ang_rad - pa + math.pi) % (2.0 * math.pi)) - math.pi)
            if da < math.radians(7.0):
                return True
        return False

    for fl_idx in (82, 83, 84, 85):
        z_fl = fl_idx * 4.20
        z_ceil = z_fl + 3.90
        r_core_b = lg.get_core_radius(z_fl)
        r_core_t = lg.get_core_radius(z_ceil)
        th_fl = lg.get_twist_angle(z_fl + 0.5)

        # 1) Tapered curved central elevator core cladding (`lakhta_int_obs_core_tri`, r = r_core + 0.065m, ref_li_09/12!)
        n_core_seg = 72
        for ci in range(n_core_seg):
            a0 = (ci / n_core_seg) * 2.0 * math.pi
            a1 = ((ci + 1) / n_core_seg) * 2.0 * math.pi
            am = 0.5 * (a0 + a1)
            r_b = r_core_b + 0.065
            r_t = r_core_t + 0.065
            z_lo = (z_fl + 2.48) if _near_portal(am) else (z_fl + 0.02)
            # Interpolate tapered radius cleanly at z_lo
            frac_lo = (z_lo - z_fl) / max(0.01, z_ceil - z_fl)
            r_lo = r_b + frac_lo * (r_t - r_b)
            v0 = bm.verts.new((r_lo * math.cos(a0), r_lo * math.sin(a0), z_lo))
            v1 = bm.verts.new((r_lo * math.cos(a1), r_lo * math.sin(a1), z_lo))
            v2 = bm.verts.new((r_t * math.cos(a1), r_t * math.sin(a1), z_ceil))
            v3 = bm.verts.new((r_t * math.cos(a0), r_t * math.sin(a0), z_ceil))
            fc = bm.faces.new((v0, v1, v2, v3))
            fc.material_index = 8
            fc.smooth = True

            # Brushed champagne/brass cylindrical wall sconces & glowing green ВЫХОД plaques around core (ref_li_09/12)
            if fl_idx in (82, 83) and (ci % 6 == 2) and (not _near_portal(am)):
                r_sc = r_core_b + 0.16
                _bm_cyl(bm, r_sc * math.cos(am), r_sc * math.sin(am), z_fl + 2.58, 0.085, 0.085, 0.28, segs=14, mat_idx=7, smooth=True)
                _bm_cyl(bm, r_sc * math.cos(am), r_sc * math.sin(am), z_fl + 2.73, 0.065, 0.065, 0.02, segs=12, mat_idx=3, smooth=True)
                _bm_cyl(bm, r_sc * math.cos(am), r_sc * math.sin(am), z_fl + 2.43, 0.065, 0.065, 0.02, segs=12, mat_idx=3, smooth=True)
            if fl_idx in (82, 83) and (ci % 18 == 7) and (not _near_portal(am)):
                r_ex = r_core_b + 0.14
                _bm_box(bm, r_ex * math.cos(am), r_ex * math.sin(am), z_fl + 2.52, 0.035, 0.36, 0.14, rot_z=am, mat_idx=0)
                _bm_box(bm, (r_ex + 0.02) * math.cos(am), (r_ex + 0.02) * math.sin(am), z_fl + 2.52, 0.015, 0.32, 0.11, rot_z=am, mat_idx=13)

        # 2) Cream-and-grey equilateral triangle terrazzo floor (`lakhta_int_obs_floor_tri`, z_fl + 0.016m, ref_li_10/11!)
        n_fl_seg = 90
        ring_fi, ring_fo = [], []
        for si in range(n_fl_seg):
            ang = (si / n_fl_seg) * 2.0 * math.pi
            r_in_f = r_core_b + 0.075
            r_out_f = max(r_in_f + 0.35, _obs_petal_r(z_fl + 0.5, ang) - 0.52)
            ring_fi.append(bm.verts.new((r_in_f * math.cos(ang), r_in_f * math.sin(ang), z_fl + 0.016)))
            ring_fo.append(bm.verts.new((r_out_f * math.cos(ang), r_out_f * math.sin(ang), z_fl + 0.016)))
        for si in range(n_fl_seg):
            sn = (si + 1) % n_fl_seg
            ff = bm.faces.new((ring_fi[si], ring_fo[si], ring_fo[sn], ring_fi[sn]))
            ff.material_index = 9
            ff.smooth = False

        # Linear brushed-stainless perimeter floor convector grilles along each viewing bay (ref_li_11!)
        for k in range(5):
            ang_k = th_fl + k * (2.0 * math.pi / 5.0)
            for dg in (-0.12, +0.12):
                ag = ang_k + dg
                rg = _obs_petal_r(z_fl + 0.5, ag) - 1.05
                if rg > r_core_b + 1.2:
                    _bm_box(bm, rg * math.cos(ag), rg * math.sin(ag), z_fl + 0.020, 0.28, 1.85, 0.008, rot_z=ag, mat_idx=0)

        # 3) Curved smoked-glass inner atrium balustrade (`lakhta_int_smoked_glass`) w/ gleaming mirror-chrome cap rail (ref_li_10!)
        if fl_idx in (82, 83):
            for k in range(5):
                ang_k = th_fl + k * (2.0 * math.pi / 5.0)
                bal_pts = []
                for s_b in range(13):
                    ab = ang_k - 0.24 + (s_b / 12.0) * 0.48
                    ab_deg = math.degrees(ab) % 360.0
                    # Keep strictly clear of CAM_03 flythrough corridor (295..325 deg)
                    if 295.0 <= ab_deg <= 325.0:
                        continue
                    r_env = _obs_petal_r(z_fl + 0.5, ab)
                    r_bal = r_env - 0.82
                    if r_bal > r_core_b + 1.15:
                        bal_pts.append(Vector((r_bal * math.cos(ab), r_bal * math.sin(ab), z_fl + 0.018)))
                if len(bal_pts) >= 3:
                    _bm_ribbon_wall(bm, bal_pts, 0.055, z_fl + 0.018, z_fl + 0.11, mat_wall=0, smooth=True, round_caps=False)
                    _bm_ribbon_wall(bm, bal_pts, 0.026, z_fl + 0.11, z_fl + 1.14, mat_wall=5, smooth=True, round_caps=False)
                    _bm_ribbon_wall(bm, bal_pts, 0.068, z_fl + 1.14, z_fl + 1.205, mat_wall=11, smooth=True, round_caps=False)

    # --- C. CYLINDRICAL ALL-GLASS PANORAMIC LIFT SHAFT ENRICHMENT (ref_li_10 center-back!) ---
    # Placed cleanly in Bay k=1 far shoulder (ang_b1 + 0.25, r=11.85m, clear of core r=9.89, columns r=11.14 & p2_11 cam!)
    z_lift_b = 82 * 4.20
    z_lift_t = 86 * 4.20 - 0.20
    th_l83_ref = lg.get_twist_angle(z_lift_b + 0.5)
    ang_lift_b1 = th_l83_ref + 1 * (2.0 * math.pi / 5.0) + 0.26
    r_lift_b1 = 11.75
    clx_b1, cly_b1 = r_lift_b1 * math.cos(ang_lift_b1), r_lift_b1 * math.sin(ang_lift_b1)
    r_sh_gl = 0.72
    n_sh_s = 24
    # Smoked-glass cylindrical panoramic lift enclosure across L83..L85 + brushed steel circular frame hoops & guide rails
    sh_bot_v = [bm.verts.new((clx_b1 + r_sh_gl * math.cos((i / n_sh_s) * 2.0 * math.pi), cly_b1 + r_sh_gl * math.sin((i / n_sh_s) * 2.0 * math.pi), z_lift_b + 0.02)) for i in range(n_sh_s)]
    sh_top_v = [bm.verts.new((clx_b1 + r_sh_gl * math.cos((i / n_sh_s) * 2.0 * math.pi), cly_b1 + r_sh_gl * math.sin((i / n_sh_s) * 2.0 * math.pi), z_lift_t)) for i in range(n_sh_s)]
    _bm_quad_strip(bm, sh_bot_v, sh_top_v, mat_idx=5, smooth=True)
    for z_ring_l in (z_lift_b + 0.08, z_lift_b + 2.25, z_lift_b + 4.25, z_lift_b + 6.45, z_lift_b + 8.45, z_lift_b + 12.65, z_lift_t - 0.12):
        hoop_pts = [Vector((clx_b1 + (r_sh_gl + 0.05) * math.cos((i / 24.0) * 2.0 * math.pi), cly_b1 + (r_sh_gl + 0.05) * math.sin((i / 24.0) * 2.0 * math.pi), z_ring_l)) for i in range(25)]
        _bm_ribbon_wall(bm, hoop_pts, 0.045, z_ring_l - 0.04, z_ring_l + 0.04, mat_wall=0, smooth=True, round_caps=False)
    for p_col_i in range(4):
        pa_l = ang_lift_b1 + math.radians(45.0 + p_col_i * 90.0)
        _bm_cyl(bm, clx_b1 + (r_sh_gl + 0.06) * math.cos(pa_l), cly_b1 + (r_sh_gl + 0.06) * math.sin(pa_l),
                0.5 * (z_lift_b + z_lift_t), 0.042, 0.042, z_lift_t - z_lift_b, segs=10, mat_idx=0, smooth=True)
    # Suspended glass lift cab inside shaft at L83.5 (z=345.2..347.7m)
    _bm_cyl(bm, clx_b1, cly_b1, z_lift_b + 1.05, 0.58, 0.58, 0.10, segs=20, mat_idx=0, smooth=True)
    _bm_cyl(bm, clx_b1, cly_b1, z_lift_b + 3.45, 0.58, 0.58, 0.12, segs=20, mat_idx=0, smooth=True)
    _bm_cyl(bm, clx_b1, cly_b1, z_lift_b + 3.36, 0.44, 0.44, 0.03, segs=16, mat_idx=3, smooth=True)

    # --- D. ICONIC CURVED «ПОЧТА РОССИИ» COUNTER w/ COBALT-BLUE/CHROME/WHITE TRIANGLE MOSAIC + MAILBOX (ref_li_12!) ---
    def _build_russian_post_counter(z_fl, ang_center, add_text_label=False):
        r_core_f = lg.get_core_radius(z_fl)
        r_cnt = r_core_f + 0.54
        n_c = 16
        arc_half = 0.145
        c_pts = [
            Vector((r_cnt * math.cos(ang_center - arc_half + (i / n_c) * (2.0 * arc_half)),
                    r_cnt * math.sin(ang_center - arc_half + (i / n_c) * (2.0 * arc_half)),
                    z_fl + 0.018))
            for i in range(n_c + 1)
        ]
        # Rounded sculpted satin-silver curved counter hull (ref_li_12: tapered bottom plinth + rounded pill belly + crisp top!)
        _bm_ribbon_wall(bm, c_pts, 0.24, z_fl + 0.018, z_fl + 0.12, mat_wall=4, smooth=True, round_caps=True)
        _bm_ribbon_wall(bm, c_pts, 0.34, z_fl + 0.12, z_fl + 0.48, mat_wall=0, smooth=True, round_caps=True)
        _bm_ribbon_wall(bm, c_pts, 0.38, z_fl + 0.48, z_fl + 0.94, mat_wall=0, smooth=True, round_caps=True)
        _bm_ribbon_wall(bm, c_pts, 0.35, z_fl + 0.94, z_fl + 1.04, mat_wall=2, smooth=True, round_caps=True)

        # Physical inlaid cobalt-blue (mat 10), mirror-chrome (mat 11) & white Corian (mat 2) equilateral triangles on front belly (ref_li_12!)
        r_tri_f = r_cnt + 0.392
        tri_cols = 12
        for row_t, z_r0, z_r1 in ((0, z_fl + 0.16, z_fl + 0.46), (1, z_fl + 0.48, z_fl + 0.78), (2, z_fl + 0.78, z_fl + 0.98)):
            for ti in range(tri_cols):
                # Keep central front panel open for crisp "ПОЧТА РОССИИ" lettering (ref_li_12!)
                if row_t == 1 and 5 <= ti <= 9:
                    continue
                if row_t == 2 and 5 <= ti <= 8:
                    continue
                at0 = ang_center - arc_half * 0.92 + (ti / tri_cols) * (arc_half * 1.84)
                at1 = ang_center - arc_half * 0.92 + ((ti + 1) / tri_cols) * (arc_half * 1.84)
                atm = 0.5 * (at0 + at1)
                m_tri = (10, 11, 2, 10, 0)[(ti * 3 + row_t * 2) % 5]
                va = bm.verts.new((r_tri_f * math.cos(at0), r_tri_f * math.sin(at0), z_r0))
                vb = bm.verts.new((r_tri_f * math.cos(at1), r_tri_f * math.sin(at1), z_r0))
                vc = bm.verts.new((r_tri_f * math.cos(atm), r_tri_f * math.sin(atm), z_r1))
                ft_u = bm.faces.new((va, vb, vc))
                ft_u.material_index = m_tri
                ft_u.smooth = False
                if ti + 1 < tri_cols and not (row_t == 1 and 4 <= ti <= 9):
                    at2 = ang_center - arc_half * 0.92 + ((ti + 1.5) / tri_cols) * (arc_half * 1.84)
                    m_dn = (11, 10, 2, 10)[(ti + row_t * 3) % 4]
                    vd = bm.verts.new((r_tri_f * math.cos(atm), r_tri_f * math.sin(atm), z_r1))
                    ve = bm.verts.new((r_tri_f * math.cos(at1), r_tri_f * math.sin(at1), z_r0))
                    vf = bm.verts.new((r_tri_f * math.cos(at2), r_tri_f * math.sin(at2), z_r1))
                    ft_d = bm.faces.new((vd, ve, vf))
                    ft_d.material_index = m_dn
                    ft_d.smooth = False

        # Iconic Royal-Blue Russian Post Mailbox sitting atop the counter + acrylic postcard standees (ref_li_12!)
        ang_mb = ang_center - 0.025
        r_mb = r_cnt + 0.04
        mbx, mby = r_mb * math.cos(ang_mb), r_mb * math.sin(ang_mb)
        _bm_box(bm, mbx, mby, z_fl + 1.34, 0.30, 0.42, 0.58, rot_z=ang_mb, mat_idx=10)
        _bm_box(bm, mbx + 0.03 * math.cos(ang_mb), mby + 0.03 * math.sin(ang_mb), z_fl + 1.64, 0.36, 0.46, 0.065, rot_z=ang_mb, mat_idx=10)
        _bm_box(bm, mbx + 0.155 * math.cos(ang_mb), mby + 0.155 * math.sin(ang_mb), z_fl + 1.54, 0.02, 0.28, 0.035, rot_z=ang_mb, mat_idx=4)
        # White double-headed eagle coat-of-arms relief badge on mailbox front
        _bm_cyl(bm, mbx + 0.158 * math.cos(ang_mb), mby + 0.158 * math.sin(ang_mb), z_fl + 1.32, 0.085, 0.085, 0.016, segs=12, rot_y=math.pi * 0.5, rot_z=ang_mb, mat_idx=2, smooth=True)
        for st_off in (-0.075, +0.065):
            as_t = ang_center + st_off
            _bm_box(bm, r_cnt * math.cos(as_t), r_cnt * math.sin(as_t), z_fl + 1.19, 0.04, 0.22, 0.30, rot_y=0.14, rot_z=as_t, mat_idx=2)

        if add_text_label:
            # Raised crisp white 3D "ПОЧТА РОССИИ" counter text (named without l83/obs_/observation_ for L83_01!)
            sign_nm = f"Lakhta_Post_Counter_Text_F{int(round(z_fl))}"
            if sign_nm in bpy.data.objects:
                bpy.data.objects.remove(bpy.data.objects[sign_nm], do_unlink=True)
            t_ang = ang_center + 0.035
            r_txt = r_cnt + 0.405
            tc = bpy.data.curves.new(name=sign_nm, type='FONT')
            tc.body = "ПОЧТА РОССИИ"
            tc.align_x = 'CENTER'
            tc.align_y = 'CENTER'
            tc.size = 0.175
            tc.extrude = 0.008
            tobj = bpy.data.objects.new(sign_nm, tc)
            tobj.location = (r_txt * math.cos(t_ang), r_txt * math.sin(t_ang), z_fl + 0.64)
            tobj.rotation_euler = (math.pi * 0.5, 0.0, t_ang + math.pi * 0.5)
            tobj.data.materials.append(m_list[2])
            col.objects.link(tobj)

    # Hero «ПОЧТА РОССИИ» counter on L83 Bay k=1 (visible right along curved core in p2_11 & s34_prev_obs_83f!) + L84 Bay k=1!
    _build_russian_post_counter(82 * 4.20, lg.get_twist_angle(82 * 4.20 + 0.5) + 1 * (2.0 * math.pi / 5.0) + 0.07, add_text_label=True)
    _build_russian_post_counter(83 * 4.20, lg.get_twist_angle(83 * 4.20 + 0.5) + 1 * (2.0 * math.pi / 5.0) + 0.07, add_text_label=True)

    # --- E. L83 & L84 SCULPTED VIEWING BENCHES, 5 BRASS/CHROME PANORAMIC BINOCULARS & DARK-BEZEL COMPASS LECTERNS ---
    for fl_idx, has_scope in ((82, True), (83, False)):
        z_fl = fl_idx * 4.20
        th_fl = lg.get_twist_angle(z_fl + 0.5)
        r_bench = 10.95 if fl_idx == 82 else 10.65
        for k in range(5):
            ang = th_fl + k * (2.0 * math.pi / 5.0)
            if k == 0:
                r_split = 10.85 if fl_idx == 82 else 10.55
                for d_ang in (-0.175, +0.175):
                    a_sub = ang + d_ang
                    bx, by = r_split * math.cos(a_sub), r_split * math.sin(a_sub)
                    _bm_box(bm, bx, by, z_fl + 0.17, 0.50, 0.90, 0.30, rot_z=a_sub, mat_idx=2, smooth=True)
                    _bm_box(bm, bx, by, z_fl + 0.03, 0.44, 0.84, 0.024, rot_z=a_sub, mat_idx=4)
                    for sl_i in range(4):
                        s_off = -0.17 + sl_i * 0.115
                        _bm_box(bm, bx + s_off * math.cos(a_sub), by + s_off * math.sin(a_sub),
                                z_fl + 0.37, 0.09, 0.96, 0.055, rot_z=a_sub, mat_idx=1)
            elif k == 1:
                # Bay k=1 has the curved Russian Post counter along inner core -> place sleek viewing bench smoothly outward clear of p2_11!
                a_b1 = ang - 0.04
                bx, by = (r_bench + 1.45) * math.cos(a_b1), (r_bench + 1.45) * math.sin(a_b1)
                _bm_box(bm, bx, by, z_fl + 0.17, 0.50, 1.85, 0.30, rot_z=a_b1, mat_idx=2, smooth=True)
                _bm_box(bm, bx, by, z_fl + 0.03, 0.44, 1.78, 0.024, rot_z=a_b1, mat_idx=4)
                for sl_i in range(4):
                    s_off = -0.17 + sl_i * 0.115
                    _bm_box(bm, bx + s_off * math.cos(a_b1), by + s_off * math.sin(a_b1),
                            z_fl + 0.37, 0.09, 1.92, 0.055, rot_z=a_b1, mat_idx=1)
            else:
                bx, by = r_bench * math.cos(ang), r_bench * math.sin(ang)
                _bm_box(bm, bx, by, z_fl + 0.17, 0.52, 2.05, 0.30, rot_z=ang, mat_idx=2, smooth=True)
                _bm_box(bm, bx, by, z_fl + 0.03, 0.46, 1.98, 0.024, rot_z=ang, mat_idx=4)
                for sl_i in range(4):
                    s_off = -0.18 + sl_i * 0.12
                    _bm_box(bm, bx + s_off * math.cos(ang), by + s_off * math.sin(ang),
                            z_fl + 0.37, 0.095, 2.15, 0.055, rot_z=ang, mat_idx=1)
                for end_s in (-1.04, +1.04):
                    ex = bx - end_s * math.sin(ang)
                    ey = by + end_s * math.cos(ang)
                    _bm_box(bm, ex, ey, z_fl + 0.23, 0.56, 0.04, 0.36, rot_z=ang, mat_idx=0)

            if has_scope:
                # 5 Brass/Chrome Dual-Eyepiece Panoramic Optical Binoculars aimed toward Gazprom Arena / Park 300 / Neva Bay
                ta = ang + (0.135 if k == 0 else (0.065 if k != 1 else 0.10))
                r_scope = 13.35 if k == 1 else (12.25 if k == 0 else 12.15)
                tx, ty = r_scope * math.cos(ta), r_scope * math.sin(ta)
                _bm_cyl(bm, tx, ty, z_fl + 0.035, 0.22, 0.20, 0.04, segs=18, mat_idx=0, smooth=True)
                _bm_cyl(bm, tx - 0.24 * math.cos(ta), ty - 0.24 * math.sin(ta),
                        z_fl + 0.11, 0.16, 0.15, 0.16, segs=14, mat_idx=1, smooth=True)
                _bm_cyl(bm, tx, ty, z_fl + 0.69, 0.068, 0.052, 1.28, segs=14, mat_idx=0, smooth=True)
                _bm_box(bm, tx, ty, z_fl + 0.97, 0.14, 0.11, 0.16, rot_z=ta, mat_idx=4)
                _bm_box(bm, tx, ty, z_fl + 1.37, 0.10, 0.24, 0.12, rot_z=ta, mat_idx=7)
                # Twin parallel chamfered brass/chrome optical barrels pointing outward (+6 deg) with dark rubber eyecups
                for b_side in (-0.075, +0.075):
                    ox_b = tx - b_side * math.sin(ta) + 0.06 * math.cos(ta)
                    oy_b = ty + b_side * math.cos(ta) + 0.06 * math.sin(ta)
                    _bm_cyl(bm, ox_b, oy_b, z_fl + 1.47, 0.042, 0.056, 0.46, segs=16,
                            rot_x=0.0, rot_y=math.radians(82.0), rot_z=ta, mat_idx=7 if (k % 2 == 1) else 0, smooth=True)
                    _bm_cyl(bm, ox_b - 0.23 * math.cos(ta), oy_b - 0.23 * math.sin(ta), z_fl + 1.44,
                            0.032, 0.036, 0.06, segs=12, rot_y=math.radians(82.0), rot_z=ta, mat_idx=4, smooth=True)

                # Slim dark-bezel wayfinding compass lectern with cobalt-blue map graphic (KILLS old blown-out white box in p2_11!)
                wa = ang + (0.19 if k == 1 else (-0.095 if k == 0 else -0.065))
                r_lec = 13.15 if k == 1 else 12.10
                wx, wy = r_lec * math.cos(wa), r_lec * math.sin(wa)
                _bm_cyl(bm, wx, wy, z_fl + 0.49, 0.04, 0.035, 0.96, segs=10, mat_idx=0, smooth=True)
                _bm_box(bm, wx, wy, z_fl + 0.99, 0.34, 0.48, 0.03, rot_y=math.radians(32.0), rot_z=wa, mat_idx=4)
                _bm_box(bm, wx, wy, z_fl + 1.005, 0.28, 0.42, 0.012, rot_y=math.radians(32.0), rot_z=wa, mat_idx=12)

    # --- F. L86 HIGH-ALTITUDE RUSSIAN POST KIOSK (z=357.0m, Bay k=2) ---
    z_l86 = 85 * 4.20
    ang_p86 = lg.get_twist_angle(z_l86 + 0.5) + 2 * (2.0 * math.pi / 5.0)
    _build_russian_post_counter(z_l86, ang_p86, add_text_label=False)

    face_smooth = [
        True, False, True, False, False, True, True, True,
        True, False, False, False, False, False,
    ]
    obj = _new_obj_from_bmesh("Lakhta_Observation_Deck_Amenities", bm, m_list, col, face_smooth=face_smooth)
    obj["zone"] = "OBSERVATION_AMENITIES"

    # Subtle warm 3800K recessed architectural gallery wash on L83 Bay k=1 & Bay k=0 (visible_camera=False)
    ang_b1_l = th_l83_ref + 1 * (2.0 * math.pi / 5.0)
    _add_interior_light(col, "Lakhta_IntLight_Obs83_PostWash", (11.2 * math.cos(ang_b1_l + 0.05), 11.2 * math.sin(ang_b1_l + 0.05), 82 * 4.20 + 3.55),
                        energy=480.0, color=(1.0, 0.95, 0.87), size=3.2, size_y=2.2, spread_deg=115.0)
    return obj


def build_all_visitor_zones(parent_col, mats):
    """Master builder for all Phase 4 authentic public visitor interiors."""
    ent_wc = build_visitor_entrance13_and_wc(parent_col, mats)
    exc = build_excursion_hall_3f_4f(parent_col, mats)
    mfb_pl = build_mfb_atrium_and_planetarium_interior(parent_col, mats)
    obs_am = build_observation_deck_amenities(parent_col, mats)
    return {
        "visitor_entrance_wc": ent_wc,
        "visitor_excursion": exc,
        "visitor_planetarium_interior": mfb_pl,
        "visitor_obs_amenities": obs_am,
    }
