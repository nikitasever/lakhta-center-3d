"""
lakhta_shafts_and_lifts.py — High-Detail 40-Shaft Schindler / Tower Zoned Elevator System
===========================================================================================
Reconstructs all 40 zoned elevator shafts inside the plumb B80 concrete core (-3 pit at
-17.65m up to L88 +377.35m) plus the Spire maintenance hoist (+377.35m to +448.20m) in
Blender 5.3 using fast batched BMesh and shared bpy.data.meshes instancing:

1. All 40 Zoned Shaft Banks inside Plumb B80 Core (aligned to CORE_SHAFTS @ 33.75 deg):
   - Low-Rise Zone 1 (L1-16), Mid-Low Zone 2 (L1-32 / L1-48)
   - Schindler 7000 Double-Deck Sky-Lobby Shuttles (L1/2 <-> L31/32 <-> L51/52)
   - 8 m/s Observation Express Shuttles (L1 <-> L83-86)
   - High-Rise Zone 3/4/5 local banks (L33-64, L51-80) & VIP Executive lifts
   - Pressurized GOST Firefighter lifts & -3 <-> L86 heavy Freight lifts
   - Spire Rack-and-Pinion Maintenance Hoist (L88 +377.35m -> +418.40m) & Upper Mast Winch (+423.8m -> +448.2m)

2. High-Detail Shaft Hardware & Mounts:
   - Machined T-section steel guide rails (car + counterweight rails) & bolted rail splice fishplates
   - Bolted steel wall rail fixing brackets (anchor plates, 4 hex bolts, gusset ribs & forged rail clips)
   - Steel shaft divider I-beams at slab horizons
   - Pit hydraulic oil buffers (2 car + 1 counterweight) & governor tension sheaves at -3 (-17.65m)
   - Overhead machine rooms at L17, L33, L49, L65, L80, L87 (grillage I-beams, PM gearless traction
     machines, multi-grooved sheaves, diverter sheaves, overspeed governors, VVVF cabinets & dynamic
     6-rope steel hoist cables coupled to every cab and counterweight)

3. High-Detail Schindler Cabs & Stacked Cast-Iron Counterweights:
   - Structural steel car sling (crosshead, upright stiles, safety plank, wedge safety gear blocks)
   - 4-corner spring-loaded 3-roller guide shoes hugging the machined T-rail blades
   - Tapered aerodynamic top/bottom fairings on express & double-deck shuttles
   - Motorized center-parting glass/stainless doors with linear door operator header
   - Lit cab interiors & 40 coupled stacked cast-iron counterweights
   - Synchronized construction growth visibility keyframes (f=90..1440) & zero CAM_03 collisions (>= 0.25m).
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


# ==============================================================================
# 1. MASTER ARCHITECTURAL & ELEVATOR ZONING CONSTANTS
# ==============================================================================

FLOOR_HEIGHT = 4.20
NUM_FLOORS = 86
BASEMENT_Z = -17.65
L88_ELEVATION = 377.35
PLAN_ROT_RAD = math.radians(33.75)
TOTAL_FRAMES = 1440


def _resolve_total_frames() -> int:
    try:
        import lakhta_animation as _la
        return max(TOTAL_FRAMES, int(getattr(_la, "TOTAL_FRAMES", TOTAL_FRAMES)))
    except Exception:
        return TOTAL_FRAMES


def _floor_core_ready_frame(fl: int) -> int:
    """Matches lakhta_animation.py core segment visibility schedule (f=90..332)."""
    if fl <= 0:
        return 91
    if fl < 45:
        return int(91 + (fl / 45.0) * (206 - 91))
    return int(207 + ((fl - 45) / max(1, 88 - 45)) * (333 - 207))


# ==============================================================================
# 2. 40 ZONED ELEVATOR SHAFTS REGISTRY (COMPATIBLE WITH lakhta_interior.py)
# ==============================================================================

def _fallback_get_core_shafts() -> list[dict]:
    """Exact 40-shaft core layout matching lakhta_interior.get_core_shafts()."""
    shafts = []
    idx = 0

    def add_shaft(cx, cy, wx, dy, fl_min, fl_max, zone, car_kind=None, glass_front=False, door_side="hall"):
        nonlocal idx
        shafts.append({
            "id": idx,
            "cx": cx,
            "cy": cy,
            "wx": wx,
            "dy": dy,
            "x0": cx - wx * 0.5,
            "x1": cx + wx * 0.5,
            "y0": cy - dy * 0.5,
            "y1": cy + dy * 0.5,
            "fl_min": fl_min,
            "fl_max": fl_max,
            "zone": zone,
            "car_kind": car_kind,
            "glass_front": glass_front,
            "door_side": door_side,
        })
        idx += 1

    for sy in (+1.0, -1.0):
        for sx in (-1.0, +1.0):
            if sx < 0:
                add_shaft(sx * 2.35, sy * 3.35, 1.40, 2.00, 0, 84, "TOURIST_EXPRESS", car_kind="panoramic", glass_front=True)
            else:
                add_shaft(sx * 2.35, sy * 3.35, 1.40, 2.00, 0, 86, "FIREFIGHTER_EXPRESS", car_kind="service", glass_front=(sy > 0))
            add_shaft(sx * 3.85, sy * 3.35, 1.40, 2.00, 0, 54, "EXPRESS_DOUBLE_DECK", car_kind="double_deck", glass_front=True)
            add_shaft(sx * 5.35, sy * 3.35, 1.40, 2.00, 0, 80, "HIGH_RISE_Z3", car_kind="double_deck" if sx < 0 else None, glass_front=(sx < 0))
            add_shaft(sx * 6.85, sy * 3.35, 1.40, 2.00, 0, 80, "HIGH_RISE_Z3", car_kind="standard" if (sx > 0 and sy < 0) else None, glass_front=(sx < 0 and sy > 0))
            add_shaft(sx * 8.35, sy * 3.35, 1.40, 2.00, 0, 54, "MID_RISE_Z2", car_kind="standard" if (sx < 0 and sy < 0) else None, glass_front=False)

    for sx, sy in ((-1.0, +1.0), (+1.0, -1.0)):
        add_shaft(sx * 2.35, sy * 5.65, 1.40, 1.90, 0, 80, "HIGH_RISE_Z3", car_kind="standard" if sx < 0 else None, door_side="rear")
        add_shaft(sx * 3.85, sy * 5.65, 1.40, 1.90, 0, 54, "MID_RISE_Z2", door_side="rear")
        add_shaft(sx * 5.35, sy * 5.65, 1.40, 1.90, 0, 54, "MID_RISE_Z2", door_side="rear")
        add_shaft(sx * 6.85, sy * 5.65, 1.40, 1.90, 0, 34, "LOW_RISE_Z1", door_side="rear")

    for sx, sy in ((-1.0, +1.0), (+1.0, -1.0)):
        add_shaft(sx * 2.35, sy * 7.65, 1.40, 1.70, 0, 34, "LOW_RISE_Z1", car_kind="standard" if sy > 0 else None, door_side="rear")
        add_shaft(sx * 3.85, sy * 7.65, 1.40, 1.70, 0, 34, "LOW_RISE_Z1", door_side="rear")
        add_shaft(sx * 5.25, sy * 7.45, 1.20, 1.50, 0, 34, "LOW_RISE_Z1", door_side="rear")

    for sx, sy in ((+1.0, +1.0), (-1.0, -1.0)):
        add_shaft(sx * 6.25, sy * 5.60, 1.30, 1.70, 0, 34, "LOW_RISE_Z1", door_side="cross")
        add_shaft(sx * 2.35, sy * 8.30, 1.40, 1.50, 0, 34, "LOW_RISE_Z1", door_side="rear")
        add_shaft(sx * 3.85, sy * 8.30, 1.40, 1.50, 0, 34, "SERVICE_LOW", door_side="rear")

    return shafts


def get_zoned_shafts() -> list[dict]:
    """
    Returns enriched specification of all 40 Lakhta Center elevator shafts, mapping
    each shaft to its Schindler operational zone, machine room level, cab type,
    counterweight pocket coordinate, and collision-free travel envelope.
    """
    try:
        import lakhta_interior as li
        raw_shafts = [dict(s) for s in li.get_core_shafts()]
    except Exception:
        raw_shafts = _fallback_get_core_shafts()

    # Exact zoning & machine-room allocation across all 40 shafts (L17, L33, L49, L65, L80, L87)
    mr_low_z1_ids = {29, 30, 31, 32, 33}         # L1-16 bank -> MR at L17 (71.4m)
    mr_midlow_z2_ids = {19, 25, 34, 35, 37, 38}  # L1-32 bank -> MR at L33 (138.6m)
    mr_midhigh_ids = {21, 22, 23, 24, 26, 27}    # L1/33-48 bank -> MR at L49 (205.8m)
    mr_zone4_ids = {3, 7, 8}                     # L33-64 bank -> MR at L65 (273.0m)
    mr_vip_z5_ids = {13, 17, 18, 20}             # L51-78 / VIP L1-78 -> MR at L80 (336.0m)
    freight_heavy_ids = {15, 36, 39}             # -3 <-> L86 heavy freight / service

    enriched = []
    for s in raw_shafts:
        sid = s["id"]
        zone = s["zone"]
        existing_kind = s.get("car_kind")
        fl_max = s["fl_max"]

        # Assign machine room floor strictly at or below fl_max (and above existing car z_max!)
        if sid in mr_low_z1_ids:
            mr_fl = 17
            schindler_zone = "LOW_RISE_Z1_L1_16"
            cab_style = "standard"
            z_min, z_max = 1.0 * FLOOR_HEIGHT, 14.5 * FLOOR_HEIGHT
        elif sid in mr_midlow_z2_ids or sid == 28:
            mr_fl = 33
            schindler_zone = "MID_LOW_Z2_L1_32"
            cab_style = "standard"
            z_min, z_max = 1.0 * FLOOR_HEIGHT, 30.5 * FLOOR_HEIGHT
        elif sid in mr_midhigh_ids:
            mr_fl = 49
            schindler_zone = "MID_HIGH_Z2_L33_48"
            cab_style = "standard"
            z_min, z_max = 31.0 * FLOOR_HEIGHT, 46.5 * FLOOR_HEIGHT
        elif sid in mr_zone4_ids:
            mr_fl = 65
            schindler_zone = "HIGH_RISE_Z4_L33_64"
            cab_style = "double_deck"
            z_min, z_max = 31.0 * FLOOR_HEIGHT, 61.5 * FLOOR_HEIGHT
        elif sid in mr_vip_z5_ids:
            mr_fl = 80
            schindler_zone = "VIP_EXEC_L1_78" if sid in (17, 20) else "HIGH_RISE_Z5_L51_78"
            cab_style = "vip" if sid in (17, 20) else "standard"
            z_min = (1.0 * FLOOR_HEIGHT) if sid in (17, 20) else (51.0 * FLOOR_HEIGHT)
            z_max = 77.5 * FLOOR_HEIGHT
        elif zone == "TOURIST_EXPRESS":
            mr_fl = 87
            schindler_zone = "OBS_EXPRESS_8MS_L1_86"
            cab_style = "panoramic"
            z_min, z_max = 3.0 * FLOOR_HEIGHT, 82.0 * FLOOR_HEIGHT
        elif zone == "FIREFIGHTER_EXPRESS":
            mr_fl = 87
            schindler_zone = "HEAVY_FREIGHT_B3_L86" if sid == 15 else "GOST_FIREFIGHTER_B3_L86"
            cab_style = "freight" if sid == 15 else "service"
            z_min, z_max = -2.0 * FLOOR_HEIGHT, 84.5 * FLOOR_HEIGHT
        elif zone == "EXPRESS_DOUBLE_DECK":
            mr_fl = 54
            schindler_zone = "SCHINDLER_7000_DOUBLE_DECK_SHUTTLE"
            cab_style = "double_deck"
            z_min, z_max = 1.0 * FLOOR_HEIGHT, 51.0 * FLOOR_HEIGHT
        elif sid in (4, 9, 14):
            mr_fl = 54
            schindler_zone = "MID_RISE_Z2_L1_52"
            cab_style = "standard"
            z_min, z_max = 1.0 * FLOOR_HEIGHT, 51.5 * FLOOR_HEIGHT
        elif sid in (2, 12):
            mr_fl = 80
            schindler_zone = "HIGH_RISE_Z3_DOUBLE_DECK_L51_80"
            cab_style = "double_deck"
            z_min, z_max = 50.0 * FLOOR_HEIGHT, 77.5 * FLOOR_HEIGHT
        elif sid in freight_heavy_ids:
            mr_fl = 33
            schindler_zone = "HEAVY_FREIGHT_LOW_B3_L32"
            cab_style = "freight"
            z_min, z_max = -2.0 * FLOOR_HEIGHT, 30.5 * FLOOR_HEIGHT
        else:
            mr_fl = min(fl_max, 80)
            schindler_zone = zone
            cab_style = existing_kind or "standard"
            z_min, z_max = 1.0 * FLOOR_HEIGHT, (mr_fl - 2.5) * FLOOR_HEIGHT

        # Counterweight rests in rear pocket inside the shaft (opposite lobby door side)
        cwt_side = 1.0 if s["cy"] >= 0.0 else -1.0
        cwt_y = (s["y1"] - 0.14) if cwt_side > 0.0 else (s["y0"] + 0.14)

        # Effective shaft rail span: terminates cleanly at mr_fl (or L87 for L84-86 express/fire)
        rail_fl_max = max(fl_max, 87) if mr_fl == 87 else fl_max

        s["schindler_zone"] = schindler_zone
        s["machine_room_fl"] = mr_fl
        s["rail_fl_max"] = rail_fl_max
        s["cab_style"] = cab_style
        s["cwt_side"] = cwt_side
        s["cwt_y"] = cwt_y
        s["z_travel_min"] = z_min
        s["z_travel_max"] = z_max
        s["has_existing_car"] = existing_kind is not None
        enriched.append(s)

    return enriched


# ==============================================================================
# 3. MATERIALS & PROCEDURAL FALLBACKS (ZERO TEX_IMAGE)
# ==============================================================================

MAT_KEYS = [
    "machined_guide_rail_steel",  # 0: precision-planed T-rail steel
    "cast_aluminum_bracket",      # 1: bolted rail fixing brackets, anchor plates & door headers
    "histar_primer_steel",        # 2: shaft divider I-beams, car sling, counterweight frame
    "hall_rigging_steel",         # 3: cast-iron counterweight blocks, PM motor stator, buffers
    "brushed_stainless",          # 4: cab cladding, aerodynamic fairings, handrails, tension sheave
    "elevator_stainless",         # 5: bright stainless hoist ropes, polished door stiles
    "interior_glass",             # 6: tempered panoramic glass & door glazing
    "interior_lighting",          # 7: 3200K luminous ceiling diffusers & backlit panels
    "watermist_pipe_red",         # 8: hydraulic buffer accents, safety gear, governor & stop boxes
    "schindler_port_panel",       # 9: cyan PORT HMI & drive cabinet screens
    "tmd_mass_gold_steel",        # 10: brass/gold encoder caps, buffer collars & spire hoist accents
]


def _set_bsdf(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return


def _make_procedural_fallback(mat_name: str, color, metallic=0.5, roughness=0.4,
                              emission=None, em_strength=0.0, transmission=0.0, alpha=1.0):
    existing = bpy.data.materials.get(mat_name)
    if existing:
        return existing
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (360, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    _set_bsdf(bsdf, ("Base Color",), color)
    _set_bsdf(bsdf, ("Metallic",), metallic)
    _set_bsdf(bsdf, ("Roughness",), roughness)
    _set_bsdf(bsdf, ("Alpha",), alpha)
    if transmission > 0.0:
        _set_bsdf(bsdf, ("Transmission Weight", "Transmission"), transmission)
        _set_bsdf(bsdf, ("IOR",), 1.52)
    if emission is not None and em_strength > 0.0:
        _set_bsdf(bsdf, ("Emission Color", "Emission"), emission)
        _set_bsdf(bsdf, ("Emission Strength",), em_strength)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def resolve_shaft_materials(materials_dict: dict | None) -> list[bpy.types.Material]:
    """Resolves the 11-slot material list from materials_dict with procedural PBR fallbacks."""
    src = dict(materials_dict) if isinstance(materials_dict, dict) else {}
    fallbacks = {
        "machined_guide_rail_steel": ("Mat_Machined_Guide_Rail_Steel", (0.72, 0.74, 0.77, 1.0), 0.94, 0.18, None, 0.0, 0.0, 1.0),
        "cast_aluminum_bracket": ("Mat_Cast_Aluminum_Bracket", (0.56, 0.59, 0.62, 1.0), 0.88, 0.34, None, 0.0, 0.0, 1.0),
        "histar_primer_steel": ("Mat_HISTAR_Primer_Steel", (0.14, 0.19, 0.24, 1.0), 0.55, 0.46, None, 0.0, 0.0, 1.0),
        "hall_rigging_steel": ("Mat_Hall_Rigging_Steel", (0.10, 0.11, 0.13, 1.0), 0.78, 0.42, None, 0.0, 0.0, 1.0),
        "brushed_stainless": ("Mat_Brushed_Stainless", (0.68, 0.70, 0.73, 1.0), 0.95, 0.24, None, 0.0, 0.0, 1.0),
        "elevator_stainless": ("Mat_Elevator_Stainless", (0.60, 0.63, 0.66, 1.0), 0.92, 0.20, None, 0.0, 0.0, 1.0),
        "interior_glass": ("Mat_Interior_Glass", (0.78, 0.88, 0.94, 1.0), 0.0, 0.05, None, 0.0, 0.88, 0.35),
        "interior_lighting": ("Mat_Interior_Warm_3200K", (1.0, 0.86, 0.64, 1.0), 0.0, 0.20, (1.0, 0.84, 0.58, 1.0), 6.5, 0.0, 1.0),
        "watermist_pipe_red": ("Mat_Watermist_Pipe_Red", (0.72, 0.06, 0.05, 1.0), 0.25, 0.32, None, 0.0, 0.0, 1.0),
        "schindler_port_panel": ("Mat_Schindler_PORT_Panel", (0.04, 0.48, 0.72, 1.0), 0.10, 0.12, (0.08, 0.72, 0.96, 1.0), 3.2, 0.0, 1.0),
        "tmd_mass_gold_steel": ("Mat_TMD_Mass_Gold_Steel", (0.78, 0.58, 0.18, 1.0), 0.92, 0.24, None, 0.0, 0.0, 1.0),
    }
    mat_list = []
    for k in MAT_KEYS:
        m = src.get(k)
        if m is None:
            fb = fallbacks[k]
            m = _make_procedural_fallback(*fb)
        mat_list.append(m)
    return mat_list


# ==============================================================================
# 4. FAST BATCHED BMESH GEOMETRY PRIMITIVES
# ==============================================================================

class _ShaftBMesh:
    """Ultra-fast O(N) batched mesh builder supporting multi-material boxes, cylinders, prisms, T-rails & brackets."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.f_mats = []
        self.smooth_flags = []

    def add_box(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
                mat_idx: int = 0, smooth: bool = False):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        if (x1 - x0) < 1e-4 or (y1 - y0) < 1e-4 or (z1 - z0) < 1e-4:
            return
        b = len(self.verts)
        self.verts.extend([
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ])
        self.faces.extend([
            (b + 0, b + 3, b + 2, b + 1),
            (b + 4, b + 5, b + 6, b + 7),
            (b + 0, b + 1, b + 5, b + 4),
            (b + 1, b + 2, b + 6, b + 5),
            (b + 2, b + 3, b + 7, b + 6),
            (b + 3, b + 0, b + 4, b + 7),
        ])
        self.f_mats.extend([mat_idx] * 6)
        self.smooth_flags.extend([smooth] * 6)

    def add_oriented_box(self, p0_xy: tuple, p1_xy: tuple, width: float, z0: float, z1: float,
                         mat_idx: int = 0, smooth: bool = False):
        dx = p1_xy[0] - p0_xy[0]
        dy = p1_xy[1] - p0_xy[1]
        length = math.hypot(dx, dy)
        if z1 < z0:
            z0, z1 = z1, z0
        if length < 1e-4 or width < 1e-4 or (z1 - z0) < 1e-4:
            return
        hw = width * 0.5
        nx = -dy / length * hw
        ny = dx / length * hw
        b = len(self.verts)
        self.verts.extend([
            (p0_xy[0] - nx, p0_xy[1] - ny, z0),
            (p1_xy[0] - nx, p1_xy[1] - ny, z0),
            (p1_xy[0] + nx, p1_xy[1] + ny, z0),
            (p0_xy[0] + nx, p0_xy[1] + ny, z0),
            (p0_xy[0] - nx, p0_xy[1] - ny, z1),
            (p1_xy[0] - nx, p1_xy[1] - ny, z1),
            (p1_xy[0] + nx, p1_xy[1] + ny, z1),
            (p0_xy[0] + nx, p0_xy[1] + ny, z1),
        ])
        self.faces.extend([
            (b + 0, b + 3, b + 2, b + 1),
            (b + 4, b + 5, b + 6, b + 7),
            (b + 0, b + 1, b + 5, b + 4),
            (b + 1, b + 2, b + 6, b + 5),
            (b + 2, b + 3, b + 7, b + 6),
            (b + 3, b + 0, b + 4, b + 7),
        ])
        self.f_mats.extend([mat_idx] * 6)
        self.smooth_flags.extend([smooth] * 6)

    def add_cylinder(self, cx: float, cy: float, cz: float, r1: float, r2: float, length: float,
                     segs: int = 12, axis: str = "Z", mat_idx: int = 0, smooth: bool = True):
        if length < 1e-4 or (r1 < 1e-4 and r2 < 1e-4):
            return
        r1 = max(1e-4, r1)
        r2 = max(1e-4, r2)
        hl = length * 0.5
        if axis == "X":
            ux, uy, uz = 0.0, 1.0, 0.0
            vx, vy, vz = 0.0, 0.0, 1.0
            wx, wy, wz = 1.0, 0.0, 0.0
        elif axis == "Y":
            ux, uy, uz = 0.0, 0.0, 1.0
            vx, vy, vz = 1.0, 0.0, 0.0
            wx, wy, wz = 0.0, 1.0, 0.0
        else:
            ux, uy, uz = 1.0, 0.0, 0.0
            vx, vy, vz = 0.0, 1.0, 0.0
            wx, wy, wz = 0.0, 0.0, 1.0

        b = len(self.verts)
        for ring_r, sgn in ((r1, -1.0), (r2, +1.0)):
            ox = cx + wx * (hl * sgn)
            oy = cy + wy * (hl * sgn)
            oz = cz + wz * (hl * sgn)
            for k in range(segs):
                a = 2.0 * math.pi * (k / segs)
                ca, sa = math.cos(a) * ring_r, math.sin(a) * ring_r
                self.verts.append((ox + ux * ca + vx * sa, oy + uy * ca + vy * sa, oz + uz * ca + vz * sa))

        for k in range(segs):
            kn = (k + 1) % segs
            self.faces.append((b + k, b + kn, b + segs + kn, b + segs + k))
            self.f_mats.append(mat_idx)
            self.smooth_flags.append(smooth)
        self.faces.append(tuple(b + (segs - 1 - k) for k in range(segs)))
        self.faces.append(tuple(b + segs + k for k in range(segs)))
        self.f_mats.extend([mat_idx, mat_idx])
        self.smooth_flags.extend([False, False])

    def add_taper_box(self, x0b: float, x1b: float, y0b: float, y1b: float, z0: float,
                      x0t: float, x1t: float, y0t: float, y1t: float, z1: float,
                      mat_idx: int = 0, smooth: bool = False):
        if z1 < z0:
            x0b, x0t = x0t, x0b
            x1b, x1t = x1t, x1b
            y0b, y0t = y0t, y0b
            y1b, y1t = y1t, y1b
            z0, z1 = z1, z0
        b = len(self.verts)
        self.verts.extend([
            (x0b, y0b, z0), (x1b, y0b, z0), (x1b, y1b, z0), (x0b, y1b, z0),
            (x0t, y0t, z1), (x1t, y0t, z1), (x1t, y1t, z1), (x0t, y1t, z1),
        ])
        self.faces.extend([
            (b + 0, b + 3, b + 2, b + 1),
            (b + 4, b + 5, b + 6, b + 7),
            (b + 0, b + 1, b + 5, b + 4),
            (b + 1, b + 2, b + 6, b + 5),
            (b + 2, b + 3, b + 7, b + 6),
            (b + 3, b + 0, b + 4, b + 7),
        ])
        self.f_mats.extend([mat_idx] * 6)
        self.smooth_flags.extend([smooth] * 6)

    def add_t_rail(self, bx: float, by: float, z0: float, z1: float, inward_dir: tuple[float, float],
                   flange_w: float = 0.14, flange_t: float = 0.016, blade_t: float = 0.022,
                   blade_h: float = 0.092, mat_idx: int = 0):
        """
        Builds a true machined T-section elevator guide rail starting at wall/bracket face (bx, by)
        and projecting along unit vector inward_dir = (ix, iy) into the shaft.
        """
        ix, iy = inward_dir
        tx, ty = -iy, ix  # tangent along flange width
        # Base mounting flange
        p_f0 = (bx + ix * (flange_t * 0.5) - tx * (flange_w * 0.5), by + iy * (flange_t * 0.5) - ty * (flange_w * 0.5))
        p_f1 = (bx + ix * (flange_t * 0.5) + tx * (flange_w * 0.5), by + iy * (flange_t * 0.5) + ty * (flange_w * 0.5))
        self.add_oriented_box(p_f0, p_f1, flange_t, z0, z1, mat_idx=mat_idx, smooth=False)
        # Machined central running blade
        p_b0 = (bx + ix * flange_t, by + iy * flange_t)
        p_b1 = (bx + ix * (flange_t + blade_h), by + iy * (flange_t + blade_h))
        self.add_oriented_box(p_b0, p_b1, blade_t, z0, z1, mat_idx=mat_idx, smooth=False)

    def add_i_beam(self, p0_xy: tuple, p1_xy: tuple, z0: float, z1: float,
                   flange_w: float = 0.14, flange_t: float = 0.020, web_t: float = 0.016, mat_idx: int = 2):
        """Builds a true 3-part structural I-beam (bottom flange, web, top flange)."""
        self.add_oriented_box(p0_xy, p1_xy, flange_w, z0, z0 + flange_t, mat_idx=mat_idx)
        self.add_oriented_box(p0_xy, p1_xy, web_t, z0 + flange_t, z1 - flange_t, mat_idx=mat_idx)
        self.add_oriented_box(p0_xy, p1_xy, flange_w, z1 - flange_t, z1, mat_idx=mat_idx)

    def add_rail_bracket(self, wall_x: float, wall_y: float, z_pos: float, inward_dir: tuple[float, float],
                         standoff: float = 0.032, flange_w: float = 0.14):
        """
        Builds a bolted steel wall rail fixing bracket ('кронштейн крепления направляющей к ядру'):
        - Wall anchor plate (0.24m x 0.16m x 0.016m)
        - 4 M16 hex anchor bolt heads
        - Slotted C-channel bracket arm + diagonal gusset rib
        - 2 forged steel rail clips clamping the T-rail base flange
        """
        ix, iy = inward_dir
        tx, ty = -iy, ix
        # 1. Wall anchor plate flush to core/divider wall
        ap_w = flange_w + 0.12
        ap_h = 0.16
        p0 = (wall_x + ix * 0.008 - tx * (ap_w * 0.5), wall_y + iy * 0.008 - ty * (ap_w * 0.5))
        p1 = (wall_x + ix * 0.008 + tx * (ap_w * 0.5), wall_y + iy * 0.008 + ty * (ap_w * 0.5))
        self.add_oriented_box(p0, p1, 0.016, z_pos - ap_h * 0.5, z_pos + ap_h * 0.5, mat_idx=2)

        # 2. 4 Corner M16 anchor bolt heads
        bolt_axis = "X" if abs(ix) > 0.5 else "Y"
        for s_t in (-1.0, +1.0):
            for s_z in (-1.0, +1.0):
                bx = wall_x + ix * 0.022 + tx * (s_t * (ap_w * 0.38))
                by = wall_y + iy * 0.022 + ty * (s_t * (ap_w * 0.38))
                bz = z_pos + s_z * 0.052
                self.add_cylinder(bx, by, bz, 0.014, 0.014, 0.016, segs=6, axis=bolt_axis, mat_idx=4, smooth=False)

        # 3. Horizontal cantilever bracket arm & diagonal gusset rib supporting the rail flange
        arm_w = flange_w + 0.06
        a0 = (wall_x + ix * 0.016, wall_y + iy * 0.016)
        a1 = (wall_x + ix * standoff, wall_y + iy * standoff)
        self.add_oriented_box(a0, a1, arm_w, z_pos - 0.032, z_pos + 0.032, mat_idx=1)
        # Diagonal gusset rib beneath bracket arm
        g0 = (wall_x + ix * 0.016, wall_y + iy * 0.016)
        g1 = (wall_x + ix * (standoff + 0.010), wall_y + iy * (standoff + 0.010))
        self.add_oriented_box(g0, g1, 0.016, z_pos - 0.095, z_pos - 0.032, mat_idx=2)

        # 4. 2 Forged steel rail clips gripping left & right wings of T-rail base flange
        for s_t in (-1.0, +1.0):
            clip_t = s_t * (flange_w * 0.5 + 0.008)
            c0 = (wall_x + ix * (standoff - 0.004) + tx * (clip_t - 0.018),
                  wall_y + iy * (standoff - 0.004) + ty * (clip_t - 0.018))
            c1 = (wall_x + ix * (standoff - 0.004) + tx * (clip_t + 0.018),
                  wall_y + iy * (standoff - 0.004) + ty * (clip_t + 0.018))
            self.add_oriented_box(c0, c1, 0.026, z_pos - 0.022, z_pos + 0.022, mat_idx=1)
            # Clip clamping bolt
            cbx = wall_x + ix * (standoff + 0.018) + tx * clip_t
            cby = wall_y + iy * (standoff + 0.018) + ty * clip_t
            self.add_cylinder(cbx, cby, z_pos, 0.009, 0.009, 0.014, segs=6, axis=bolt_axis, mat_idx=4, smooth=False)

    def to_mesh(self, name: str, mat_list: list) -> bpy.types.Mesh:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        for m in mat_list:
            mesh.materials.append(m)
        if self.faces:
            mesh.polygons.foreach_set("material_index", self.f_mats)
            mesh.polygons.foreach_set("use_smooth", self.smooth_flags)
        mesh.update()
        return mesh


