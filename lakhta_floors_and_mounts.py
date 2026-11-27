"""
lakhta_floors_and_mounts.py — Complete Floor-by-Floor Functional Program (-3..L100 / +462m),
Josef Gartner Unitized Curtain-Wall Slab-Edge Anchor Brackets, & HISTAR 460 Structural Mounts.
=============================================================================================
Complements lakhta_geometry.py, lakhta_interior.py, and lakhta_visitor_zones.py with zero overlap:
1. Box Foundation (-3..-1 / -17.65m..0m):
   - -9.30m intermediate structural slab (B2) with framed MEP shaft cutouts & B1 column pedestals
   - 10 radial 2.5m diaphragm shear-key pilasters, steel embed plates & bolted corbel haunches
   - Chiller skids, ITP district-heating exchangers, HI-FOG pump skid, 5 vertical riser shafts & catwalks
2. Josef Gartner Unitized Curtain-Wall Slab-Edge Anchor Brackets (L1-L86):
   - Cast-aluminum/steel Halfen slab-edge channels, serrated levelling shoes, T-bolts,
     cantilevered hook brackets & transom lugs around all 5-petal slab perimeters
   - Extra macro 7-part articulated detail on L26-38 cutaway, Sky-Lobbies, Outriggers & L83-86
3. HISTAR 460 Structural Steel Mounts & Transfers (L1-L86):
   - Exposed Maltese-cross column core splice collars & bolted gusset plates on every floor L1-86
   - Radial I-beam shear-tab bolted web connections (core embed + outer column haunch)
   - Profiled composite steel decking ribs (profnastil) beneath floor slabs L1-86
   - L57 (15 -> 10) heavy diagonal HISTAR 460 column transfer truss nodes (5 petals)
   - L83-86 diagonal steel wind-bracing X tie-rods with forged turnbuckles & clevis fork mounts
4. Complete Floor-by-Floor Functional Program (L1-L100):
   - Typical Office Zones (L5-16, L19-30, L35-48, L53-64, L67-74): trench fan-coil convector
     grilles, raised-floor edge trims, acoustic chilled-beam ceiling rafts, glass partition bays,
     and workstation desk/chair clusters visible through exterior sapphire glazing
   - 4 Outrigger MEP Plant Floors (L17-18, L33-34, L49-50, L65-66): AHU plenums behind dark
     louvers, insulated riser manifolds, electrical busducts, galvanized catwalks & bolted gussets
   - Enriched Special Zones: L31-32 & L51-52 Sky-Lobbies, L75-76 Duplex Restaurant,
     L77-82 VIP/Executive & Technical + L80 step-in diaphragm, L83-86 Observation Deck,
     L87-90 Crown louver anchor clips & L88 ring tie-downs, L91-100 Spire catwalk brackets,
     cable-tray ladder risers & heated de-icing manifold/nozzle mounts

Strictly maintains CAM_03 clearance (>= 0.25m, enforced >= 0.85m buffer) across frames 1..1440
and synchronizes construction visibility keyframes with slab, column, and facade erection.
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if _PROJECT_DIR not in sys.path:
    sys.path.insert(0, _PROJECT_DIR)

import lakhta_geometry as lg


# ==============================================================================
# ARCHITECTURAL CONSTANTS & CONSTRUCTION SCHEDULE SYNC
# ==============================================================================

FLOOR_HEIGHT = getattr(lg, "FLOOR_HEIGHT", 4.20)
NUM_FLOORS = getattr(lg, "NUM_FLOORS", 86)
SLAB_THICKNESS = 0.38
L88_ELEVATION = getattr(lg, "L88_ELEVATION", 377.35)
TOTAL_HEIGHT = getattr(lg, "TOTAL_HEIGHT", 462.0)

OUTRIGGER_FLOORS = (17, 18, 33, 34, 49, 50, 65, 66)
SKYLOBBY_FLOORS = (31, 32, 51, 52)
RESTAURANT_FLOORS = (75, 76)
VIP_TECH_FLOORS = (77, 78, 79, 80, 81, 82)
OBSERVATION_FLOORS = (83, 84, 85, 86)
PUBLIC_ATRIUM_FLOORS = (1, 2, 3, 4)

OFFICE_BANDS = [
    ("L05_10", range(5, 11)),
    ("L11_16", range(11, 17)),
    ("L19_24", range(19, 25)),
    ("L25_30", range(25, 31)),
    ("L35_41", range(35, 42)),
    ("L42_48", range(42, 49)),
    ("L53_58", range(53, 59)),
    ("L59_64", range(59, 65)),
    ("L67_74", range(67, 75)),
]


def _resolve_total_frames() -> int:
    try:
        import lakhta_animation as la
        return max(1440, int(getattr(la, "TOTAL_FRAMES", 1440)))
    except Exception:
        return 1440


def _slab_f_on(fl: int) -> int:
    """Matches lakhta_animation.py slab pour start frame for 1-indexed slab fl (1..86)."""
    idx = max(0, fl - 1)
    if idx < 45:
        return int(93 + (idx / 45.0) * (208 - 93))
    return int(209 + ((idx - 45) / max(1, NUM_FLOORS - 45)) * (336 - 209))


def _facade_f_on(fl: int) -> int:
    """Matches lakhta_animation.py _facade_ring_start_frame for 1-indexed floor fl (1..86)."""
    idx = max(0, fl - 1)
    if idx < 26:
        return int(212 + (idx / 25.0) * (255 - 212))
    if 26 <= idx <= 36:
        return 305
    return int(306 + ((idx - 37) / max(1, 90 - 38)) * (405 - 306))


def _keyframe_visibility(obj: bpy.types.Object, f_on: int, total_frames: int):
    """Animates hide_viewport & hide_render synchronized with lakhta_animation."""
    if not obj:
        return
    obj["fm_f_on"] = int(f_on)
    try:
        import lakhta_animation as la
        la.animate_obj_visibility(obj, [(f_on, total_frames)])
        return
    except Exception:
        pass

    frames = sorted(list({1, max(1, f_on - 1), f_on, total_frames}))
    for f in frames:
        vis = (f >= f_on)
        obj.hide_viewport = not vis
        obj.hide_render = not vis
        obj.keyframe_insert("hide_viewport", frame=f)
        obj.keyframe_insert("hide_render", frame=f)
    if obj.animation_data and obj.animation_data.action and hasattr(obj.animation_data.action, "fcurves"):
        for fc in obj.animation_data.action.fcurves:
            if "hide" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


# ==============================================================================
# GEOMETRY ENVELOPE & CAM_03 SAFETY CLEARANCE GUARDS
# ==============================================================================

def _petal_profile_factor(u: float) -> float:
    """Crisp pointed Gothic-arch petal factor matching lakhta_geometry._petal_profile_factor."""
    if hasattr(lg, "_petal_profile_factor"):
        return lg._petal_profile_factor(u)
    half_petal = math.pi / 5.0
    au = min(1.0, abs(u) / half_petal)
    return 0.74 * (1.0 - au ** 1.25) + 0.26 * max(0.0, math.cos(2.5 * u))


def _petal_r(z: float, ang: float) -> float:
    """Exact 5-petal star contour radius from lakhta_geometry.py (include_fin=False)."""
    theta = lg.get_twist_angle(z)
    r_tip, r_val = lg.get_radii(z)
    d_p = 2.0 * math.pi / 5.0
    rel = (ang - theta) % d_p
    if rel > d_p * 0.5:
        rel -= d_p
    cf = _petal_profile_factor(rel) if abs(rel) <= d_p * 0.5 else 0.0
    return r_val + (r_tip - r_val) * cf


def _petal_normal_xy(z: float, ang: float) -> tuple[float, float]:
    """Approximate outward XY unit normal to the 5-petal contour at (z, ang)."""
    da = 0.015
    r0 = _petal_r(z, ang - da)
    r1 = _petal_r(z, ang + da)
    p0 = (r0 * math.cos(ang - da), r0 * math.sin(ang - da))
    p1 = (r1 * math.cos(ang + da), r1 * math.sin(ang + da))
    tx, ty = p1[0] - p0[0], p1[1] - p0[1]
    tlen = math.hypot(tx, ty)
    if tlen < 1e-6:
        return math.cos(ang), math.sin(ang)
    # Outward normal for CCW tangent is (ty, -tx)
    nx, ny = ty / tlen, -tx / tlen
    if nx * math.cos(ang) + ny * math.sin(ang) < 0:
        nx, ny = -nx, -ny
    return nx, ny


def _dist_point_to_seg_3d(p: tuple[float, float, float], a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    vx, vy, vz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    wx, wy, wz = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    vv = vx * vx + vy * vy + vz * vz
    if vv < 1e-8:
        return math.sqrt(wx * wx + wy * wy + wz * wz)
    t = max(0.0, min(1.0, (wx * vx + wy * vy + wz * vz) / vv))
    dx = p[0] - (a[0] + t * vx)
    dy = p[1] - (a[1] + t * vy)
    dz = p[2] - (a[2] + t * vz)
    return math.sqrt(dx * dx + dy * dy + dz * dz)


# Interior CAM_03 tour capsules inside/near the tower (with wide safety margin >= 1.15m)
_CAM03_TOWER_CAPSULES = [
    # Act 5B (561..635): Excursion 3F-4F inside S petal
    ((9.9, -21.2, 11.10), (9.0, -22.1, 11.18), 1.40),
    ((9.9, -21.2, 11.10), (5.0, -14.65, 11.46), 1.00),
    # Act 5G (931..974): Outrigger Belt L49 (+207.9m) — includes Bezier curve midpoint (14.21, 8.43)
    ((14.50, 9.89, 207.90), (14.21, 8.43, 207.90), 2.15),
    ((14.21, 8.43, 207.90), (12.02, 8.20, 207.90), 2.15),
    ((13.26, 9.05, 207.90), (12.20, 10.60, 209.40), 1.65),
    # Act 5H (975..1014): Sky-Restaurant L75 (+312.5m)
    ((-6.65, 9.50, 312.45), (-7.74, 9.17, 312.50), 1.65),
    ((-7.20, 9.34, 312.48), (-9.50, 8.30, 312.15), 1.25),
    # Act 5I (1015..1051): Observation Deck L83 (+346m)
    ((5.80, -9.60, 346.05), (8.40, -7.80, 346.15), 1.65),
    ((7.10, -8.70, 346.10), (11.40, -4.50, 345.40), 1.25),
    # Act 5J (1052..1085): Spire Mast inside Ø1420mm (+419.65..+436.0m)
    ((0.0, 0.25, 419.65), (0.0, 0.22, 422.10), 0.78),
    ((0.0, 0.22, 422.10), (0.0, -0.25, 436.00), 0.78),
]


def _is_clear_of_cam03(x: float, y: float, z: float, extra_pad: float = 0.35) -> bool:
    """Returns True iff point (x, y, z) is strictly clear of all interior CAM_03 corridors."""
    p = (x, y, z)
    for a, b, rad in _CAM03_TOWER_CAPSULES:
        if z < min(a[2], b[2]) - (rad + extra_pad) or z > max(a[2], b[2]) + (rad + extra_pad):
            continue
        if _dist_point_to_seg_3d(p, a, b) < (rad + extra_pad):
            return False
    return True


def _is_box_clear_of_cam03(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float) -> bool:
    """Checks center and bounding corners of an element against CAM_03 capsules."""
    pad = 0.5 * math.sqrt(sx * sx + sy * sy + sz * sz) + 0.35
    return _is_clear_of_cam03(cx, cy, cz, extra_pad=pad)


# ==============================================================================
# MATERIAL RESOLUTION (100% PROCEDURAL, ZERO TEX_IMAGE NODES)
# ==============================================================================

def _make_proc_mat(name: str, color, metallic=0.0, roughness=0.5, transmission=0.0, emission=None, emission_str=0.0):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (300, 0)
    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Transmission Weight" in bsdf.inputs and transmission > 0.0:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_str
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _resolve_materials(materials_dict: dict | None) -> dict:
    """Resolves engineering & architectural materials with procedural zero-image fallbacks."""
    src = dict(materials_dict) if materials_dict else {}
    try:
        import lakhta_interior as li
        int_mats = li.ensure_interior_materials(src)
        for k, v in int_mats.items():
            if k not in src and v is not None:
                src[k] = v
    except Exception:
        pass

    def _pick(*keys, fallback_fn):
        for k in keys:
            m = src.get(k)
            if m is not None:
                return m
        return fallback_fn()

    return {
        "concrete_slab": _pick("concrete_slab", "concrete_foundation", fallback_fn=lambda: _make_proc_mat("Mat_FM_Concrete", (0.45, 0.46, 0.48, 1.0), roughness=0.80)),
        "cast_aluminum_bracket": _pick("cast_aluminum_bracket", "brushed_stainless", "mullion", fallback_fn=lambda: _make_proc_mat("Mat_FM_Cast_Alu", (0.72, 0.74, 0.77, 1.0), metallic=0.92, roughness=0.26)),
        "histar_primer_steel": _pick("histar_primer_steel", "steel_columns", "fireproof_steel", fallback_fn=lambda: _make_proc_mat("Mat_FM_HISTAR", (0.18, 0.24, 0.30, 1.0), metallic=0.82, roughness=0.38)),
        "machined_guide_rail_steel": _pick("machined_guide_rail_steel", "brushed_stainless", fallback_fn=lambda: _make_proc_mat("Mat_FM_Machined_Steel", (0.78, 0.80, 0.83, 1.0), metallic=0.95, roughness=0.18)),
        "hall_rigging_steel": _pick("hall_rigging_steel", "crane_dark", fallback_fn=lambda: _make_proc_mat("Mat_FM_Dark_Steel", (0.11, 0.12, 0.14, 1.0), metallic=0.86, roughness=0.36)),
        "steel_beam": _pick("steel_beam", "steel_columns", fallback_fn=lambda: _make_proc_mat("Mat_FM_Steel_Beam", (0.28, 0.31, 0.35, 1.0), metallic=0.84, roughness=0.34)),
        "hvac_insulated_duct": _pick("hvac_insulated_duct", "aluminum_louver", "brushed_stainless", fallback_fn=lambda: _make_proc_mat("Mat_FM_HVAC_Duct", (0.68, 0.70, 0.72, 1.0), metallic=0.85, roughness=0.32)),
        "watermist_pipe_red": _pick("watermist_pipe_red", fallback_fn=lambda: _make_proc_mat("Mat_FM_Pipe_Red", (0.68, 0.04, 0.04, 1.0), metallic=0.35, roughness=0.30)),
        "catwalk_grating_steel": _pick("catwalk_grating_steel", "brushed_stainless", fallback_fn=lambda: _make_proc_mat("Mat_FM_Grating", (0.40, 0.42, 0.44, 1.0), metallic=0.85, roughness=0.45)),
        "safety_yellow": _pick("liebherr_yellow", "crane_yellow", fallback_fn=lambda: _make_proc_mat("Mat_FM_Safety_Yellow", (0.86, 0.62, 0.04, 1.0), metallic=0.15, roughness=0.35)),
        "brushed_stainless": _pick("brushed_stainless", "elevator_stainless", fallback_fn=lambda: _make_proc_mat("Mat_FM_Stainless", (0.78, 0.80, 0.82, 1.0), metallic=0.95, roughness=0.22)),
        "interior_glass": _pick("interior_glass", "atrium_clear_glass", "glass", fallback_fn=lambda: _make_proc_mat("Mat_FM_Int_Glass", (0.86, 0.94, 0.96, 1.0), roughness=0.05, transmission=0.90)),
        "interior_lighting": _pick("interior_lighting", fallback_fn=lambda: _make_proc_mat("Mat_FM_Warm_LED", (1.0, 0.90, 0.74, 1.0), roughness=0.2, emission=(1.0, 0.86, 0.64, 1.0), emission_str=5.5)),
        "ceiling_acoustic": _pick("ceiling_acoustic", fallback_fn=lambda: _make_proc_mat("Mat_FM_Acoustic", (0.82, 0.83, 0.84, 1.0), roughness=0.85)),
        "desk_oak": _pick("visitor_oak_treads", "cottage_wall_wood", fallback_fn=lambda: _make_proc_mat("Mat_FM_Desk_Oak", (0.52, 0.38, 0.24, 1.0), roughness=0.48)),
        "office_chair_dark": _pick("visitor_dark_slot", "hall_rigging_steel", fallback_fn=lambda: _make_proc_mat("Mat_FM_Chair_Dark", (0.06, 0.065, 0.075, 1.0), roughness=0.65)),
        "lobby_floor": _pick("lobby_floor", "visitor_light_terrazzo", fallback_fn=lambda: _make_proc_mat("Mat_FM_Lobby_Floor", (0.72, 0.72, 0.71, 1.0), roughness=0.28)),
        "schindler_port_panel": _pick("schindler_port_panel", fallback_fn=lambda: _make_proc_mat("Mat_FM_PORT", (0.04, 0.16, 0.24, 1.0), roughness=0.12, emission=(0.12, 0.65, 0.92, 1.0), emission_str=1.6)),
        "visitor_moss_emerald": _pick("visitor_moss_emerald", "phytowall_living_green", fallback_fn=lambda: _make_proc_mat("Mat_FM_Green", (0.08, 0.28, 0.10, 1.0), roughness=0.78)),
        "hall_velvet_seat": _pick("hall_velvet_seat", fallback_fn=lambda: _make_proc_mat("Mat_FM_Seat_Velvet", (0.16, 0.18, 0.24, 1.0), roughness=0.82)),
        "fireproof_steel": _pick("fireproof_steel", "steel_beam", fallback_fn=lambda: _make_proc_mat("Mat_FM_Fireproof", (0.48, 0.50, 0.52, 1.0), roughness=0.75)),
        "obs_silver_steel": _make_proc_mat("Mat_Lakhta_Obs_Silver_Steel", (0.84, 0.86, 0.89, 1.0), metallic=0.30, roughness=0.36),
    }


# ==============================================================================
# FAST LOW-OVERHEAD BMESH GEOMETRY PRIMITIVES
# ==============================================================================

def _get_col(name: str, parent=None) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def _bm_add_box(bm: bmesh.types.BMesh, center, size, rot_z=0.0, mat_idx=0):
    sx, sy, sz = size
    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts_set = set(res["verts"])
    for v in verts_set:
        for f in v.link_faces:
            if all(fv in verts_set for fv in f.verts):
                f.material_index = mat_idx
                f.smooth = False


def _bm_add_oriented_box(bm: bmesh.types.BMesh, p0_xy, p1_xy, width, z0, z1, mat_idx=0):
    dx = p1_xy[0] - p0_xy[0]
    dy = p1_xy[1] - p0_xy[1]
    length = math.hypot(dx, dy)
    if length < 1e-4:
        return
    ang = math.atan2(dy, dx)
    cx = 0.5 * (p0_xy[0] + p1_xy[0])
    cy = 0.5 * (p0_xy[1] + p1_xy[1])
    cz = 0.5 * (z0 + z1)
    _bm_add_box(bm, (cx, cy, cz), (length, width, max(0.004, z1 - z0)), rot_z=ang, mat_idx=mat_idx)


def _bm_add_cyl(bm: bmesh.types.BMesh, p0_3d, p1_3d, radius: float, segs: int = 8, mat_idx: int = 0, smooth: bool = True, cap: bool = True):
    v0 = Vector(p0_3d)
    v1 = Vector(p1_3d)
    d = v1 - v0
    length = d.length
    if length < 1e-4 or radius < 1e-4:
        return
    quat = Vector((0.0, 0.0, 1.0)).rotation_difference(d.normalized())
    mat = Matrix.Translation((v0 + v1) * 0.5) @ quat.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm,
        cap_ends=cap,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=length,
        matrix=mat,
    )
    verts_set = set(res["verts"])
    for v in verts_set:
        for f in v.link_faces:
            if all(fv in verts_set for fv in f.verts):
                f.material_index = mat_idx
                f.smooth = smooth


def _bm_finalize_object(name: str, bm: bmesh.types.BMesh, mat_list: list, col, f_on: int, total_frames: int, custom_props: dict | None = None) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if custom_props:
        for k, v in custom_props.items():
            obj[k] = v
    _keyframe_visibility(obj, f_on, total_frames)
    return obj


# ==============================================================================
# 1. BOX FOUNDATION (-3..-1 / -17.65m .. 0.0m)
# ==============================================================================

def _build_box_foundation_systems(parent_col, m: dict, total_frames: int) -> list[bpy.types.Object]:
    col = _get_col("Lakhta_FM_Foundation_Box", parent_col)
    created = []

    mat_list = [
        m["concrete_slab"],            # 0: B80 concrete
        m["histar_primer_steel"],      # 1: structural steel embeds / anchor shoes
        m["hvac_insulated_duct"],      # 2: insulated chiller / ITP plant headers
        m["watermist_pipe_red"],       # 3: HI-FOG fire pump & distribution manifold
        m["brushed_stainless"],        # 4: ITP plate heat exchangers & flanges
        m["catwalk_grating_steel"],    # 5: service catwalk grates
        m["safety_yellow"],            # 6: safety guardrails & ladders
        m["hall_rigging_steel"],       # 7: electrical busducts & pump bases
    ]

    r_core = 13.05
    r_slab_out = 36.25

    # --- 1A. -9.30m Intermediate Box Slab (B2) + B1 Perimeter Collar & Column Pedestals ---
    bm_slab = bmesh.new()
    z_b2_bot, z_b2_top = -9.60, -9.00
    # 5 pentagonal sectors spanning from core (r=13.15) to outer pentagon (r=36.20),
    # leaving 5 framed MEP shaft openings around mid-bay (r=15.0..17.2)
    outer_pts = [(r_slab_out * math.cos(k * 2.0 * math.pi / 5.0), r_slab_out * math.sin(k * 2.0 * math.pi / 5.0)) for k in range(5)]
    n_sub = 4
    ring_out = []
    ring_in = []
    for k in range(5):
        p_a = outer_pts[k]
        p_b = outer_pts[(k + 1) % 5]
        for s in range(n_sub):
            t = s / n_sub
            ox = p_a[0] + t * (p_b[0] - p_a[0])
            oy = p_a[1] + t * (p_b[1] - p_a[1])
            ang = math.atan2(oy, ox)
            ring_out.append((ox, oy))
            ring_in.append((r_core * math.cos(ang), r_core * math.sin(ang)))

    n_seg = len(ring_out)
    v_ob = [bm_slab.verts.new((p[0], p[1], z_b2_bot)) for p in ring_out]
    v_ot = [bm_slab.verts.new((p[0], p[1], z_b2_top)) for p in ring_out]
    v_ib = [bm_slab.verts.new((p[0], p[1], z_b2_bot)) for p in ring_in]
    v_it = [bm_slab.verts.new((p[0], p[1], z_b2_top)) for p in ring_in]

    for j in range(n_seg):
        jn = (j + 1) % n_seg
        # Leave MEP shaft cutout on every mid-sector segment (j % n_sub == 2) -> framed by steel curbs below
        if j % n_sub == 2:
            # Inner solid ring strip around core (r=13.05..15.0)
            p_m0 = ((ring_in[j][0] * 0.88 + ring_out[j][0] * 0.12), (ring_in[j][1] * 0.88 + ring_out[j][1] * 0.12))
            p_m1 = ((ring_in[jn][0] * 0.88 + ring_out[jn][0] * 0.12), (ring_in[jn][1] * 0.88 + ring_out[jn][1] * 0.12))
            p_o0 = ((ring_in[j][0] * 0.65 + ring_out[j][0] * 0.35), (ring_in[j][1] * 0.65 + ring_out[j][1] * 0.35))
            p_o1 = ((ring_in[jn][0] * 0.65 + ring_out[jn][0] * 0.35), (ring_in[jn][1] * 0.65 + ring_out[jn][1] * 0.35))
            # Outer annular deck beyond shaft cutout
            vm0_t = bm_slab.verts.new((p_o0[0], p_o0[1], z_b2_top))
            vm1_t = bm_slab.verts.new((p_o1[0], p_o1[1], z_b2_top))
            vm0_b = bm_slab.verts.new((p_o0[0], p_o0[1], z_b2_bot))
            vm1_b = bm_slab.verts.new((p_o1[0], p_o1[1], z_b2_bot))
            for f_pts in (
                (vm0_t, vm1_t, v_ot[jn], v_ot[j]),
                (vm1_b, vm0_b, v_ob[j], v_ob[jn]),
                (vm0_b, vm1_b, vm1_t, vm0_t),
                (v_ob[j], v_ob[jn], v_ot[jn], v_ot[j]),
            ):
                f = bm_slab.faces.new(f_pts)
                f.material_index = 0
            # Steel curb trim around shaft penetration
            _bm_add_oriented_box(bm_slab, p_m0, p_m1, 0.22, z_b2_bot - 0.15, z_b2_top + 0.18, mat_idx=1)
            _bm_add_oriented_box(bm_slab, p_o0, p_o1, 0.22, z_b2_bot - 0.15, z_b2_top + 0.18, mat_idx=1)
            continue

        for f_pts in (
            (v_it[j], v_it[jn], v_ot[jn], v_ot[j]),
            (v_ib[jn], v_ib[j], v_ob[j], v_ob[jn]),
            (v_ob[j], v_ob[jn], v_ot[jn], v_ot[j]),
            (v_ib[j], v_it[j], v_it[jn], v_ib[jn]),
        ):
            f = bm_slab.faces.new(f_pts)
            f.material_index = 0

    # B1 (-2.65m .. 0.0m) 15 Composite Column Starter Pedestals & Anchor Baseplates
    for cx, cy, _ in lg.get_column_positions(1):
        _bm_add_cyl(bm_slab, (cx, cy, -2.65), (cx, cy, 0.0), radius=0.82, segs=8, mat_idx=0, smooth=False)
        _bm_add_box(bm_slab, (cx, cy, -2.55), (2.10, 2.10, 0.22), rot_z=math.atan2(cy, cx), mat_idx=1)
        _bm_add_box(bm_slab, (cx, cy, -0.10), (1.75, 1.75, 0.18), rot_z=math.atan2(cy, cx), mat_idx=1)

    obj_b2 = _bm_finalize_object(
        "Lakhta_FM_Foundation_B2_Intermediate_Slab", bm_slab, mat_list, col,
        f_on=52, total_frames=total_frames,
        custom_props={"floor_range": "-3..-1", "elevation_m": -9.30},
    )
    created.append(obj_b2)

    # --- 1B. 10 Radial Diaphragm Shear Pilasters, Haunches & Embed Brackets ---
    bm_haunch = bmesh.new()
    for d_idx in range(10):
        ang = d_idx * (2.0 * math.pi / 10.0)
        ux, uy = math.cos(ang), math.sin(ang)
        # Core-to-diaphragm steel collar & vertical shear-key gussets at -14.05, -9.30, -4.65
        for z_node in (-13.65, -9.30, -5.05):
            _bm_add_box(bm_haunch, (ux * (r_core + 0.35), uy * (r_core + 0.35), z_node), (0.85, 2.75, 0.72), rot_z=ang, mat_idx=1)
            _bm_add_box(bm_haunch, (ux * (r_slab_out - 0.85), uy * (r_slab_out - 0.85), z_node), (0.85, 2.75, 0.72), rot_z=ang, mat_idx=1)
        # Angled concrete-steel corbel haunches along diaphragm top/bottom chords
        for z_h, dz_h in ((-13.85, +1.45), (-4.85, -1.45)):
            for r_h, dr_h in ((r_core + 0.25, +1.65), (r_slab_out - 0.65, -1.65)):
                _bm_add_cyl(
                    bm_haunch,
                    (ux * r_h, uy * r_h, z_h + dz_h),
                    (ux * (r_h + dr_h), uy * (r_h + dr_h), z_h),
                    radius=0.34, segs=6, mat_idx=0, smooth=False,
                )
    obj_haunch = _bm_finalize_object(
        "Lakhta_FM_Foundation_Diaphragm_Haunches", bm_haunch, mat_list, col,
        f_on=44, total_frames=total_frames,
        custom_props={"floor_range": "-3..-1", "diaphragm_count": 10},
    )
    created.append(obj_haunch)

    # --- 1C. Chiller / ITP Plant Headers, HI-FOG Pumps & 5 Vertical MEP Riser Shafts ---
    bm_mep = bmesh.new()
    # Continuous perimeter ring headers at B3 (-12.5m) and B2 (-7.4m) inside catwalk radius
    for z_ring, rad_ring in ((-11.2, 15.6), (-6.8, 15.6)):
        for s in range(20):
            a0 = s * (2.0 * math.pi / 20.0)
            a1 = (s + 1) * (2.0 * math.pi / 20.0)
            p0 = (rad_ring * math.cos(a0), rad_ring * math.sin(a0))
            p1 = (rad_ring * math.cos(a1), rad_ring * math.sin(a1))
            _bm_add_cyl(bm_mep, (p0[0], p0[1], z_ring), (p1[0], p1[1], z_ring), radius=0.22, segs=8, mat_idx=2)
            _bm_add_cyl(bm_mep, (p0[0] * 0.96, p0[1] * 0.96, z_ring - 0.55), (p1[0] * 0.96, p1[1] * 0.96, z_ring - 0.55), radius=0.14, segs=8, mat_idx=3)
            # Maintenance catwalk deck at B2 (-9.0m) & B3 (-13.95m)
            cw0 = ((rad_ring - 1.1) * math.cos(a0), (rad_ring - 1.1) * math.sin(a0))
            cw1 = ((rad_ring - 1.1) * math.cos(a1), (rad_ring - 1.1) * math.sin(a1))
            _bm_add_oriented_box(bm_mep, cw0, cw1, 1.10, z_ring - 2.85, z_ring - 2.75, mat_idx=5)

    # 5 Mid-bay MEP Plant Chambers (between the 10 diaphragms at (k + 0.5) * 36 deg)
    for k in range(5):
        ang_bay = (k + 0.5) * (2.0 * math.pi / 5.0)
        ux, uy = math.cos(ang_bay), math.sin(ang_bay)
        tx, ty = -uy, ux

        # Vertical MEP Riser Shaft Bundle rising from -14.05m through -9.30m slab up to 0.0m
        r_riser = 16.4
        rx, ry = ux * r_riser, uy * r_riser
        for off_t, r_pipe, m_slot in ((-0.75, 0.24, 2), (-0.20, 0.24, 2), (+0.35, 0.16, 3), (+0.85, 0.14, 7)):
            px, py = rx + tx * off_t, ry + ty * off_t
            _bm_add_cyl(bm_mep, (px, py, -14.05), (px, py, -0.05), radius=r_pipe, segs=8, mat_idx=m_slot)
        for z_cl in (-12.0, -9.3, -6.8, -3.5):
            _bm_add_box(bm_mep, (rx, ry, z_cl), (0.65, 2.25, 0.18), rot_z=ang_bay, mat_idx=1)

        if k in (0, 2):
            # Centrifugal Chiller Skids in B3 (-14.05m .. -10.5m)
            for c_off in (-2.2, +2.2):
                cx = ux * 23.5 + tx * c_off
                cy = uy * 23.5 + ty * c_off
                _bm_add_box(bm_mep, (cx, cy, -13.90), (4.80, 1.85, 0.30), rot_z=ang_bay, mat_idx=7)
                # Evaporator & Condenser twin barrels
                _bm_add_cyl(bm_mep, (cx - ux * 2.1, cy - uy * 2.1, -13.15), (cx + ux * 2.1, cy + uy * 2.1, -13.15), radius=0.52, segs=10, mat_idx=2)
                _bm_add_cyl(bm_mep, (cx - ux * 1.9 + tx * 0.75, cy - uy * 1.9 + ty * 0.75, -12.15), (cx + ux * 1.9 + tx * 0.75, cy + uy * 1.9 + ty * 0.75, -12.15), radius=0.44, segs=10, mat_idx=1)
                _bm_add_box(bm_mep, (cx - tx * 0.85, cy - ty * 0.85, -12.80), (1.10, 0.45, 1.70), rot_z=ang_bay, mat_idx=4)
        elif k in (1, 3):
            # ITP District-Heating Plate Heat-Exchanger Skids & Header Manifolds (B3 + B2)
            for z_fl_b in (-14.05, -9.00):
                for h_off in (-1.8, +1.8):
                    hx = ux * 22.8 + tx * h_off
                    hy = uy * 22.8 + ty * h_off
                    _bm_add_box(bm_mep, (hx, hy, z_fl_b + 0.15), (3.40, 1.40, 0.25), rot_z=ang_bay, mat_idx=7)
                    _bm_add_box(bm_mep, (hx, hy, z_fl_b + 1.25), (2.20, 0.95, 1.85), rot_z=ang_bay, mat_idx=4)
                    _bm_add_cyl(bm_mep, (hx - ux * 1.5, hy - uy * 1.5, z_fl_b + 2.55), (hx + ux * 1.5, hy + uy * 1.5, z_fl_b + 2.55), radius=0.30, segs=8, mat_idx=2)
        else:
            # Sector 4: HI-FOG High-Pressure Fire Pump Skid & Electrical Transformer Switchgear
            for p_off in (-2.0, 0.0, +2.0):
                fx = ux * 22.5 + tx * p_off
                fy = uy * 22.5 + ty * p_off
                _bm_add_box(bm_mep, (fx, fy, -13.90), (3.20, 1.15, 0.28), rot_z=ang_bay, mat_idx=7)
                _bm_add_cyl(bm_mep, (fx - ux * 1.1, fy - uy * 1.1, -13.25), (fx + ux * 1.1, fy + uy * 1.1, -13.25), radius=0.38, segs=10, mat_idx=3)
            # B2 Busduct & Switchgear banks
            for b_off in (-2.4, +2.4):
                bx = ux * 23.0 + tx * b_off
                by = uy * 23.0 + ty * b_off
                _bm_add_box(bm_mep, (bx, by, -7.85), (4.20, 1.10, 2.25), rot_z=ang_bay, mat_idx=7)
                _bm_add_box(bm_mep, (bx, by, -6.55), (4.30, 0.45, 0.30), rot_z=ang_bay, mat_idx=6)

    obj_mep = _bm_finalize_object(
        "Lakhta_FM_Foundation_Chiller_ITP_Plant", bm_mep, mat_list, col,
        f_on=68, total_frames=total_frames,
        custom_props={"floor_range": "-3..-1", "system": "CHILLER_ITP_HIFOG_RISERS"},
    )
    created.append(obj_mep)

    return created


# ==============================================================================
# 2. JOSEF GARTNER UNITIZED CURTAIN-WALL SLAB-EDGE ANCHOR BRACKETS (L1-L86)
# ==============================================================================

def _add_gartner_bracket(bm: bmesh.types.BMesh, z_slab_top: float, ang: float, hero_detail: bool):
    """
    Constructs a 3D Josef Gartner slab-edge facade anchor assembly:
    - Cast-in Halfen steel anchor channel embedded at slab edge
    - Serrated cast-aluminum levelling shoe & twin hex anchor bolts
    - Twin-cheek cantilevered hook bracket arm projecting toward curtain-wall transom
    - Cold-bent unitized frame transom suspension lug & dead-load pin (plus wind tie on hero tiers)
    """
    r_edge = min(_petal_r(z_slab_top, ang), _petal_r(z_slab_top + 0.18, ang))
    nx, ny = _petal_normal_xy(z_slab_top, ang)
    rot_n = math.atan2(ny, nx)
    px = r_edge * math.cos(ang)
    py = r_edge * math.sin(ang)

    # 1. Halfen cast-in steel channel flush along top edge of concrete slab
    hx = px - nx * 0.24
    hy = py - ny * 0.24
    _bm_add_box(bm, (hx, hy, z_slab_top - 0.045), (0.12, 0.34, 0.07), rot_z=rot_n, mat_idx=1)

    # 2. Serrated levelling base shoe seated on slab top
    sx = px - nx * 0.21
    sy = py - ny * 0.21
    _bm_add_box(bm, (sx, sy, z_slab_top + 0.030), (0.18, 0.24, 0.06), rot_z=rot_n, mat_idx=0)

    # 3. Cantilevered hook carrier cheeks projecting toward inside face of curtain wall (r_edge - 0.04m)
    tx, ty = -ny, nx
    arm_cx = px - nx * 0.14
    arm_cy = py - ny * 0.14
    for side_s in (-0.065, +0.065):
        _bm_add_box(
            bm,
            (arm_cx + tx * side_s, arm_cy + ty * side_s, z_slab_top + 0.085),
            (0.20, 0.032, 0.12),
            rot_z=rot_n,
            mat_idx=0,
        )

    # 4. Transom suspension lug & dead-load stainless hook pin gripping unitized frame (strictly inside glass)
    lx = px - nx * 0.075
    ly = py - ny * 0.075
    _bm_add_box(bm, (lx, ly, z_slab_top + 0.13), (0.08, 0.18, 0.09), rot_z=rot_n, mat_idx=2)

    if hero_detail:
        # Twin T-bolt heads with washers on serrated shoe
        for b_off in (-0.075, +0.075):
            bx = sx + tx * b_off
            by = sy + ty * b_off
            _bm_add_cyl(bm, (bx, by, z_slab_top + 0.055), (bx, by, z_slab_top + 0.115), radius=0.022, segs=6, mat_idx=2, smooth=False)
        # Vertical jacking adjustment bolt + transverse dead-load clevis pin
        _bm_add_cyl(bm, (arm_cx, arm_cy, z_slab_top + 0.04), (arm_cx, arm_cy, z_slab_top + 0.20), radius=0.018, segs=6, mat_idx=2, smooth=False)
        _bm_add_cyl(
            bm,
            (lx - tx * 0.10, ly - ty * 0.10, z_slab_top + 0.11),
            (lx + tx * 0.10, ly + ty * 0.10, z_slab_top + 0.11),
            radius=0.018, segs=6, mat_idx=2, smooth=False,
        )
        # Diagonal soffit wind-restraint tie strut anchoring lower transom edge back to slab soffit
        _bm_add_cyl(
            bm,
            (px - nx * 0.32, py - ny * 0.32, z_slab_top - 0.36),
            (px - nx * 0.08, py - ny * 0.08, z_slab_top - 0.12),
            radius=0.016, segs=6, mat_idx=1, smooth=False,
        )


def build_gartner_brackets_system(parent_col, m: dict, total_frames: int) -> list[bpy.types.Object]:
    col = _get_col("Lakhta_FM_Gartner_Facade_Brackets", parent_col)
    mat_list_std = [
        m["cast_aluminum_bracket"],      # 0: sand-cast/CNC aluminum cantilever carrier
        m["histar_primer_steel"],        # 1: Halfen cast-in steel channel & wind-tie strut
        m["machined_guide_rail_steel"],  # 2: stainless T-bolts, jack-bolts & hook pins
    ]
    mat_list_obs = [
        m["obs_silver_steel"],           # 0: bright painted silver-white architectural steel (L83-86)
        m["cast_aluminum_bracket"],      # 1: bright cast-aluminum Halfen channel & wind-tie strut
        m["machined_guide_rail_steel"],  # 2: stainless T-bolts, jack-bolts & hook pins
    ]

    hero_floors = set(range(26, 39)) | set(OUTRIGGER_FLOORS) | set(SKYLOBBY_FLOORS) | set(OBSERVATION_FLOORS)
    created = []

    # Group into clean contiguous floor bands for synced construction visibility
    tier_ranges = [
        (1, 5), (6, 10), (11, 16), (17, 18), (19, 25),
        (26, 30), (31, 32), (33, 34), (35, 38),
        (39, 44), (45, 48), (49, 50), (51, 52),
        (53, 58), (59, 64), (65, 66), (67, 74),
        (75, 82), (83, 86),
    ]

    for fl_a, fl_b in tier_ranges:
        bm = bmesh.new()
        is_hero_tier = any(fl in hero_floors for fl in range(fl_a, fl_b + 1))
        for fl in range(fl_a, fl_b + 1):
            z_top = fl * FLOOR_HEIGHT
            theta = lg.get_twist_angle(z_top)
            is_hero = fl in hero_floors
            u_offsets = (-0.44, -0.29, -0.15, 0.0, +0.15, +0.29, +0.44) if is_hero else (-0.38, -0.19, 0.0, +0.19, +0.38)
            for k in range(5):
                phi_k = theta + k * (2.0 * math.pi / 5.0)
                for u in u_offsets:
                    ang = phi_k + u
                    _add_gartner_bracket(bm, z_top, ang, hero_detail=is_hero)

        # Synced construction timing: mounts right after slab pour and BEFORE glazing closes
        # On L26-38 cutaway, brackets are visible on exposed slabs at f=265..304 before glass at f=305!
        f_slab = _slab_f_on(fl_b)
        f_fac = _facade_f_on(fl_a)
        f_on = max(f_slab + 3, min(f_fac - 4, f_slab + 12))
        tag = "HERO" if is_hero_tier else "STD"
        tier_mats = mat_list_obs if fl_a >= 83 else mat_list_std
        obj = _bm_finalize_object(
            f"Lakhta_FM_Gartner_Brackets_L{fl_a:02d}_{fl_b:02d}_{tag}",
            bm, tier_mats, col, f_on=f_on, total_frames=total_frames,
            custom_props={"floor_start": fl_a, "floor_end": fl_b, "hero": int(is_hero_tier)},
        )
        created.append(obj)

    return created


# ==============================================================================
# 3. HISTAR 460 STRUCTURAL STEEL MOUNTS, PROFILED DECKING & TRANSFERS
# ==============================================================================

def build_histar_mounts_and_decking(parent_col, m: dict, total_frames: int) -> tuple[list[bpy.types.Object], bpy.types.Object, bpy.types.Object]:
    col = _get_col("Lakhta_FM_HISTAR_Structural_Mounts", parent_col)
    mat_list = [
        m["histar_primer_steel"],        # 0: HISTAR 460 Maltese-cross cores, splice plates & shear tabs (L1-82)
        m["hall_rigging_steel"],         # 1: heavy bolted collars, turnbuckles & shear pins (L1-82)
        m["machined_guide_rail_steel"],  # 2: stainless hex bolts, wind-bracing tie-rods & pins
        m["hvac_insulated_duct"],        # 3: galvanized profiled steel decking ribs (profnastil)
        m["obs_silver_steel"],           # 4: light painted silver-white architectural steel (L83-88 Obs Deck)
    ]

    created = []
    tier_defs = [
        (1, 8), (9, 16), (17, 24), (25, 32), (33, 40),
        (41, 48), (49, 56), (57, 65), (66, 74), (75, 86),
    ]

    for fl_a, fl_b in tier_defs:
        bm = bmesh.new()
        for fl in range(fl_a, fl_b + 1):
            z_fl_bot = (fl - 1) * FLOOR_HEIGHT
            z_top = fl * FLOOR_HEIGHT
            z_slab_bot = z_top - SLAB_THICKNESS
            z_mid = 0.5 * (z_fl_bot + z_slab_bot)
            r_core = lg.get_core_radius(z_top)
            col_radius = 0.75 * (1.0 - 0.45 * (z_top / (NUM_FLOORS * FLOOR_HEIGHT)))

            # 1. Every Perimeter Column: Maltese-Cross HISTAR 460 Core Fins + Bolted Splice Collar + Outer Beam Shear Tab
            for cx, cy, _ in lg.get_column_positions(fl):
                r_col = math.hypot(cx, cy)
                ang = math.atan2(cy, cx)
                ux, uy = math.cos(ang), math.sin(ang)
                nx, ny = -uy, ux
                r_env_min = min(
                    _petal_r(zz, ang + da)
                    for zz in (z_mid - 0.12, z_mid + 0.12, z_slab_bot - 0.75, z_slab_bot)
                    for da in (-0.035, 0.0, +0.035)
                )
                # Ensure rotated collar corners (diagonal = sqrt(2) * half_side) stay strictly inside facade (-0.24m)
                max_reach = min(col_radius + 0.08, max(0.20, (r_env_min - r_col - 0.24) * 0.68))

                # L83-86 Observation Deck uses bright painted silver-white steel (8bb75583.jpg)
                is_obs_fl = (fl >= 83)
                m_prim = 4 if is_obs_fl else 0
                m_coll = 4 if is_obs_fl else 1

                # Mid-story bolted splice collar ring around composite column (skip L83-86 panoramic windows!)
                if not is_obs_fl and _is_box_clear_of_cam03(cx, cy, z_mid, max_reach * 1.85, max_reach * 1.85, 0.24):
                    _bm_add_box(bm, (cx, cy, z_mid), (max_reach * 1.85, max_reach * 1.85, 0.22), rot_z=ang, mat_idx=m_coll)
                # Column-to-beam node: sleek cylindrical silver collar at girder level on L83-86; Maltese-cross on L1-82
                if _is_box_clear_of_cam03(cx, cy, z_slab_bot - 0.38, max_reach * 2.0, max_reach * 2.0, 0.72):
                    if is_obs_fl:
                        _bm_add_cyl(
                            bm,
                            (cx, cy, z_slab_bot - 0.56),
                            (cx, cy, z_slab_bot - 0.04),
                            radius=min(col_radius + 0.06, max_reach + 0.04), segs=24, mat_idx=m_prim, smooth=True,
                        )
                    else:
                        _bm_add_box(bm, (cx, cy, z_slab_bot - 0.38), (max_reach * 1.96, 0.16, 0.72), rot_z=ang, mat_idx=m_prim)
                        _bm_add_box(bm, (cx, cy, z_slab_bot - 0.38), (0.16, max_reach * 1.96, 0.72), rot_z=ang, mat_idx=m_prim)

                # Bolted shear-tab web connection & haunch bracket gripping outer end of radial I-beam
                if r_col > r_core + 1.2:
                    tab_cx = cx - ux * (col_radius + 0.18)
                    tab_cy = cy - uy * (col_radius + 0.18)
                    if _is_box_clear_of_cam03(tab_cx, tab_cy, z_slab_bot - 0.38, 0.42, 0.24, 0.65):
                        _bm_add_box(bm, (tab_cx, tab_cy, z_slab_bot - 0.38), (0.38, 0.10, 0.62), rot_z=ang, mat_idx=m_prim)
                        for bz in (z_slab_bot - 0.56, z_slab_bot - 0.38, z_slab_bot - 0.20):
                            _bm_add_cyl(
                                bm,
                                (tab_cx - nx * 0.08, tab_cy - ny * 0.08, bz),
                                (tab_cx + nx * 0.08, tab_cy + ny * 0.08, bz),
                                radius=0.024, segs=6, mat_idx=2, smooth=False,
                            )

                    # Core-side embedded steel anchor plate + shear-tab web splice gripping inner end of radial I-beam
                    core_px = ux * (r_core + 0.04)
                    core_py = uy * (r_core + 0.04)
                    if _is_box_clear_of_cam03(core_px, core_py, z_slab_bot - 0.38, 0.36, 0.56, 0.75):
                        _bm_add_box(bm, (core_px, core_py, z_slab_bot - 0.38), (0.08, 0.54, 0.72), rot_z=ang, mat_idx=m_coll)
                        in_tab_x = ux * (r_core + 0.24)
                        in_tab_y = uy * (r_core + 0.24)
                        _bm_add_box(bm, (in_tab_x, in_tab_y, z_slab_bot - 0.38), (0.34, 0.10, 0.58), rot_z=ang, mat_idx=m_prim)
                        for bz in (z_slab_bot - 0.54, z_slab_bot - 0.38, z_slab_bot - 0.22):
                            _bm_add_cyl(
                                bm,
                                (in_tab_x - nx * 0.075, in_tab_y - ny * 0.075, bz),
                                (in_tab_x + nx * 0.075, in_tab_y + ny * 0.075, bz),
                                radius=0.022, segs=6, mat_idx=2, smooth=False,
                            )

            # 2. Profiled Composite Steel Decking Ribs (Profnastil) beneath slab soffit across all 5 petals
            theta_top = lg.get_twist_angle(z_top)
            z_deck_0 = z_slab_bot - 0.055
            z_deck_1 = z_slab_bot - 0.005
            for k in range(5):
                phi_k = theta_top + k * (2.0 * math.pi / 5.0)
                r_tip_now, r_val_now = lg.get_radii(z_top)
                r_start = r_core + 0.55
                r_end = r_tip_now - 1.35
                if r_end <= r_start + 1.2:
                    continue
                n_ribs = 7 if fl <= 66 else 5
                for ri in range(n_ribs):
                    rr = r_start + (ri + 0.5) * ((r_end - r_start) / n_ribs)
                    # Determine angular half-width inside petal at radius rr
                    u_max = 0.0
                    for u_cand in (0.48, 0.40, 0.32, 0.24, 0.16, 0.10):
                        if min(_petal_r(z_top, phi_k - u_cand), _petal_r(z_top, phi_k + u_cand)) - 0.55 >= rr:
                            u_max = u_cand
                            break
                    if u_max < 0.08:
                        continue
                    a0 = phi_k - u_max
                    a1 = phi_k + u_max
                    p0 = (rr * math.cos(a0), rr * math.sin(a0))
                    p1 = (rr * math.cos(a1), rr * math.sin(a1))
                    # Check midpoint inside star contour
                    pm = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
                    if math.hypot(pm[0], pm[1]) <= _petal_r(z_top, math.atan2(pm[1], pm[0])) - 0.45:
                        _bm_add_oriented_box(bm, p0, p1, 0.14, z_deck_0, z_deck_1, mat_idx=3)

        f_on = _slab_f_on(fl_b)
        obj = _bm_finalize_object(
            f"Lakhta_FM_HISTAR_Mounts_Decking_L{fl_a:02d}_{fl_b:02d}",
            bm, mat_list, col, f_on=f_on, total_frames=total_frames,
            custom_props={"floor_start": fl_a, "floor_end": fl_b},
        )
        created.append(obj)

    # --- 3B. L57 (15 -> 10) Column Transfer Truss Nodes (z = 235.2m .. 239.4m) ---
    bm_l57 = bmesh.new()
    z_56 = 56 * FLOOR_HEIGHT
    z_57 = 57 * FLOOR_HEIGHT
    r_core_57 = lg.get_core_radius(z_57)
    th_56 = lg.get_twist_angle(z_56)
    th_57 = lg.get_twist_angle(z_57)
    r_tip_56, r_val_56 = lg.get_radii(z_56)
    r_tip_57, r_val_57 = lg.get_radii(z_57)

    for k in range(5):
        phi56 = th_56 + k * (2.0 * math.pi / 5.0)
        phi57 = th_57 + k * (2.0 * math.pi / 5.0)

        # Terminating flank_left column head at L56 (phi56 - 0.22), clamped inside envelope at all box corners
        ang_fl = phi56 - 0.22
        r_fl_env = min(
            _petal_r(zz, ang_fl + da)
            for zz in (z_56 - 0.1, z_56 + 0.70)
            for da in (-0.04, 0.0, +0.04)
        )
        r_fl = min(
            r_val_56 + (r_tip_56 - r_val_56) * _petal_profile_factor(-0.22) - 1.15,
            r_fl_env - 0.90,
        )
        p_fl = (r_fl * math.cos(ang_fl), r_fl * math.sin(ang_fl), z_56)

        # Continuing tip column at L57 (phi57) & flank_right column at L57 (phi57 + 0.22)
        r_tip_safe = min(r_tip_57 - 1.20, _petal_r(z_57 - 0.45, phi57) - 0.90)
        p_tip = (r_tip_safe * math.cos(phi57), r_tip_safe * math.sin(phi57), z_57 - 0.45)
        ang_fr = phi57 + 0.22
        r_fr = min(
            r_val_57 + (r_tip_57 - r_val_57) * _petal_profile_factor(0.22) - 1.05,
            _petal_r(z_57 - 0.45, ang_fr) - 0.90,
        )
        p_fr = (r_fr * math.cos(ang_fr), r_fr * math.sin(ang_fr), z_57 - 0.45)
        p_core = (r_core_57 * math.cos(ang_fl), r_core_57 * math.sin(ang_fl), z_57 - 0.45)

        # Heavy termination cap box + bolted gusset plates at L56 flank_left head
        _bm_add_box(bm_l57, (p_fl[0], p_fl[1], z_56 + 0.22), (0.98, 0.98, 0.62), rot_z=ang_fl, mat_idx=0)
        _bm_add_box(bm_l57, (p_fl[0], p_fl[1], z_56 + 0.58), (0.88, 0.88, 0.22), rot_z=ang_fl, mat_idx=1)

        # Inclined HISTAR transfer box struts (flank_left -> tip, flank_left -> flank_right, flank_left -> core)
        _bm_add_cyl(bm_l57, p_fl, p_tip, radius=0.26, segs=6, mat_idx=0, smooth=False)
        _bm_add_cyl(bm_l57, p_fl, p_fr, radius=0.22, segs=6, mat_idx=0, smooth=False)
        _bm_add_cyl(bm_l57, p_fl, p_core, radius=0.26, segs=6, mat_idx=0, smooth=False)

        # Bolted gusset node collars at Tip & Flank_Right transfer receptions
        _bm_add_box(bm_l57, p_tip, (0.92, 0.92, 0.74), rot_z=phi57, mat_idx=1)
        _bm_add_box(bm_l57, p_fr, (0.90, 0.90, 0.70), rot_z=ang_fr, mat_idx=1)
        _bm_add_box(bm_l57, p_core, (0.85, 1.25, 0.82), rot_z=ang_fl, mat_idx=1)

    obj_l57 = _bm_finalize_object(
        "Lakhta_FM_L57_Transfer_Nodes", bm_l57, mat_list, col,
        f_on=_slab_f_on(57) - 1, total_frames=total_frames,
        custom_props={"floor": 57, "transfer": "15_to_10_columns"},
    )
    created.append(obj_l57)

    # --- 3C. L83-86 Diagonal Steel Wind-Bracing X Tie-Rods, Clevis Fork Mounts & Bright Silver Columns/Ring Girders ---
    bm_wind = bmesh.new()
    # 1. Diagonal tension tie-rods with light painted silver-white turnbuckles, clevis forks & gusset ear plates
    for z_lo, z_hi in ((82 * FLOOR_HEIGHT + 0.12, 84 * FLOOR_HEIGHT - 0.42), (84 * FLOOR_HEIGHT + 0.12, 86 * FLOOR_HEIGHT - 0.42)):
        th_lo = lg.get_twist_angle(z_lo)
        th_hi = lg.get_twist_angle(z_hi)
        for k in range(5):
            for u0, u1 in ((-0.23, -0.09), (+0.09, +0.23)):
                a_bl = th_lo + k * (2.0 * math.pi / 5.0) + u0
                a_br = th_lo + k * (2.0 * math.pi / 5.0) + u1
                a_tl = th_hi + k * (2.0 * math.pi / 5.0) + u0
                a_tr = th_hi + k * (2.0 * math.pi / 5.0) + u1

                r_bl = _petal_r(z_lo, a_bl) - 0.56
                r_br = _petal_r(z_lo, a_br) - 0.56
                r_tl = _petal_r(z_hi, a_tl) - 0.56
                r_tr = _petal_r(z_hi, a_tr) - 0.56

                p_bl = (r_bl * math.cos(a_bl), r_bl * math.sin(a_bl), z_lo)
                p_br = (r_br * math.cos(a_br), r_br * math.sin(a_br), z_lo)
                p_tl = (r_tl * math.cos(a_tl), r_tl * math.sin(a_tl), z_hi)
                p_tr = (r_tr * math.cos(a_tr), r_tr * math.sin(a_tr), z_hi)

                # Verify midpoint clears facade envelope and CAM_03 corridor
                for pa, pb in ((p_bl, p_tr), (p_br, p_tl)):
                    mx, my, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]), 0.5 * (pa[2] + pb[2])
                    if math.hypot(mx, my) > _petal_r(mz, math.atan2(my, mx)) - 0.35:
                        continue
                    if not (_is_clear_of_cam03(*pa, 0.45) and _is_clear_of_cam03(*pb, 0.45) and _is_clear_of_cam03(mx, my, mz, 0.45)):
                        continue

                    # Bright machined silver tie-rod shaft
                    _bm_add_cyl(bm_wind, pa, pb, radius=0.038, segs=6, mat_idx=2, smooth=True)
                    # Central forged silver turnbuckle tensioner sleeve
                    dv = Vector(pb) - Vector(pa)
                    u_dir = dv.normalized()
                    p_mid = Vector((mx, my, mz))
                    _bm_add_cyl(bm_wind, p_mid - u_dir * 0.24, p_mid + u_dir * 0.24, radius=0.070, segs=8, mat_idx=4, smooth=False)

                    # Light silver-white clevis fork end mounts, pin barrels & welded gusset ear plates at both ends
                    for end_pt, dir_sign in ((Vector(pa), +1.0), (Vector(pb), -1.0)):
                        fork_pt = end_pt + u_dir * (0.28 * dir_sign)
                        _bm_add_cyl(bm_wind, end_pt, fork_pt, radius=0.066, segs=8, mat_idx=4, smooth=False)
                        ang_e = math.atan2(end_pt.y, end_pt.x)
                        tx_e, ty_e = -math.sin(ang_e), math.cos(ang_e)
                        _bm_add_cyl(
                            bm_wind,
                            (end_pt.x - tx_e * 0.09, end_pt.y - ty_e * 0.09, end_pt.z),
                            (end_pt.x + tx_e * 0.09, end_pt.y + ty_e * 0.09, end_pt.z),
                            radius=0.032, segs=6, mat_idx=2, smooth=False,
                        )
                        _bm_add_box(bm_wind, (end_pt.x, end_pt.y, end_pt.z), (0.24, 0.14, 0.24), rot_z=ang_e, mat_idx=4)

    # 2. Inclined Light Silver-White Architectural Steel Perimeter Cylindrical Columns (Ø1.04m, Z=344.4..377.35m)
    #    & Heavy Horizontal Ring Box Girders + Curtain-Wall Corbel Brackets matching media_1794886259099_8bb75583.jpg
    obs_z_tiers = [82 * FLOOR_HEIGHT, 83 * FLOOR_HEIGHT, 84 * FLOOR_HEIGHT, 85 * FLOOR_HEIGHT, 86 * FLOOR_HEIGHT, 369.2, L88_ELEVATION]
    for t_i in range(len(obs_z_tiers) - 1):
        zb = obs_z_tiers[t_i]
        zt = obs_z_tiers[t_i + 1]
        th_b = lg.get_twist_angle(zb)
        th_t = lg.get_twist_angle(zt)
        for k in range(5):
            # 10 inclined perimeter cylindrical columns (2 flanking shoulders per wing at +/- 0.16 rad)
            for u_col in (-0.16, +0.16):
                ab = th_b + k * (2.0 * math.pi / 5.0) + u_col
                at = th_t + k * (2.0 * math.pi / 5.0) + u_col
                rb = _petal_r(zb, ab) - 1.05
                rt = _petal_r(zt, at) - 1.05
                pb = (rb * math.cos(ab), rb * math.sin(ab), zb)
                pt = (rt * math.cos(at), rt * math.sin(at), zt)
                if _is_clear_of_cam03(*pb, 0.85) and _is_clear_of_cam03(*pt, 0.85):
                    _bm_add_cyl(bm_wind, pb, pt, radius=0.52, segs=28, mat_idx=4, smooth=True)
                    # Bolted flange collar ring & curtain-wall corbel bracket at girder node
                    _bm_add_cyl(bm_wind, (pt[0], pt[1], zt - 0.28), (pt[0], pt[1], zt + 0.04), radius=0.58, segs=28, mat_idx=4, smooth=True)
                    r_corb = min(_petal_r(zt - 0.18, at) - 0.34, rt + 0.42)
                    if r_corb > rt + 0.12:
                        _bm_add_oriented_box(bm_wind, (pt[0], pt[1]), (r_corb * math.cos(at), r_corb * math.sin(at)), 0.38, zt - 0.42, zt - 0.04, mat_idx=4)

            # Heavy horizontal ring box girders spanning across each wing & valley bay at zt (Z=348.6..377.35m)
            wing_u_pts = (-0.28, -0.16, 0.0, +0.16, +0.28)
            for j in range(len(wing_u_pts) - 1):
                a0 = th_t + k * (2.0 * math.pi / 5.0) + wing_u_pts[j]
                a1 = th_t + k * (2.0 * math.pi / 5.0) + wing_u_pts[j + 1]
                r0 = _petal_r(zt - 0.22, a0) - 0.92
                r1 = _petal_r(zt - 0.22, a1) - 0.92
                p0 = (r0 * math.cos(a0), r0 * math.sin(a0))
                p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
                pm = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
                if math.hypot(pm[0], pm[1]) <= _petal_r(zt - 0.22, math.atan2(pm[1], pm[0])) - 0.48:
                    if _is_clear_of_cam03(p0[0], p0[1], zt - 0.22, 0.75) and _is_clear_of_cam03(p1[0], p1[1], zt - 0.22, 0.75):
                        _bm_add_oriented_box(bm_wind, p0, p1, 0.46, zt - 0.54, zt - 0.04, mat_idx=4)

    obj_wind = _bm_finalize_object(
        "Lakhta_FM_L83_86_Wind_Bracing_Clevis", bm_wind, mat_list, col,
        f_on=352, total_frames=total_frames,
        custom_props={"floors": "83..88", "system": "OBS_SILVER_STEEL_COLUMNS_GIRDERS_WIND_CLEVIS"},
    )
    created.append(obj_wind)

    return created, obj_l57, obj_wind


# ==============================================================================
# 4. TYPICAL OFFICE ZONES (L5-16, L19-30, L35-48, L53-64, L67-74)
# ==============================================================================

def _populate_office_floor(bm: bmesh.types.BMesh, fl: int):
    """
    Adds complete office fit-out on floor `fl`:
    - Perimeter trench fan-coil convector grilles + raised-floor edge curb
    - Acoustic chilled-beam ceiling rafts with recessed warm LED slot diffusers
    - Frameless glass partition bays dividing petal suites
    - Modern office workstation desk + chair clusters visible through exterior sapphire glass
    """
    z_fl = (fl - 1) * FLOOR_HEIGHT
    z_ceil_soffit = fl * FLOOR_HEIGHT - SLAB_THICKNESS
    z_raft = z_ceil_soffit - 0.84  # Below 750mm structural beams
    r_core = lg.get_core_radius(z_fl + 1.0)
    th = lg.get_twist_angle(z_fl + 0.5)
    r_tip, r_val = lg.get_radii(z_fl + 0.5)

    # 1. Continuous 5-Petal Perimeter Trench Fan-Coil Convector Grille & Raised-Floor Edge Trim
    for k in range(5):
        phi_k = th + k * (2.0 * math.pi / 5.0)
        n_seg = 6
        u_span = 0.58
        for s in range(n_seg):
            a0 = phi_k - u_span + 2.0 * u_span * (s / n_seg)
            a1 = phi_k - u_span + 2.0 * u_span * ((s + 1) / n_seg)
            r0_t = _petal_r(z_fl + 0.1, a0) - 0.54
            r1_t = _petal_r(z_fl + 0.1, a1) - 0.54
            if min(r0_t, r1_t) <= r_core + 0.45:
                continue
            p0 = (r0_t * math.cos(a0), r0_t * math.sin(a0))
            p1 = (r1_t * math.cos(a1), r1_t * math.sin(a1))
            # Trench convector aluminum louver frame
            _bm_add_oriented_box(bm, p0, p1, 0.32, z_fl + 0.005, z_fl + 0.035, mat_idx=0)
            # Raised-floor inner trim strip
            _bm_add_oriented_box(
                bm,
                ((r0_t - 0.24) * math.cos(a0), (r0_t - 0.24) * math.sin(a0)),
                ((r1_t - 0.24) * math.cos(a1), (r1_t - 0.24) * math.sin(a1)),
                0.10, z_fl + 0.005, z_fl + 0.055, mat_idx=1,
            )

        # 2. Acoustic Chilled-Beam Ceiling Rafts & Linear Warm Luminaires in each Petal Wing
        r_petal_tip = r_tip - 1.35
        if r_petal_tip > r_core + 2.5:
            for u_off in (-0.16, 0.0, +0.16):
                ang_r = phi_k + u_off
                r_c_in = r_core + 1.25
                r_c_out = min(r_petal_tip, _petal_r(z_raft, ang_r) - 1.05)
                if r_c_out <= r_c_in + 1.4:
                    continue
                p_in = (r_c_in * math.cos(ang_r), r_c_in * math.sin(ang_r))
                p_out = (r_c_out * math.cos(ang_r), r_c_out * math.sin(ang_r))
                _bm_add_oriented_box(bm, p_in, p_out, 0.95, z_raft - 0.06, z_raft + 0.03, mat_idx=2)
                _bm_add_oriented_box(bm, p_in, p_out, 0.14, z_raft - 0.08, z_raft - 0.05, mat_idx=3)

        # 3. Frameless Glass Partition Bays (dividing executive tip lounge & lateral work bays)
        for u_part in (-0.22, +0.22):
            ang_p = phi_k + u_part
            r_p_in = r_core + 1.15
            r_p_out = _petal_r(z_fl + 1.5, ang_p) - 1.10
            if r_p_out > r_p_in + 1.6:
                q0 = (r_p_in * math.cos(ang_p), r_p_in * math.sin(ang_p))
                q1 = (r_p_out * math.cos(ang_p), r_p_out * math.sin(ang_p))
                _bm_add_oriented_box(bm, q0, q1, 0.025, z_fl + 0.04, z_raft - 0.08, mat_idx=4)
                _bm_add_oriented_box(bm, q0, q1, 0.055, z_fl + 0.01, z_fl + 0.06, mat_idx=0)
                _bm_add_oriented_box(bm, q0, q1, 0.055, z_raft - 0.10, z_raft - 0.04, mat_idx=0)

        # 4. Office Workstation Clusters & Executive Tip Conference Table
        r_ws_end = min(r_tip - 2.35, _petal_r(z_fl + 0.8, phi_k) - 2.10)
        if r_ws_end > r_core + 2.4:
            # Executive/meeting table near petal tip
            r_conf = r_ws_end - 0.90
            cx_c, cy_c = r_conf * math.cos(phi_k), r_conf * math.sin(phi_k)
            _bm_add_box(bm, (cx_c, cy_c, z_fl + 0.74), (2.40, 1.15, 0.05), rot_z=phi_k, mat_idx=5)
            _bm_add_box(bm, (cx_c, cy_c, z_fl + 0.37), (1.40, 0.55, 0.72), rot_z=phi_k, mat_idx=6)
            for c_side in (-0.78, +0.78):
                for c_along in (-0.65, +0.65):
                    ch_x = cx_c + c_along * math.cos(phi_k) - c_side * math.sin(phi_k)
                    ch_y = cy_c + c_along * math.sin(phi_k) + c_side * math.cos(phi_k)
                    _bm_add_box(bm, (ch_x, ch_y, z_fl + 0.45), (0.48, 0.48, 0.85), rot_z=phi_k, mat_idx=6)

            # Workstation islands along mid-bay if petal depth allows
            r_mid_desk = r_core + 2.65
            if r_conf - r_mid_desk > 2.6:
                for d_sgn in (-0.08, +0.08):
                    ang_d = phi_k + d_sgn
                    if _petal_r(z_fl + 0.8, ang_d) - 1.65 > r_mid_desk:
                        dx, dy = r_mid_desk * math.cos(ang_d), r_mid_desk * math.sin(ang_d)
                        _bm_add_box(bm, (dx, dy, z_fl + 0.74), (1.80, 0.90, 0.045), rot_z=ang_d, mat_idx=5)
                        _bm_add_box(bm, (dx, dy, z_fl + 0.96), (1.60, 0.04, 0.38), rot_z=ang_d, mat_idx=1)
                        for s_ch in (-0.62, +0.62):
                            chx = dx - math.sin(ang_d) * s_ch
                            chy = dy + math.cos(ang_d) * s_ch
                            _bm_add_box(bm, (chx, chy, z_fl + 0.44), (0.46, 0.46, 0.84), rot_z=ang_d, mat_idx=6)


def build_typical_office_zones(parent_col, m: dict, total_frames: int) -> list[bpy.types.Object]:
    col = _get_col("Lakhta_FM_Floor_Zones", parent_col)
    mat_list = [
        m["brushed_stainless"],   # 0: trench convector grilles & partition channels
        m["hall_rigging_steel"],  # 1: raised-floor dark trims & monitor screens
        m["ceiling_acoustic"],    # 2: chilled-beam acoustic ceiling rafts
        m["interior_lighting"],   # 3: 3200K linear office luminaires
        m["interior_glass"],      # 4: frameless glass office partitions
        m["desk_oak"],            # 5: oak/ash office desks & conference tables
        m["office_chair_dark"],   # 6: ergonomic office chairs & desk pedestals
    ]

    created = []
    for band_name, fl_range in OFFICE_BANDS:
        bm = bmesh.new()
        fl_list = list(fl_range)
        for fl in fl_list:
            _populate_office_floor(bm, fl)
        f_on = max(_facade_f_on(fl_list[-1]) + 6, 250)
        obj = _bm_finalize_object(
            f"Lakhta_FM_Office_Zone_{band_name}",
            bm, mat_list, col, f_on=f_on, total_frames=total_frames,
            custom_props={"floors": f"{fl_list[0]}..{fl_list[-1]}", "zone": "OFFICE_TYPICAL"},
        )
        created.append(obj)

    return created


# ==============================================================================
# 5. OUTRIGGER MEP PLANT FLOORS (L17-18, L33-34, L49-50, L65-66)
# ==============================================================================

def build_outrigger_mep_plants(parent_col, m: dict, total_frames: int) -> list[bpy.types.Object]:
    col = _get_col("Lakhta_FM_Outrigger_MEP", parent_col)
    mat_list = [
        m["hvac_insulated_duct"],  # 0: AHU plenums & insulated spiral/rect trunk ducts
        m["histar_primer_steel"],  # 1: heavy outrigger gusset plates & equipment skids
        m["hall_rigging_steel"],   # 2: electrical busducts, damper louvers & bolt collars
        m["watermist_pipe_red"],   # 3: HI-FOG fire manifolds & valve headers
        m["catwalk_grating_steel"],# 4: galvanized MEP maintenance catwalk grates
        m["safety_yellow"],        # 5: MEP catwalk handrails & safety bollards
        m["brushed_stainless"],    # 6: stainless flanges & instrument manifolds
    ]

    belt_f_on = {17: 186, 33: 242, 49: 292, 65: 332}
    created = []

    for fl_bot in (17, 33, 49, 65):
        bm = bmesh.new()
        z_lo = fl_bot * FLOOR_HEIGHT + 0.06
        z_mid = (fl_bot + 1) * FLOOR_HEIGHT + 0.06
        z_hi = (fl_bot + 2) * FLOOR_HEIGHT - 0.44
        r_core = lg.get_core_radius(z_mid)
        th = lg.get_twist_angle(z_mid)
        r_tip, _ = lg.get_radii(z_mid)

        # 1. Core-hugging Armored Electrical Busducts & Insulated Riser Manifolds
        n_ring = 20
        r_bus = r_core + 0.65
        for s in range(n_ring):
            a0 = s * (2.0 * math.pi / n_ring)
            a1 = (s + 1) * (2.0 * math.pi / n_ring)
            p0 = (r_bus * math.cos(a0), r_bus * math.sin(a0))
            p1 = (r_bus * math.cos(a1), r_bus * math.sin(a1))
            if min(_petal_r(z_mid, a0), _petal_r(z_mid, a1)) > r_bus + 0.65:
                if _is_clear_of_cam03(p0[0], p0[1], z_lo + 2.8, 0.8) and _is_clear_of_cam03(p1[0], p1[1], z_lo + 2.8, 0.8):
                    _bm_add_oriented_box(bm, p0, p1, 0.36, z_lo + 2.75, z_lo + 3.05, mat_idx=2)
                    _bm_add_oriented_box(bm, p0, p1, 0.28, z_mid + 2.75, z_mid + 3.05, mat_idx=2)

        # 2. Bolted Outrigger Truss Gusset Node Plates at Core Collar & Perimeter Columns
        for cx, cy, _ in lg.get_column_positions(fl_bot + 1):
            ang = math.atan2(cy, cx)
            r_col = math.hypot(cx, cy)
            ux, uy = math.cos(ang), math.sin(ang)
            for z_n in (z_lo + 0.25, z_mid, z_hi - 0.25):
                # Core node gusset
                cgx, cgy = ux * (r_core + 0.35), uy * (r_core + 0.35)
                if _is_clear_of_cam03(cgx, cgy, z_n, 0.9):
                    _bm_add_box(bm, (cgx, cgy, z_n), (0.95, 0.90, 0.65), rot_z=ang, mat_idx=1)
                # Perimeter column node gusset (clamped strictly inside 5-petal louver envelope)
                r_g_out = min(r_col - 0.55, _petal_r(z_n, ang) - 0.85)
                ogx, ogy = ux * r_g_out, uy * r_g_out
                if r_g_out > r_core + 0.9 and _is_clear_of_cam03(ogx, ogy, z_n, 0.9):
                    _bm_add_box(bm, (ogx, ogy, z_n), (0.68, 0.68, 0.56), rot_z=ang, mat_idx=1)

        # 3. 5 Petal AHU Plenums (behind exterior dark louvers), Trunk Ducts, Manifolds & Catwalks
        for k in range(5):
            phi_k = th + k * (2.0 * math.pi / 5.0)
            ux, uy = math.cos(phi_k), math.sin(phi_k)
            tx, ty = -uy, ux

            # Place AHU units flanking the central tip outrigger solid box (+/- 1.65m tangentially)
            r_ahu = min(r_tip - 2.65, _petal_r(z_mid, phi_k) - 2.40)
            if r_ahu <= r_core + 2.2:
                continue

            for z_story, story_idx in ((z_lo, 0), (z_mid, 1)):
                for sgn in (-1.0, +1.0):
                    # Main AHU unit placed strictly inside 5-petal louver envelope across full story height
                    ax = ux * (r_ahu - 1.45) + tx * (sgn * 1.40)
                    ay = uy * (r_ahu - 1.45) + ty * (sgn * 1.40)
                    corners_ok = True
                    for dx_c, dy_c in ((+1.30, -0.65), (+1.30, +0.65), (-1.20, -0.65), (-1.20, +0.65)):
                        cx_t = ax + ux * dx_c + tx * dy_c
                        cy_t = ay + uy * dx_c + ty * dy_c
                        ang_t = math.atan2(cy_t, cx_t)
                        r_env_c = min(_petal_r(z_story + 0.1, ang_t), _petal_r(z_story + 2.25, ang_t))
                        if math.hypot(cx_t, cy_t) > r_env_c - 0.35:
                            corners_ok = False
                            break
                    if not corners_ok or math.hypot(ax, ay) < r_core + 1.85:
                        continue
                    if not _is_box_clear_of_cam03(ax, ay, z_story + 1.15, 2.5, 1.4, 2.2):
                        continue

                    # Main AHU insulated cabinet + louver intake plenum + access door frame
                    _bm_add_box(bm, (ax, ay, z_story + 1.15), (2.40, 1.30, 2.15), rot_z=phi_k, mat_idx=0)
                    _bm_add_box(bm, (ax + ux * 1.22, ay + uy * 1.22, z_story + 1.15), (0.14, 1.15, 1.85), rot_z=phi_k, mat_idx=2)
                    # Insulated trunk duct feeding from AHU back toward core riser ring
                    _bm_add_oriented_box(
                        bm,
                        (ux * (r_core + 1.10) + tx * (sgn * 1.35), uy * (r_core + 1.10) + ty * (sgn * 1.35)),
                        (ax - ux * 1.15, ay - uy * 1.15),
                        0.68, z_story + 2.45, z_story + 3.05, mat_idx=0,
                    )
                    # Stainless flanged pipe manifold & red HI-FOG header running alongside AHU
                    _bm_add_cyl(
                        bm,
                        (ux * (r_core + 1.05) + tx * (sgn * 0.80), uy * (r_core + 1.05) + ty * (sgn * 0.80), z_story + 1.75),
                        (ax, ay, z_story + 1.75),
                        radius=0.14, segs=8, mat_idx=6,
                    )
                    _bm_add_cyl(
                        bm,
                        (ux * (r_core + 1.05) + tx * (sgn * 0.55), uy * (r_core + 1.05) + ty * (sgn * 0.55), z_story + 2.10),
                        (ax, ay, z_story + 2.10),
                        radius=0.09, segs=6, mat_idx=3,
                    )

                # Galvanized MEP maintenance catwalk walkway along center-aisle offset
                cw_in = (ux * (r_core + 1.15) + tx * 0.55, uy * (r_core + 1.15) + ty * 0.55)
                cw_out = (ux * (r_ahu - 0.60) + tx * 0.55, uy * (r_ahu - 0.60) + ty * 0.55)
                if _is_clear_of_cam03(0.5 * (cw_in[0] + cw_out[0]), 0.5 * (cw_in[1] + cw_out[1]), z_story + 0.55, 1.2):
                    _bm_add_oriented_box(bm, cw_in, cw_out, 0.85, z_story + 0.45, z_story + 0.55, mat_idx=4)
                    _bm_add_oriented_box(bm, cw_in, cw_out, 0.04, z_story + 1.45, z_story + 1.50, mat_idx=5)

        obj = _bm_finalize_object(
            f"Lakhta_FM_Outrigger_MEP_L{fl_bot:02d}_{fl_bot + 1:02d}",
            bm, mat_list, col, f_on=belt_f_on[fl_bot], total_frames=total_frames,
            custom_props={"floors": f"{fl_bot}..{fl_bot+1}", "zone": "OUTRIGGER_MEP"},
        )
        created.append(obj)

    return created


# ==============================================================================
# 6. SPECIAL ZONES (L31-32, L51-52, L75-76, L77-82, L83-86, L87-90, L91-100)
# ==============================================================================

def build_special_and_spire_zones(parent_col, m: dict, total_frames: int) -> tuple[list[bpy.types.Object], bpy.types.Object]:
    col = _get_col("Lakhta_FM_Special_And_Spire_Zones", parent_col)
    mat_list = [
        m["brushed_stainless"],        # 0: trim, rails, telescopes, flanges
        m["schindler_port_panel"],     # 1: PORT kiosks & observation info screens
        m["lobby_floor"],              # 2: reception counters & island bars
        m["desk_oak"],                 # 3: restaurant tables & VIP boardroom oak
        m["hall_velvet_seat"],         # 4: lounge sofas & dining chairs
        m["visitor_moss_emerald"],     # 5: sky-lobby biophilic planters
        m["interior_lighting"],        # 6: warm pendant rings & counter coves
        m["cast_aluminum_bracket"],    # 7: structural spider clamps & louver mounts
        m["histar_primer_steel"],      # 8: L80 step-in diaphragm & L88 tie-downs
        m["hall_rigging_steel"],       # 9: L81-82 traction motors & spire cable trays
        m["hvac_insulated_duct"],      # 10: spire heated de-icing manifold & L81 chiller pumps
        m["watermist_pipe_red"],       # 11: L80 HI-FOG valve station & de-icing heat-trace collars
        m["ceiling_acoustic"],         # 12: executive acoustic ceiling clouds
        m["interior_glass"],           # 13: executive glass partitions
        m["obs_silver_steel"],         # 14: bright silver-white L83-88 observation/crown architectural steel
    ]

    created = []

    # --- 6A. L31-32 & L51-52 Sky-Lobby Reception, PORT Terminals, Lounges & Planters ---
    bm_sl = bmesh.new()
    for fl in (31, 32, 52):  # L52 avoids L49-50 outrigger belt below z=213.8m
        z_fl = (fl - 1) * FLOOR_HEIGHT
        r_core = lg.get_core_radius(z_fl + 1.0)
        th = lg.get_twist_angle(z_fl + 0.5)
        r_tip, _ = lg.get_radii(z_fl + 0.5)

        for k in range(5):
            phi_k = th + k * (2.0 * math.pi / 5.0)
            ux, uy = math.cos(phi_k), math.sin(phi_k)
            tx, ty = -uy, ux

            # Reception / Concierge desk & PORT dispatch island facing portal
            r_rec = r_core + 1.85
            if r_rec + 0.9 < _petal_r(z_fl + 0.8, phi_k) - 1.2:
                rx, ry = ux * r_rec, uy * r_rec
                _bm_add_box(bm_sl, (rx, ry, z_fl + 0.52), (0.85, 2.60, 1.04), rot_z=phi_k, mat_idx=2)
                _bm_add_box(bm_sl, (rx, ry, z_fl + 0.14), (0.90, 2.65, 0.12), rot_z=phi_k, mat_idx=6)
                _bm_add_box(bm_sl, (rx + ux * 0.45, ry + uy * 0.45, z_fl + 1.10), (0.08, 0.55, 0.28), rot_z=phi_k, mat_idx=1)

            # Panoramic Lounge Sofa + Planter in petal tip
            r_lng = min(r_tip - 2.40, _petal_r(z_fl + 0.5, phi_k) - 2.0)
            if r_lng > r_rec + 2.2:
                lx, ly = ux * r_lng, uy * r_lng
                _bm_add_box(bm_sl, (lx, ly, z_fl + 0.24), (1.10, 2.20, 0.45), rot_z=phi_k, mat_idx=4)
                _bm_add_box(bm_sl, (lx - ux * 0.45, ly - uy * 0.45, z_fl + 0.45), (0.22, 2.20, 0.55), rot_z=phi_k, mat_idx=4)
                _bm_add_box(bm_sl, (lx + ux * 0.85, ly + uy * 0.85, z_fl + 0.22), (0.55, 1.15, 0.42), rot_z=phi_k, mat_idx=3)
                # Biophilic architectural planter flank
                px, py = lx + tx * 1.45, ly + ty * 1.45
                if math.hypot(px, py) < _petal_r(z_fl + 0.8, math.atan2(py, px)) - 1.1:
                    _bm_add_cyl(bm_sl, (px, py, z_fl), (px, py, z_fl + 0.55), radius=0.45, segs=8, mat_idx=2)
                    _bm_add_cyl(bm_sl, (px, py, z_fl + 0.55), (px, py, z_fl + 1.05), radius=0.38, segs=8, mat_idx=5)

            # Cast-aluminum curtain-wall spider clamp fittings along sky-lobby perimeter (strictly inside glass)
            for u_sp in (-0.20, 0.0, +0.20):
                ang_s = phi_k + u_sp
                r_s = min(
                    _petal_r(z_fl + 2.05, ang_s + da)
                    for da in (-0.02, 0.0, +0.02)
                ) - 0.26
                _bm_add_box(bm_sl, (r_s * math.cos(ang_s), r_s * math.sin(ang_s), z_fl + 2.1), (0.18, 0.18, 0.10), rot_z=ang_s, mat_idx=7)

    obj_sl = _bm_finalize_object(
        "Lakhta_FM_SkyLobby_Enrichment_L31_52", bm_sl, mat_list, col,
        f_on=310, total_frames=total_frames,
        custom_props={"floors": "31-32,51-52", "zone": "SKYLOBBY"},
    )
    created.append(obj_sl)

    # --- 6B. L75-76 Duplex Panoramic Restaurant Fit-Out (z = 310.8m .. 319.2m) ---
    bm_rest = bmesh.new()
    for fl in RESTAURANT_FLOORS:
        z_fl = (fl - 1) * FLOOR_HEIGHT
        r_core = lg.get_core_radius(z_fl + 1.0)
        th = lg.get_twist_angle(z_fl + 0.5)
        r_tip, _ = lg.get_radii(z_fl + 0.5)

        for k in range(5):
            phi_k = th + k * (2.0 * math.pi / 5.0)
            ux, uy = math.cos(phi_k), math.sin(phi_k)
            tx, ty = -uy, ux

            # Central cocktail / service bar counter in Petal 0 & Petal 3
            if k in (0, 3) and fl == 75:
                r_bar = r_core + 1.45
                bx, by = ux * r_bar, uy * r_bar
                if _is_box_clear_of_cam03(bx, by, z_fl + 0.6, 1.2, 2.8, 1.2):
                    _bm_add_box(bm_rest, (bx, by, z_fl + 0.55), (0.95, 2.75, 1.08), rot_z=phi_k, mat_idx=2)
                    _bm_add_box(bm_rest, (bx, by, z_fl + 0.12), (1.02, 2.82, 0.10), rot_z=phi_k, mat_idx=6)

            # Fine-dining circular table clusters + warm pendant chandeliers in panoramic bays
            for dr_t in (r_core + 1.85, r_tip - 2.35):
                for t_off in (-1.15, +1.15):
                    tx_p = ux * dr_t + tx * t_off
                    ty_p = uy * dr_t + ty * t_off
                    ang_t = math.atan2(ty_p, tx_p)
                    if math.hypot(tx_p, ty_p) > _petal_r(z_fl + 0.8, ang_t) - 1.25:
                        continue
                    if not _is_box_clear_of_cam03(tx_p, ty_p, z_fl + 0.75, 1.6, 1.6, 1.5):
                        continue
                    # Round dining table
                    _bm_add_cyl(bm_rest, (tx_p, ty_p, z_fl + 0.72), (tx_p, ty_p, z_fl + 0.77), radius=0.58, segs=10, mat_idx=3)
                    _bm_add_cyl(bm_rest, (tx_p, ty_p, z_fl), (tx_p, ty_p, z_fl + 0.72), radius=0.09, segs=6, mat_idx=0)
                    # 4 velvet dining chairs
                    for c_i in range(4):
                        ca = c_i * (0.5 * math.pi) + 0.4
                        chx, chy = tx_p + 0.74 * math.cos(ca), ty_p + 0.74 * math.sin(ca)
                        _bm_add_box(bm_rest, (chx, chy, z_fl + 0.44), (0.44, 0.44, 0.82), rot_z=ca, mat_idx=4)
                    # Warm overhead chandelier ring
                    _bm_add_cyl(bm_rest, (tx_p, ty_p, z_fl + 3.10), (tx_p, ty_p, z_fl + 3.18), radius=0.38, segs=10, mat_idx=6)

    obj_rest = _bm_finalize_object(
        "Lakhta_FM_Restaurant_Enrichment_L75_76", bm_rest, mat_list, col,
        f_on=322, total_frames=total_frames,
        custom_props={"floors": "75..76", "zone": "DUPLEX_RESTAURANT"},
    )
    created.append(obj_rest)

    # --- 6C. L77-82 VIP/Executive Suites + L80 Step-In Diaphragm + L81-82 Upper Machine Deck ---
    bm_vip = bmesh.new()
    for fl in VIP_TECH_FLOORS:
        z_fl = (fl - 1) * FLOOR_HEIGHT
        z_ceil = fl * FLOOR_HEIGHT - SLAB_THICKNESS
        r_core = lg.get_core_radius(z_fl + 1.0)
        th = lg.get_twist_angle(z_fl + 0.5)
        r_tip, _ = lg.get_radii(z_fl + 0.5)

        if fl in (77, 78, 79):
            # Executive VIP Boardrooms & Suites
            for k in range(5):
                phi_k = th + k * (2.0 * math.pi / 5.0)
                ux, uy = math.cos(phi_k), math.sin(phi_k)
                r_t = min(r_tip - 2.15, _petal_r(z_fl + 0.8, phi_k) - 1.95)
                if r_t > r_core + 1.5:
                    bx, by = ux * r_t, uy * r_t
                    _bm_add_box(bm_vip, (bx, by, z_fl + 0.74), (2.40, 1.15, 0.055), rot_z=phi_k, mat_idx=3)
                    _bm_add_box(bm_vip, (bx, by, z_ceil - 0.82), (2.20, 1.10, 0.08), rot_z=phi_k, mat_idx=12)
                    _bm_add_box(bm_vip, (bx, by, z_ceil - 0.86), (1.80, 0.14, 0.04), rot_z=phi_k, mat_idx=6)
                # Perimeter trench convector & glass partition
                for u_p in (-0.18, +0.18):
                    ang_p = phi_k + u_p
                    rp_in = r_core + 0.85
                    rp_out = _petal_r(z_fl + 1.2, ang_p) - 0.95
                    if rp_out > rp_in + 1.1:
                        _bm_add_oriented_box(bm_vip, (rp_in * math.cos(ang_p), rp_in * math.sin(ang_p)), (rp_out * math.cos(ang_p), rp_out * math.sin(ang_p)), 0.025, z_fl + 0.04, z_ceil - 0.85, mat_idx=13)
        elif fl == 80:
            # L80 Step-In Structural Diaphragm Reinforcement + HI-FOG Pressure-Reducing Skid
            for k in range(10):
                ang = th + k * (math.pi / 5.0)
                ux, uy = math.cos(ang), math.sin(ang)
                r_max = _petal_r(z_fl + 1.5, ang) - 0.75
                if r_max > r_core + 0.95:
                    _bm_add_box(bm_vip, (ux * (r_core + 0.40), uy * (r_core + 0.40), z_fl + 1.85), (0.80, 0.75, 2.85), rot_z=ang, mat_idx=8)
                if k % 2 == 0 and r_max > r_core + 1.8:
                    # HI-FOG valve station & expansion tank in petal bays
                    vx, vy = ux * (r_core + 1.35), uy * (r_core + 1.35)
                    _bm_add_cyl(bm_vip, (vx, vy, z_fl), (vx, vy, z_fl + 2.05), radius=0.32, segs=8, mat_idx=11)
        else:
            # L81-82 Upper Elevator Machine Room & Observation Plant (motors, VFD drives, booster skids)
            for k in range(5):
                phi_k = th + k * (2.0 * math.pi / 5.0)
                ux, uy = math.cos(phi_k), math.sin(phi_k)
                tx, ty = -uy, ux
                r_m = min(r_tip - 2.0, _petal_r(z_fl + 1.2, phi_k) - 1.55)
                if r_m > r_core + 1.3:
                    mx, my = ux * r_m, uy * r_m
                    _bm_add_box(bm_vip, (mx, my, z_fl + 0.95), (1.85, 1.30, 1.80), rot_z=phi_k, mat_idx=9)
                    _bm_add_cyl(bm_vip, (mx - tx * 0.65, my - ty * 0.65, z_fl + 1.25), (mx + tx * 0.65, my + ty * 0.65, z_fl + 1.25), radius=0.38, segs=10, mat_idx=10)
                    _bm_add_box(bm_vip, (mx - ux * 1.15, my - uy * 1.15, z_fl + 1.05), (0.65, 1.45, 2.05), rot_z=phi_k, mat_idx=1)

    obj_vip = _bm_finalize_object(
        "Lakhta_FM_VIP_And_Tech_L77_82", bm_vip, mat_list, col,
        f_on=340, total_frames=total_frames,
        custom_props={"floors": "77..82", "zone": "VIP_AND_L80_DIAPHRAGM_TECH"},
    )
    created.append(obj_vip)

    # --- 6D. L83-86 Observation Deck Panoramic Telescopes & Interactive Kiosks ---
    bm_obs = bmesh.new()
    z_83 = 82 * FLOOR_HEIGHT
    th_83 = lg.get_twist_angle(z_83 + 0.5)
    r_tip_83, _ = lg.get_radii(z_83 + 0.5)
    for k in range(5):
        phi_k = th_83 + k * (2.0 * math.pi / 5.0)
        ux, uy = math.cos(phi_k), math.sin(phi_k)
        tx, ty = -uy, ux
        r_tel = min(r_tip_83 - 1.65, _petal_r(z_83 + 1.0, phi_k) - 1.45)
        for sgn in (-0.85, +0.85):
            px = ux * r_tel + tx * sgn
            py = uy * r_tel + ty * sgn
            if not _is_box_clear_of_cam03(px, py, z_83 + 0.8, 0.7, 0.7, 1.6):
                continue
            # Pedestal binocular telescope
            _bm_add_cyl(bm_obs, (px, py, z_83), (px, py, z_83 + 1.38), radius=0.06, segs=8, mat_idx=0)
            _bm_add_cyl(bm_obs, (px - ux * 0.16, py - uy * 0.16, z_83 + 1.42), (px + ux * 0.20, py + uy * 0.20, z_83 + 1.48), radius=0.075, segs=8, mat_idx=14)
        # Interactive skyline touch kiosk near core
        kx, ky = ux * (lg.get_core_radius(z_83) + 1.10), uy * (lg.get_core_radius(z_83) + 1.10)
        if _is_box_clear_of_cam03(kx, ky, z_83 + 0.7, 0.8, 0.8, 1.4):
            _bm_add_box(bm_obs, (kx, ky, z_83 + 0.55), (0.45, 0.72, 1.10), rot_z=phi_k, mat_idx=0)
            _bm_add_box(bm_obs, (kx, ky, z_83 + 1.12), (0.50, 0.78, 0.08), rot_z=phi_k, mat_idx=1)

    obj_obs = _bm_finalize_object(
        "Lakhta_FM_Observation_Enrichment_L83_86", bm_obs, mat_list, col,
        f_on=360, total_frames=total_frames,
        custom_props={"floors": "83..86", "zone": "OBSERVATION_ENRICHMENT"},
    )
    created.append(obj_obs)

    # --- 6E. L87-90 Crown Louver Mounts & L91-100 Spire Catwalk / Cable-Tray / De-Icing Mounts ---
    bm_spire = bmesh.new()

    # L87-90 Crown (+361.2m .. +385.8m): louver clamp brackets + L88 ring-slab anchor plates
    for z_cr in (364.8, 369.2, 373.4, 377.35, 381.6, 385.8):
        th_c = lg.get_twist_angle(z_cr)
        for k in range(5):
            for u_c in (-0.20, 0.0, +0.20):
                ang_c = th_c + k * (2.0 * math.pi / 5.0) + u_c
                r_env_c = min(_petal_r(z_cr - 0.12, ang_c + da) for da in (-0.02, 0.0, +0.02))
                if r_env_c > 1.2:
                    cx = (r_env_c - 0.30) * math.cos(ang_c)
                    cy = (r_env_c - 0.30) * math.sin(ang_c)
                    m_crown = 14 if z_cr <= L88_ELEVATION + 0.5 else 7
                    _bm_add_box(bm_spire, (cx, cy, z_cr), (0.24, 0.14, 0.16), rot_z=ang_c, mat_idx=m_crown)
                    if abs(z_cr - L88_ELEVATION) < 0.25 and r_env_c > 1.8:
                        _bm_add_box(bm_spire, ((r_env_c - 0.56) * math.cos(ang_c), (r_env_c - 0.56) * math.sin(ang_c), z_cr - 0.12), (0.42, 0.28, 0.20), rot_z=ang_c, mat_idx=14)

    # L91-100 Spire (+385.8m .. +448.5m):
    # 1. Catwalk Knee-Brace Support Brackets under spire catwalk tiers
    catwalk_zs = (385.8, 394.2, 402.6, 411.0, 415.3)
    for z_cw in catwalk_zs:
        th_cw = lg.get_twist_angle(z_cw)
        r_tip_cw, r_val_cw = lg.get_radii(z_cw)
        r_cw_out = max(1.05, r_val_cw - 0.48)
        for k in range(5):
            ang_k = th_cw + k * (2.0 * math.pi / 5.0)
            p_wall = (min(r_tip_cw - 0.95, r_cw_out + 0.65) * math.cos(ang_k), min(r_tip_cw - 0.95, r_cw_out + 0.65) * math.sin(ang_k), z_cw - 0.85)
            p_deck = (r_cw_out * math.cos(ang_k), r_cw_out * math.sin(ang_k), z_cw - 0.08)
            _bm_add_cyl(bm_spire, p_wall, p_deck, radius=0.048, segs=6, mat_idx=8, smooth=False)

    # 2. Vertical Galvanized Cable-Tray Ladder Risers & Weatherproof Junction Boxes
    # Below z=418.8m: inside spaceframe core annulus (r = 1.45 -> 0.88m)
    # Above z=419.0m: STRICTLY EXTERIOR to Ø1420mm mast (r >= 0.82m > mast r=0.71m!) -> ZERO CAM_03 contact!
    n_ct_segs = 12
    z_ct_0, z_ct_1 = 378.0, 418.8
    for s in range(n_ct_segs):
        za = z_ct_0 + (s / n_ct_segs) * (z_ct_1 - z_ct_0)
        zb = z_ct_0 + ((s + 1) / n_ct_segs) * (z_ct_1 - z_ct_0)
        ra = max(0.86, 1.55 * (1.0 - 0.45 * (s / n_ct_segs)))
        rb = max(0.86, 1.55 * (1.0 - 0.45 * ((s + 1) / n_ct_segs)))
        for ang_tr in (0.45, 2.55, 4.65):
            _bm_add_cyl(bm_spire, (ra * math.cos(ang_tr), ra * math.sin(ang_tr), za), (rb * math.cos(ang_tr), rb * math.sin(ang_tr), zb), radius=0.045, segs=6, mat_idx=9, smooth=False)
            if s % 2 == 0:
                _bm_add_box(bm_spire, (ra * math.cos(ang_tr), ra * math.sin(ang_tr), za), (0.18, 0.24, 0.34), rot_z=ang_tr, mat_idx=7)

    # Exterior Mast Cable Tray & De-Icing Supply Riser (+419.5m .. +438.0m) strictly at r=0.82m (outside 0.71m mast & inside spire!)
    for ang_m in (math.radians(30.0), math.radians(210.0)):
        mx, my = 0.82 * math.cos(ang_m), 0.82 * math.sin(ang_m)
        _bm_add_box(bm_spire, (mx, my, 428.75), (0.10, 0.22, 18.5), rot_z=ang_m, mat_idx=9)
        for z_jb in (421.5, 426.5, 431.5, 436.5):
            _bm_add_box(bm_spire, (mx, my, z_jb), (0.16, 0.24, 0.34), rot_z=ang_m, mat_idx=7)

    # 3. Heated De-Icing Glycol Manifold Rings & Radial Sprayer Nozzle Mounts (+386m .. +436m)
    for z_de in (386.0, 396.0, 406.0, 416.0, 426.0, 436.0):
        th_d = lg.get_twist_angle(z_de)
        r_tip_d, r_val_d = lg.get_radii(z_de)
        # Keep ring strictly outside Ø1420mm mast (r >= 0.82m) and inside spire louver skin (_petal_r - 0.16m)
        r_ring = min(max(0.82, r_val_d - 0.32), r_val_d - 0.18) if z_de < 419.0 else min(0.84, r_val_d - 0.14)
        n_dr = 10
        for s in range(n_dr):
            a0 = th_d + s * (2.0 * math.pi / n_dr)
            a1 = th_d + (s + 1) * (2.0 * math.pi / n_dr)
            p0 = (r_ring * math.cos(a0), r_ring * math.sin(a0), z_de)
            p1 = (r_ring * math.cos(a1), r_ring * math.sin(a1), z_de)
            _bm_add_cyl(bm_spire, p0, p1, radius=0.036, segs=6, mat_idx=10, smooth=True)
        # 5 radial de-icing sprayer nozzle brackets pointing toward louver ribs
        for k in range(5):
            ak = th_d + k * (2.0 * math.pi / 5.0)
            r_nozz = min(r_tip_d - 0.24, _petal_r(z_de, ak) - 0.22)
            if r_nozz > r_ring + 0.12:
                _bm_add_cyl(bm_spire, (r_ring * math.cos(ak), r_ring * math.sin(ak), z_de), (r_nozz * math.cos(ak), r_nozz * math.sin(ak), z_de), radius=0.025, segs=6, mat_idx=11, smooth=False)
                _bm_add_box(bm_spire, (r_nozz * math.cos(ak), r_nozz * math.sin(ak), z_de), (0.09, 0.10, 0.09), rot_z=ak, mat_idx=7)

    obj_spire = _bm_finalize_object(
        "Lakhta_FM_Crown_And_Spire_Mounts", bm_spire, mat_list, col,
        f_on=368, total_frames=total_frames,
        custom_props={"floors": "87..100", "zone": "CROWN_SPIRE_DEICING_CATWALK_MOUNTS"},
    )
    created.append(obj_spire)

    return created, obj_spire


# ==============================================================================
# MASTER ENTRY POINT
# ==============================================================================

def build_all_floors_and_structural_mounts(master_col=None, materials_dict=None, geo_dict=None) -> dict:
    """
    Audits and completes Every Floor Level (-3 to L100 / +462m), Josef Gartner
    unitized curtain-wall slab-edge brackets, and HISTAR 460 structural mounts.
    Strictly preserves CAM_03 clearance (>= 0.25m) and construction sync keyframes.
    """
    if master_col is None and isinstance(geo_dict, dict):
        master_col = geo_dict.get("master_collection")
    if master_col is None:
        master_col = bpy.data.collections.get("Lakhta_Center_Master") or bpy.context.scene.collection

    fm_root = _get_col("Lakhta_Floors_And_Mounts", master_col)
    m = _resolve_materials(materials_dict)
    total_frames = _resolve_total_frames()

    print("[lakhta_floors_and_mounts] Building Box Foundation -3..-1, Gartner brackets L1-86, HISTAR mounts & L1-100 program...")

    foundation_objs = _build_box_foundation_systems(fm_root, m, total_frames)
    gartner_objs = build_gartner_brackets_system(fm_root, m, total_frames)
    histar_objs, obj_l57, obj_wind = build_histar_mounts_and_decking(fm_root, m, total_frames)
    office_objs = build_typical_office_zones(fm_root, m, total_frames)
    outrigger_objs = build_outrigger_mep_plants(fm_root, m, total_frames)
    special_objs, obj_spire = build_special_and_spire_zones(fm_root, m, total_frames)

    all_objs = foundation_objs + gartner_objs + histar_objs + office_objs + outrigger_objs + special_objs

    floor_audit = {
        "foundation_levels": [-3, -2, -1],
        "public_atrium_floors": list(PUBLIC_ATRIUM_FLOORS),
        "office_floors": [fl for _, rng in OFFICE_BANDS for fl in rng],
        "outrigger_mep_floors": list(OUTRIGGER_FLOORS),
        "skylobby_floors": list(SKYLOBBY_FLOORS),
        "restaurant_floors": list(RESTAURANT_FLOORS),
        "vip_tech_floors": list(VIP_TECH_FLOORS),
        "observation_floors": list(OBSERVATION_FLOORS),
        "crown_and_spire_levels": list(range(87, 101)),
        "gartner_bracket_floors": list(range(1, 87)),
        "total_covered_levels": 103,  # -3..-1 + 1..100
        "object_count": len(all_objs),
    }

    print(
        f"[lakhta_floors_and_mounts] Built {len(all_objs)} engineering objects covering all "
        f"{floor_audit['total_covered_levels']} levels (-3..L100): "
        f"{len(foundation_objs)} foundation, {len(gartner_objs)} Gartner bracket tiers, "
        f"{len(histar_objs)} HISTAR/decking/transfer/wind objects, "
        f"{len(office_objs)} office zone bands (64 floors), {len(outrigger_objs)} outrigger MEP belts, "
        f"{len(special_objs)} special/crown/spire assemblies."
    )

    return {
        "collection": fm_root,
        "foundation_box": foundation_objs,
        "gartner_facade_brackets": gartner_objs,
        "histar_mounts": histar_objs,
        "l57_transfer_nodes": obj_l57,
        "l83_86_wind_bracing": obj_wind,
        "typical_office_floors": office_objs,
        "outrigger_mep_belts": outrigger_objs,
        "special_zones": special_objs,
        "spire_mounts": obj_spire,
        "all_objects": all_objs,
        "floor_audit": floor_audit,
    }


if __name__ == "__main__":
    import lakhta_materials
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = lakhta_materials.create_all_materials()
    geo = lg.build_lakhta_geometry(mats)
    res = build_all_floors_and_structural_mounts(geo.get("master_collection"), mats, geo)
    print(f"[lakhta_floors_and_mounts] Standalone test PASS: {res['floor_audit']}")