# ==============================================================================
# 5. COLLECTION & TIMELINE SYNC HELPERS
# ==============================================================================

def _get_or_create_collection(name: str, parent=None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        if parent is not None:
            parent.children.link(col)
        else:
            bpy.context.scene.collection.children.link(col)
    return col


def _link_obj(name: str, mesh: bpy.types.Mesh, loc=(0.0, 0.0, 0.0), rot_z: float = 0.0,
              collection=None, parent=None) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, rot_z)
    if parent is not None:
        obj.parent = parent
    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(obj)
    return obj


def _animate_visibility(obj: bpy.types.Object, visible_ranges: list[tuple[int, int]]):
    """Animates hide_viewport & hide_render using CONSTANT interpolation (Blender 5.3 compatible)."""
    if not obj:
        return
    try:
        import lakhta_animation as la
        la.animate_obj_visibility(obj, visible_ranges)
        return
    except Exception:
        pass

    tf = _resolve_total_frames()
    key_frames = {1, tf}
    for s, e in visible_ranges:
        key_frames.add(max(1, s))
        key_frames.add(min(tf, e))
        if s > 1:
            key_frames.add(s - 1)
        if e < tf:
            key_frames.add(e + 1)
    for f in sorted(key_frames):
        vis = any(s <= f <= e for s, e in visible_ranges)
        obj.hide_viewport = not vis
        obj.hide_render = not vis
        obj.keyframe_insert("hide_viewport", frame=f)
        obj.keyframe_insert("hide_render", frame=f)


def _apply_bezier(obj: bpy.types.Object):
    try:
        import lakhta_animation as la
        la.apply_fcurve_interpolation(obj, "BEZIER")
    except Exception:
        pass


# ==============================================================================
# 6. PIT HYDRAULIC BUFFERS & GOVERNOR TENSION SHEAVES (-3 @ -17.65m)
# ==============================================================================

def build_pit_buffers_and_sheaves(parent_col, shafts: list[dict], mat_list: list) -> bpy.types.Object:
    """Builds -3 (-17.65m) pit hydraulic oil buffers, buffer plinths & tension sheaves for all 40 shafts."""
    sb = _ShaftBMesh()
    z_pit = 0.0  # placed at world z = BASEMENT_Z (-17.65m)

    for sh in shafts:
        cx, cy = sh["cx"], sh["cy"]
        x0, x1, y0, y1 = sh["x0"], sh["x1"], sh["y0"], sh["y1"]
        cwt_y = sh["cwt_y"]
        cwt_dir_y = -1.0 if sh["cwt_side"] > 0 else +1.0

        # Concrete/steel raised buffer pedestal beam
        sb.add_box(cx - 0.44, cx + 0.44, cy - 0.22, cy + 0.22, z_pit, z_pit + 0.55, mat_idx=2)
        # 2 Car hydraulic oil buffers (cylinders + flanges + chrome plungers + rubber impact heads)
        for bx_off in (-0.24, +0.24):
            bx = cx + bx_off
            sb.add_box(bx - 0.13, bx + 0.13, cy - 0.13, cy + 0.13, z_pit + 0.55, z_pit + 0.60, mat_idx=2)
            sb.add_cylinder(bx, cy, z_pit + 1.10, 0.095, 0.095, 1.00, segs=10, axis="Z", mat_idx=3)
            sb.add_cylinder(bx, cy, z_pit + 1.88, 0.048, 0.048, 0.62, segs=10, axis="Z", mat_idx=0)
            sb.add_cylinder(bx, cy, z_pit + 2.22, 0.085, 0.085, 0.08, segs=10, axis="Z", mat_idx=8)
            # Side oil return reservoir pipe
            sb.add_cylinder(bx + 0.10, cy, z_pit + 1.08, 0.018, 0.018, 0.72, segs=6, axis="Z", mat_idx=8)

        # Counterweight buffer pedestal + oil buffer
        sb.add_box(cx - 0.22, cx + 0.22, cwt_y - 0.12, cwt_y + 0.12, z_pit, z_pit + 0.50, mat_idx=2)
        sb.add_cylinder(cx, cwt_y, z_pit + 0.92, 0.082, 0.082, 0.84, segs=10, axis="Z", mat_idx=3)
        sb.add_cylinder(cx, cwt_y, z_pit + 1.54, 0.042, 0.042, 0.48, segs=10, axis="Z", mat_idx=0)
        sb.add_cylinder(cx, cwt_y, z_pit + 1.81, 0.075, 0.075, 0.07, segs=10, axis="Z", mat_idx=8)

        # Governor tension sheave assembly mounted beside left rail in pit
        ts_x = x0 + 0.18
        ts_y = cy + cwt_dir_y * 0.42
        sb.add_box(x0 + 0.02, ts_x + 0.08, ts_y - 0.06, ts_y + 0.06, z_pit + 0.42, z_pit + 0.50, mat_idx=2)
        sb.add_cylinder(ts_x, ts_y, z_pit + 0.82, 0.15, 0.15, 0.055, segs=12, axis="X", mat_idx=4)
        sb.add_box(ts_x - 0.06, ts_x + 0.06, ts_y - 0.09, ts_y + 0.09, z_pit + 0.24, z_pit + 0.56, mat_idx=3)
        # Pit emergency stop switch box & short steel access ladder
        sb.add_box(x1 - 0.10, x1 - 0.02, cy - 0.36, cy - 0.24, z_pit + 1.25, z_pit + 1.45, mat_idx=8)
        for lr_y in (cy - 0.52, cy - 0.28):
            sb.add_box(x1 - 0.09, x1 - 0.05, lr_y - 0.015, lr_y + 0.015, z_pit + 0.10, z_pit + 3.20, mat_idx=2)
        for rz in (0.45, 0.85, 1.25, 1.65, 2.05, 2.45, 2.85):
            sb.add_box(x1 - 0.08, x1 - 0.06, cy - 0.52, cy - 0.28, z_pit + rz, z_pit + rz + 0.025, mat_idx=4)

    mesh = sb.to_mesh("Mesh_Lakhta_Shafts_Pit_Buffers_Sheaves", mat_list)
    obj = _link_obj(
        "Lakhta_Shafts_Pit_Buffers_And_Sheaves", mesh,
        loc=(0.0, 0.0, BASEMENT_Z), rot_z=PLAN_ROT_RAD, collection=parent_col,
    )
    obj["zone"] = "PIT_B3_BUFFERS_SHEAVES"
    return obj


# ==============================================================================
# 7. PER-FLOOR SHAFT HARDWARE: T-RAILS, BOLTED BRACKETS & DIVIDER I-BEAMS
# ==============================================================================

def _build_floor_shaft_hw_mesh(name: str, fl: int, floor_h: float, shafts: list[dict], mat_list: list) -> bpy.types.Mesh:
    """
    Builds high-detail T-section car & counterweight guide rails, bolted steel wall rail
    fixing brackets ('кронштейны крепления направляющих'), splice fishplates, and
    structural divider I-beams for every active shaft on floor `fl`.
    """
    sb = _ShaftBMesh()
    z_top = floor_h

    # Bracket vertical tiers: 2 tiers per 4.2m floor, or 8 tiers across 17.65m basement
    if floor_h > 8.0:
        bracket_zs = [1.8 + 2.1 * k for k in range(8)]
    else:
        bracket_zs = [0.95, 3.05]

    for sh in shafts:
        if not (sh["fl_min"] <= fl <= sh["rail_fl_max"]):
            continue
        x0, x1, y0, y1 = sh["x0"], sh["x1"], sh["y0"], sh["y1"]
        cx, cy = sh["cx"], sh["cy"]
        cwt_y = sh["cwt_y"]
        cwt_dir_y = -1.0 if sh["cwt_side"] > 0 else +1.0
        wall_y_cwt = y1 if sh["cwt_side"] > 0 else y0

        # 1. Steel shaft divider I-beams at slab horizon with bolted end gussets
        z_ib0 = max(0.0, z_top - 0.34)
        z_ib1 = min(z_top, z_top - 0.12)
        sb.add_i_beam((x0, y0 + 0.05), (x0, y1 - 0.05), z_ib0, z_ib1, flange_w=0.11, flange_t=0.018, web_t=0.014, mat_idx=2)
        sb.add_i_beam((x1, y0 + 0.05), (x1, y1 - 0.05), z_ib0, z_ib1, flange_w=0.11, flange_t=0.018, web_t=0.014, mat_idx=2)
        sb.add_i_beam((x0 + 0.05, y0), (x1 - 0.05, y0), z_ib0, z_ib1, flange_w=0.11, flange_t=0.018, web_t=0.014, mat_idx=2)
        sb.add_i_beam((x0 + 0.05, y1), (x1 - 0.05, y1), z_ib0, z_ib1, flange_w=0.11, flange_t=0.018, web_t=0.014, mat_idx=2)

        # 2. Machined T-section Car Guide Rails (left & right walls, blade proud at +-0.573m)
        rail_standoff = 0.028
        sb.add_t_rail(x0 + rail_standoff, cy, 0.0, z_top, (+1.0, 0.0), flange_w=0.135, flange_t=0.015, blade_t=0.022, blade_h=0.088, mat_idx=0)
        sb.add_t_rail(x1 - rail_standoff, cy, 0.0, z_top, (-1.0, 0.0), flange_w=0.135, flange_t=0.015, blade_t=0.022, blade_h=0.088, mat_idx=0)

        # Rail splice fishplates at slab boundary
        sb.add_box(x0 + 0.012, x0 + 0.028, cy - 0.072, cy + 0.072, max(0.0, z_top - 0.22), z_top, mat_idx=2)
        sb.add_box(x1 - 0.028, x1 - 0.012, cy - 0.072, cy + 0.072, max(0.0, z_top - 0.22), z_top, mat_idx=2)

        # 3. Twin Counterweight T-section Guide Rails (along rear pocket wall)
        cwt_x_off = min(0.38, sh["wx"] * 0.27)
        for sx_c in (-1.0, +1.0):
            rx_c = cx + sx_c * cwt_x_off
            sb.add_t_rail(
                rx_c, wall_y_cwt + cwt_dir_y * 0.022, 0.0, z_top,
                (0.0, cwt_dir_y), flange_w=0.095, flange_t=0.012, blade_t=0.016, blade_h=0.062, mat_idx=0,
            )

        # 4. Bolted Steel Wall Rail Fixing Brackets ('кронштейны крепления направляющих к ядру')
        for bz in bracket_zs:
            if bz >= z_top - 0.08:
                continue
            sb.add_rail_bracket(x0, cy, bz, (+1.0, 0.0), standoff=rail_standoff, flange_w=0.135)
            sb.add_rail_bracket(x1, cy, bz, (-1.0, 0.0), standoff=rail_standoff, flange_w=0.135)
            for sx_c in (-1.0, +1.0):
                rx_c = cx + sx_c * cwt_x_off
                sb.add_rail_bracket(rx_c, wall_y_cwt, bz, (0.0, cwt_dir_y), standoff=0.022, flange_w=0.095)

    return sb.to_mesh(name, mat_list)


# ==============================================================================
# 8. OVERHEAD MACHINE ROOMS (L17, L33, L49, L65, L80, L87)
# ==============================================================================

def build_overhead_machine_rooms(parent_col, shafts: list[dict], mat_list: list) -> list[bpy.types.Object]:
    """
    Constructs 6 dedicated Schindler machine rooms at L17, L33, L49, L65, L80, and L87:
    - Heavy structural grillage I-beams on elastomer isolation pads
    - Gearless Permanent-Magnet (PM) traction machines with ribbed stator drums,
      multi-grooved main drive sheaves, dual caliper disc brakes & gold encoder caps
    - Deflector/diverter sheaves aligned to counterweight pockets
    - Overspeed governor assemblies & VVVF traction drive cabinets
    """
    mr_levels = [17, 33, 49, 65, 80, 87]
    mr_objs = []

    for mr_fl in mr_levels:
        z_mr = mr_fl * FLOOR_HEIGHT
        sb = _ShaftBMesh()
        # Match shafts whose machine room sits at this floor (L54 express double-deck also shows secondary controller bank at L49)
        target_fl_match = {mr_fl}
        if mr_fl == 49:
            target_fl_match.add(54)

        active_here = [s for s in shafts if s["machine_room_fl"] in target_fl_match]
        # Build full traction machine skids above shafts terminating at mr_fl; drive banks at L49 for L54 shafts
        for sh in active_here:
            cx, cy, x0, x1 = sh["cx"], sh["cy"], sh["x0"], sh["x1"]
            cwt_y = sh["cwt_y"]
            is_primary_mr = (sh["machine_room_fl"] == mr_fl) or (mr_fl == 87 and sh["machine_room_fl"] == 87)

            if not is_primary_mr:
                # VVVF auxiliary regenerative drive cabinet beside shaft bay at L49 outrigger MEP floor
                cab_y = sh["y1"] + 0.25 if sh["cy"] > 0 else sh["y0"] - 0.25
                sb.add_box(cx - 0.34, cx + 0.34, cab_y - 0.18, cab_y + 0.18, 0.0, 2.05, mat_idx=4)
                sb.add_box(cx - 0.22, cx + 0.22, cab_y - 0.19, cab_y + 0.19, 1.28, 1.56, mat_idx=9)
                continue

            # Grillage structural I-beams spanning shaft top + steel machine-room floor deck
            sb.add_i_beam((x0 - 0.14, cy - 0.42), (x1 + 0.14, cy - 0.42), 0.04, 0.34, flange_w=0.16, mat_idx=2)
            sb.add_i_beam((x0 - 0.14, cy + 0.42), (x1 + 0.14, cy + 0.42), 0.04, 0.34, flange_w=0.16, mat_idx=2)
            sb.add_i_beam((x0 - 0.12, sh["y0"] - 0.42), (x1 + 0.12, sh["y0"] - 0.42), -0.22, 0.0, flange_w=0.14, mat_idx=2)
            sb.add_i_beam((x0 - 0.12, sh["y1"] + 0.42), (x1 + 0.12, sh["y1"] + 0.42), -0.22, 0.0, flange_w=0.14, mat_idx=2)
            # Machine-room steel deck plate outside rope drop zone
            deck_y0 = (sh["y0"] - 0.48) if sh["cy"] > 0 else (sh["y1"] + 0.06)
            deck_y1 = (sh["y0"] - 0.06) if sh["cy"] > 0 else (sh["y1"] + 0.48)
            sb.add_box(x0 - 0.14, x1 + 0.14, deck_y0, deck_y1, -0.06, 0.0, mat_idx=2)
            if mr_fl == 87:
                # Ground L87 elevated machine-room steel deck down onto L86 concrete slab (-4.20m)
                for sx_leg in (x0 - 0.06, x1 + 0.06):
                    for sy_leg in (sh["y0"] - 0.08, sh["y1"] + 0.08):
                        sb.add_box(sx_leg - 0.07, sx_leg + 0.07, sy_leg - 0.07, sy_leg + 0.07, -FLOOR_HEIGHT, 0.04, mat_idx=2)

            # Vibration-isolation elastomer pads
            for px in (x0 - 0.04, x1 + 0.04):
                for py in (cy - 0.42, cy + 0.42):
                    sb.add_box(px - 0.09, px + 0.09, py - 0.09, py + 0.09, 0.0, 0.04, mat_idx=3)

            # Machine bedplate frame
            sb.add_box(cx - 0.48, cx + 0.48, cy - 0.50, cy + 0.50, 0.34, 0.44, mat_idx=2)

            # Gearless PM Traction Motor (ribbed stator drum + multi-grooved main drive sheave + disc brakes)
            mz = 0.88
            sb.add_cylinder(cx - 0.16, cy, mz, 0.38, 0.38, 0.52, segs=16, axis="X", mat_idx=3)
            # Radial cooling ribs on stator drum
            for r_k in range(8):
                ang = r_k * (math.pi / 4.0)
                ry_off = 0.39 * math.cos(ang)
                rz_off = 0.39 * math.sin(ang)
                sb.add_box(cx - 0.40, cx + 0.08, cy + ry_off - 0.015, cy + ry_off + 0.015, mz + rz_off - 0.015, mz + rz_off + 0.015, mat_idx=1)
            # Gold encoder end-cap
            sb.add_cylinder(cx - 0.45, cy, mz, 0.14, 0.14, 0.08, segs=12, axis="X", mat_idx=10)

            # Grooved Main Traction Sheave (Ø720mm) + Dual Caliper Disc Brakes
            sheave_x = cx + 0.24
            sb.add_cylinder(sheave_x, cy, mz, 0.36, 0.36, 0.16, segs=18, axis="X", mat_idx=4)
            sb.add_cylinder(sheave_x - 0.12, cy, mz, 0.39, 0.39, 0.04, segs=18, axis="X", mat_idx=0)
            for b_sgn in (-1.0, +1.0):
                sb.add_box(sheave_x - 0.16, sheave_x - 0.08, cy + b_sgn * 0.34 - 0.08, cy + b_sgn * 0.34 + 0.08, mz - 0.10, mz + 0.10, mat_idx=8)

            # Deflector / Diverter Sheave directly aligned to counterweight pocket
            div_z = 0.72
            sb.add_cylinder(sheave_x, cwt_y, div_z, 0.25, 0.25, 0.14, segs=16, axis="X", mat_idx=4)
            sb.add_box(sheave_x - 0.11, sheave_x + 0.11, cwt_y - 0.12, cwt_y + 0.12, 0.34, div_z + 0.04, mat_idx=2)

            # Overspeed Governor flywheel on corner pedestal
            gov_x, gov_y = x0 + 0.20, cy - 0.42
            sb.add_box(gov_x - 0.10, gov_x + 0.10, gov_y - 0.10, gov_y + 0.10, 0.34, 0.68, mat_idx=2)
            sb.add_cylinder(gov_x, gov_y, 0.84, 0.16, 0.16, 0.05, segs=14, axis="X", mat_idx=8)

            # VVVF Drive Cabinet mounted cleanly on solid machine-room deck outside rope drop
            cab_x = cx - 0.28
            cab_y = (sh["y0"] - 0.26) if sh["cy"] > 0 else (sh["y1"] + 0.26)
            sb.add_box(cab_x - 0.28, cab_x + 0.28, cab_y - 0.16, cab_y + 0.16, 0.0, 1.85, mat_idx=4)
            sb.add_box(cab_x - 0.18, cab_x + 0.18, cab_y - 0.17, cab_y + 0.17, 1.15, 1.45, mat_idx=9)
            sb.add_box(cab_x + 0.20, cab_x + 0.26, cab_y - 0.17, cab_y + 0.17, 1.50, 1.62, mat_idx=8)

        mesh = sb.to_mesh(f"Mesh_Lakhta_MachineRoom_L{mr_fl:02d}", mat_list)
        mr_obj = _link_obj(
            f"Lakhta_Shafts_Traction_MachineRoom_L{mr_fl:02d}", mesh,
            loc=(0.0, 0.0, z_mr), rot_z=PLAN_ROT_RAD, collection=parent_col,
        )
        mr_obj["zone"] = f"MACHINE_ROOM_L{mr_fl:02d}"
        mr_objs.append((mr_fl, mr_obj))

    return mr_objs


# ==============================================================================
# 9. HIGH-DETAIL SCHINDLER CABS, SLING RIGS, ROLLER GUIDE SHOES & COUNTERWEIGHTS
# ==============================================================================

def _add_sling_shoes_and_door_operator(sb: _ShaftBMesh, hw: float, hd: float, z_bot: float, z_top: float,
                                       is_express: bool = False, double_deck_mid_z: float | None = None):
    """
    Adds structural steel car sling ('каркас'), progressive wedge safety gear blocks ('ловители'),
    4-corner spring-loaded 3-roller guide shoes ('роликовые башмаки') hugging T-rail blades,
    motorized linear door operator header, and tapered aerodynamic shrouds.
    """
    # 1. Left & right structural steel upright sling stiles
    for sx in (-1.0, +1.0):
        st_x0 = (hw + 0.005) if sx > 0 else (-hw - 0.050)
        st_x1 = (hw + 0.050) if sx > 0 else (-hw - 0.005)
        sb.add_box(st_x0, st_x1, -0.09, +0.09, z_bot - 0.14, z_top + 0.24, mat_idx=2)
        # Diagonal brace tie-rods stabilizing sling upright
        sb.add_box(st_x0 + 0.01, st_x1 - 0.01, -0.35, -0.09, z_bot + 0.35, z_bot + 0.40, mat_idx=2)
        sb.add_box(st_x0 + 0.01, st_x1 - 0.01, +0.09, +0.35, z_bot + 0.35, z_bot + 0.40, mat_idx=2)

    # 2. Upper Crosshead Double-Channel Beam + Central Rope Hitch & Load Cell
    sb.add_box(-hw - 0.05, hw + 0.05, -0.14, -0.05, z_top + 0.10, z_top + 0.28, mat_idx=2)
    sb.add_box(-hw - 0.05, hw + 0.05, +0.05, +0.14, z_top + 0.10, z_top + 0.28, mat_idx=2)
    sb.add_box(-0.26, +0.26, -0.16, +0.16, z_top + 0.28, z_top + 0.38, mat_idx=3)
    sb.add_cylinder(0.0, 0.0, z_top + 0.44, 0.08, 0.08, 0.10, segs=10, axis="Z", mat_idx=10)

    # 3. Lower Safety Plank + Progressive Wedge Safety Gear Housings ('ловители')
    sb.add_box(-hw - 0.05, hw + 0.05, -0.13, +0.13, z_bot - 0.18, z_bot - 0.04, mat_idx=2)
    for sx in (-1.0, +1.0):
        sg_x = sx * (hw + 0.03)
        sb.add_box(sg_x - 0.045, sg_x + 0.045, -0.08, +0.08, z_bot - 0.20, z_bot + 0.04, mat_idx=8)

    # 4. 4-Corner Spring-Loaded 3-Roller Guide Shoes ('роликовые башмаки') hugging T-rail blade
    # Rail blade sits at x = +-(hw + 0.035..0.06), y = +-0.011
    for sz_shoe in (z_bot + 0.06, z_top + 0.18):
        for sx in (-1.0, +1.0):
            base_x = sx * (hw + 0.025)
            shoe_dir = sx
            # Cast aluminum mounting shoe bracket + coil spring housing
            sb.add_box(base_x - 0.025, base_x + 0.025, -0.075, +0.075, sz_shoe - 0.075, sz_shoe + 0.075, mat_idx=1)
            sb.add_cylinder(base_x + shoe_dir * 0.025, 0.0, sz_shoe + 0.06, 0.020, 0.020, 0.045, segs=8, axis="X", mat_idx=10)
            # Nose roller pressing front edge of T-blade + 2 flanking side rollers hugging blade faces
            sb.add_cylinder(base_x + shoe_dir * 0.015, 0.0, sz_shoe, 0.032, 0.032, 0.026, segs=10, axis="Y", mat_idx=0)
            for sy_r in (-0.030, +0.030):
                sb.add_cylinder(base_x + shoe_dir * 0.045, sy_r, sz_shoe, 0.028, 0.028, 0.024, segs=10, axis="Z", mat_idx=0)

    # 5. Motorized Center-Parting Door Operator Header(s) above front doorway
    header_zs = [z_top - 0.12]
    if double_deck_mid_z is not None:
        header_zs.append(double_deck_mid_z - 0.12)
    for hz in header_zs:
        # Linear aluminum extrusion track rail + drive belt housing
        sb.add_box(-hw + 0.05, hw - 0.05, -hd - 0.06, -hd + 0.01, hz - 0.04, hz + 0.08, mat_idx=1)
        # Brushless DC operator motor cylinder + toothed belt pulley
        sb.add_cylinder(-hw + 0.20, -hd - 0.04, hz + 0.04, 0.042, 0.042, 0.14, segs=10, axis="X", mat_idx=3)
        for px_r in (-hw + 0.12, -0.10, +0.10, hw - 0.12):
            sb.add_cylinder(px_r, -hd - 0.045, hz + 0.02, 0.026, 0.026, 0.02, segs=10, axis="Y", mat_idx=4)

    # 6. Tapered Aerodynamic Top & Bottom Shrouds ('обтекатели') on Express & Double-Deck Shuttles
    if is_express:
        # Bottom wedge nose cone
        sb.add_taper_box(
            -hw * 0.35, hw * 0.35, -hd * 0.35, hd * 0.35, z_bot - 0.78,
            -hw + 0.02, hw - 0.02, -hd + 0.02, hd - 0.02, z_bot - 0.02,
            mat_idx=4, smooth=False,
        )
        # Top aerodynamic shroud fairing (clearing upright stiles & hoist ropes)
        sb.add_taper_box(
            -hw + 0.02, hw - 0.02, -hd + 0.02, hd - 0.02, z_top + 0.02,
            -hw * 0.35, hw * 0.35, -hd * 0.35, hd * 0.35, z_top + 0.78,
            mat_idx=4, smooth=False,
        )


def _build_complete_cab_mesh(name: str, cab_style: str, mat_list: list) -> bpy.types.Mesh:
    """Builds a full multi-material Schindler elevator cab with lit interior, doors, sling & roller shoes."""
    sb = _ShaftBMesh()
    hw = 0.54
    hd = 0.66

    def _add_cab_module(zb: float, h_cab: float, panoramic: bool, vip: bool, freight: bool):
        # Platform frame & terrazzo floor
        sb.add_box(-hw, hw, -hd, hd, zb, zb + 0.15, mat_idx=2)
        floor_mat = 4 if freight else 5
        sb.add_box(-hw + 0.05, hw - 0.05, -hd + 0.04, hd - 0.05, zb + 0.15, zb + 0.18, mat_idx=floor_mat)

        # Enclosure side & rear walls
        wall_mat = 6 if panoramic else (10 if vip else 4)
        sb.add_box(-hw, -hw + 0.055, -hd, hd, zb + 0.15, zb + h_cab - 0.12, mat_idx=wall_mat)
        sb.add_box(hw - 0.055, hw, -hd, hd, zb + 0.15, zb + h_cab - 0.12, mat_idx=wall_mat)
        sb.add_box(-hw + 0.055, hw - 0.055, hd - 0.055, hd, zb + 0.15, zb + h_cab - 0.12, mat_idx=4)

        # Center-parting front doors (glazed on panoramic/express, brushed stainless on service/freight)
        door_mat = 6 if (panoramic or vip or not freight) else 4
        sb.add_box(-hw + 0.07, -0.014, -hd, -hd + 0.036, zb + 0.18, zb + h_cab - 0.14, mat_idx=door_mat)
        sb.add_box(0.014, hw - 0.07, -hd, -hd + 0.036, zb + 0.18, zb + h_cab - 0.14, mat_idx=door_mat)
        sb.add_box(-0.014, 0.014, -hd - 0.005, -hd + 0.042, zb + 0.18, zb + h_cab - 0.12, mat_idx=5)

        # Interior handrails & backlit rear wall + luminous ceiling diffuser
        sb.add_box(-hw + 0.08, -hw + 0.115, -hd + 0.14, hd - 0.14, zb + 0.89, zb + 0.93, mat_idx=5)
        sb.add_box(hw - 0.115, hw - 0.08, -hd + 0.14, hd - 0.14, zb + 0.89, zb + 0.93, mat_idx=5)
        sb.add_box(-hw + 0.12, hw - 0.12, hd - 0.115, hd - 0.08, zb + 0.89, zb + 0.93, mat_idx=5)

        sb.add_box(-hw + 0.08, hw - 0.08, -hd + 0.08, hd - 0.08, zb + h_cab - 0.22, zb + h_cab - 0.12, mat_idx=7)
        sb.add_box(-hw + 0.10, hw - 0.10, hd - 0.09, hd - 0.055, zb + 0.36, zb + h_cab - 0.28, mat_idx=7)
        # Car Operating Panel (COP)
        sb.add_box(hw - 0.08, hw - 0.055, -hd + 0.14, -hd + 0.26, zb + 0.98, zb + 1.54, mat_idx=9)
        # Roof canopy
        sb.add_box(-hw - 0.03, hw + 0.03, -hd - 0.03, hd + 0.03, zb + h_cab - 0.12, zb + h_cab, mat_idx=2)

    if cab_style == "double_deck":
        _add_cab_module(0.0, 3.35, panoramic=False, vip=False, freight=False)
        for px in (-hw, hw - 0.07):
            for py in (-hd, hd - 0.07):
                sb.add_box(px, px + 0.07, py, py + 0.07, 3.35, FLOOR_HEIGHT, mat_idx=2)
        _add_cab_module(FLOOR_HEIGHT, 3.35, panoramic=False, vip=False, freight=False)
        z_top = FLOOR_HEIGHT + 3.35
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, z_top, is_express=True, double_deck_mid_z=3.35)
    elif cab_style == "panoramic":
        _add_cab_module(0.0, 3.60, panoramic=True, vip=False, freight=False)
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, 3.60, is_express=True)
    elif cab_style == "vip":
        _add_cab_module(0.0, 3.55, panoramic=False, vip=True, freight=False)
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, 3.55, is_express=True)
    elif cab_style == "freight":
        _add_cab_module(0.0, 3.65, panoramic=False, vip=False, freight=True)
        # Heavy yellow/red bumper rub-rails on freight cab
        sb.add_box(-hw + 0.06, hw - 0.06, hd - 0.09, hd - 0.05, 0.45, 0.60, mat_idx=8)
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, 3.65, is_express=False)
    else:
        _add_cab_module(0.0, 3.35, panoramic=False, vip=False, freight=False)
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, 3.35, is_express=False)

    return sb.to_mesh(name, mat_list)


def _build_sling_upgrade_mesh(name: str, cab_style: str, mat_list: list) -> bpy.types.Mesh:
    """
    Builds a non-overlapping high-detail sling + roller guide shoes + door operator + aerodynamic
    shroud rig meant to be parented directly onto existing Lakhta_Elevator_Car_* objects.
    """
    sb = _ShaftBMesh()
    hw = 0.54
    hd = 0.66
    if cab_style == "double_deck":
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, FLOOR_HEIGHT + 3.35, is_express=True, double_deck_mid_z=3.35)
    elif cab_style == "panoramic":
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, 3.60, is_express=True)
    elif cab_style in ("service", "freight"):
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, 3.55, is_express=False)
    else:
        _add_sling_shoes_and_door_operator(sb, hw, hd, 0.0, 3.35, is_express=False)
    return sb.to_mesh(name, mat_list)


def _build_counterweight_mesh(name: str, mat_list: list) -> bpy.types.Mesh:
    """
    Builds a high-detail stacked cast-iron counterweight frame ('противовес'):
    - Welded steel channel side stiles, top crosshead + rope hitch, bottom buffer striker
    - 4 corner guide shoes engaging the rear counterweight T-rails
    - 16 individually stacked cast-iron filler plates with clamping tie-rods
    """
    sb = _ShaftBMesh()
    cw_hw = 0.36
    cw_hd = 0.075
    cw_h = 3.20

    # Side channel stiles, top crosshead + hitch, bottom striker plank
    sb.add_box(-cw_hw - 0.04, -cw_hw, -cw_hd, cw_hd, 0.0, cw_h, mat_idx=2)
    sb.add_box(cw_hw, cw_hw + 0.04, -cw_hd, cw_hd, 0.0, cw_h, mat_idx=2)
    sb.add_box(-cw_hw - 0.04, cw_hw + 0.04, -cw_hd - 0.01, cw_hd + 0.01, cw_h - 0.14, cw_h, mat_idx=2)
    sb.add_box(-cw_hw - 0.04, cw_hw + 0.04, -cw_hd - 0.01, cw_hd + 0.01, 0.0, 0.14, mat_idx=2)
    sb.add_cylinder(0.0, 0.0, cw_h + 0.09, 0.06, 0.06, 0.18, segs=10, axis="Z", mat_idx=10)

    # 4 corner guide shoes hugging the counterweight T-rails (x = +-0.38m)
    for sz in (0.12, cw_h - 0.12):
        for sx in (-1.0, +1.0):
            sb.add_box(sx * cw_hw - 0.03, sx * cw_hw + 0.03, -cw_hd - 0.02, cw_hd + 0.02, sz - 0.06, sz + 0.06, mat_idx=1)

    # 16 individually stacked cast-iron filler weights with 8mm shadow gaps + 2 vertical tie-rods
    n_plates = 16
    plate_pitch = (cw_h - 0.36) / n_plates
    for p in range(n_plates):
        pz0 = 0.18 + p * plate_pitch
        pz1 = pz0 + plate_pitch - 0.012
        sb.add_box(-cw_hw + 0.015, cw_hw - 0.015, -cw_hd + 0.01, cw_hd - 0.01, pz0, pz1, mat_idx=3)
    for rx in (-0.18, +0.18):
        sb.add_cylinder(rx, 0.0, cw_h * 0.5, 0.012, 0.012, cw_h - 0.10, segs=6, axis="Z", mat_idx=5)

    return sb.to_mesh(name, mat_list)


def _build_unit_rope_bundle_mesh(name: str, mat_list: list) -> bpy.types.Mesh:
    """
    Builds a 6-rope unit-length steel hoist wire bundle spanning local Z in [-1.0, 0.0]
    so scaling along Z anchors the top to the overhead traction sheave and bottom to cab/counterweight hitch.
    """
    sb = _ShaftBMesh()
    for rx in (-0.125, -0.075, -0.025, +0.025, +0.075, +0.125):
        sb.add_cylinder(rx, 0.0, -0.5, 0.0085, 0.0085, 1.0, segs=6, axis="Z", mat_idx=5)
    return sb.to_mesh(name, mat_list)


# ==============================================================================
# 10. SPIRE MAINTENANCE HOIST (L88 +377.35m -> +448.20m)
# ==============================================================================

def build_spire_maintenance_hoist(parent_col, mat_list: list) -> list[bpy.types.Object]:
    """
    Constructs the Spire Rack-and-Pinion Service Hoist (L88 +377.35m -> L99 +418.40m at x=+1.35, y=-0.55)
    and Upper Ø1420mm Mast Winch & Guide Rail (+423.80m -> +448.20m at x=-0.38, y=0.0).
    Strictly maintains >= 1.55m clearance from CAM_03 at (0.0, 0.22..0.25, 419.65..422.10).
    """
    tf = _resolve_total_frames()
    sb_mast = _ShaftBMesh()
    hx, hy = 1.35, -0.55
    z_lo, z_hi = L88_ELEVATION, 418.40
    half_m = 0.22

    # 4 Vertical corner mast tubes + rack-and-pinion gear bar
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            sb_mast.add_cylinder(hx + sx * half_m, hy + sy * half_m, 0.5 * (z_lo + z_hi), 0.026, 0.026, z_hi - z_lo, segs=8, axis="Z", mat_idx=2)
    sb_mast.add_box(hx - 0.035, hx + 0.035, hy + half_m + 0.01, hy + half_m + 0.055, z_lo, z_hi, mat_idx=3)

    # Horizontal & diagonal lattice rungs + wall tie-in brackets every 4.20m
    n_bays = int((z_hi - z_lo) / 2.10)
    for b in range(n_bays):
        zb0 = z_lo + b * 2.10
        zb1 = min(z_hi, zb0 + 2.10)
        sb_mast.add_box(hx - half_m, hx + half_m, hy - half_m, hy + half_m, zb1 - 0.04, zb1, mat_idx=2)
        if b % 2 == 0:
            # Tie-in bracket anchoring hoist mast to Spire inner truss ring
            sb_mast.add_oriented_box((hx, hy), (0.95, -0.40), 0.09, zb1 - 0.05, zb1 + 0.05, mat_idx=1)

    # Pit spring buffers at L88 +377.35m & top overrun sheave head at 418.40m
    sb_mast.add_cylinder(hx - 0.10, hy, z_lo + 0.35, 0.05, 0.05, 0.70, segs=8, axis="Z", mat_idx=8)
    sb_mast.add_cylinder(hx + 0.10, hy, z_lo + 0.35, 0.05, 0.05, 0.70, segs=8, axis="Z", mat_idx=8)
    sb_mast.add_cylinder(hx, hy, z_hi + 0.16, 0.18, 0.18, 0.10, segs=12, axis="X", mat_idx=10)

    # Upper Mast Hoist Guide Rail & Top Electric Winch (+423.80m -> +448.20m, strictly above CAM_03 max z 422.10m!)
    ux, uy = -0.38, 0.0
    sb_mast.add_t_rail(ux - 0.06, uy, 423.80, 448.20, (+1.0, 0.0), flange_w=0.10, flange_t=0.012, blade_t=0.016, blade_h=0.06, mat_idx=0)
    for wz in range(424, 449, 4):
        sb_mast.add_rail_bracket(ux - 0.08, uy, float(wz), (+1.0, 0.0), standoff=0.02, flange_w=0.10)
    sb_mast.add_cylinder(ux + 0.08, uy, 447.80, 0.14, 0.14, 0.24, segs=12, axis="Y", mat_idx=10)
    sb_mast.add_cylinder(ux + 0.08, uy, 435.80, 0.008, 0.008, 24.0, segs=6, axis="Z", mat_idx=5)

    mast_mesh = sb_mast.to_mesh("Mesh_Lakhta_Spire_Maintenance_Hoist", mat_list)
    mast_obj = _link_obj("Lakhta_Shafts_Spire_Maintenance_Hoist", mast_mesh, collection=parent_col)
    mast_obj["zone"] = "SPIRE_MAINTENANCE_HOIST"
    _animate_visibility(mast_obj, [(362, tf)])

    # Animated Spire Service Hoist Cage (local Z=0 base)
    sb_cab = _ShaftBMesh()
    sb_cab.add_box(-0.34, +0.34, -0.34, +0.34, 0.0, 0.10, mat_idx=2)
    sb_cab.add_box(-0.34, +0.34, -0.34, +0.34, 2.05, 2.15, mat_idx=2)
    for sx in (-0.32, +0.32):
        for sy in (-0.32, +0.32):
            sb_cab.add_box(sx - 0.02, sx + 0.02, sy - 0.02, sy + 0.02, 0.10, 2.05, mat_idx=10)
    # Protective safety mesh guardrails + warm work light bar
    sb_cab.add_box(-0.33, +0.33, -0.33, +0.33, 1.00, 1.06, mat_idx=10)
    sb_cab.add_box(-0.20, +0.20, -0.20, +0.20, 1.98, 2.05, mat_idx=7)
    # Rack-pinion drive motor unit gripping mast
    sb_cab.add_cylinder(0.0, -0.40, 1.15, 0.11, 0.11, 0.22, segs=10, axis="Y", mat_idx=8)

    cab_mesh = sb_cab.to_mesh("Mesh_Lakhta_Spire_Hoist_Cab", mat_list)
    cab_obj = _link_obj("Lakhta_Shafts_Spire_Hoist_Cab", cab_mesh, loc=(hx, hy + 0.56, 378.2), collection=parent_col)
    cab_obj["zone"] = "SPIRE_MAINTENANCE_HOIST_CAB"
    _animate_visibility(cab_obj, [(362, tf)])

    for f, z in [(362, 378.2), (650, 414.0), (1040, 384.0), (1260, 415.0), (tf, 396.0)]:
        cab_obj.location.z = z
        cab_obj.keyframe_insert("location", frame=f)
    _apply_bezier(cab_obj)

    return [mast_obj, cab_obj]


# ==============================================================================
# 11. ANIMATION CHOREOGRAPHY FOR ALL 40 SHAFTS, CABS, COUNTERWEIGHTS & ROPES
# ==============================================================================

def _compute_shuttle_waypoints(idx: int, z_min: float, z_max: float, f_on: int, tf: int) -> list[tuple[int, float]]:
    """Deterministic multi-stop elevator travel waypoints matching lakhta_animation.py."""
    phase = (idx * 35) % 80
    z_range = max(8.0, z_max - z_min)
    raw = [
        (212, z_min),
        (270 + (phase % 25), z_min + z_range * 0.40),
        (340 + (phase % 25), z_min + z_range * 0.85),
        (460 + (phase % 30), z_max),
        (600 + (phase % 30), z_min + z_range * 0.25),
        (760 + (phase % 30), z_min + z_range * 0.78),
        (920 + (phase % 30), z_max),
        (1030 + (phase % 25), z_min + z_range * 0.92),
        (1160 + (phase % 30), z_min + z_range * 0.20),
        (1300 + (phase % 30), z_min + z_range * 0.80),
        (tf, z_min + z_range * 0.50),
    ]
    clamped = []
    last_f = f_on - 1
    for f, z in raw:
        cf = max(last_f + 1, min(tf, f))
        clamped.append((cf, z))
        last_f = cf
    if clamped[0][0] > f_on:
        clamped.insert(0, (f_on, clamped[0][1]))
    return clamped


def _find_existing_car(shaft_id: int) -> bpy.types.Object | None:
    prefix = f"Lakhta_Elevator_Car_{shaft_id + 1:02d}_"
    for obj in bpy.data.objects:
        if obj.name.startswith(prefix):
            return obj
    return None


# ==============================================================================
# 12. MASTER ENTRY POINT
# ==============================================================================

def build_high_detail_shafts_and_lifts(master_col=None, materials_dict=None, geo_dict=None) -> dict:
    """
    Master builder for all 40 high-detail Schindler elevator shafts (-3 pit to L88 + Spire hoist),
    machined T-section guide rails, bolted rail fixing brackets, pit oil buffers & tension sheaves,
    6 overhead machine rooms, high-detail cabs, roller guide shoes, counterweights & dynamic ropes.
    """
    if master_col is None and isinstance(geo_dict, dict):
        master_col = geo_dict.get("master_collection")
    root_col = _get_or_create_collection("Lakhta_Shafts_And_Lifts", master_col)
    col_hw = _get_or_create_collection("Lakhta_Shafts_Hardware", root_col)
    col_mr = _get_or_create_collection("Lakhta_Shafts_MachineRooms", root_col)
    col_cabs = _get_or_create_collection("Lakhta_Shafts_Cabs_And_Counterweights", root_col)
    col_ropes = _get_or_create_collection("Lakhta_Shafts_Hoist_Ropes", root_col)

    mat_list = resolve_shaft_materials(materials_dict)
    shafts = get_zoned_shafts()
    tf = _resolve_total_frames()
    cos_r, sin_r = math.cos(PLAN_ROT_RAD), math.sin(PLAN_ROT_RAD)

    # 1. Pit Hydraulic Oil Buffers & Tension Sheaves at -3 (-17.65m)
    pit_obj = build_pit_buffers_and_sheaves(col_hw, shafts, mat_list)
    _animate_visibility(pit_obj, [(91, tf)])

    # 2. Per-Floor Shaft Hardware (T-rails, bolted brackets, divider I-beams) for Basement..L87
    hw_mesh_cache = {}
    floor_hw_objs = []
    for i in range(NUM_FLOORS + 2):  # 0=Basement, 1..86=L1..L86, 87=L87-L88 Overrun/MR
        if i == 0:
            z_b, floor_h, fl, label = BASEMENT_Z, 17.65, 0, "Basement"
        elif i <= NUM_FLOORS:
            fl = i
            z_b = (i - 1) * FLOOR_HEIGHT
            floor_h = FLOOR_HEIGHT
            label = f"F{fl:02d}"
        else:
            fl = 87
            z_b = NUM_FLOORS * FLOOR_HEIGHT
            floor_h = L88_ELEVATION - z_b
            label = "L87_L88"

        active_mask = tuple(1 if (sh["fl_min"] <= fl <= sh["rail_fl_max"]) else 0 for sh in shafts)
        cache_key = (round(floor_h, 2), active_mask)
        if cache_key not in hw_mesh_cache:
            hw_mesh_cache[cache_key] = _build_floor_shaft_hw_mesh(
                f"Mesh_Shafts_HW_{label}", fl, floor_h, shafts, mat_list
            )
        hw_obj = _link_obj(
            f"Lakhta_Shafts_Rails_Brackets_{label}", hw_mesh_cache[cache_key],
            loc=(0.0, 0.0, z_b), rot_z=PLAN_ROT_RAD, collection=col_hw,
        )
        hw_obj["floor_number"] = fl
        f_on = _floor_core_ready_frame(fl)
        _animate_visibility(hw_obj, [(f_on, tf)])
        floor_hw_objs.append(hw_obj)

    # 3. 6 Overhead Machine Rooms (L17, L33, L49, L65, L80, L87)
    mr_pairs = build_overhead_machine_rooms(col_mr, shafts, mat_list)
    mr_objs = []
    for mr_fl, mr_obj in mr_pairs:
        f_mr_on = min(tf, _floor_core_ready_frame(mr_fl) + 3)
        _animate_visibility(mr_obj, [(f_mr_on, tf)])
        mr_objs.append(mr_obj)

    # 4. Shared Cab, Sling-Upgrade, Counterweight & Rope Bundle Meshes
    cab_meshes = {
        "double_deck": _build_complete_cab_mesh("Mesh_Schindler_Cab_DoubleDeck", "double_deck", mat_list),
        "panoramic": _build_complete_cab_mesh("Mesh_Schindler_Cab_Panoramic", "panoramic", mat_list),
        "vip": _build_complete_cab_mesh("Mesh_Schindler_Cab_VIP", "vip", mat_list),
        "freight": _build_complete_cab_mesh("Mesh_Schindler_Cab_Freight", "freight", mat_list),
        "standard": _build_complete_cab_mesh("Mesh_Schindler_Cab_Standard", "standard", mat_list),
        "service": _build_complete_cab_mesh("Mesh_Schindler_Cab_Service", "service", mat_list),
    }
    sling_meshes = {
        "double_deck": _build_sling_upgrade_mesh("Mesh_Schindler_SlingRig_DoubleDeck", "double_deck", mat_list),
        "panoramic": _build_sling_upgrade_mesh("Mesh_Schindler_SlingRig_Panoramic", "panoramic", mat_list),
        "service": _build_sling_upgrade_mesh("Mesh_Schindler_SlingRig_Service", "service", mat_list),
        "standard": _build_sling_upgrade_mesh("Mesh_Schindler_SlingRig_Standard", "standard", mat_list),
    }
    cwt_mesh = _build_counterweight_mesh("Mesh_Schindler_Counterweight_16Stack", mat_list)
    rope_mesh = _build_unit_rope_bundle_mesh("Mesh_Schindler_HoistRopes_6x16mm", mat_list)

    cab_objs = []
    sling_rig_objs = []
    cwt_objs = []
    rope_objs = []

    for sh in shafts:
        sid = sh["id"]
        wx = sh["cx"] * cos_r - sh["cy"] * sin_r
        wy = sh["cx"] * sin_r + sh["cy"] * cos_r
        cwt_wx = sh["cx"] * cos_r - sh["cwt_y"] * sin_r
        cwt_wy = sh["cx"] * sin_r + sh["cwt_y"] * cos_r
        cab_rot = PLAN_ROT_RAD if sh["cy"] > 0.0 else (PLAN_ROT_RAD + math.pi)

        z_min = sh["z_travel_min"]
        z_max = sh["z_travel_max"]
        mr_fl = sh["machine_room_fl"]
        z_sheave = mr_fl * FLOOR_HEIGHT + 0.88
        z_div = mr_fl * FLOOR_HEIGHT + 0.72
        cab_style = sh["cab_style"]
        cab_top_h = (FLOOR_HEIGHT + 3.55) if cab_style == "double_deck" else 3.70

        # Gate visibility cleanly past both Stage 2 core completion of fl_max and f=212
        f_cab_on = max(212, _floor_core_ready_frame(sh["rail_fl_max"]) + 2)
        waypoints = _compute_shuttle_waypoints(sid, z_min, z_max, f_cab_on, tf)

        existing_car = _find_existing_car(sid)
        if existing_car is not None:
            # Attach non-overlapping high-detail sling, 4 roller shoes, door operator & fairing rig
            rig_key = sh.get("car_kind") if sh.get("car_kind") in sling_meshes else "standard"
            rig_obj = _link_obj(
                f"Lakhta_Shafts_Car_Sling_GuideShoes_{sid + 1:02d}",
                sling_meshes[rig_key],
                loc=(0.0, 0.0, 0.0), rot_z=0.0, collection=col_cabs, parent=existing_car,
            )
            rig_obj["zone"] = sh["schindler_zone"]
            _animate_visibility(rig_obj, [(212, tf)])
            sling_rig_objs.append(rig_obj)
            # Match lakhta_interior.py z_min/z_max for coupled counterweight & ropes
            ex_zmin = z_min
            ex_zmax = z_max
            try:
                if sh["zone"] == "TOURIST_EXPRESS":
                    ex_zmin = (3.0 * FLOOR_HEIGHT) if sh["cy"] > 0 else 104.5
                    ex_zmax = 82.0 * FLOOR_HEIGHT
                elif sh["zone"] == "FIREFIGHTER_EXPRESS":
                    ex_zmin, ex_zmax = 1.0 * FLOOR_HEIGHT, 84.5 * FLOOR_HEIGHT
                elif sh["zone"] == "EXPRESS_DOUBLE_DECK":
                    ex_zmin = 122.1 if sh["cy"] > 0 else 118.7
                    ex_zmax = 51.0 * FLOOR_HEIGHT
                elif sh["zone"] == "HIGH_RISE_Z3":
                    ex_zmin = (31.0 * FLOOR_HEIGHT) if (sh.get("car_kind") == "double_deck" and sh["cy"] < 0) else (
                        50.0 * FLOOR_HEIGHT if sh.get("car_kind") == "double_deck" else 31.0 * FLOOR_HEIGHT
                    )
                    ex_zmax = 77.5 * FLOOR_HEIGHT
                elif sh["zone"] == "MID_RISE_Z2":
                    ex_zmin, ex_zmax = 24.0 * FLOOR_HEIGHT, 51.5 * FLOOR_HEIGHT
                else:
                    ex_zmin, ex_zmax = 1.0 * FLOOR_HEIGHT, 32.0 * FLOOR_HEIGHT
            except Exception:
                pass
            ex_waypoints = _compute_shuttle_waypoints(sid, ex_zmin, ex_zmax, 212, tf)
            cab_waypoints_for_cwt = ex_waypoints
            cwt_vis_on = 212 if ex_zmax < 220.0 else f_cab_on
            z_span_min, z_span_max = ex_zmin, ex_zmax
        else:
            # Build complete high-detail Schindler cab for all remaining zoned shafts
            cab_obj = _link_obj(
                f"Lakhta_Shafts_Cab_{sid + 1:02d}_{sh['schindler_zone']}",
                cab_meshes[cab_style],
                loc=(wx, wy, z_min), rot_z=cab_rot, collection=col_cabs,
            )
            cab_obj["zone"] = sh["schindler_zone"]
            cab_obj["shaft_id"] = sid
            _animate_visibility(cab_obj, [(f_cab_on, tf)])
            for f, zc in waypoints:
                cab_obj.location.z = zc
                cab_obj.keyframe_insert("location", frame=f)
            _apply_bezier(cab_obj)
            cab_objs.append(cab_obj)
            cab_waypoints_for_cwt = waypoints
            cwt_vis_on = f_cab_on
            z_span_min, z_span_max = z_min, z_max

        # Coupled Stacked Cast-Iron Counterweight (1:1 opposite travel)
        cwt_obj = _link_obj(
            f"Lakhta_Shafts_Counterweight_{sid + 1:02d}_{sh['schindler_zone']}",
            cwt_mesh,
            loc=(cwt_wx, cwt_wy, z_span_max), rot_z=PLAN_ROT_RAD, collection=col_cabs,
        )
        cwt_obj["zone"] = sh["schindler_zone"]
        cwt_obj["shaft_id"] = sid
        _animate_visibility(cwt_obj, [(cwt_vis_on, tf)])
        for f, zc in cab_waypoints_for_cwt:
            z_cwt = max(BASEMENT_Z + 2.2, min(z_div - 3.6, z_span_min + z_span_max - zc))
            cwt_obj.location.z = z_cwt
            cwt_obj.keyframe_insert("location", frame=f)
        _apply_bezier(cwt_obj)
        cwt_objs.append(cwt_obj)

        # Dynamic 6-Rope Car & Counterweight Hoist Cable Bundles anchored at Overhead Sheaves
        car_rope = _link_obj(
            f"Lakhta_Shafts_CarHoistRopes_{sid + 1:02d}",
            rope_mesh,
            loc=(wx, wy, z_sheave), rot_z=PLAN_ROT_RAD, collection=col_ropes,
        )
        _animate_visibility(car_rope, [(cwt_vis_on, tf)])
        cwt_rope = _link_obj(
            f"Lakhta_Shafts_CwtHoistRopes_{sid + 1:02d}",
            rope_mesh,
            loc=(cwt_wx, cwt_wy, z_div), rot_z=PLAN_ROT_RAD, collection=col_ropes,
        )
        _animate_visibility(cwt_rope, [(cwt_vis_on, tf)])
        for f, zc in cab_waypoints_for_cwt:
            car_rope.scale.z = max(1.0, z_sheave - (zc + cab_top_h))
            car_rope.keyframe_insert("scale", frame=f)
            z_cwt = max(BASEMENT_Z + 2.2, min(z_div - 3.6, z_span_min + z_span_max - zc))
            cwt_rope.scale.z = max(1.0, z_div - (z_cwt + 3.25))
            cwt_rope.keyframe_insert("scale", frame=f)
        _apply_bezier(car_rope)
        _apply_bezier(cwt_rope)
        rope_objs.extend([car_rope, cwt_rope])

    # 5. Spire Maintenance Hoist (L88 +377.35m -> +448.20m)
    spire_hoist_objs = build_spire_maintenance_hoist(col_hw, mat_list)

    print(
        f"[lakhta_shafts_and_lifts] Built 40 zoned shafts ({len(floor_hw_objs)} levels, "
        f"{len(hw_mesh_cache)} unique rail/bracket meshes), pit buffers/sheaves, "
        f"{len(mr_objs)} overhead machine rooms, {len(cab_objs)} complete cabs + "
        f"{len(sling_rig_objs)} sling-shoe rigs, {len(cwt_objs)} counterweights, "
        f"{len(rope_objs)} hoist rope bundles, and Spire maintenance hoist."
    )

    return {
        "collection": root_col,
        "shafts": shafts,
        "pit_buffers": pit_obj,
        "floor_hardware": floor_hw_objs,
        "machine_rooms": mr_objs,
        "cabs": cab_objs,
        "sling_rigs": sling_rig_objs,
        "counterweights": cwt_objs,
        "hoist_ropes": rope_objs,
        "spire_hoist": spire_hoist_objs,
    }


if __name__ == "__main__":
    import lakhta_materials
    import lakhta_geometry

    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = lakhta_materials.create_all_materials()
    geo = lakhta_geometry.build_lakhta_geometry(mats)
    res = build_high_detail_shafts_and_lifts(geo.get("master_collection"), mats, geo)
    print(f"[lakhta_shafts_and_lifts] Standalone verification OK: {len(res['shafts'])} shafts built.")
