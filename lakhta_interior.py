"""
lakhta_interior.py — Complete Architectural & Structural Interior Reconstruction
for Lakhta Center (St. Petersburg, 462.0 m) in Blender 5.3.

Reconstructs the realistic interior systems based on RAASN / Gorproject blueprints
and construction photography:
1. Central Core Interior (87 levels, -17.65m to +361.20m):
   - Core floor slabs (`core_slabs`) punched cleanly for active shafts & stairwells
   - Internal partition walls, brushed stainless/glass lift portals, fire airlocks,
     core exterior doorway frames aligned to portals {1, 5, 9, 13} (33.75 deg axis),
     and recessed 3200K ceiling light coves (`core_partitions`)
   - 40 elevator shafts across Low-rise, Mid-rise, High-rise, Double-Deck Express,
     L3-L83 Tourist Express, and Firefighter/Service zones (`elevator_shafts`, 87 per-floor)
   - 16 individually animated 3D elevator cabs (`elevator_cars`: Double-Deck,
     Panoramic Tourist, Standard Office, and Firefighter/Service cabs)
   - Twin symmetric 1.35m-wide switchback smoke-free stairwells with white guardrails,
     pressurized airlocks, and signature ice-blue LED stringer lighting (`stairs`)
2. Outer Structural Floor Interiors (86 floors, +0.38m slab underside clearances):
   - Radial cellular steel I-beams (750mm depth), secondary chordal beams,
     mid-span ring girders, and linear warm ceiling lighting (`floor_beams`)
3. Signature Public & Upper Engineering Zones:
   - Lower Public Atrium & Mezzanine Gallery (`atrium`, L1-L4)
   - Panoramic Observation Deck & Viewing Ring (`observation_deck`, L83-L86)
   - Spire Structural Framing & Ø1420mm Mast Spiral Maintenance Stair (`spire_framing`, L87..+449m)

Optimized via shared `bpy.data.meshes` instancing across identical core zones
for minimal GPU VRAM footprint on AMD Radeon RX 6800 XT (Cycles HIP).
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
# MASTER BLUEPRINT CONSTANTS & ALIGNMENT
# ==============================================================================

FLOOR_HEIGHT = getattr(lg, "FLOOR_HEIGHT", 4.20)
NUM_FLOORS = getattr(lg, "NUM_FLOORS", 86)
SLAB_THICKNESS = 0.38
CORE_SLAB_THICKNESS = 0.35
TOTAL_FRAMES = 1440


def _resolve_total_frames() -> int:
    """Returns active timeline frame count (>= 1440), syncing with lakhta_animation if updated."""
    try:
        import lakhta_animation as _la
        return max(TOTAL_FRAMES, int(getattr(_la, "TOTAL_FRAMES", TOTAL_FRAMES)))
    except Exception:
        return TOTAL_FRAMES

# Portal centers in lakhta_geometry.py: {1, 5, 9, 13} -> 33.75, 123.75, 213.75, 303.75 deg.
# Aligning local +X to 33.75 deg puts Portal 1 (+X) and Portal 9 (-X) dead center on
# the main diametral lift corridor (pointing straight toward Camera Shot 1 at 217.9 deg).
PLAN_ROT_RAD = math.radians(33.75)

# Clear walkways around (0, 0) where K-4 internal climbing crane mast (2.4m x 2.4m) operates
MAIN_HALL_HALF_W = 2.20    # Total 4.40m main diametral lift hall width
CROSS_CORR_HALF_W = 1.50   # Total 3.00m transverse cross-corridor width

# Core interior material slot order (used across multi-material core meshes)
CORE_MAT_KEYS = [
    "concrete_slab",       # 0
    "lobby_floor",         # 1
    "partition_wall",      # 2
    "elevator_stainless",  # 3
    "interior_glass",      # 4
    "interior_lighting",   # 5
    "steel_beam",          # 6
    "fire_door",           # 7
    "stair_steps",         # 8
    "stair_rail",          # 9
    "stair_blue_led",      # 10
    "brushed_stainless",   # 11
    "ceiling_acoustic",    # 12
    "floor_joint",         # 13
    "watermist_pipe_red",  # 14: HI-FOG >80 atm signal-red manifolds & pump skids
    "fireproof_steel",     # 15: intumescent vermiculite coated outrigger trusses & cores
    "schindler_port_panel",# 16: Schindler PORT glass/cyan touch dispatch terminals
    "structural_glass_fin",# 17: multi-laminated emerald-tinted structural glass fin
    "hall_rigging_steel",  # 18: dark gunmetal heavy mechanical/BMU/truss steel
    "exit_sign_green",     # 19: ISO evacuation green luminous airlock/stair sign
]
CAB_LIGHT_MAT_IDX = len(CORE_MAT_KEYS)


# ==============================================================================
# 1. PARAMETRIC SHAFT, STAIRWELL & CLEARANCE SPECIFICATION (SINGLE SOURCE)
# ==============================================================================

def get_core_clear_radius(fl: int) -> float:
    """
    Returns maximum safe interior apothem radius inside the 16-sided core shell
    at floor index fl (0 = basement top 0m, 1..86 = floor fl top z = fl * 4.20).
    """
    if fl <= 0:
        z_check = -0.5
    else:
        z_check = fl * FLOOR_HEIGHT
    r_out = lg.get_core_radius(max(0.0, z_check))
    t_wall = lg.get_core_wall_thickness(z_check)
    r_in_vert = r_out - t_wall
    r_apothem = r_in_vert * math.cos(math.pi / 16.0)
    return r_apothem - 0.14


def get_core_shafts() -> list[dict]:
    """
    Returns exact specification of all 40 Lakhta Center elevator shafts in local
    core coordinates (aligned to PLAN_ROT_RAD = 33.75 deg).
    Every box [cx - w/2, cx + w/2] x [cy - d/2, cy + d/2] is verified non-overlapping
    and strictly within get_core_clear_radius(fl_max).
    """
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

    # --- 1. INNER ROW ALONG MAIN DIAMETRAL LIFT HALL (20 shafts: 5 per quadrant) ---
    # Slots at |lx| = 2.35, 3.85, 5.35, 6.85, 8.35; |ly| = 3.35 (box [2.35..4.35])
    for sy in (+1.0, -1.0):
        for sx in (-1.0, +1.0):
            # Slot I0 (|lx| = 2.35, r_corner = 5.31m <= 7.99m at L86)
            if sx < 0:
                # Portal 9 side: Twin L3->L83 High-Speed Tourist Observation Shuttles (showcase!)
                add_shaft(
                    sx * 2.35, sy * 3.35, 1.40, 2.00, 0, 84,
                    "TOURIST_EXPRESS",
                    car_kind="panoramic",
                    glass_front=True,
                )
            else:
                # Portal 1 side: Twin Firefighter / Service Express L0->L86
                add_shaft(
                    sx * 2.35, sy * 3.35, 1.40, 2.00, 0, 86,
                    "FIREFIGHTER_EXPRESS",
                    car_kind="service",
                    glass_front=(sy > 0),
                )

            # Slot I1 (|lx| = 3.85, r_corner = 6.29m <= 9.59m at L80):
            # 4 Double-Deck Express Sky-Lobby Shuttles (L1 -> L31-32 & L51-52)
            add_shaft(
                sx * 3.85, sy * 3.35, 1.40, 2.00, 0, 54,
                "EXPRESS_DOUBLE_DECK",
                car_kind="double_deck",
                glass_front=True,
            )

            # Slot I2 (|lx| = 5.35, r_corner = 7.45m <= 9.59m at L80):
            # 4 High-Rise Zone 3 Double-Deck Office Lifts (L51-L80)
            add_shaft(
                sx * 5.35, sy * 3.35, 1.40, 2.00, 0, 80,
                "HIGH_RISE_Z3",
                car_kind="double_deck" if sx < 0 else None,
                glass_front=(sx < 0),
            )

            # Slot I3 (|lx| = 6.85, r_corner = 8.71m <= 9.59m at L80):
            # 4 High-Rise Zone 3 Office Lifts (L51-L80)
            add_shaft(
                sx * 6.85, sy * 3.35, 1.40, 2.00, 0, 80,
                "HIGH_RISE_Z3",
                car_kind="standard" if (sx > 0 and sy < 0) else None,
                glass_front=(sx < 0 and sy > 0),
            )

            # Slot I4 (|lx| = 8.35, r_corner = 10.04m <= 10.22m at Basement & 11.89m at L58):
            # 4 Mid-Rise Zone 2 Office Lifts (L31-L52)
            add_shaft(
                sx * 8.35, sy * 3.35, 1.40, 2.00, 0, 54,
                "MID_RISE_Z2",
                car_kind="standard" if (sx < 0 and sy < 0) else None,
                glass_front=False,
            )

    # --- 2. BACK ROW IN NW (-x, +y) AND SE (+x, -y) QUADRANTS (8 shafts) ---
    # Twin Stairwells live in NE (+x, +y) and SW (-x, -y), leaving NW & SE wide open.
    # Slots at |ly| = 5.65 ([4.70..6.60])
    for sx, sy in ((-1.0, +1.0), (+1.0, -1.0)):
        # r_corner = 7.27m -> L0..L80 High-Rise Z3
        add_shaft(sx * 2.35, sy * 5.65, 1.40, 1.90, 0, 80, "HIGH_RISE_Z3",
                  car_kind="standard" if sx < 0 else None, door_side="rear")
        # r_corner = 8.01m -> L0..L54 Mid-Rise Z2
        add_shaft(sx * 3.85, sy * 5.65, 1.40, 1.90, 0, 54, "MID_RISE_Z2", door_side="rear")
        # r_corner = 8.95m -> L0..L54 Mid-Rise Z2
        add_shaft(sx * 5.35, sy * 5.65, 1.40, 1.90, 0, 54, "MID_RISE_Z2", door_side="rear")
        # r_corner = 10.03m -> L0..L34 Low-Rise Z1
        add_shaft(sx * 6.85, sy * 5.65, 1.40, 1.90, 0, 34, "LOW_RISE_Z1", door_side="rear")

    # --- 3. REAR BANK IN NW (-x, +y) AND SE (+x, -y) QUADRANTS (6 shafts) ---
    # Slots at |ly| = 7.65 ([6.80..8.50])
    for sx, sy in ((-1.0, +1.0), (+1.0, -1.0)):
        # r_corner = 9.03m -> Low-Rise Z1
        add_shaft(sx * 2.35, sy * 7.65, 1.40, 1.70, 0, 34, "LOW_RISE_Z1",
                  car_kind="standard" if sy > 0 else None, door_side="rear")
        # r_corner = 9.64m -> Low-Rise Z1
        add_shaft(sx * 3.85, sy * 7.65, 1.40, 1.70, 0, 34, "LOW_RISE_Z1", door_side="rear")
        # r_corner = 10.07m -> Low-Rise Z1 (leaves 0.10m divider gap cleanly beside sx*3.85)
        add_shaft(sx * 5.25, sy * 7.45, 1.20, 1.50, 0, 34, "LOW_RISE_Z1", door_side="rear")

    # --- 4. OUTER BAYS BESIDE/BEHIND TWIN STAIRWELLS IN NE (+x, +y) & SW (-x, -y) (6 shafts) ---
    # NE/SW Stairwells occupy |lx| in [1.65..5.45], |ly| in [4.65..7.35] for fl <= 80.
    for sx, sy in ((+1.0, +1.0), (-1.0, -1.0)):
        # Side service shaft beside stairwell: |lx| in [5.60..6.90], |ly| in [4.75..6.45], r_c=9.44m
        add_shaft(sx * 6.25, sy * 5.60, 1.30, 1.70, 0, 34, "LOW_RISE_Z1", door_side="cross")
        # Rear crescent shafts behind stairwell: |ly| in [7.55..9.05], r_c=9.56m & 10.13m
        add_shaft(sx * 2.35, sy * 8.30, 1.40, 1.50, 0, 34, "LOW_RISE_Z1", door_side="rear")
        add_shaft(sx * 3.85, sy * 8.30, 1.40, 1.50, 0, 34, "SERVICE_LOW", door_side="rear")

    assert len(shafts) == 40, f"Expected 40 shafts, got {len(shafts)}"
    return shafts


def get_core_stairwells(fl: int) -> list[dict]:
    """
    Returns exact twin smoke-free switchback stairwell boxes for floor fl (0..86).
    For fl <= 80: symmetric NE (+x,+y) and SW (-x,-y) chambers behind the inner elevator row
    with 1.35m flights + pressurized airlock opening to transverse cross-corridor.
    For fl >= 81 (core tapers to 7.99m clear at L86): transitions cleanly into vacated
    inner-row Zone 1/2 slots within r_corner = 7.74m <= 7.99m!
    """
    if fl <= 80:
        # 3.80m along X, 2.70m along Y (two 1.25..1.35m flights + center gap); r_c = 9.15m <= 9.59m (L80)
        return [
            {
                "name": "NE",
                "sign": 1,
                "x0": 1.65,
                "x1": 5.45,
                "y0": 4.65,
                "y1": 7.35,
                "flight_w": 1.25,
                "has_airlock": True,
            },
            {
                "name": "SW",
                "sign": -1,
                "x0": -5.45,
                "x1": -1.65,
                "y0": -7.35,
                "y1": -4.65,
                "flight_w": 1.25,
                "has_airlock": True,
            },
        ]
    else:
        # Top L81-L86 observation/spire access stairs inside r_c = 7.74m <= 7.99m
        return [
            {
                "name": "NE_Upper",
                "sign": 1,
                "x0": 3.15,
                "x1": 5.95,
                "y0": 2.35,
                "y1": 4.95,
                "flight_w": 1.20,
                "has_airlock": False,
            },
            {
                "name": "SW_Upper",
                "sign": -1,
                "x0": -5.95,
                "x1": -3.15,
                "y0": -4.95,
                "y1": -2.35,
                "flight_w": 1.20,
                "has_airlock": False,
            },
        ]


CORE_SHAFTS = get_core_shafts()


# ==============================================================================
# 2. PBR MATERIAL FACTORY & SHARED MESH UTILITIES
# ==============================================================================

def _set_bsdf_input(bsdf, names, value):
    for name in names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return


def _get_or_create_material(name: str, builder_fn):
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    builder_fn(mat)
    return mat


def ensure_interior_materials(materials_dict: dict | None = None) -> dict:
    """
    Guarantees all interior architectural, structural, emissive LED, and glass
    materials exist in the returned dictionary without modifying exterior materials.
    """
    mats = dict(materials_dict) if materials_dict else {}

    def _build_warm_light(mat):
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        out.location = (760, 0)

        val = nodes.new("ShaderNodeValue")
        val.name = "Emission_Controller"
        val.label = "Emission_Controller"
        val.outputs[0].default_value = 6.5
        val.location = (-460, 260)

        # World-space floor & suite occupancy mask:
        # Keeps Visitor Excursion (<22m), MFB Atrium (X<-35m), Observation Deck (>344m) uniformly lit,
        # while scattering realistic dark/unlit vs warm occupied office bays on L6-L81 (22m..344m)!
        geo = nodes.new("ShaderNodeNewGeometry")
        geo.location = (-980, -40)
        sep = nodes.new("ShaderNodeSeparateXYZ")
        sep.location = (-780, -40)
        links.new(geo.outputs["Position"], sep.inputs["Vector"])

        # Quantize 4.2m floors and ~14m radial office suites for deterministic White Noise hash
        snap_xy = nodes.new("ShaderNodeVectorMath")
        snap_xy.operation = 'SNAP'
        snap_xy.location = (-780, -240)
        snap_xy.inputs[1].default_value = (13.5, 13.5, 4.2)
        links.new(geo.outputs["Position"], snap_xy.inputs[0])

        wn = nodes.new("ShaderNodeTexWhiteNoise")
        wn.noise_dimensions = '3D'
        wn.location = (-560, -240)
        links.new(snap_xy.outputs["Vector"], wn.inputs["Vector"])

        occ_ramp = nodes.new("ShaderNodeValToRGB")
        occ_ramp.location = (-360, -240)
        occ_ramp.color_ramp.elements[0].position = 0.44
        occ_ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
        e_mid = occ_ramp.color_ramp.elements.new(0.68)
        e_mid.color = (0.38, 0.38, 0.38, 1.0)
        occ_ramp.color_ramp.elements[-1].position = 0.86
        occ_ramp.color_ramp.elements[-1].color = (1.0, 1.0, 1.0, 1.0)
        links.new(wn.outputs["Value"], occ_ramp.inputs["Fac"])

        # Compute office shaft indicator: (Z > 22) * (Z < 344) * (X > -35)
        gt_22 = nodes.new("ShaderNodeMath")
        gt_22.operation = 'GREATER_THAN'
        gt_22.location = (-560, 40)
        gt_22.inputs[1].default_value = 22.0
        links.new(sep.outputs["Z"], gt_22.inputs[0])

        lt_344 = nodes.new("ShaderNodeMath")
        lt_344.operation = 'LESS_THAN'
        lt_344.location = (-560, -80)
        lt_344.inputs[1].default_value = 344.0
        links.new(sep.outputs["Z"], lt_344.inputs[0])

        gt_x = nodes.new("ShaderNodeMath")
        gt_x.operation = 'GREATER_THAN'
        gt_x.location = (-560, 160)
        gt_x.inputs[1].default_value = -35.0
        links.new(sep.outputs["X"], gt_x.inputs[0])

        band_z = nodes.new("ShaderNodeMath")
        band_z.operation = 'MULTIPLY'
        band_z.location = (-380, -20)
        links.new(gt_22.outputs["Value"], band_z.inputs[0])
        links.new(lt_344.outputs["Value"], band_z.inputs[1])

        is_office = nodes.new("ShaderNodeMath")
        is_office.operation = 'MULTIPLY'
        is_office.location = (-200, 60)
        links.new(band_z.outputs["Value"], is_office.inputs[0])
        links.new(gt_x.outputs["Value"], is_office.inputs[1])

        mix_occ = nodes.new("ShaderNodeMix")
        mix_occ.data_type = 'FLOAT'
        mix_occ.location = (-20, 40)
        mix_occ.inputs["A"].default_value = 1.0
        links.new(is_office.outputs["Value"], mix_occ.inputs["Factor"])
        links.new(occ_ramp.outputs["Color"], mix_occ.inputs["B"])

        final_str = nodes.new("ShaderNodeMath")
        final_str.operation = 'MULTIPLY'
        final_str.location = (160, 140)
        links.new(val.outputs[0], final_str.inputs[0])
        links.new(mix_occ.outputs["Result"], final_str.inputs[1])

        em = nodes.new("ShaderNodeEmission")
        em.name = "Interior_Emission"
        em.inputs["Color"].default_value = (1.0, 0.76, 0.42, 1.0)
        em.location = (340, 120)

        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        _set_bsdf_input(bsdf, ["Base Color"], (0.86, 0.82, 0.72, 1.0))
        _set_bsdf_input(bsdf, ["Roughness"], 0.35)
        bsdf.location = (340, -120)

        add_sh = nodes.new("ShaderNodeAddShader")
        add_sh.location = (560, 0)

        links.new(final_str.outputs["Value"], em.inputs["Strength"])
        links.new(em.outputs["Emission"], add_sh.inputs[0])
        links.new(bsdf.outputs["BSDF"], add_sh.inputs[1])
        links.new(add_sh.outputs["Shader"], out.inputs["Surface"])

    def _build_principled(color, metallic=0.0, roughness=0.5, emission=None, em_strength=0.0, transmission=0.0, ior=1.45):
        def _fn(mat):
            nodes = mat.node_tree.nodes
            links = mat.node_tree.links
            nodes.clear()
            out = nodes.new("ShaderNodeOutputMaterial")
            bsdf = nodes.new("ShaderNodeBsdfPrincipled")
            _set_bsdf_input(bsdf, ["Base Color"], color)
            _set_bsdf_input(bsdf, ["Metallic"], metallic)
            _set_bsdf_input(bsdf, ["Roughness"], roughness)
            _set_bsdf_input(bsdf, ["IOR"], ior)
            if transmission > 0.0:
                _set_bsdf_input(bsdf, ["Transmission Weight", "Transmission"], transmission)
            if emission is not None and em_strength > 0.0:
                _set_bsdf_input(bsdf, ["Emission Color", "Emission"], emission)
                _set_bsdf_input(bsdf, ["Emission Strength"], em_strength)
            links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return _fn

    # Reuse or build warm emissive ceiling light (always ensure Emission_Controller exists!)
    if "interior_lighting" not in mats or mats["interior_lighting"] is None:
        mat_wl = _get_or_create_material("Mat_Interior_Warm_Light", _build_warm_light)
        if not mat_wl.node_tree.nodes.get("Emission_Controller"):
            _build_warm_light(mat_wl)
        mats["interior_lighting"] = mat_wl

    # Defaults for exterior materials if called standalone without lakhta_materials
    if not mats.get("concrete_slab"):
        mats["concrete_slab"] = _get_or_create_material(
            "Mat_Concrete_Slab", _build_principled((0.46, 0.46, 0.47, 1.0), 0.0, 0.78)
        )
    if not mats.get("concrete_core"):
        mats["concrete_core"] = mats["concrete_slab"]
    if not mats.get("steel_columns"):
        mats["steel_columns"] = _get_or_create_material(
            "Mat_Steel_Columns", _build_principled((0.36, 0.39, 0.43, 1.0), 0.85, 0.34)
        )
    if not mats.get("steel_spire"):
        mats["steel_spire"] = mats["steel_columns"]
    if not mats.get("glass"):
        mats["glass"] = _get_or_create_material(
            "Mat_Interior_Glass_Fallback",
            _build_principled((0.86, 0.94, 0.98, 1.0), 0.0, 0.05, transmission=0.92, ior=1.50),
        )

    def _build_architectural_glass(mat):
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        transp = nodes.new("ShaderNodeBsdfTransparent")
        transp.inputs["Color"].default_value = (0.86, 0.95, 0.99, 1.0)
        glossy = nodes.new("ShaderNodeBsdfGlossy")
        glossy.inputs["Color"].default_value = (0.90, 0.96, 1.0, 1.0)
        glossy.inputs["Roughness"].default_value = 0.04
        mix_sh = nodes.new("ShaderNodeMixShader")
        mix_sh.inputs["Fac"].default_value = 0.14
        links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
        links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
        links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    interior_specs = {
        "lobby_floor": ("Mat_Interior_Lobby_Floor", _build_principled((0.48, 0.49, 0.50, 1.0), 0.04, 0.28)),
        "partition_wall": ("Mat_Interior_Partition_Wall", _build_principled((0.66, 0.67, 0.65, 1.0), 0.0, 0.70)),
        "elevator_stainless": ("Mat_Interior_Elevator_Stainless", _build_principled((0.58, 0.60, 0.63, 1.0), 0.94, 0.22)),
        "brushed_stainless": ("Mat_Interior_Brushed_Stainless", _build_principled((0.62, 0.64, 0.67, 1.0), 0.95, 0.26)),
        "ceiling_acoustic": ("Mat_Interior_Ceiling_Acoustic", _build_principled((0.75, 0.76, 0.74, 1.0), 0.06, 0.56)),
        "floor_joint": ("Mat_Interior_Floor_Joint", _build_principled((0.16, 0.17, 0.19, 1.0), 0.25, 0.48)),
        "interior_glass": ("Mat_Interior_Glass_Partition", _build_architectural_glass),
        "steel_beam": ("Mat_Interior_Steel_Beam", _build_principled((0.28, 0.31, 0.35, 1.0), 0.82, 0.38)),
        "fire_door": ("Mat_Interior_Fire_Door", _build_principled((0.40, 0.43, 0.46, 1.0), 0.30, 0.45)),
        "stair_steps": ("Mat_Interior_Stair_Steps", _build_principled((0.45, 0.46, 0.47, 1.0), 0.0, 0.68)),
        "stair_rail": ("Mat_Interior_Stair_Rail", _build_principled((0.72, 0.74, 0.76, 1.0), 0.15, 0.42)),
        "stair_blue_led": ("Mat_Interior_Stair_Blue_LED", _build_principled((0.06, 0.58, 1.0, 1.0), 0.0, 0.20, emission=(0.08, 0.68, 1.0, 1.0), em_strength=12.0)),
        "elevator_cab_light": ("Mat_Interior_Elevator_Cab_Light", _build_principled((0.95, 0.94, 0.90, 1.0), 0.0, 0.20, emission=(1.0, 0.86, 0.62, 1.0), em_strength=16.0)),
        "watermist_pipe_red": ("Mat_Interior_Watermist_Pipe_Red", _build_principled((0.68, 0.06, 0.05, 1.0), 0.35, 0.34)),
        "fireproof_steel": ("Mat_Interior_Fireproof_Steel", _build_principled((0.48, 0.49, 0.48, 1.0), 0.06, 0.82)),
        "schindler_port_panel": ("Mat_Interior_Schindler_PORT", _build_principled((0.03, 0.05, 0.08, 1.0), 0.10, 0.12, emission=(0.06, 0.62, 0.98, 1.0), em_strength=3.2)),
        "structural_glass_fin": ("Mat_Interior_Structural_Glass_Fin", _build_principled((0.72, 0.92, 0.88, 1.0), 0.0, 0.04, transmission=0.88, ior=1.52)),
        "hall_rigging_steel": ("Mat_Interior_Hall_Rigging_Steel", _build_principled((0.12, 0.13, 0.15, 1.0), 0.85, 0.36)),
        "exit_sign_green": ("Mat_Interior_Exit_Sign_Green", _build_principled((0.04, 0.72, 0.24, 1.0), 0.0, 0.25, emission=(0.08, 0.96, 0.34, 1.0), em_strength=10.0)),
        "catwalk_grating_steel": ("Mat_Interior_Catwalk_Grating_Steel", _build_principled((0.36, 0.38, 0.41, 1.0), 0.88, 0.44)),
    }
    for key, (mat_name, fn) in interior_specs.items():
        if key not in mats or mats[key] is None:
            mats[key] = _get_or_create_material(mat_name, fn)

    def _build_phytowall_fallback(mat):
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        tex_coord = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 9.5
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.65
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.025, 0.11, 0.025, 1.0)
        e1 = ramp.color_ramp.elements.new(0.55)
        e1.color = (0.07, 0.28, 0.05, 1.0)
        ramp.color_ramp.elements[-1].position = 0.85
        ramp.color_ramp.elements[-1].color = (0.24, 0.45, 0.07, 1.0)
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.38
        bump.inputs["Distance"].default_value = 0.04
        links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        _set_bsdf_input(bsdf, ["Roughness"], 0.62)
        _set_bsdf_input(bsdf, ["Subsurface Weight", "Subsurface"], 0.20)
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def _build_champagne_triangle_fallback(mat):
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        tex_coord = nodes.new("ShaderNodeTexCoord")
        vor = nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 48.0
        vor.inputs["Randomness"].default_value = 0.05
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = (0.14, 0.12, 0.10, 1.0)
        ramp.color_ramp.elements[1].position = 0.28
        ramp.color_ramp.elements[1].color = (0.68, 0.61, 0.50, 1.0)
        links.new(tex_coord.outputs["Object"], vor.inputs["Vector"])
        links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        _set_bsdf_input(bsdf, ["Metallic"], 0.85)
        _set_bsdf_input(bsdf, ["Roughness"], 0.28)
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    realism_specs = {
        "phytowall_living_green": ("Mat_Phytowall_Living_Green_Fallback", _build_phytowall_fallback),
        "perforated_champagne_triangle": ("Mat_Perforated_Champagne_Triangle_Fallback", _build_champagne_triangle_fallback),
        "outrigger_dark_louver": ("Mat_Outrigger_Dark_Louver_Fallback", _build_principled((0.10, 0.11, 0.13, 1.0), 0.85, 0.36)),
        "visitor_white_sculpt": ("Mat_Visitor_White_Sculpt_Fallback", _build_principled((0.86, 0.86, 0.84, 1.0), 0.02, 0.28)),
        "visitor_oak_treads": ("Mat_Visitor_Oak_Fallback", _build_principled((0.46, 0.28, 0.14, 1.0), 0.0, 0.42)),
        "visitor_dark_marble": ("Mat_Visitor_Dark_Marble_Fallback", _build_principled((0.08, 0.09, 0.10, 1.0), 0.04, 0.24)),
        "visitor_light_terrazzo": ("Mat_Visitor_Light_Terrazzo_Fallback", _build_principled((0.72, 0.71, 0.68, 1.0), 0.02, 0.26)),
        "exhibition_cobalt_blue": ("Mat_Exhibition_Cobalt_Blue_Fallback", _build_principled((0.04, 0.14, 0.58, 1.0), 0.12, 0.26)),
        "brass_stanchion": ("Mat_Brass_Stanchion_Fallback", _build_principled((0.78, 0.60, 0.28, 1.0), 0.94, 0.20)),
        "stanchion_navy_rope": ("Mat_Stanchion_Navy_Rope_Fallback", _build_principled((0.04, 0.08, 0.26, 1.0), 0.0, 0.82)),
        "visitor_foliage_canopy": ("Mat_Visitor_Foliage_Fallback", _build_principled((0.06, 0.24, 0.06, 1.0), 0.0, 0.64)),
        "visitor_moss_emerald": ("Mat_Visitor_Moss_Fallback", _build_principled((0.09, 0.34, 0.08, 1.0), 0.0, 0.78)),
        "visitor_tree_bark": ("Mat_Visitor_Tree_Bark_Fallback", _build_principled((0.24, 0.17, 0.11, 1.0), 0.0, 0.82)),
        "skybridge_warm_led": ("Mat_Skybridge_Warm_LED_Fallback", _build_principled((1.0, 0.84, 0.58, 1.0), 0.0, 0.20, emission=(1.0, 0.78, 0.44, 1.0), em_strength=10.0)),
        "visitor_dark_slot": ("Mat_Visitor_Dark_Slot_Fallback", _build_principled((0.04, 0.04, 0.05, 1.0), 0.20, 0.48)),
        "atrium_corian_white": ("Mat_Atrium_Corian_White_Fallback", _build_principled((0.82, 0.84, 0.82, 1.0), 0.0, 0.22)),
        "atrium_ivy_mound": ("Mat_Atrium_Ivy_Mound_Fallback", _build_principled((0.07, 0.24, 0.06, 1.0), 0.0, 0.44)),
        "atrium_pebble_gravel": ("Mat_Atrium_Pebble_Gravel_Fallback", _build_principled((0.50, 0.46, 0.39, 1.0), 0.0, 0.68)),
        "atrium_smoked_glass": ("Mat_Atrium_Smoked_Glass_Fallback", _build_principled((0.08, 0.11, 0.14, 1.0), 0.0, 0.05, transmission=0.72, ior=1.52)),
        "office_acoustic_felt": ("Mat_Office_Acoustic_Felt_Fallback", _build_principled((0.48, 0.51, 0.54, 1.0), 0.0, 0.90)),
        "office_gazprom_coffer_blue": ("Mat_Office_Gazprom_Coffer_Blue_Fallback", _build_principled((0.07, 0.28, 0.48, 1.0), 0.04, 0.68)),
        "office_baffle_led_3500k": ("Mat_Office_Baffle_LED_3500K_Fallback", _build_principled((1.0, 0.95, 0.86, 1.0), 0.0, 0.24, emission=(1.0, 0.92, 0.78, 1.0), em_strength=3.2)),
    }
    for key, (mat_name, fn) in realism_specs.items():
        if key not in mats or mats[key] is None:
            mats[key] = _get_or_create_material(mat_name, fn)

    return mats


# ==============================================================================
# EXPORTED WALKABLE MFB ATRIUM SPOTS FOR @city_life_h (SPRINT 37 BLOCK G)
# ==============================================================================
_MFB_AX0, _MFB_AY0 = -98.0, 17.0
_MFB_U_LEN = math.hypot(52.0, 46.0)
_MFB_UX, _MFB_UY = 52.0 / _MFB_U_LEN, 46.0 / _MFB_U_LEN
_MFB_NX, _MFB_NY = -_MFB_UY, _MFB_UX


def _mfb_atr_world(s: float, u: float, z: float) -> tuple[float, float, float]:
    return (
        round(_MFB_AX0 + s * _MFB_UX + u * _MFB_NX, 3),
        round(_MFB_AY0 + s * _MFB_UY + u * _MFB_NY, 3),
        round(z, 3),
    )


# 12 verified walkable (x, y, z) 3-tuples: 8 on the MFB Atrium terrazzo floor (Z=0.108m,
# strictly clear of wave seating islands, pebble pocket, ivy mounds, Ficus planters & CAM_03)
# + 4 on the upper swooping cantilevered MFB pedestrian bridges (sky1 Z=15.2..16.0m, sky2 Z=20.6..21.4m).
MFB_ATRIUM_SPOTS = [
    _mfb_atr_world(-13.5, -1.8, 0.108),  # SW arrival concourse approaching Corian wave islands
    _mfb_atr_world(-12.2, +1.4, 0.108),  # SW concourse beside curved living-ivy mound
    _mfb_atr_world(-8.5, -4.8, 0.108),   # SE promenade viewing pebble pocket & Ficus trees
    _mfb_atr_world(-3.2, +7.6, 0.108),   # NW gallery walk between wave islands & living green wall
    _mfb_atr_world(+4.8, +1.8, 0.108),   # NE plaza apron beneath the 19m mirrored Planetarium sphere
    _mfb_atr_world(+6.5, -2.6, 0.108),   # NE concourse facing SE curtain wall & exhibition zone
    _mfb_atr_world(+11.2, +3.4, 0.108),  # NE promenade approaching trapezoidal Ficus planters
    _mfb_atr_world(+14.8, +0.6, 0.108),  # NE entry concourse inside revolving airlocks
    _mfb_atr_world(-13.5, +7.5, 15.20),  # Lower swooping cantilevered bridge (sky1 NW overlook)
    _mfb_atr_world(-10.2, -2.5, 16.00),  # Lower swooping cantilevered bridge (sky1 center span)
    _mfb_atr_world(-9.0, -3.5, 20.60),   # Upper swooping cantilevered bridge (sky2 SW span)
    _mfb_atr_world(-4.5, +5.5, 21.40),   # Upper swooping cantilevered bridge (sky2 center span)
]


# ==============================================================================
# EXPORTED WALKABLE PANORAMIC TOWER OFFICE SPOTS FOR @city_life_h (SPRINT 40)
# ==============================================================================
def _tower_polar_spot(fl: int, petal_idx: int, d_ang_deg: float, r_val: float) -> tuple[float, float, float]:
    """Computes exact world (x, y, z) walkable office spot on floor `fl` relative to petal axis."""
    z_fl = fl * FLOOR_HEIGHT
    ang = lg.get_twist_angle(z_fl) + petal_idx * (2.0 * math.pi / 5.0) + math.radians(d_ang_deg)
    return (round(r_val * math.cos(ang), 3), round(r_val * math.sin(ang), 3), round(z_fl + 0.015, 3))


# 14 verified walkable (x, y, z) 3-tuples across F20 (Open-Plan HQ), F42 (Boardroom & Gazprom Blue Lounge)
# and F68 (High-Altitude Sky-Office), strictly clear of desks, tables, chairs, glass walls, planters & columns.
TOWER_OFFICE_SPOTS = [
    # F20 Open-Plan HQ Floor (Z = 84.015m) — main ring corridor & workstation cross-aisles (5 spots)
    _tower_polar_spot(20, 0, -14.0, 16.0),   # Petal 0 inner corridor approaching collaborative desk bays
    _tower_polar_spot(20, 0, +16.0, 16.2),   # Petal 0 north-east corridor past ficus planter
    _tower_polar_spot(20, 0,   0.0, 27.6),   # Petal 0 panoramic perimeter promenade overlook
    _tower_polar_spot(20, 1, -12.0, 16.2),   # Petal 1 inner corridor near collaborative bay
    _tower_polar_spot(20, 1,   0.0, 27.6),   # Petal 1 panoramic perimeter walk
    # F42 Executive Boardroom & Gazprom Blue Lounge (Z = 176.415m) — lounge & boardroom aisles (5 spots)
    _tower_polar_spot(42, 0, -16.0, 16.2),   # Petal 0 Gazprom-blue lounge arrival corridor
    _tower_polar_spot(42, 0, +14.0, 16.4),   # Petal 0 lounge walk beside coffee bar & greenery planter
    _tower_polar_spot(42, 0,  -4.0, 25.0),   # Petal 0 panoramic window promenade behind wingback chairs
    _tower_polar_spot(42, 1, -15.0, 16.2),   # Petal 1 corridor outside glass-walled executive boardroom
    _tower_polar_spot(42, 1, +12.0, 21.8),   # Petal 1 panoramic side walkway beside boardroom
    # F68 High-Altitude Sky-Office Floor (Z = 285.615m) — panoramic sky-lounge & walkways (4 spots)
    _tower_polar_spot(68, 0, -15.0, 14.4),   # Petal 0 sky-lounge corridor overlooking Gulf of Finland
    _tower_polar_spot(68, 0, +14.0, 15.2),   # Petal 0 panoramic perimeter sky-walk
    _tower_polar_spot(68, 1, -14.0, 14.4),   # Petal 1 sky-office arrival walkway
    _tower_polar_spot(68, 2,   0.0, 15.6),   # Petal 2 executive sky-bay overlook
]


def _get_or_create_collection(name: str, parent_col=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent_col is not None:
            parent_col.children.link(col)
        else:
            bpy.context.scene.collection.children.link(col)
    return col


def _petal_radius_at_angle(z: float, world_angle: float) -> float:
    """Exact 5-petal star outer radius at height z and world azimuth angle."""
    theta = lg.get_twist_angle(z)
    r_tip, r_valley = lg.get_radii(z)
    d_petal = 2.0 * math.pi / 5.0
    rel = (world_angle - theta) % d_petal
    if rel > d_petal * 0.5:
        rel -= d_petal
    cos_factor = (math.cos(2.5 * rel)) ** 1.8 if abs(rel) <= d_petal * 0.5 else 0.0
    return r_valley + (r_tip - r_valley) * cos_factor


def _create_multi_mat_mesh(
    name: str, verts, faces, mat_indices, materials, smooth: bool = False, smooth_mask=None
) -> bpy.types.Mesh:
    mesh = bpy.data.meshes.new(name)
    for m in materials:
        mesh.materials.append(m)
    mesh.from_pydata(verts, [], faces)
    if mat_indices and len(mat_indices) == len(mesh.polygons):
        mesh.polygons.foreach_set("material_index", mat_indices)
    if smooth_mask is not None and len(smooth_mask) == len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", smooth_mask)
    elif smooth and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    if len(faces) > 0:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
    mesh.update()
    return mesh


def _link_mesh_object(name: str, mesh: bpy.types.Mesh, location=(0.0, 0.0, 0.0), rotation_z: float = 0.0, collection=None) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    if rotation_z != 0.0:
        obj.rotation_euler = (0.0, 0.0, rotation_z)
    if collection is not None:
        collection.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj


# ==============================================================================
# 3. LOW-LEVEL PROCEDURAL GEOMETRY PRIMITIVES (MANIFOLD QUADS)
# ==============================================================================

def _add_box(verts, faces, mats, x0, x1, y0, y1, z0, z1, mat_idx=0, top_mat_idx=None):
    if x1 <= x0 + 1e-5 or y1 <= y0 + 1e-5 or z1 <= z0 + 1e-5:
        return
    b = len(verts)
    verts.extend([
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ])
    faces.extend([
        [b + 0, b + 3, b + 2, b + 1],  # bottom
        [b + 4, b + 5, b + 6, b + 7],  # top
        [b + 0, b + 1, b + 5, b + 4],  # -Y
        [b + 1, b + 2, b + 6, b + 5],  # +X
        [b + 2, b + 3, b + 7, b + 6],  # +Y
        [b + 3, b + 0, b + 4, b + 7],  # -X
    ])
    tm = top_mat_idx if top_mat_idx is not None else mat_idx
    mats.extend([mat_idx, tm, mat_idx, mat_idx, mat_idx, mat_idx])


def _add_oriented_box(verts, faces, mats, p0, p1, width, z0, z1, mat_idx=0, cap_ends=True):
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 1e-4 or width <= 1e-5 or z1 <= z0 + 1e-5:
        return
    nx = -dy / length * (width * 0.5)
    ny = dx / length * (width * 0.5)
    b = len(verts)
    verts.extend([
        (p0[0] - nx, p0[1] - ny, z0),
        (p0[0] + nx, p0[1] + ny, z0),
        (p1[0] + nx, p1[1] + ny, z0),
        (p1[0] - nx, p1[1] - ny, z0),
        (p0[0] - nx, p0[1] - ny, z1),
        (p0[0] + nx, p0[1] + ny, z1),
        (p1[0] + nx, p1[1] + ny, z1),
        (p1[0] - nx, p1[1] - ny, z1),
    ])
    faces.extend([
        [b + 0, b + 3, b + 2, b + 1],
        [b + 4, b + 5, b + 6, b + 7],
        [b + 0, b + 4, b + 7, b + 3],
        [b + 1, b + 2, b + 6, b + 5],
    ])
    mats.extend([mat_idx, mat_idx, mat_idx, mat_idx])
    if cap_ends:
        faces.extend([
            [b + 0, b + 1, b + 5, b + 4],
            [b + 3, b + 7, b + 6, b + 2],
        ])
        mats.extend([mat_idx, mat_idx])


def _add_i_beam(verts, faces, mats, p0, p1, z_bot, z_top, flange_w=0.32, flange_t=0.045, web_t=0.045, mat_idx=0, add_stiffeners=True):
    """Builds a true structural 3D steel I-beam between 2D points p0 and p1 in [z_bot, z_top]."""
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 0.15:
        return
    # Bottom flange
    _add_oriented_box(verts, faces, mats, p0, p1, flange_w, z_bot, z_bot + flange_t, mat_idx=mat_idx)
    # Top flange
    _add_oriented_box(verts, faces, mats, p0, p1, flange_w, z_top - flange_t, z_top, mat_idx=mat_idx)
    # Central web
    _add_oriented_box(verts, faces, mats, p0, p1, web_t, z_bot + flange_t, z_top - flange_t, mat_idx=mat_idx)

    if add_stiffeners and length > 2.2:
        ux, uy = dx / length, dy / length
        n_ribs = max(2, min(6, int(length / 1.8)))
        for k in range(1, n_ribs):
            s = (k / n_ribs) * length
            cx = p0[0] + ux * s
            cy = p0[1] + uy * s
            rb0 = (cx - ux * 0.03, cy - uy * 0.03)
            rb1 = (cx + ux * 0.03, cy + uy * 0.03)
            _add_oriented_box(verts, faces, mats, rb0, rb1, flange_w * 0.90, z_bot + flange_t, z_top - flange_t, mat_idx=mat_idx)


def _add_tube_segment(verts, faces, mats, p0_3d, p1_3d, radius, sides=8, mat_idx=0):
    """Builds an extruded circular/polygonal steel tube or diagonal strut between two 3D points."""
    vx = p1_3d[0] - p0_3d[0]
    vy = p1_3d[1] - p0_3d[1]
    vz = p1_3d[2] - p0_3d[2]
    L = math.sqrt(vx * vx + vy * vy + vz * vz)
    if L < 1e-4:
        return
    ax, ay, az = vx / L, vy / L, vz / L
    # Orthonormal basis perpendicular to axis
    if abs(az) < 0.92:
        ux, uy, uz = -ay, ax, 0.0
    else:
        ux, uy, uz = 1.0, 0.0, 0.0
    ul = math.sqrt(ux * ux + uy * uy + uz * uz)
    ux, uy, uz = ux / ul, uy / ul, uz / ul
    wx = ay * uz - az * uy
    wy = az * ux - ax * uz
    wz = ax * uy - ay * ux

    b = len(verts)
    for pt in (p0_3d, p1_3d):
        for s in range(sides):
            ang = s * (2.0 * math.pi / sides)
            ca, sa = math.cos(ang), math.sin(ang)
            verts.append((
                pt[0] + radius * (ca * ux + sa * wx),
                pt[1] + radius * (ca * uy + sa * wy),
                pt[2] + radius * (ca * uz + sa * wz),
            ))
    for s in range(sides):
        sn = (s + 1) % sides
        faces.append([b + s, b + sn, b + sides + sn, b + sides + s])
        mats.append(mat_idx)
    # Caps
    faces.append([b + i for i in range(sides - 1, -1, -1)])
    mats.append(mat_idx)
    faces.append([b + sides + i for i in range(sides)])
    mats.append(mat_idx)


def _keyframe_visibility(obj: bpy.types.Object, visible_ranges: list[tuple[int, int]], total_frames: int | None = None):
    """Keyframes hide_viewport and hide_render with CONSTANT interpolation for standalone stage syncing."""
    if not obj:
        return
    if total_frames is None:
        total_frames = _resolve_total_frames()
    key_frames = {1, total_frames}
    for start, end in visible_ranges:
        key_frames.add(max(1, start))
        key_frames.add(min(total_frames, end))
        if start > 1:
            key_frames.add(start - 1)
        if end < total_frames:
            key_frames.add(end + 1)

    for f in sorted(key_frames):
        is_visible = any(start <= f <= end for start, end in visible_ranges)
        obj.hide_viewport = not is_visible
        obj.hide_render = not is_visible
        obj.keyframe_insert("hide_viewport", frame=f)
        obj.keyframe_insert("hide_render", frame=f)

    action = obj.animation_data.action if obj.animation_data else None
    if action:
        fcurves = list(getattr(action, "fcurves", []))
        if hasattr(action, "layers"):
            for layer in action.layers:
                for strip in layer.strips:
                    if hasattr(strip, "channelbags"):
                        for cb in strip.channelbags:
                            fcurves.extend(list(cb.fcurves))
        for fc in fcurves:
            if "hide" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _add_cellular_i_beam(
    verts, faces, mats, p0, p1, z_bot, z_top,
    flange_w=0.32, flange_t=0.045, web_t=0.045, n_openings=5, mat_idx=0,
):
    """
    Constructs an authentic perforated cellular open-web steel I-beam between p0 and p1 in [z_bot, z_top],
    featuring continuous top/bottom flanges, solid vertical web posts, and top/bottom web aperture
    haunches matching Lakhta Sky-Lobby and office floor ceiling girders.
    """
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length < 0.20:
        return
    if length < 2.1 or (z_top - z_bot) < 0.42:
        _add_i_beam(verts, faces, mats, p0, p1, z_bot, z_top, flange_w=flange_w, flange_t=flange_t, web_t=web_t, mat_idx=mat_idx, add_stiffeners=True)
        return

    # Continuous bottom & top steel flanges
    _add_oriented_box(verts, faces, mats, p0, p1, flange_w, z_bot, z_bot + flange_t, mat_idx=mat_idx)
    _add_oriented_box(verts, faces, mats, p0, p1, flange_w, z_top - flange_t, z_top, mat_idx=mat_idx)

    ux, uy = dx / length, dy / length
    z_web_b = z_bot + flange_t
    z_web_t = z_top - flange_t
    web_h = z_web_t - z_web_b
    lip_h = max(0.055, web_h * 0.22)

    n_bays = max(3, min(n_openings, int(length / 1.15)))
    bay_len = length / n_bays
    post_len = min(0.32, bay_len * 0.30)

    def _pt(s: float):
        return (p0[0] + ux * s, p0[1] + uy * s)

    # End & intermediate solid vertical web posts + thin top/bottom bridge webs framing circular-style cells
    for k in range(n_bays + 1):
        s_c = k * bay_len
        s0 = max(0.0, s_c - 0.5 * post_len)
        s1 = min(length, s_c + 0.5 * post_len)
        if s1 - s0 > 0.04:
            _add_oriented_box(verts, faces, mats, _pt(s0), _pt(s1), web_t, z_web_b, z_web_t, mat_idx=mat_idx)

        if k < n_bays:
            op0 = s1
            op1 = min(length, (k + 1) * bay_len - 0.5 * post_len)
            if op1 - op0 > 0.14:
                _add_oriented_box(verts, faces, mats, _pt(op0), _pt(op1), web_t, z_web_b, z_web_b + lip_h, mat_idx=mat_idx)
                _add_oriented_box(verts, faces, mats, _pt(op0), _pt(op1), web_t, z_web_t - lip_h, z_web_t, mat_idx=mat_idx)


# ==============================================================================
# 4. CORE ZONE TEMPLATE MESH BUILDERS
# ==============================================================================

def _point_in_cutouts(x: float, y: float, boxes: list[tuple[float, float, float, float]]) -> bool:
    for x0, x1, y0, y1 in boxes:
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


def _build_core_slab_mesh(name: str, fl: int, r_in: float, floor_h: float, mat_list: list) -> bpy.types.Mesh:
    """
    Generates a manifold annular concrete + terrazzo floor slab inside the circular core
    with exact cutouts for every active elevator shaft and both stairwells on floor `fl`.
    Cells near `r_in` clip smoothly onto `r_in` so no corner protrudes beyond the core wall.
    """
    verts, faces, f_mats = [], [], []
    z_top = floor_h
    z_bot = floor_h - CORE_SLAB_THICKNESS

    # Active shaft & stairwell openings on this floor
    cutout_boxes = []
    for sh in CORE_SHAFTS:
        if sh["fl_min"] <= fl <= sh["fl_max"]:
            cutout_boxes.append((sh["x0"] + 0.04, sh["x1"] - 0.04, sh["y0"] + 0.04, sh["y1"] - 0.04))
    for sw in get_core_stairwells(fl):
        cutout_boxes.append((sw["x0"] + 0.08, sw["x1"] - 0.08, sw["y0"] + 0.08, sw["y1"] - 0.08))

    # Breakpoint grid aligned to corridor, shaft, and stairwell edges
    xs_raw = sorted({
        -r_in, -10.5, -9.05, -7.65, -6.90, -6.15, -5.60, -4.65, -3.15, -1.65, -1.50,
        0.0,
        1.50, 1.65, 3.15, 4.65, 5.60, 6.15, 6.90, 7.65, 9.05, 10.5, r_in,
    })
    ys_raw = sorted({
        -r_in, -9.05, -8.50, -7.55, -7.35, -6.80, -6.60, -4.70, -4.35, -2.35, -2.20,
        0.0,
        2.20, 2.35, 4.35, 4.70, 6.60, 6.80, 7.35, 7.55, 8.50, 9.05, r_in,
    })
    xs = [x for x in xs_raw if -r_in - 1e-4 <= x <= r_in + 1e-4]
    ys = [y for y in ys_raw if -r_in - 1e-4 <= y <= r_in + 1e-4]
    if xs[0] > -r_in + 1e-3:
        xs.insert(0, -r_in)
    if xs[-1] < r_in - 1e-3:
        xs.append(r_in)
    if ys[0] > -r_in + 1e-3:
        ys.insert(0, -r_in)
    if ys[-1] < r_in - 1e-3:
        ys.append(r_in)

    # Deduplicate tightly spaced grid lines (<0.05m) while keeping -r_in and +r_in exact
    def _clean_coords(vals):
        out = [vals[0]]
        for v in vals[1:-1]:
            if v - out[-1] >= 0.08 and vals[-1] - v >= 0.08:
                out.append(v)
        out.append(vals[-1])
        return out

    xs = _clean_coords(xs)
    ys = _clean_coords(ys)

    for ix in range(len(xs) - 1):
        x0, x1 = xs[ix], xs[ix + 1]
        cx = 0.5 * (x0 + x1)
        for iy in range(len(ys) - 1):
            y0, y1 = ys[iy], ys[iy + 1]
            cy = 0.5 * (y0 + y1)

            if _point_in_cutouts(cx, cy, cutout_boxes):
                continue
            if math.hypot(cx, cy) > r_in:
                continue

            corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            clipped = []
            for px, py in corners:
                rr = math.hypot(px, py)
                if rr > r_in and rr > 1e-6:
                    scale = r_in / rr
                    clipped.append((px * scale, py * scale))
                else:
                    clipped.append((px, py))

            # Check non-degenerate area after clipping
            area2 = sum(
                clipped[k][0] * clipped[(k + 1) % 4][1] - clipped[(k + 1) % 4][0] * clipped[k][1]
                for k in range(4)
            )
            if abs(area2) < 0.02:
                continue

            b = len(verts)
            for px, py in clipped:
                verts.append((px, py, z_bot))
            for px, py in clipped:
                verts.append((px, py, z_top))
            faces.extend([
                [b + 0, b + 3, b + 2, b + 1],  # underside concrete
                [b + 4, b + 5, b + 6, b + 7],  # top finished terrazzo lobby floor
                [b + 0, b + 1, b + 5, b + 4],
                [b + 1, b + 2, b + 6, b + 5],
                [b + 2, b + 3, b + 7, b + 6],
                [b + 3, b + 0, b + 4, b + 7],
            ])
            f_mats.extend([0, 1, 0, 0, 0, 0])

    return _create_multi_mat_mesh(name, verts, faces, f_mats, mat_list, smooth=False)


def _add_core_airlocks_and_exits(verts, faces, f_mats, fl: int, r_in: float, r_out: float, z_base: float, z_top: float):
    """
    Constructs all 6 core perimeter evacuation portals, pressurized airlock vestibules
    (тамбур-шлюзы adjoining NE/SW stairwells on L1..L80), overhead insulated pressurization/
    watermist pipes, and ISO green evacuation signs (`habr_430452_core_plan_stairs_airlocks_exits.png`).
    """
    if fl < 1:
        return

    r_lim_core = r_out - 0.02
    r_x_outer = math.sqrt(max(4.0, r_lim_core ** 2 - 2.20 ** 2))
    r_x_inner = min(max(5.5, r_in - 0.05), r_x_outer - 0.12)
    r_y_outer = math.sqrt(max(4.0, r_lim_core ** 2 - 1.50 ** 2))
    r_y_inner = min(max(5.5, r_in - 0.05), r_y_outer - 0.12)

    # Portal 1 (+X) and Portal 9 (-X) along diametral lift hall + overhead pipes & exit beacons
    for sx in (-1.0, +1.0):
        px0, px1 = (r_x_inner, r_x_outer) if sx > 0 else (-r_x_outer, -r_x_inner)
        _add_box(verts, faces, f_mats, px0, px1, -2.20, -2.02, z_base, z_top, mat_idx=11)
        _add_box(verts, faces, f_mats, px0, px1, +2.02, +2.20, z_base, z_top, mat_idx=11)
        _add_box(verts, faces, f_mats, px0, px1, -2.20, +2.20, z_top - 0.22, z_top, mat_idx=11)
        # Green EXIT floor & header plaques + twin overhead watermist/pressurization pipes
        gx0, gx1 = (r_x_inner - 0.35, r_x_inner - 0.05) if sx > 0 else (-r_x_inner + 0.05, -r_x_inner + 0.35)
        _add_box(verts, faces, f_mats, gx0, gx1, -0.34, +0.34, z_base + 2.48, z_base + 2.66, mat_idx=19)
        _add_box(verts, faces, f_mats, gx0, gx1, -0.45, +0.45, z_base + 0.004, z_base + 0.016, mat_idx=19)
        _add_box(verts, faces, f_mats, px0 - sx * 0.45 if sx > 0 else px0, px1 if sx > 0 else px1 + 0.45, -1.65, -1.49, z_top - 0.34, z_top - 0.18, mat_idx=11)
        _add_box(verts, faces, f_mats, px0 - sx * 0.45 if sx > 0 else px0, px1 if sx > 0 else px1 + 0.45, +1.52, +1.62, z_top - 0.32, z_top - 0.22, mat_idx=14)

    # Portal 5 (+Y) and Portal 13 (-Y) along transverse cross-corridor + overhead pipes & exit beacons
    for sy in (-1.0, +1.0):
        py0, py1 = (r_y_inner, r_y_outer) if sy > 0 else (-r_y_outer, -r_y_inner)
        _add_box(verts, faces, f_mats, -1.50, -1.34, py0, py1, z_base, z_top, mat_idx=11)
        _add_box(verts, faces, f_mats, +1.34, +1.50, py0, py1, z_base, z_top, mat_idx=11)
        _add_box(verts, faces, f_mats, -1.50, +1.50, py0, py1, z_top - 0.22, z_top, mat_idx=11)
        gy0, gy1 = (r_y_inner - 0.35, r_y_inner - 0.05) if sy > 0 else (-r_y_inner + 0.05, -r_y_inner + 0.35)
        _add_box(verts, faces, f_mats, -0.34, +0.34, gy0, gy1, z_base + 2.48, z_base + 2.66, mat_idx=19)
        _add_box(verts, faces, f_mats, -0.45, +0.45, gy0, gy1, z_base + 0.004, z_base + 0.016, mat_idx=19)
        _add_box(verts, faces, f_mats, -1.10, -0.96, py0 - sy * 0.45 if sy > 0 else py0, py1 if sy > 0 else py1 + 0.45, z_top - 0.34, z_top - 0.18, mat_idx=11)
        _add_box(verts, faces, f_mats, +0.98, +1.08, py0 - sy * 0.45 if sy > 0 else py0, py1 if sy > 0 else py1 + 0.45, z_top - 0.32, z_top - 0.22, mat_idx=14)

    # Pressurized Airlock Egress Exits #5 & #6 adjoining NE (+1,+1) & SW (-1,-1) stairwells (L1..L80)
    if fl <= 80:
        r_safe_box = r_in - 0.14
        x_lim = 5.50
        y_lim = math.sqrt(max(0.0, r_safe_box ** 2 - x_lim ** 2))
        if y_lim > 7.68:
            wt = 0.14
            for sgn in (+1.0, -1.0):
                ax0, ax1 = (4.60, 5.48) if sgn > 0 else (-5.48, -4.60)
                ay0, ay1 = (7.35, y_lim) if sgn > 0 else (-y_lim, -7.35)
                # Side vestibule enclosure walls
                _add_box(verts, faces, f_mats, ax0, ax0 + wt, min(ay0, ay1), max(ay0, ay1), z_base, z_top, mat_idx=2)
                _add_box(verts, faces, f_mats, ax1 - wt, ax1, min(ay0, ay1), max(ay0, ay1), z_base, z_top, mat_idx=2)
                # Double fire-rated glazed airlock threshold at outer rim (r <= r_in - 0.14)
                fy = ay1 - 0.22 if sgn > 0 else ay0 + 0.22
                fy_b, fy_t = min(fy, ay1 if sgn > 0 else ay0), max(fy, ay1 if sgn > 0 else ay0)
                _add_box(verts, faces, f_mats, ax0 + wt, ax1 - wt, fy_b, fy_t, z_base + 2.35, z_top, mat_idx=2)
                _add_box(verts, faces, f_mats, ax0 + wt - 0.02, ax0 + wt + 0.06, fy_b - 0.02, fy_t + 0.02, z_base, z_base + 2.35, mat_idx=7)
                _add_box(verts, faces, f_mats, ax1 - wt - 0.06, ax1 - wt + 0.02, fy_b - 0.02, fy_t + 0.02, z_base, z_base + 2.35, mat_idx=7)
                _add_box(verts, faces, f_mats, ax0 + wt + 0.06, ax1 - wt - 0.06, fy_b + 0.04, fy_t - 0.04, z_base, z_base + 2.30, mat_idx=4)
                # Hydraulic door closer bar, vertical LED beacon strip & bright ISO green EXIT signage
                _add_box(verts, faces, f_mats, ax0 + wt + 0.08, ax1 - wt - 0.08, fy_b - 0.03, fy_t + 0.03, z_base + 2.24, z_base + 2.34, mat_idx=11)
                _add_box(verts, faces, f_mats, ax0 + wt + 0.14, ax1 - wt - 0.14, min(fy_b, fy_t) - 0.04, max(fy_b, fy_t) + 0.04, z_base + 2.38, z_base + 2.54, mat_idx=19)
                _add_box(verts, faces, f_mats, ax0 + wt + 0.02, ax0 + wt + 0.07, min(ay0, ay1) + 0.05, max(ay0, ay1) - 0.05, z_top - 0.24, z_top - 0.12, mat_idx=5)
                # Twin overhead air-pressurization duct + red watermist pipe (`habr_430452_floor16_airlock_vestibule.jpeg`)
                _add_box(verts, faces, f_mats, ax0 + wt + 0.12, ax0 + wt + 0.30, min(ay0, ay1), max(ay0, ay1), z_top - 0.34, z_top - 0.18, mat_idx=11)
                _add_box(verts, faces, f_mats, ax1 - wt - 0.22, ax1 - wt - 0.12, min(ay0, ay1), max(ay0, ay1), z_top - 0.30, z_top - 0.20, mat_idx=14)


def _add_schindler_port_kiosks(verts, faces, f_mats, fl: int, z_base: float):
    """Places floor-standing Schindler PORT destination dispatch pedestals in core elevator lobbies."""
    if fl < 1 or fl > 85:
        return
    pedestal_xs = [(-1.90, -2.02), (1.90, 2.02)] if fl > 78 else [(-4.60, -2.02), (-1.90, -2.02), (1.90, 2.02), (4.60, 2.02)]
    for kx, ky in pedestal_xs:
        sgn_y = 1.0 if ky > 0 else -1.0
        _add_box(verts, faces, f_mats, kx - 0.11, kx + 0.11, ky - 0.10, ky + 0.10, z_base, z_base + 0.04, mat_idx=13)
        _add_box(verts, faces, f_mats, kx - 0.06, kx + 0.06, ky - 0.05, ky + 0.05, z_base + 0.04, z_base + 1.18, mat_idx=11)
        _add_box(verts, faces, f_mats, kx - 0.09, kx + 0.09, ky - 0.08, ky + 0.08, z_base + 1.18, z_base + 1.30, mat_idx=13)
        scr_y0 = ky - 0.095 if sgn_y > 0 else ky + 0.065
        scr_y1 = ky - 0.065 if sgn_y > 0 else ky + 0.095
        _add_box(verts, faces, f_mats, kx - 0.075, kx + 0.075, scr_y0, scr_y1, z_base + 1.19, z_base + 1.32, mat_idx=16)


def _add_core_watermist_pumps(verts, faces, f_mats, fl: int, r_in: float, z_base: float, z_top: float):
    """
    Constructs high-pressure >80 atm HI-FOG signal-red watermist pump manifold skids inside
    verified shaft-free mechanical bays on Basement + Outrigger technical core floors (L0, 17, 33, 49, 65).
    """
    if fl not in (0, 17, 33, 49, 65):
        return
    bays = []
    if fl in (0, 17, 33) and r_in > 11.65:
        bays = [(6.20, 7.95, -7.95, -6.82), (-7.95, -6.20, 6.82, 7.95)]
    elif fl in (49, 65) and r_in > 10.10:
        bays = [(3.25, 6.65, -7.00, -4.85), (-6.65, -3.25, 4.85, 7.00)]

    for bx0, bx1, by0, by1 in bays:
        # Steel equipment skid frame + stainless pump heads + signal-red pressure barrels & overhead header
        _add_box(verts, faces, f_mats, bx0, bx1, by0, by1, z_base, z_base + 0.12, mat_idx=18)
        ym = 0.5 * (by0 + by1)
        span_x = bx1 - bx0
        n_pumps = 3 if span_x < 2.2 else 4
        for pk in range(n_pumps):
            px = bx0 + (pk + 0.5) * (span_x / n_pumps)
            _add_box(verts, faces, f_mats, px - 0.14, px + 0.14, ym - 0.24, ym + 0.24, z_base + 0.12, z_base + 1.25, mat_idx=14)
            _add_box(verts, faces, f_mats, px - 0.11, px + 0.11, ym - 0.18, ym + 0.18, z_base + 1.25, z_base + 1.62, mat_idx=3)
            _add_box(verts, faces, f_mats, px - 0.04, px + 0.04, ym - 0.04, ym + 0.04, z_base + 1.62, z_top - 0.24, mat_idx=14)
        # Overhead high-pressure collector manifold header & control cabinet
        _add_box(verts, faces, f_mats, bx0 + 0.05, bx1 - 0.05, ym - 0.10, ym + 0.10, z_top - 0.30, z_top - 0.16, mat_idx=14)
        _add_box(verts, faces, f_mats, bx0 + 0.06, bx0 + 0.36, by1 - 0.28, by1 - 0.05, z_base + 0.12, z_base + 1.85, mat_idx=11)
        _add_box(verts, faces, f_mats, bx0 + 0.10, bx0 + 0.32, by1 - 0.30, by1 - 0.27, z_base + 1.25, z_base + 1.60, mat_idx=16)


def _build_core_partition_mesh(name: str, fl: int, r_in: float, r_out: float, floor_h: float, mat_list: list) -> bpy.types.Mesh:
    """
    Builds internal shear/lobby partition walls, stainless & glass elevator portal frames,
    illuminated PORT hall indicators, pressurized stairwell fire doors, perimeter core doorway
    casings (at 0, 90, 180, 270 deg local -> Portals 1, 5, 9, 13), and warm 3200K ceiling coves.
    """
    verts, faces, f_mats = [], [], []
    h_clear = floor_h - CORE_SLAB_THICKNESS  # 3.85m clear height below floor slab

    # For basement (17.65m), only upper 4.2m is furnished near concourse level
    z_base = max(0.0, h_clear - 3.85)
    z_top = h_clear

    is_skylobby = fl in (31, 32, 51, 52)

    # --- 1. ELEVATOR LOBBY PORTALS & PARTITIONS ---
    for sh in CORE_SHAFTS:
        if not (sh["fl_min"] <= fl <= sh["fl_max"]):
            continue
        x0, x1, y0, y1 = sh["x0"], sh["x1"], sh["y0"], sh["y1"]

        if sh["door_side"] == "hall":
            # Corridor-facing front wall at |ly| = 2.35 (facing central hall |ly| <= 2.20)
            is_pos_y = sh["cy"] > 0
            fy0 = y0 if is_pos_y else y1 - 0.14
            fy1 = y0 + 0.14 if is_pos_y else y1
            door_w = 1.06
            door_cx = sh["cx"]
            dx0, dx1 = door_cx - door_w * 0.5, door_cx + door_w * 0.5
            door_h = min(z_top - 0.20, z_base + 2.55)
            hall_dir = -1.0 if is_pos_y else +1.0
            ind_y = fy0 if is_pos_y else fy1

            # Side wall piers & transom lintel around opening
            _add_box(verts, faces, f_mats, x0, dx0, fy0, fy1, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, dx1, x1, fy0, fy1, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, dx0, dx1, fy0, fy1, door_h, z_top, mat_idx=2)

            # Deep brushed stainless reveal jambs, threshold saddle & header portal surround
            _add_box(verts, faces, f_mats, dx0 - 0.02, dx0 + 0.08, fy0 - 0.04, fy1 + 0.04, z_base, door_h + 0.07, mat_idx=11)
            _add_box(verts, faces, f_mats, dx1 - 0.08, dx1 + 0.02, fy0 - 0.04, fy1 + 0.04, z_base, door_h + 0.07, mat_idx=11)
            _add_box(verts, faces, f_mats, dx0 - 0.02, dx1 + 0.02, fy0 - 0.04, fy1 + 0.04, door_h - 0.06, door_h + 0.07, mat_idx=11)
            # Dark recessed shadow-gap trim & brushed saddle plate
            _add_box(verts, faces, f_mats, dx0, dx1, fy0 - 0.02, fy1 + 0.02, z_base, z_base + 0.015, mat_idx=11)
            _add_box(verts, faces, f_mats, dx0 - 0.035, dx1 + 0.035, min(ind_y, ind_y + 0.045 * hall_dir), max(ind_y, ind_y + 0.045 * hall_dir), door_h + 0.07, door_h + 0.095, mat_idx=13)

            # Architectural PORT hall indicator console above portal + right-jamb call lantern bezel
            bezel_y0, bezel_y1 = min(ind_y, ind_y + 0.035 * hall_dir), max(ind_y, ind_y + 0.035 * hall_dir)
            _add_box(verts, faces, f_mats, door_cx - 0.30, door_cx + 0.30, bezel_y0, bezel_y1, door_h + 0.095, door_h + 0.24, mat_idx=13)
            lit_y0, lit_y1 = min(ind_y, ind_y + 0.045 * hall_dir), max(ind_y, ind_y + 0.045 * hall_dir)
            _add_box(verts, faces, f_mats, door_cx - 0.25, door_cx + 0.25, lit_y0, lit_y1, door_h + 0.12, door_h + 0.21, mat_idx=5)

            # Vertical hall call/destination touch pillar on pier adjacent to portal
            if x1 - dx1 >= 0.14:
                _add_box(verts, faces, f_mats, dx1 + 0.03, dx1 + 0.12, bezel_y0, bezel_y1, z_base + 1.02, z_base + 1.38, mat_idx=11)
                _add_box(verts, faces, f_mats, dx1 + 0.055, dx1 + 0.095, lit_y0, lit_y1, z_base + 1.07, z_base + 1.33, mat_idx=5)

            # Sky-Lobby vertical brushed-stainless pilaster fin + backlit frieze band
            if is_skylobby:
                _add_box(verts, faces, f_mats, x0, x0 + 0.07, min(ind_y, ind_y + 0.05 * hall_dir), max(ind_y, ind_y + 0.05 * hall_dir), z_base, z_top - 0.18, mat_idx=11)
                _add_box(verts, faces, f_mats, x0 + 0.07, x1, lit_y0, lit_y1, z_top - 0.25, z_top - 0.19, mat_idx=5)

            # Glazed vision doors on Express/Tourist/High-Rise & Sky-Lobby portals with stainless center mullion
            ym = 0.5 * (fy0 + fy1)
            if sh["glass_front"] or is_skylobby:
                _add_box(verts, faces, f_mats, dx0 + 0.08, door_cx - 0.015, ym - 0.015, ym + 0.015, z_base + 0.02, door_h - 0.07, mat_idx=4)
                _add_box(verts, faces, f_mats, door_cx + 0.015, dx1 - 0.08, ym - 0.015, ym + 0.015, z_base + 0.02, door_h - 0.07, mat_idx=4)
                # Center stainless door parting stile & horizontal sight-rail
                _add_box(verts, faces, f_mats, door_cx - 0.015, door_cx + 0.015, ym - 0.022, ym + 0.022, z_base + 0.02, door_h - 0.07, mat_idx=11)
                _add_box(verts, faces, f_mats, dx0 + 0.08, dx1 - 0.08, ym - 0.020, ym + 0.020, z_base + 1.10, z_base + 1.15, mat_idx=11)
            else:
                # Bi-parting brushed stainless leaves with dark central reveal seam
                _add_box(verts, faces, f_mats, dx0 + 0.08, door_cx - 0.015, ym - 0.02, ym + 0.02, z_base + 0.02, door_h - 0.07, mat_idx=11)
                _add_box(verts, faces, f_mats, door_cx + 0.015, dx1 - 0.08, ym - 0.02, ym + 0.02, z_base + 0.02, door_h - 0.07, mat_idx=11)
                _add_box(verts, faces, f_mats, door_cx - 0.015, door_cx + 0.015, ym - 0.012, ym + 0.012, z_base + 0.02, door_h - 0.07, mat_idx=13)

            # Back & side partition walls separating shaft from adjacent compartments
            by0 = y1 - 0.12 if is_pos_y else y0
            by1 = y1 if is_pos_y else y0 + 0.12
            _add_box(verts, faces, f_mats, x0, x1, by0, by1, z_base, z_top, mat_idx=2)
        else:
            # Rear/side service shaft divider walls
            _add_box(verts, faces, f_mats, x0, x0 + 0.10, y0, y1, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, x1 - 0.10, x1, y0, y1, z_base, z_top, mat_idx=2)

    # --- 2. TWIN STAIRWELL WALLS & PRESSURIZED FIRE AIRLOCKS (ТАМБУР-ШЛЮЗЫ) ---
    for sw in get_core_stairwells(fl):
        sx0, sx1, sy0, sy1 = sw["x0"], sw["x1"], sw["y0"], sw["y1"]
        sgn = sw["sign"]
        wt = 0.18

        # Perimeter concrete/block enclosure around stairwell (glaze door facing cross-corridor)
        # Long outer wall (away from hall)
        if sgn > 0:
            _add_box(verts, faces, f_mats, sx0, sx1, sy1 - wt, sy1, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx0, sx1, sy0, sy0 + wt, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx1 - wt, sx1, sy0, sy1, z_base, z_top, mat_idx=2)
            # Cross-corridor wall (x0 side) with fire door + panoramic fire-rated stairwell glass strip
            d_y0, d_y1 = sy0 + 0.30, sy0 + 1.40
            _add_box(verts, faces, f_mats, sx0, sx0 + wt, sy0, d_y0, z_base, z_top, mat_idx=2)
            # Lower knee wall + lintel around glass stairwell vision wall (reveals glowing blue LED steps!)
            _add_box(verts, faces, f_mats, sx0, sx0 + wt, d_y1, sy1, z_base, z_base + 0.85, mat_idx=2)
            _add_box(verts, faces, f_mats, sx0, sx0 + wt, d_y1, sy1, z_base + 2.45, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx0 + 0.06, sx0 + 0.12, d_y1, sy1 - 0.10, z_base + 0.85, z_base + 2.45, mat_idx=4)
            _add_box(verts, faces, f_mats, sx0, sx0 + wt, d_y0, d_y1, z_base + 2.35, z_top, mat_idx=2)
            # Fire-rated glazed door frame & vision door leaf
            _add_box(verts, faces, f_mats, sx0 - 0.02, sx0 + wt + 0.02, d_y0, d_y0 + 0.08, z_base, z_base + 2.35, mat_idx=7)
            _add_box(verts, faces, f_mats, sx0 - 0.02, sx0 + wt + 0.02, d_y1 - 0.08, d_y1, z_base, z_base + 2.35, mat_idx=7)
            _add_box(verts, faces, f_mats, sx0 + 0.06, sx0 + 0.12, d_y0 + 0.08, d_y1 - 0.08, z_base, z_base + 2.30, mat_idx=4)
        else:
            _add_box(verts, faces, f_mats, sx0, sx1, sy0, sy0 + wt, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx0, sx1, sy1 - wt, sy1, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx0, sx0 + wt, sy0, sy1, z_base, z_top, mat_idx=2)
            # Cross-corridor wall (x1 side) with fire door + panoramic fire-rated stairwell glass strip
            d_y0, d_y1 = sy1 - 1.40, sy1 - 0.30
            _add_box(verts, faces, f_mats, sx1 - wt, sx1, sy0, d_y0, z_base, z_base + 0.85, mat_idx=2)
            _add_box(verts, faces, f_mats, sx1 - wt, sx1, sy0, d_y0, z_base + 2.45, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx1 - 0.12, sx1 - 0.06, sy0 + 0.10, d_y0, z_base + 0.85, z_base + 2.45, mat_idx=4)
            _add_box(verts, faces, f_mats, sx1 - wt, sx1, d_y1, sy1, z_base, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx1 - wt, sx1, d_y0, d_y1, z_base + 2.35, z_top, mat_idx=2)
            _add_box(verts, faces, f_mats, sx1 - wt - 0.02, sx1 + 0.02, d_y0, d_y0 + 0.08, z_base, z_base + 2.35, mat_idx=7)
            _add_box(verts, faces, f_mats, sx1 - wt - 0.02, sx1 + 0.02, d_y1 - 0.08, d_y1, z_base, z_base + 2.35, mat_idx=7)
            _add_box(verts, faces, f_mats, sx1 - 0.12, sx1 - 0.06, d_y0 + 0.08, d_y1 - 0.08, z_base, z_base + 2.30, mat_idx=4)

        # Pressurized Airlock Vestibule Header Beam (Tampon-Shlyuz)
        if sw.get("has_airlock"):
            ax = (sx0 - 0.35) if sgn > 0 else (sx1 + 0.35)
            ay_c = (sy0 + 0.85) if sgn > 0 else (sy1 - 0.85)
            _add_box(verts, faces, f_mats, min(sx0, ax), max(sx0, ax) if sgn > 0 else max(sx1, ax), ay_c - 0.65, ay_c + 0.65, z_base + 2.45, z_top, mat_idx=2)

    # --- 3. EXTERIOR CORE PERIMETER 6-EXIT PORTALS, AIRLOCK VESTIBULES, PORT KIOSKS & WATERMIST SKIDS ---
    _add_core_airlocks_and_exits(verts, faces, f_mats, fl, r_in, r_out, z_base, z_top)
    _add_schindler_port_kiosks(verts, faces, f_mats, fl, z_base)
    _add_core_watermist_pumps(verts, faces, f_mats, fl, r_in, z_base, z_top)

    # --- 4. SUSPENDED LIFT-LOBBY ACOUSTIC CEILINGS & 3200K RECESSED LIGHT COVES ---
    z_ceil_b, z_ceil_t = z_top - 0.16, z_top - 0.08
    z_trim_b, z_trim_t = z_top - 0.18, z_top - 0.08
    z_l0, z_l1 = z_top - 0.10, z_top - 0.02
    # Keep bounding box strictly inside core radius even at corners
    hall_max = math.sqrt(max(12.0, (r_in - 0.15) ** 2 - 2.20 ** 2))
    hall_len = min(max(3.6, r_in - 0.45), hall_max)

    # Modular coffered ceiling bays along -X and +X lift hall wings (preserving central +/-1.45m crane path)
    def _add_hall_ceiling_wing(x_start: float, x_end: float):
        span = x_end - x_start
        n_bays = max(2, int(round(span / 1.80)))
        dx_bay = span / n_bays
        gap = 0.035
        for bi in range(n_bays):
            bx0 = x_start + bi * dx_bay + gap
            bx1 = x_start + (bi + 1) * dx_bay - gap
            if bx1 - bx0 > 0.15:
                _add_box(verts, faces, f_mats, bx0, bx1, -1.78, +1.78, z_ceil_b, z_ceil_t, mat_idx=12)
            if bi > 0:
                sx_j = x_start + bi * dx_bay
                _add_box(verts, faces, f_mats, sx_j - gap, sx_j + gap, -1.78, +1.78, z_ceil_b + 0.02, z_ceil_t + 0.02, mat_idx=13)
        # Brushed stainless edge fascia strips bordering longitudinal light cove troughs
        _add_box(verts, faces, f_mats, x_start, x_end, -1.84, -1.78, z_trim_b, z_trim_t, mat_idx=11)
        _add_box(verts, faces, f_mats, x_start, x_end, +1.78, +1.84, z_trim_b, z_trim_t, mat_idx=11)

    if hall_len > 1.85:
        _add_hall_ceiling_wing(-hall_len, -1.45)
        _add_hall_ceiling_wing(+1.45, +hall_len)

    # Twin recessed 3200K warm linear coves running along lift hall perimeter troughs
    _add_box(verts, faces, f_mats, -hall_len, hall_len, -2.06, -1.86, z_l0, z_l1, mat_idx=5)
    _add_box(verts, faces, f_mats, -hall_len, hall_len, +1.86, +2.06, z_l0, z_l1, mat_idx=5)
    # Recessed centerline luminaire slots inside the acoustic ceiling coffers
    _add_box(verts, faces, f_mats, -hall_len, -1.55, -0.20, +0.20, z_ceil_b - 0.015, z_ceil_b + 0.02, mat_idx=5)
    _add_box(verts, faces, f_mats, +1.55, hall_len, -0.20, +0.20, z_ceil_b - 0.015, z_ceil_b + 0.02, mat_idx=5)

    # Transverse cross-corridor suspended ceiling coffers & twin light coves (Portal 13 <-> Portal 5)
    cross_max = math.sqrt(max(12.0, (r_in - 0.15) ** 2 - 1.50 ** 2))
    cross_len = min(max(3.6, r_in - 0.45), cross_max)
    for sy_s, sy_e in ((-cross_len, -2.20), (2.20, cross_len)):
        if sy_e - sy_s > 0.60:
            n_cb = max(2, int(round((sy_e - sy_s) / 1.80)))
            dy_c = (sy_e - sy_s) / n_cb
            for bi in range(n_cb):
                by0 = sy_s + bi * dy_c + 0.03
                by1 = sy_s + (bi + 1) * dy_c - 0.03
                _add_box(verts, faces, f_mats, -1.06, +1.06, by0, by1, z_ceil_b, z_ceil_t, mat_idx=12)
                if bi > 0:
                    sy_j = sy_s + bi * dy_c
                    _add_box(verts, faces, f_mats, -1.06, +1.06, sy_j - 0.03, sy_j + 0.03, z_ceil_b + 0.02, z_ceil_t + 0.02, mat_idx=13)
            _add_box(verts, faces, f_mats, -1.12, -1.06, sy_s, sy_e, z_trim_b, z_trim_t, mat_idx=11)
            _add_box(verts, faces, f_mats, +1.06, +1.12, sy_s, sy_e, z_trim_b, z_trim_t, mat_idx=11)
            _add_box(verts, faces, f_mats, -1.34, -1.14, sy_s, sy_e, z_l0, z_l1, mat_idx=5)
            _add_box(verts, faces, f_mats, +1.14, +1.34, sy_s, sy_e, z_l0, z_l1, mat_idx=5)

    return _create_multi_mat_mesh(name, verts, faces, f_mats, mat_list, smooth=False)


def _add_single_floor_stair_flight(verts, faces, mats, sw: dict, z_start: float, floor_h: float):
    """
    Constructs one complete 2-flight switchback reinforced concrete stair with half-landing,
    perforated white guardrails, tubular handrail, and signature ice-blue LED stringer strip
    for the given stairwell box `sw` over vertical rise `floor_h`.
    """
    x0, x1, y0, y1 = sw["x0"] + 0.20, sw["x1"] - 0.20, sw["y0"] + 0.20, sw["y1"] - 0.20
    yc = 0.5 * (y0 + y1)
    well_half = 0.10

    # Two symmetric lanes in Y: Lane A (lower Y, goes +X), Lane B (upper Y, returns -X)
    ya0, ya1 = y0, yc - well_half
    yb0, yb1 = yc + well_half, y1

    # Landing on far +X end; entry landing on -X end
    land_w = 0.90
    if sw["sign"] > 0:
        # Door is at x0 side -> entry at x0, half-landing at x1 side
        rx0, rx1 = x0 + 0.55, x1 - land_w
        lx0, lx1 = x1 - land_w, x1
        go_dir = 1.0
    else:
        # Door is at x1 side -> entry at x1, half-landing at x0 side
        rx0, rx1 = x0 + land_w, x1 - 0.55
        lx0, lx1 = x0, x0 + land_w
        go_dir = -1.0

    n_steps = max(6, min(10, int(round(floor_h / 0.42))))
    dz_half = floor_h * 0.5
    step_dz = dz_half / n_steps
    run_len = rx1 - rx0
    step_dx = run_len / n_steps

    # Half-landing deck at z_mid
    z_mid = z_start + dz_half
    _add_box(verts, faces, mats, lx0, lx1, y0, y1, z_mid - 0.16, z_mid, mat_idx=8)
    # Entry sill step at z_start
    if sw["sign"] > 0:
        _add_box(verts, faces, mats, x0, rx0, ya0, yb1, z_start - 0.08, z_start + 0.02, mat_idx=8)
    else:
        _add_box(verts, faces, mats, rx1, x1, ya0, yb1, z_start - 0.08, z_start + 0.02, mat_idx=8)

    # Flight 1 (z_start -> z_mid along Lane A) with anti-slip nosing strips
    for k in range(n_steps):
        if go_dir > 0:
            sx0 = rx0 + k * step_dx
            sx1 = sx0 + step_dx
            nx0, nx1 = sx0, min(sx1, sx0 + 0.045)
        else:
            sx1 = rx1 - k * step_dx
            sx0 = sx1 - step_dx
            nx0, nx1 = max(sx0, sx1 - 0.045), sx1
        sz0 = z_start + k * step_dz - 0.14
        sz1 = z_start + (k + 1) * step_dz
        _add_box(verts, faces, mats, sx0, sx1, ya0, ya1, max(z_start - 0.14, sz0), sz1, mat_idx=8)
        _add_box(verts, faces, mats, nx0, nx1, ya0 + 0.04, ya1 - 0.04, sz1 - 0.012, sz1 + 0.008, mat_idx=13)

    # Flight 2 (z_mid -> z_start + floor_h along Lane B, returning) with anti-slip nosing strips
    for k in range(n_steps):
        if go_dir > 0:
            sx1 = rx1 - k * step_dx
            sx0 = sx1 - step_dx
            nx0, nx1 = max(sx0, sx1 - 0.045), sx1
        else:
            sx0 = rx0 + k * step_dx
            sx1 = sx0 + step_dx
            nx0, nx1 = sx0, min(sx1, sx0 + 0.045)
        sz0 = z_mid + k * step_dz - 0.14
        sz1 = z_mid + (k + 1) * step_dz
        _add_box(verts, faces, mats, sx0, sx1, yb0, yb1, max(z_mid - 0.14, sz0), sz1, mat_idx=8)
        _add_box(verts, faces, mats, nx0, nx1, yb0 + 0.04, yb1 - 0.04, sz1 - 0.012, sz1 + 0.008, mat_idx=13)

    # White perforated-steel parapet balustrades, cap rails, offset stainless handrails & continuous zigzag ice-blue LED stringers
    p_a_s = (rx0, ya1) if go_dir > 0 else (rx1, ya1)
    p_a_e = (rx1, ya1) if go_dir > 0 else (rx0, ya1)
    p_b_s = (rx1, yb0) if go_dir > 0 else (rx0, yb0)
    p_b_e = (rx0, yb0) if go_dir > 0 else (rx1, yb0)

    rail_h = 0.98
    for lane_p0, lane_p1, z_b0, y_inner, y_grab_off in (
        (p_a_s, p_a_e, z_start, ya1 - 0.03, -0.055),
        (p_b_s, p_b_e, z_mid, yb0 + 0.03, +0.055),
    ):
        segs = 6
        for s in range(segs):
            t0 = s / segs
            t1 = (s + 1) / segs
            q0 = (lane_p0[0] + t0 * (lane_p1[0] - lane_p0[0]), y_inner)
            q1 = (lane_p0[0] + t1 * (lane_p1[0] - lane_p0[0]), y_inner)
            z0_s = z_b0 + t0 * dz_half
            z1_s = z_b0 + t1 * dz_half
            zm_s = 0.5 * (z0_s + z1_s)
            # Signature continuous zigzag ice-blue LED linear strip recessed under parapet stringer (`habr_430452_core_stairwell_flight_1350mm.jpeg`)
            _add_oriented_box(verts, faces, mats, q0, q1, 0.065, zm_s - 0.05, zm_s + 0.04, mat_idx=10)
            # White perforated architectural steel parapet balustrade panel
            _add_oriented_box(verts, faces, mats, q0, q1, 0.05, zm_s + 0.04, zm_s + rail_h - 0.065, mat_idx=9)
            # Brushed steel cap plate & offset tubular stainless grabrail
            _add_oriented_box(verts, faces, mats, q0, q1, 0.075, zm_s + rail_h - 0.065, zm_s + rail_h, mat_idx=11)
            g0 = (q0[0], y_inner + y_grab_off)
            g1 = (q1[0], y_inner + y_grab_off)
            _add_oriented_box(verts, faces, mats, g0, g1, 0.038, zm_s + 0.84, zm_s + 0.89, mat_idx=3)

    # Half-landing & entry threshold continuous baseboard ice-blue LED strip, perforated parapet wrap, bulkhead light & exit plaque
    lx_edge = lx0 + 0.04 if go_dir > 0 else lx1 - 0.04
    _add_box(verts, faces, mats, lx_edge - 0.03, lx_edge + 0.03, yc - well_half, yc + well_half, z_mid, z_mid + rail_h, mat_idx=9)
    _add_box(verts, faces, mats, lx_edge - 0.04, lx_edge + 0.04, yc - well_half, yc + well_half, z_mid + rail_h - 0.06, z_mid + rail_h, mat_idx=11)
    # Landing baseboard LED wraps (`habr_430452_core_stairwell_landing.jpeg`)
    lx_wall = lx1 - 0.04 if go_dir > 0 else lx0 + 0.04
    _add_box(verts, faces, mats, lx_wall - 0.03, lx_wall + 0.03, y0, y1, z_mid, z_mid + 0.08, mat_idx=10)
    # Half-landing ceiling corner cove luminaire & green floor plaque
    _add_box(verts, faces, mats, lx_wall - 0.08, lx_wall, y0 + 0.25, y1 - 0.25, z_mid + 1.85, z_mid + 1.98, mat_idx=5)
    ex_x = x0 + 0.04 if sw["sign"] > 0 else x1 - 0.04
    _add_box(verts, faces, mats, ex_x - 0.03, ex_x + 0.03, yc - well_half - 0.45, yc - well_half - 0.10, z_start + 0.02, z_start + 0.14, mat_idx=10)
    _add_box(verts, faces, mats, ex_x - 0.03, ex_x + 0.03, ya0 + 0.25, ya0 + 0.65, z_start + 2.18, z_start + 2.34, mat_idx=19)


def _build_stairwell_mesh(name: str, fl: int, floor_h: float, mat_list: list) -> bpy.types.Mesh:
    """Builds twin symmetric switchback stairwell mesh in local Z [0, floor_h]."""
    verts, faces, f_mats = [], [], []
    stairwells = get_core_stairwells(fl)
    if fl == 0 and floor_h > 6.0:
        # 4 stacked sub-flights descending cleanly through the 17.65m basement
        n_sub = 4
        sub_h = floor_h / n_sub
        for k in range(n_sub):
            for sw in stairwells:
                _add_single_floor_stair_flight(verts, faces, f_mats, sw, k * sub_h, sub_h)
    else:
        for sw in stairwells:
            _add_single_floor_stair_flight(verts, faces, f_mats, sw, 0.0, floor_h)
    return _create_multi_mat_mesh(name, verts, faces, f_mats, mat_list, smooth=False)


def _build_elevator_shaft_mesh(name: str, fl: int, floor_h: float, mat_list: list) -> bpy.types.Mesh:
    """
    Builds per-floor elevator shaft steel framing for every active lift on floor `fl`:
    - 4 corner structural vertical steel posts
    - Horizontal divider steel collar beams at floor top & mid-level
    - Left & right vertical T-guide rails
    - Vertical steel traction hoist wire ropes (offset near rear wall so cabins run cleanly in front)
    """
    verts, faces, f_mats = [], [], []
    z_top = floor_h
    z_mid = floor_h * 0.5

    for sh in CORE_SHAFTS:
        if not (sh["fl_min"] <= fl <= sh["fl_max"]):
            continue
        x0, x1, y0, y1 = sh["x0"], sh["x1"], sh["y0"], sh["y1"]
        cx, cy = sh["cx"], sh["cy"]

        # 4 vertical corner steel cage posts (0.09m x 0.09m)
        p_sz = 0.045
        for px in (x0 + p_sz, x1 - p_sz):
            for py in (y0 + p_sz, y1 - p_sz):
                _add_box(verts, faces, f_mats, px - p_sz, px + p_sz, py - p_sz, py + p_sz, 0.0, z_top, mat_idx=6)

        # Horizontal steel divider beams at slab level (and mid-floor tie on deep shafts)
        for z_ring in ([z_top - 0.24] if floor_h < 6.0 else [4.2 * k for k in range(1, 5)]):
            zb0, zb1 = max(0.0, z_ring), min(z_top, z_ring + 0.16)
            _add_box(verts, faces, f_mats, x0, x1, y0, y0 + 0.10, zb0, zb1, mat_idx=6)
            _add_box(verts, faces, f_mats, x0, x1, y1 - 0.10, y1, zb0, zb1, mat_idx=6)
            _add_box(verts, faces, f_mats, x0, x0 + 0.10, y0, y1, zb0, zb1, mat_idx=6)
            _add_box(verts, faces, f_mats, x1 - 0.10, x1, y0, y1, zb0, zb1, mat_idx=6)

        # Vertical T-section steel guide rails on left & right walls
        _add_box(verts, faces, f_mats, x0 + 0.02, x0 + 0.10, cy - 0.05, cy + 0.05, 0.0, z_top, mat_idx=3)
        _add_box(verts, faces, f_mats, x1 - 0.10, x1 - 0.02, cy - 0.05, cy + 0.05, 0.0, z_top, mat_idx=3)

        # Vertical steel hoist cables near rear counterweight zone
        rear_y = (y1 - 0.22) if cy > 0 else (y0 + 0.22)
        for rx_off in (-0.24, -0.08, +0.08, +0.24):
            _add_box(verts, faces, f_mats, cx + rx_off - 0.014, cx + rx_off + 0.014, rear_y - 0.014, rear_y + 0.014, 0.0, z_top, mat_idx=3)

        # Mid-height side bracing strut on standard 4.2m floors
        if floor_h < 6.0:
            _add_box(verts, faces, f_mats, x0, x0 + 0.07, y0 + 0.08, y1 - 0.08, z_mid - 0.05, z_mid + 0.05, mat_idx=6)
            _add_box(verts, faces, f_mats, x1 - 0.07, x1, y0 + 0.08, y1 - 0.08, z_mid - 0.05, z_mid + 0.05, mat_idx=6)

    return _create_multi_mat_mesh(name, verts, faces, f_mats, mat_list, smooth=False)


# ==============================================================================
# 5. ANIMATED 3D ELEVATOR CAB TEMPLATES (LOCAL Z=0 BASE AT CENTER (0,0))
# ==============================================================================

def _build_elevator_cab_mesh(name: str, cab_kind: str, cab_w: float, cab_d: float, mat_list: list) -> bpy.types.Mesh:
    """
    Builds a detailed multi-material elevator cab mesh centered horizontally at (0, 0)
    with car floor at local z = 0.0 (matching lakhta_animation.py location.z keyframes).
    Supports: 'double_deck', 'panoramic', 'standard', 'service'.
    """
    verts, faces, f_mats = [], [], []
    hw = cab_w * 0.5 - 0.16   # ~0.54m half-width inside 1.40m shaft
    hd = cab_d * 0.5 - 0.34   # ~0.66m half-depth (clears rear cables)

    def _add_single_deck_box(z_b: float, h_cab: float, panoramic: bool):
        # Structural steel base platform + honed terrazzo floor inlay + brushed baseboard kickplate
        _add_box(verts, faces, f_mats, -hw, hw, -hd, hd, z_b, z_b + 0.16, mat_idx=6)
        _add_box(verts, faces, f_mats, -hw + 0.06, hw - 0.06, -hd + 0.04, hd - 0.06, z_b + 0.16, z_b + 0.185, mat_idx=1)
        _add_box(verts, faces, f_mats, -hw + 0.055, -hw + 0.075, -hd + 0.04, hd - 0.06, z_b + 0.18, z_b + 0.30, mat_idx=11)
        _add_box(verts, faces, f_mats, hw - 0.075, hw - 0.055, -hd + 0.04, hd - 0.06, z_b + 0.18, z_b + 0.30, mat_idx=11)
        _add_box(verts, faces, f_mats, -hw + 0.06, hw - 0.06, hd - 0.085, hd - 0.06, z_b + 0.18, z_b + 0.30, mat_idx=11)

        # Side & rear brushed stainless enclosure walls (or glazed sides on panoramic)
        side_mat = 4 if panoramic else 11
        _add_box(verts, faces, f_mats, -hw, -hw + 0.06, -hd, hd, z_b + 0.16, z_b + h_cab - 0.14, mat_idx=side_mat)
        _add_box(verts, faces, f_mats, hw - 0.06, hw, -hd, hd, z_b + 0.16, z_b + h_cab - 0.14, mat_idx=side_mat)
        _add_box(verts, faces, f_mats, -hw + 0.06, hw - 0.06, hd - 0.06, hd, z_b + 0.16, z_b + h_cab - 0.14, mat_idx=11)

        # Front glazed elevator doors + slim center stainless stile & top transom framing
        _add_box(verts, faces, f_mats, -hw + 0.08, -0.015, -hd, -hd + 0.04, z_b + 0.18, z_b + h_cab - 0.16, mat_idx=4)
        _add_box(verts, faces, f_mats, 0.015, hw - 0.08, -hd, -hd + 0.04, z_b + 0.18, z_b + h_cab - 0.16, mat_idx=4)
        _add_box(verts, faces, f_mats, -0.015, 0.015, -hd - 0.005, -hd + 0.045, z_b + 0.18, z_b + h_cab - 0.14, mat_idx=11)
        _add_box(verts, faces, f_mats, -hw + 0.06, hw - 0.06, -hd, -hd + 0.05, z_b + h_cab - 0.24, z_b + h_cab - 0.14, mat_idx=11)

        # Interior tubular brushed-stainless handrails (поручни) + stand-off mounting brackets on walls
        rail_z0, rail_z1 = z_b + 0.89, z_b + 0.935
        _add_box(verts, faces, f_mats, -hw + 0.095, -hw + 0.13, -hd + 0.14, hd - 0.14, rail_z0, rail_z1, mat_idx=11)
        _add_box(verts, faces, f_mats, hw - 0.13, hw - 0.095, -hd + 0.14, hd - 0.14, rail_z0, rail_z1, mat_idx=11)
        _add_box(verts, faces, f_mats, -hw + 0.14, hw - 0.14, hd - 0.13, hd - 0.095, rail_z0, rail_z1, mat_idx=11)
        for by_br in (-hd + 0.22, 0.0, hd - 0.22):
            _add_box(verts, faces, f_mats, -hw + 0.06, -hw + 0.10, by_br - 0.02, by_br + 0.02, rail_z0 + 0.01, rail_z1 - 0.01, mat_idx=11)
            _add_box(verts, faces, f_mats, hw - 0.10, hw - 0.06, by_br - 0.02, by_br + 0.02, rail_z0 + 0.01, rail_z1 - 0.01, mat_idx=11)
        for bx_br in (-hw * 0.55, 0.0, hw * 0.55):
            _add_box(verts, faces, f_mats, bx_br - 0.02, bx_br + 0.02, hd - 0.10, hd - 0.06, rail_z0 + 0.01, rail_z1 - 0.01, mat_idx=11)

        # Suspended slatted luminous ceiling diffuser + architectural wall light panels (световые панели)
        _add_box(verts, faces, f_mats, -hw + 0.08, hw - 0.08, -hd + 0.08, hd - 0.08, z_b + h_cab - 0.25, z_b + h_cab - 0.15, mat_idx=CAB_LIGHT_MAT_IDX)
        for rib_y in (-hd * 0.48, 0.0, hd * 0.48):
            _add_box(verts, faces, f_mats, -hw + 0.07, hw - 0.07, rib_y - 0.022, rib_y + 0.022, z_b + h_cab - 0.29, z_b + h_cab - 0.23, mat_idx=11)

        # Backlit rear architectural wall panels framed by brushed stainless vertical reveal mullions
        _add_box(verts, faces, f_mats, -hw + 0.10, hw - 0.10, hd - 0.10, hd - 0.06, z_b + 0.34, z_b + h_cab - 0.30, mat_idx=CAB_LIGHT_MAT_IDX)
        for mx_off in (-hw * 0.36, +hw * 0.36):
            _add_box(verts, faces, f_mats, mx_off - 0.02, mx_off + 0.02, hd - 0.115, hd - 0.06, z_b + 0.32, z_b + h_cab - 0.28, mat_idx=11)

        # Side wall backlit recessed sconces + Car Operating Panel (COP) console near right front jamb
        if not panoramic:
            for side_x0, side_x1 in ((-hw + 0.06, -hw + 0.09), (hw - 0.09, hw - 0.06)):
                _add_box(verts, faces, f_mats, side_x0, side_x1, -hd * 0.35, hd * 0.45, z_b + 1.05, z_b + h_cab - 0.36, mat_idx=CAB_LIGHT_MAT_IDX)
        _add_box(verts, faces, f_mats, hw - 0.085, hw - 0.055, -hd + 0.14, -hd + 0.28, z_b + 0.96, z_b + 1.58, mat_idx=13)
        _add_box(verts, faces, f_mats, hw - 0.092, hw - 0.08, -hd + 0.18, -hd + 0.24, z_b + 1.04, z_b + 1.50, mat_idx=CAB_LIGHT_MAT_IDX)

        # Vertical interior corner accent light bars for crisp visibility from outside
        _add_box(verts, faces, f_mats, -hw + 0.07, -hw + 0.12, -hd + 0.07, -hd + 0.12, z_b + 0.25, z_b + h_cab - 0.26, mat_idx=CAB_LIGHT_MAT_IDX)
        _add_box(verts, faces, f_mats, hw - 0.12, hw - 0.07, -hd + 0.07, -hd + 0.12, z_b + 0.25, z_b + h_cab - 0.26, mat_idx=CAB_LIGHT_MAT_IDX)
        # Canopy roof & guide sling frame
        _add_box(verts, faces, f_mats, -hw - 0.04, hw + 0.04, -hd - 0.04, hd + 0.04, z_b + h_cab - 0.14, z_b + h_cab, mat_idx=6)

    if cab_kind == "double_deck":
        # Two stacked cabs on exact 4.20m floor pitch!
        _add_single_deck_box(0.0, 3.35, panoramic=False)
        # Structural steel safety truss spacer between lower deck roof (3.35) & upper deck floor (4.20)
        for px in (-hw, hw - 0.08):
            for py in (-hd, hd - 0.08):
                _add_box(verts, faces, f_mats, px, px + 0.08, py, py + 0.08, 3.35, FLOOR_HEIGHT, mat_idx=6)
        _add_single_deck_box(FLOOR_HEIGHT, 3.35, panoramic=False)
        total_h = FLOOR_HEIGHT + 3.35
    elif cab_kind == "panoramic":
        _add_single_deck_box(0.0, 3.60, panoramic=True)
        # Aerodynamic upper & lower shroud cones (brushed stainless)
        _add_box(verts, faces, f_mats, -hw * 0.7, hw * 0.7, -hd * 0.7, hd * 0.7, -0.45, 0.0, mat_idx=11)
        _add_box(verts, faces, f_mats, -hw * 0.7, hw * 0.7, -hd * 0.7, hd * 0.7, 3.60, 4.05, mat_idx=11)
        total_h = 3.60
    elif cab_kind == "service":
        _add_single_deck_box(0.0, 3.55, panoramic=False)
        # Heavy roof rescue hatch frame
        _add_box(verts, faces, f_mats, -0.35, 0.35, -0.35, 0.35, 3.55, 3.72, mat_idx=7)
        total_h = 3.55
    else:
        _add_single_deck_box(0.0, 3.35, panoramic=False)
        total_h = 3.35

    # External steel safety sling stiles on left & right walls engaging guide rails
    _add_box(verts, faces, f_mats, -hw - 0.06, -hw, -0.10, 0.10, 0.0, total_h, mat_idx=6)
    _add_box(verts, faces, f_mats, hw, hw + 0.06, -0.10, 0.10, 0.0, total_h, mat_idx=6)

    return _create_multi_mat_mesh(name, verts, faces, f_mats, mat_list, smooth=False)


def build_elevator_cars(parent_col, mat_list: list) -> list[dict]:
    """
    Creates 16 animated multi-deck, panoramic tourist, high-speed office, and
    firefighter/service elevator car objects linked across 4 shared template meshes.
    Each returned dict conforms to lakhta_animation.animate_interior_elements.
    """
    col = _get_or_create_collection("Lakhta_Interior_Elevators", parent_col)

    cab_meshes = {
        "double_deck": _build_elevator_cab_mesh("Mesh_Cab_DoubleDeck", "double_deck", 1.40, 2.00, mat_list),
        "panoramic": _build_elevator_cab_mesh("Mesh_Cab_Panoramic_Tourist", "panoramic", 1.40, 2.00, mat_list),
        "standard": _build_elevator_cab_mesh("Mesh_Cab_Standard_Office", "standard", 1.40, 2.00, mat_list),
        "service": _build_elevator_cab_mesh("Mesh_Cab_Service_Firefighter", "service", 1.40, 2.00, mat_list),
    }

    cos_r, sin_r = math.cos(PLAN_ROT_RAD), math.sin(PLAN_ROT_RAD)
    cars = []

    for sh in CORE_SHAFTS:
        kind = sh.get("car_kind")
        if not kind:
            continue

        # World coordinates of shaft center
        wx = sh["cx"] * cos_r - sh["cy"] * sin_r
        wy = sh["cx"] * sin_r + sh["cy"] * cos_r

        # Realistic zoning travel limits (leaving double-deck 7.55m height clear of shaft top!)
        zone = sh["zone"]
        if zone == "TOURIST_EXPRESS":
            # Car 01 runs full L3->L83; Car 11 runs staggered Sky-Lobby -> L83 so panoramic cab visibly sits at L32 at f=150
            z_min = (3.0 * FLOOR_HEIGHT) if sh["cy"] > 0 else 104.5
            z_max = 82.0 * FLOOR_HEIGHT        # L83 observation deck (top 348.0m < 352.8m L84 cap)
        elif zone == "FIREFIGHTER_EXPRESS":
            z_min = 1.0 * FLOOR_HEIGHT
            z_max = 84.5 * FLOOR_HEIGHT        # Below L86 cap (361.2m)
        elif zone == "EXPRESS_DOUBLE_DECK":
            # Staggered Sky-Lobby express shuttles calibrated so lower deck (cy>0) & upper deck (cy<0) sit at L32 (130.2m) at f=150!
            z_min = 122.1 if sh["cy"] > 0 else 118.7
            z_max = 51.0 * FLOOR_HEIGHT        # Upper deck reaches L52 (218.4 + 3.35 = 221.75m < L54 226.8m)
        elif zone == "HIGH_RISE_Z3":
            z_min = (31.0 * FLOOR_HEIGHT) if (kind == "double_deck" and sh["cy"] < 0) else (50.0 * FLOOR_HEIGHT if kind == "double_deck" else 31.0 * FLOOR_HEIGHT)
            z_max = 77.5 * FLOOR_HEIGHT        # Below L80 cap (336.0m)
        elif zone == "MID_RISE_Z2":
            z_min = 24.0 * FLOOR_HEIGHT
            z_max = 51.5 * FLOOR_HEIGHT
        else:
            z_min = 1.0 * FLOOR_HEIGHT
            z_max = 32.0 * FLOOR_HEIGHT

        # Flip Y-rotation by 180 deg when shaft sits on -Y side so glass doors always face central hall!
        cab_rot = PLAN_ROT_RAD if sh["cy"] > 0 else (PLAN_ROT_RAD + math.pi)
        obj_name = f"Lakhta_Elevator_Car_{sh['id']+1:02d}_{zone}"
        car_obj = _link_mesh_object(obj_name, cab_meshes[kind], location=(wx, wy, z_min), rotation_z=cab_rot, collection=col)
        car_obj["zone"] = zone
        car_obj["shaft_id"] = sh["id"]

        cars.append({
            "obj": car_obj,
            "zone": zone,
            "shaft_idx": sh["id"],
            "z_min": z_min,
            "z_max": z_max,
            "is_double_deck": (kind == "double_deck"),
            "is_panoramic": (kind == "panoramic"),
        })

    return cars


# ==============================================================================
# 6. RADIAL STRUCTURAL STEEL FLOOR BEAMS & CEILING LIGHTING (L1..L86)
# ==============================================================================

def build_floor_beams(parent_col, mats: dict) -> list[bpy.types.Object]:
    """
    Constructs 86 per-floor batched structural steel floor framing objects (matching `slabs` 1..86):
    - Radial 750mm perforated cellular steel I-beams (with open web apertures) from core collar
      to every perimeter column (15 beams L1-56, 10 L57-83, 5 L84-86)
    - Curved core shear-collar ledger ring, chordal perimeter edge girders & curtain-wall bracket shoes
    - Intumescent fireproofed beams & signal-red HI-FOG watermist ceiling mains on outrigger/L80 levels
    - Recessed warm 3200K linear ceiling luminaire strips glowing smoothly through glass facade
    Positioned strictly at z in [z_slab_bot - 0.78, z_slab_bot] underneath concrete slabs!
    """
    col = _get_or_create_collection("Lakhta_Interior_Beams", parent_col)
    beam_mats = [
        mats["steel_beam"],          # 0: standard steel I-beams & collar
        mats["interior_lighting"],   # 1: 3200K linear architectural ceiling coves
        mats["fireproof_steel"],     # 2: mineral intumescent fireproofing on outrigger/diaphragm ceilings
        mats["watermist_pipe_red"],  # 3: HI-FOG >80 atm ceiling ring mains & sprinkler headers
        mats["brushed_stainless"],   # 4: perimeter curtain-wall bracket upper shoes
    ]
    beam_objs = []
    tech_outrigger_set = {17, 18, 33, 34, 49, 50, 65, 66, 80}

    for fl in range(1, NUM_FLOORS + 1):
        z_top = fl * FLOOR_HEIGHT
        z_slab_bot = z_top - SLAB_THICKNESS
        z_main_bot = z_slab_bot - 0.75   # 750mm deep main radial cellular beam (within -0.80m test limit)
        z_sec_bot = z_slab_bot - 0.42    # 420mm secondary purlin beam
        is_tech = fl in tech_outrigger_set
        steel_slot = 2 if is_tech else 0

        r_core = lg.get_core_radius(z_top)
        col_positions = lg.get_column_positions(fl)

        verts, faces, f_mats = [], [], []

        # 0. Curved core shear-collar steel ledger ring hugging outer core wall (`r_core + 0.04..0.38`)
        r_collar = r_core + 0.22
        for k16 in range(16):
            a0 = k16 * (2.0 * math.pi / 16.0) + PLAN_ROT_RAD
            a1 = (k16 + 1) * (2.0 * math.pi / 16.0) + PLAN_ROT_RAD
            c0 = (r_collar * math.cos(a0), r_collar * math.sin(a0))
            c1 = (r_collar * math.cos(a1), r_collar * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, c0, c1, 0.34, z_slab_bot - 0.48, z_slab_bot - 0.02, mat_idx=steel_slot)
            if is_tech:
                # Signal-red HI-FOG overhead ring distribution main around core annulus
                r_wm = r_core + 0.95
                w0 = (r_wm * math.cos(a0), r_wm * math.sin(a0))
                w1 = (r_wm * math.cos(a1), r_wm * math.sin(a1))
                _add_oriented_box(verts, faces, f_mats, w0, w1, 0.14, z_slab_bot - 0.30, z_slab_bot - 0.16, mat_idx=3)

        # 1. Radial perforated cellular I-beams from core outer collar to each perimeter column
        ring_mid_pts = []
        col_ring_pts = []
        for cx, cy, _ in col_positions:
            r_col = math.hypot(cx, cy)
            if r_col <= r_core + 0.8:
                continue
            ux, uy = cx / r_col, cy / r_col
            ang = math.atan2(cy, cx)
            p_start = (ux * max(r_core - 0.02, 0.5), uy * max(r_core - 0.02, 0.5))
            p_end = (ux * (r_col - 0.42), uy * (r_col - 0.42))
            _add_cellular_i_beam(
                verts, faces, f_mats, p_start, p_end,
                z_bot=z_main_bot, z_top=z_slab_bot,
                flange_w=0.34 if is_tech else 0.32, flange_t=0.048, web_t=0.045,
                n_openings=5, mat_idx=steel_slot,
            )

            # Curtain-wall upper slab-edge bracket anchor shoe projecting toward twisted mullion line
            r_shoe_out = min(_petal_radius_at_angle(z_slab_bot, ang) - 0.24, r_col + 0.35)
            r_shoe_in = max(r_core + 0.4, r_shoe_out - 0.65)
            if r_shoe_out > r_shoe_in + 0.20:
                _add_oriented_box(
                    verts, faces, f_mats,
                    (ux * r_shoe_in, uy * r_shoe_in),
                    (ux * r_shoe_out, uy * r_shoe_out),
                    0.22, z_slab_bot - 0.56, z_slab_bot - 0.04, mat_idx=4,
                )

            if is_tech and r_col > r_core + 2.2:
                # Radial signal-red watermist feeder branch along outrigger/mechanical ceiling
                _add_oriented_box(
                    verts, faces, f_mats,
                    (ux * (r_core + 0.95), uy * (r_core + 0.95)),
                    (ux * (r_col - 0.90), uy * (r_col - 0.90)),
                    0.10, z_slab_bot - 0.28, z_slab_bot - 0.18, mat_idx=3,
                )

            # Linear warm architectural ceiling light strip running parallel to beam soffit
            px, py = -uy * 0.45, ux * 0.45
            l_start = (ux * (r_core + 1.1) + px, uy * (r_core + 1.1) + py)
            l_end = (ux * max(r_core + 1.6, r_col - 1.6) + px, uy * max(r_core + 1.6, r_col - 1.6) + py)
            if math.hypot(l_end[0] - l_start[0], l_end[1] - l_start[1]) > 1.2:
                _add_oriented_box(
                    verts, faces, f_mats, l_start, l_end, 0.16,
                    z_slab_bot - 0.10, z_slab_bot - 0.02, mat_idx=1,
                )

            r_mid = 0.50 * (r_core + r_col)
            ring_mid_pts.append((ang, (ux * r_mid, uy * r_mid)))
            col_ring_pts.append((ang, p_end))

        # 2. Secondary wing chord purlins (at t=0.35, 0.70 radial chords) & mid-span halo ring
        ring_mid_pts.sort(key=lambda t: t[0])
        col_ring_pts.sort(key=lambda t: t[0])

        is_dbl_height_lo = fl in (31, 51)
        th_fl = lg.get_twist_angle(z_top)
        purlin_rays = sorted(
            [
                (
                    math.atan2(cy, cx),
                    (cx / math.hypot(cx, cy), cy / math.hypot(cx, cy)),
                    math.hypot(cx, cy) - 0.42,
                )
                for cx, cy, _ in col_positions
                if math.hypot(cx, cy) > r_core + 0.8
            ],
            key=lambda item: item[0],
        )
        n_pr = len(purlin_rays)
        for j in range(n_pr):
            ang_a, u_a, r_col_a = purlin_rays[j]
            ang_b, u_b, r_col_b = purlin_rays[(j + 1) % n_pr]
            # Skip intermediate viewing-wing purlins in double-height sky-lobby bays (L31, L51)
            if is_dbl_height_lo:
                ang_mid_p = 0.5 * (ang_a + ang_b)
                if any(abs(((ang_mid_p - (th_fl + kk * (2.0 * math.pi / 5.0)) + math.pi) % (2.0 * math.pi)) - math.pi) < 0.35 for kk in (0, 2)):
                    continue
            for frac in (0.35, 0.70):
                ra = r_core + frac * (r_col_a - r_core)
                rb = r_core + frac * (r_col_b - r_core)
                pa = (u_a[0] * ra, u_a[1] * ra)
                pb = (u_b[0] * rb, u_b[1] * rb)
                if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 15.0:
                    _add_i_beam(
                        verts, faces, f_mats, pa, pb,
                        z_bot=z_sec_bot, z_top=z_slab_bot,
                        flange_w=0.18, flange_t=0.030, web_t=0.028,
                        mat_idx=steel_slot, add_stiffeners=False,
                    )

        n_m = len(ring_mid_pts)
        for j in range(n_m):
            p0 = ring_mid_pts[j][1]
            p1 = ring_mid_pts[(j + 1) % n_m][1]
            # Warm mid-ring architectural cove light strip (illuminates outer glass floor bands!)
            _add_oriented_box(
                verts, faces, f_mats, p0, p1, 0.22,
                z_slab_bot - 0.07, z_slab_bot - 0.01, mat_idx=1,
            )

        n_c = len(col_ring_pts)
        for j in range(n_c):
            p0 = col_ring_pts[j][1]
            p1 = col_ring_pts[(j + 1) % n_c][1]
            # Perimeter chord girder connecting adjacent columns
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 15.0:
                _add_i_beam(
                    verts, faces, f_mats, p0, p1,
                    z_bot=z_sec_bot, z_top=z_slab_bot,
                    flange_w=0.22, flange_t=0.035, web_t=0.03,
                    mat_idx=steel_slot, add_stiffeners=False,
                )

        mesh = _create_multi_mat_mesh(f"Mesh_Floor_Beams_F{fl:02d}", verts, faces, f_mats, beam_mats, smooth=False)
        obj = _link_mesh_object(f"Lakhta_Floor_Beams_F{fl:02d}", mesh, collection=col)
        obj["floor_number"] = fl
        obj["elevation"] = z_top
        beam_objs.append(obj)

    return beam_objs


# ==============================================================================
# 6B. OUTRIGGER BELTS (L17-18/33-34/49-50/65-66), L80 DIAPHRAGM, SKY-LOBBIES & BUFFER LOGGIAS
# ==============================================================================

def _safe_petal_pt(z_val: float, ang: float, r_target: float, margin: float = 0.55) -> tuple[float, float, float]:
    """Clamps point at elevation z_val & azimuth ang strictly inside 5-petal glass skin."""
    r_env = _petal_radius_at_angle(z_val, ang)
    r_safe = min(r_target, max(0.5, r_env - margin))
    return (r_safe * math.cos(ang), r_safe * math.sin(ang), z_val)


def _build_outrigger_belt_obj(parent_col, fl_bot: int, f_on: int, mat_list: list, total_frames: int | None = None) -> bpy.types.Object:
    """
    Constructs one complete 2-story composite outrigger truss belt (L17-18, L33-34, L49-50, L65-66):
    - Embedded core steel shear collar drum & radial anchor gusset fins (`fireproof_steel`)
    - Flanking composite twin-X diagonal outrigger trusses to perimeter Maltese-cross column bays
    - Twin flanking fireproof steel truss stiffeners + gusset end-collars framing tip outrigger boxes
    - Mechanical zone signal-red HI-FOG watermist ring manifolds & risers (`watermist_pipe_red`)
    """
    verts, faces, f_mats = [], [], []
    z_bot = fl_bot * FLOOR_HEIGHT + 0.08
    z_mid = z_bot + FLOOR_HEIGHT
    z_top = (fl_bot + 2) * FLOOR_HEIGHT - 0.42
    r_core = lg.get_core_radius(z_mid)
    theta_m = lg.get_twist_angle(z_mid)

    # 1. Core shear-collar steel drum & bolted top/mid/bottom stiffener rings (clamped inside petal valleys)
    r_col_drum = r_core + 0.24
    rw_pipe = r_core + 1.15
    for k16 in range(16):
        a0 = k16 * (2.0 * math.pi / 16.0) + PLAN_ROT_RAD
        a1 = (k16 + 1) * (2.0 * math.pi / 16.0) + PLAN_ROT_RAD
        am = 0.5 * (a0 + a1)
        r_drum_0 = min(r_col_drum, _petal_radius_at_angle(z_top, a0) - 0.42, _petal_radius_at_angle(z_bot, a0) - 0.42)
        r_drum_1 = min(r_col_drum, _petal_radius_at_angle(z_top, a1) - 0.42, _petal_radius_at_angle(z_bot, a1) - 0.42)
        r_drum_m = min(r_col_drum, _petal_radius_at_angle(z_top, am) - 0.42, _petal_radius_at_angle(z_bot, am) - 0.42)
        if min(r_drum_0, r_drum_1, r_drum_m) > 3.5:
            r_d0 = min(r_drum_0, r_drum_m)
            r_d1 = min(r_drum_1, r_drum_m)
            p0 = (r_d0 * math.cos(a0), r_d0 * math.sin(a0))
            p1 = (r_d1 * math.cos(a1), r_d1 * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.32, z_bot, z_bot + 0.35, mat_idx=0)
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.32, z_mid - 0.20, z_mid + 0.20, mat_idx=0)
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.32, z_top - 0.35, z_top, mat_idx=0)
        # Mechanical ring main pipes (HI-FOG signal red + stainless pressurization header) hugged strictly inside curtain wall
        r_pw_0 = min(rw_pipe, _petal_radius_at_angle(z_mid + 1.26, a0) - 0.55, _petal_radius_at_angle(z_bot + 1.06, a0) - 0.55)
        r_pw_1 = min(rw_pipe, _petal_radius_at_angle(z_mid + 1.26, a1) - 0.55, _petal_radius_at_angle(z_bot + 1.06, a1) - 0.55)
        r_pw_m = min(rw_pipe, _petal_radius_at_angle(z_mid + 1.26, am) - 0.55, _petal_radius_at_angle(z_bot + 1.06, am) - 0.55)
        if min(r_pw_0, r_pw_1, r_pw_m) > 4.0:
            w0 = (min(r_pw_0, r_pw_m) * math.cos(a0), min(r_pw_0, r_pw_m) * math.sin(a0))
            w1 = (min(r_pw_1, r_pw_m) * math.cos(a1), min(r_pw_1, r_pw_m) * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, w0, w1, 0.14, z_bot + 0.90, z_bot + 1.06, mat_idx=2)
            _add_oriented_box(verts, faces, f_mats, w0, w1, 0.14, z_mid + 1.10, z_mid + 1.26, mat_idx=2)

    # 2. Radial composite twin-X outrigger trusses on EVERY flanking & tip bay
    col_positions = lg.get_column_positions(fl_bot + 1)
    def _clamp_belt_xy(pt_xy: tuple[float, float], clearance: float = 0.45) -> tuple[float, float]:
        rr = math.hypot(pt_xy[0], pt_xy[1])
        if rr < 1e-4:
            return pt_xy
        pa = math.atan2(pt_xy[1], pt_xy[0])
        r_env_min = min(_petal_radius_at_angle(zz, pa) for zz in (z_bot, z_mid, z_top)) - clearance
        if rr > r_env_min and r_env_min > 1.0:
            sc = r_env_min / rr
            return (pt_xy[0] * sc, pt_xy[1] * sc)
        return pt_xy

    for cx, cy, _ in col_positions:
        r_col = math.hypot(cx, cy)
        if r_col <= r_core + 1.8:
            continue
        ang = math.atan2(cy, cx)
        ux, uy = math.cos(ang), math.sin(ang)

        # Check angular proximity to Lakhta_Outrigger_* 5 tip solid boxes (`phi_k`)
        d_tip = min(abs(((ang - (theta_m + k * (2.0 * math.pi / 5.0)) + math.pi) % (2.0 * math.pi)) - math.pi) for k in range(5))
        is_tip_bay = d_tip < 0.08

        p_in = _safe_petal_pt(z_bot, ang, r_core + 0.32, margin=0.45)[:2]
        p_out = _safe_petal_pt(z_mid, ang, r_col - 0.42, margin=0.65)[:2]
        if math.hypot(p_out[0] - p_in[0], p_out[1] - p_in[1]) < 1.6:
            continue

        # Offset chords outside the 0.85m tip solid box (+/-0.56m) vs centered (0.0m) on open flanking bays
        offsets = (-0.56, +0.56) if is_tip_bay else (0.0,)
        nx, ny = -uy, ux
        for off in offsets:
            a_in = _clamp_belt_xy((p_in[0] + nx * off, p_in[1] + ny * off), clearance=0.45)
            a_out = _clamp_belt_xy((p_out[0] + nx * off, p_out[1] + ny * off), clearance=0.55)
            if math.hypot(a_out[0] - a_in[0], a_out[1] - a_in[1]) < 1.2:
                continue
            a_mid = (0.5 * (a_in[0] + a_out[0]), 0.5 * (a_in[1] + a_out[1]))
            rad_t = 0.14 if is_tip_bay else 0.22
            # Horizontal top/mid/bottom truss chords + heavy core & column gusset collars
            _add_oriented_box(verts, faces, f_mats, a_in, a_out, rad_t * 1.6, z_bot, z_bot + 0.30, mat_idx=0)
            _add_oriented_box(verts, faces, f_mats, a_in, a_out, rad_t * 1.5, z_mid - 0.16, z_mid + 0.16, mat_idx=0)
            _add_oriented_box(verts, faces, f_mats, a_in, a_out, rad_t * 1.6, z_top - 0.30, z_top, mat_idx=0)
            # Bolted dark steel gusset collars at core & column connections
            _add_oriented_box(verts, faces, f_mats, a_in, (a_in[0] + ux * 0.55, a_in[1] + uy * 0.55), rad_t * 2.1, z_bot + 0.05, z_top - 0.05, mat_idx=1)
            _add_oriented_box(verts, faces, f_mats, (a_out[0] - ux * 0.45, a_out[1] - uy * 0.45), a_out, rad_t * 2.1, z_bot + 0.05, z_top - 0.05, mat_idx=1)
            # Two-tier X-brace diagonals across lower and upper stories + quarter-span MEP portal web plates
            for zb, zt in ((z_bot + 0.25, z_mid - 0.10), (z_mid + 0.10, z_top - 0.25)):
                _add_tube_segment(verts, faces, f_mats, (a_in[0], a_in[1], zb), (a_mid[0], a_mid[1], zt), radius=rad_t, sides=6, mat_idx=0)
                _add_tube_segment(verts, faces, f_mats, (a_in[0], a_in[1], zt), (a_mid[0], a_mid[1], zb), radius=rad_t, sides=6, mat_idx=0)
                _add_tube_segment(verts, faces, f_mats, (a_mid[0], a_mid[1], zb), (a_out[0], a_out[1], zt), radius=rad_t, sides=6, mat_idx=0)
                _add_tube_segment(verts, faces, f_mats, (a_mid[0], a_mid[1], zt), (a_out[0], a_out[1], zb), radius=rad_t, sides=6, mat_idx=0)
            # Framed MEP service opening jamb posts at 0.35 & 0.65 span (`habr_399809_outrigger_two_story_truss_detail.png`)
            for u_mep in (0.35, 0.65):
                mx = a_in[0] + u_mep * (a_out[0] - a_in[0])
                my = a_in[1] + u_mep * (a_out[1] - a_in[1])
                _add_oriented_box(
                    verts, faces, f_mats,
                    (mx - ux * 0.18, my - uy * 0.18), (mx + ux * 0.18, my + uy * 0.18),
                    rad_t * 1.4, z_bot + 0.30, z_mid - 0.18, mat_idx=1,
                )
                _add_oriented_box(
                    verts, faces, f_mats,
                    (mx - ux * 0.18, my - uy * 0.18), (mx + ux * 0.18, my + uy * 0.18),
                    rad_t * 1.4, z_mid + 0.18, z_top - 0.30, mat_idx=1,
                )

    mesh = _create_multi_mat_mesh(f"Mesh_Lakhta_Outrigger_Belt_{fl_bot}", verts, faces, f_mats, mat_list, smooth=False)
    obj = _link_mesh_object(f"Lakhta_Interior_Outrigger_Belt_{fl_bot}", mesh, collection=parent_col)
    obj["outrigger_floor"] = fl_bot
    tf = _resolve_total_frames() if total_frames is None else total_frames
    _keyframe_visibility(obj, [(f_on, tf)], total_frames=tf)
    return obj


def _build_l80_diaphragm_obj(parent_col, f_on: int, mat_list: list, total_frames: int | None = None) -> bpy.types.Object:
    """
    Constructs the Level 80 (+331.8m..+336.0m) top structural distribution diaphragm belt
    tying the upper tapered core into all 10 L80 perimeter column heads (`habr_399809_outrigger_floor_levels_scheme.jpg`).
    """
    verts, faces, f_mats = [], [], []
    z_bot = 79 * FLOOR_HEIGHT + 0.08
    z_top = 80 * FLOOR_HEIGHT - 0.42
    r_core = lg.get_core_radius(80 * FLOOR_HEIGHT)

    # Core shear collar + radial transfer girders & diagonal K-struts to all 10 columns
    ring_pts = []
    for cx, cy, _ in lg.get_column_positions(80):
        r_col = math.hypot(cx, cy)
        if r_col <= r_core + 0.9:
            continue
        ang = math.atan2(cy, cx)
        p_in = _safe_petal_pt(z_bot, ang, r_core + 0.25, margin=0.40)[:2]
        p_out = _safe_petal_pt(z_top, ang, r_col - 0.35, margin=0.60)[:2]
        if math.hypot(p_out[0] - p_in[0], p_out[1] - p_in[1]) > 1.1:
            _add_i_beam(verts, faces, f_mats, p_in, p_out, z_bot, z_top - 0.02, flange_w=0.38, flange_t=0.05, web_t=0.05, mat_idx=0)
            p_mid = (0.5 * (p_in[0] + p_out[0]), 0.5 * (p_in[1] + p_out[1]))
            _add_tube_segment(verts, faces, f_mats, (p_in[0], p_in[1], z_bot + 0.2), (p_mid[0], p_mid[1], z_top - 0.2), radius=0.14, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, (p_mid[0], p_mid[1], z_bot + 0.2), (p_out[0], p_out[1], z_top - 0.2), radius=0.14, sides=6, mat_idx=1)
            ring_pts.append((ang, p_out))

    ring_pts.sort(key=lambda t: t[0])
    for j in range(len(ring_pts)):
        p0, p1 = ring_pts[j][1], ring_pts[(j + 1) % len(ring_pts)][1]
        _add_i_beam(verts, faces, f_mats, p0, p1, z_top - 0.85, z_top - 0.02, flange_w=0.30, flange_t=0.045, web_t=0.04, mat_idx=0, add_stiffeners=False)

    mesh = _create_multi_mat_mesh("Mesh_Lakhta_Diaphragm_L80", verts, faces, f_mats, mat_list, smooth=False)
    obj = _link_mesh_object("Lakhta_Interior_Diaphragm_L80", mesh, collection=parent_col)
    tf = _resolve_total_frames() if total_frames is None else total_frames
    _keyframe_visibility(obj, [(f_on, tf)], total_frames=tf)
    return obj


def _build_skylobby_obj(parent_col, fl_lo: int, f_on: int, mat_list: list, total_frames: int | None = None) -> bpy.types.Object:
    """
    Constructs a Double-Height Express Lift Transfer Sky-Lobby (L31-32 or L51-52) with
    curved mezzanine glass balustrades, illuminated soffit fascias, sweeping atrium feature
    stair (`fl_lo -> fl_lo+1`), and double-height slender column mullions (`habr_412129_skylobby_l31_interior_360.png`).
    """
    verts, faces, f_mats = [], [], []
    z0 = (fl_lo - 1) * FLOOR_HEIGHT
    z_mezz = fl_lo * FLOOR_HEIGHT
    z_ceil = (fl_lo + 1) * FLOOR_HEIGHT - SLAB_THICKNESS
    r_core = lg.get_core_radius(z_mezz)
    th0 = lg.get_twist_angle(z_mezz)

    # 1. Sweeping emerald-tinted mezzanine glass gallery rails & warm fascia halo across petals k=0..4
    for k in range(5):
        phi_k = th0 + k * (2.0 * math.pi / 5.0)
        for s in range(6):
            a0 = phi_k - 0.24 + 0.08 * s
            a1 = phi_k - 0.24 + 0.08 * (s + 1)
            r0 = min(r_core + 3.4, _petal_radius_at_angle(z_mezz, a0) - 0.85)
            r1 = min(r_core + 3.4, _petal_radius_at_angle(z_mezz, a1) - 0.85)
            if min(r0, r1) <= r_core + 0.75:
                continue
            p0 = (r0 * math.cos(a0), r0 * math.sin(a0))
            p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.16, z_mezz - 0.16, z_mezz - 0.04, mat_idx=5)
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.036, z_mezz, z_mezz + 1.12, mat_idx=3)
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.08, z_mezz + 1.12, z_mezz + 1.18, mat_idx=4)
            # Suspended 3200K sky-lobby chandelier ring cove below upper ceiling
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.12, z_ceil - 0.28, z_ceil - 0.16, mat_idx=5)
            if s in (1, 4):
                # Slender double-height brushed stainless structural fin mullion & composite box column
                _add_tube_segment(verts, faces, f_mats, (p0[0], p0[1], z0), (p0[0], p0[1], z_ceil - 0.05), radius=0.075, sides=6, mat_idx=4)
                r_box = max(r_core + 0.55, r0 - 0.65)
                bcx, bcy = r_box * math.cos(a0), r_box * math.sin(a0)
                _add_box(verts, faces, f_mats, bcx - 0.42, bcx + 0.42, bcy - 0.42, bcy + 0.42, z0, z_ceil - 0.05, mat_idx=0)
                if s == 4:
                    r_diag_out = min(r_box + 2.4, _petal_radius_at_angle(z_ceil, a0) - 1.25)
                    if r_diag_out > r_box + 1.0:
                        dx_o, dy_o = r_diag_out * math.cos(a0), r_diag_out * math.sin(a0)
                        _add_tube_segment(verts, faces, f_mats, (bcx, bcy, z0 + 0.25), (dx_o, dy_o, z_ceil - 0.25), radius=0.14, sides=6, mat_idx=0)
                        _add_tube_segment(verts, faces, f_mats, (bcx, bcy, z_ceil - 0.25), (dx_o, dy_o, z0 + 0.25), radius=0.14, sides=6, mat_idx=0)
        # Flanking core pilasters: twin insulated cylindrical HVAC riser ducts & signal-red fire-hydrant cabinets
        for d_sgn in (-1.0, +1.0):
            ang_d = phi_k + d_sgn * 0.11
            r_duct = r_core + 0.36
            dx_c, dy_c = r_duct * math.cos(ang_d), r_duct * math.sin(ang_d)
            if r_duct + 0.25 < _petal_radius_at_angle(z_mezz, ang_d) - 0.55:
                _add_tube_segment(verts, faces, f_mats, (dx_c, dy_c, z0), (dx_c, dy_c, z_ceil - 0.05), radius=0.22, sides=8, mat_idx=4)
        fh_ang = phi_k + 0.20
        r_fh = r_core + 0.24
        fx, fy = r_fh * math.cos(fh_ang), r_fh * math.sin(fh_ang)
        if r_fh + 0.25 < _petal_radius_at_angle(z_mezz, fh_ang) - 0.55:
            _add_box(verts, faces, f_mats, fx - 0.18, fx + 0.18, fy - 0.14, fy + 0.14, z0 + 0.90, z0 + 1.85, mat_idx=2)
            _add_box(verts, faces, f_mats, fx - 0.18, fx + 0.18, fy - 0.14, fy + 0.14, z_mezz + 0.90, z_mezz + 1.85, mat_idx=2)

    # 2. Curved monumental transfer stair rising L_lo -> L_{lo+1} inside Petal Wing k=0
    n_steps = 16
    a_s0, a_s1 = th0 - 0.20, th0 + 0.20
    for st in range(n_steps):
        t0, t1 = st / n_steps, (st + 1) / n_steps
        a0, a1 = a_s0 + t0 * (a_s1 - a_s0), a_s0 + t1 * (a_s1 - a_s0)
        zt = z0 + t1 * FLOOR_HEIGHT
        zb = zt - 0.18
        am = 0.5 * (a0 + a1)
        r_in_st = r_core + 0.85
        r_out_st = min(r_in_st + 1.35, _petal_radius_at_angle(zt, am) - 1.05)
        if r_out_st <= r_in_st + 0.45:
            continue
        rm = 0.5 * (r_in_st + r_out_st)
        q0, q1 = (rm * math.cos(a0), rm * math.sin(a0)), (rm * math.cos(a1), rm * math.sin(a1))
        _add_oriented_box(verts, faces, f_mats, q0, q1, r_out_st - r_in_st, zb, zt, mat_idx=4)
        _add_oriented_box(verts, faces, f_mats, q0, q1, r_out_st - r_in_st - 0.16, zt - 0.06, zt - 0.01, mat_idx=5)
        for rr in (r_in_st + 0.05, r_out_st - 0.05):
            g0, g1 = (rr * math.cos(a0), rr * math.sin(a0)), (rr * math.cos(a1), rr * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.032, zt, zt + 1.00, mat_idx=3)
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.07, zt + 1.00, zt + 1.06, mat_idx=4)

    mesh = _create_multi_mat_mesh(f"Mesh_Lakhta_SkyLobby_L{fl_lo}_{fl_lo + 1}", verts, faces, f_mats, mat_list, smooth=False)
    obj = _link_mesh_object(f"Lakhta_Interior_SkyLobby_L{fl_lo}_{fl_lo + 1}", mesh, collection=parent_col)
    tf = _resolve_total_frames() if total_frames is None else total_frames
    _keyframe_visibility(obj, [(f_on, tf)], total_frames=tf)
    return obj


def _build_facade_brackets_tier_obj(parent_col, tier_idx: int, floors: list[int], f_on: int, mat_list: list, total_frames: int | None = None) -> bpy.types.Object:
    """
    Constructs interior composite Maltese-cross column steel cores, 2-story corner buffer
    loggia glass-fin bays, and inclined twin-tube curtain-wall ladder brackets for a floor tier.
    """
    verts, faces, f_mats = [], [], []
    for fl in floors:
        z_bot = (fl - 1) * FLOOR_HEIGHT + 0.05
        z_top = fl * FLOOR_HEIGHT - SLAB_THICKNESS - 0.02
        z_mid = 0.5 * (z_bot + z_top)
        r_core = lg.get_core_radius(z_mid)

        # 1. Exposed cruciform Maltese-cross steel column cores & bolted splice collar rings
        for cx, cy, _ in lg.get_column_positions(fl):
            r_col = math.hypot(cx, cy)
            ang = math.atan2(cy, cx)
            r_env_m = _petal_radius_at_angle(z_mid, ang)
            # Clamp arm reach so outer edge of cruciform stays strictly inside glass skin (-0.42m)
            arm = min(0.42, max(0.18, r_env_m - r_col - 0.45))
            ux, uy = math.cos(ang), math.sin(ang)
            nx, ny = -uy, ux
            if arm > 0.16:
                _add_oriented_box(
                    verts, faces, f_mats,
                    (cx - ux * arm, cy - uy * arm), (cx + ux * arm, cy + uy * arm),
                    0.20, z_bot, z_top, mat_idx=0,
                )
                _add_oriented_box(
                    verts, faces, f_mats,
                    (cx - nx * arm, cy - ny * arm), (cx + nx * arm, cy + ny * arm),
                    0.20, z_bot, z_top, mat_idx=0,
                )
                # Bolted structural splice collar mid-height
                _add_box(verts, faces, f_mats, cx - arm * 0.9, cx + arm * 0.9, cy - arm * 0.9, cy + arm * 0.9, z_mid - 0.08, z_mid + 0.08, mat_idx=1)

        # 2. Inclined twin-post curtain-wall ladder brackets & corner buffer loggia glass fins
        th_b = lg.get_twist_angle(z_bot)
        th_t = lg.get_twist_angle(z_top)
        z_b2 = z_top + SLAB_THICKNESS
        z_t2 = min((fl + 1) * FLOOR_HEIGHT - SLAB_THICKNESS - 0.02, 85 * FLOOR_HEIGHT)
        for k in range(5):
            for off in (-0.28, -0.14, 0.0, +0.14, +0.28):
                ab = th_b + k * (2.0 * math.pi / 5.0) + off
                at = th_t + k * (2.0 * math.pi / 5.0) + off
                rb = _petal_radius_at_angle(z_bot, ab) - 0.42
                rt = _petal_radius_at_angle(z_top, at) - 0.42
                if min(rb, rt) <= r_core + 0.45:
                    continue
                txb, tyb = -math.sin(ab) * 0.12, math.cos(ab) * 0.12
                txt, tyt = -math.sin(at) * 0.12, math.cos(at) * 0.12
                pb0 = (rb * math.cos(ab) - txb, rb * math.sin(ab) - tyb, z_bot)
                pt0 = (rt * math.cos(at) - txt, rt * math.sin(at) - tyt, z_top)
                pb1 = (rb * math.cos(ab) + txb, rb * math.sin(ab) + tyb, z_bot)
                pt1 = (rt * math.cos(at) + txt, rt * math.sin(at) + tyt, z_top)
                _add_tube_segment(verts, faces, f_mats, pb0, pt0, radius=0.028, sides=6, mat_idx=4)
                _add_tube_segment(verts, faces, f_mats, pb1, pt1, radius=0.028, sides=6, mat_idx=4)
                for u_r in (0.25, 0.50, 0.75):
                    r0 = (pb0[0] + u_r * (pt0[0] - pb0[0]), pb0[1] + u_r * (pt0[1] - pb0[1]), z_bot + u_r * (z_top - z_bot))
                    r1 = (pb1[0] + u_r * (pt1[0] - pb1[0]), pb1[1] + u_r * (pt1[1] - pb1[1]), z_bot + u_r * (z_top - z_bot))
                    _add_tube_segment(verts, faces, f_mats, r0, r1, radius=0.020, sides=6, mat_idx=4)

            # 2-story corner buffer loggia emerald glass-fin cavity wall (`habr_400345_two_story_buffer_zone_interior.jpg`)
            if fl % 4 == 0 and fl <= 76:
                for b_sgn in (-1.0, +1.0):
                    a_buf0 = th_b + k * (2.0 * math.pi / 5.0) + b_sgn * 0.34
                    a_buf1 = th_b + k * (2.0 * math.pi / 5.0) + b_sgn * 0.44
                    rb0 = _petal_radius_at_angle(z_b2, a_buf0) - 1.65
                    rb1 = _petal_radius_at_angle(z_b2, a_buf1) - 1.45
                    if min(rb0, rb1) > r_core + 0.65:
                        q0 = (rb0 * math.cos(a_buf0), rb0 * math.sin(a_buf0))
                        q1 = (rb1 * math.cos(a_buf1), rb1 * math.sin(a_buf1))
                        # Two-story vertical emerald structural glass fin mullion & mid-level loggia guardrail
                        _add_oriented_box(verts, faces, f_mats, q0, q1, 0.045, z_bot, z_t2, mat_idx=3)
                        _add_oriented_box(verts, faces, f_mats, q0, q1, 0.085, z_b2, z_b2 + 0.07, mat_idx=4)
                        _add_oriented_box(verts, faces, f_mats, q0, q1, 0.075, z_t2 - 0.14, z_t2, mat_idx=1)

    mesh = _create_multi_mat_mesh(f"Mesh_Lakhta_Facade_Brackets_T{tier_idx}", verts, faces, f_mats, mat_list, smooth=False)
    obj = _link_mesh_object(f"Lakhta_Interior_Facade_Brackets_T{tier_idx}", mesh, collection=parent_col)
    tf = _resolve_total_frames() if total_frames is None else total_frames
    _keyframe_visibility(obj, [(f_on, tf)], total_frames=tf)
    return obj


def _build_l75_76_restaurant_obj(parent_col, f_on: int, mat_list: list, total_frames: int | None = None) -> bpy.types.Object:
    """
    Constructs the Two-Story Scenic Restaurant Atrium & Gallery Mezzanine at Levels 75-76
    (+310.8m..+319.2m) in panoramic Petal Bays k=0 & k=4 (`habr_399809` / #91).
    """
    verts, faces, f_mats = [], [], []
    z_fl0 = 74 * FLOOR_HEIGHT
    z_mezz = 75 * FLOOR_HEIGHT
    z_ceil = 76 * FLOOR_HEIGHT - SLAB_THICKNESS
    r_core = lg.get_core_radius(z_mezz)
    th_m = lg.get_twist_angle(z_mezz)

    for k in (0, 4):
        phi_k = th_m + k * (2.0 * math.pi / 5.0)
        for s in range(6):
            a0 = phi_k - 0.22 + (0.44 * s / 6.0)
            a1 = phi_k - 0.22 + (0.44 * (s + 1) / 6.0)
            r0 = min(r_core + 3.0, _petal_radius_at_angle(z_mezz, a0) - 0.85)
            r1 = min(r_core + 3.0, _petal_radius_at_angle(z_mezz, a1) - 0.85)
            if min(r0, r1) <= r_core + 0.65:
                continue
            p0 = (r0 * math.cos(a0), r0 * math.sin(a0))
            p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.16, z_mezz - 0.16, z_mezz - 0.04, mat_idx=5)
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.036, z_mezz, z_mezz + 1.10, mat_idx=3)
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.08, z_mezz + 1.10, z_mezz + 1.16, mat_idx=4)
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.12, z_ceil - 0.26, z_ceil - 0.14, mat_idx=5)
            if s in (1, 4):
                _add_tube_segment(verts, faces, f_mats, (p0[0], p0[1], z_fl0), (p0[0], p0[1], z_ceil - 0.05), radius=0.065, sides=6, mat_idx=4)

    mesh = _create_multi_mat_mesh("Mesh_Lakhta_Restaurant_L75_76", verts, faces, f_mats, mat_list, smooth=False)
    obj = _link_mesh_object("Lakhta_Interior_Restaurant_L75_76", mesh, collection=parent_col)
    tf = _resolve_total_frames() if total_frames is None else total_frames
    _keyframe_visibility(obj, [(f_on, tf)], total_frames=tf)
    return obj


def build_structural_belts_and_skylobbies(parent_col, mats: dict) -> list[bpy.types.Object]:
    """
    Constructs Stage-synchronized multi-story internal engineering assemblies:
    - 4 Two-story composite outrigger truss belts (L17-18, L33-34, L49-50, L65-66)
    - L80 Crown structural distribution diaphragm belt
    - L31-32 & L51-52 Double-height express sky-lobby mezzanine galleries & feature stairs
    - L75-76 Two-story scenic restaurant gallery mezzanine in Petal Bays 0 & 4
    - Exposed Maltese-cross column steel cores, 2-story corner buffer loggias & curtain-wall brackets
    """
    col = _get_or_create_collection("Lakhta_Interior_Structural_Belts", parent_col)
    mat_list = [
        mats["fireproof_steel"],       # 0: sprayed vermiculite intumescent outrigger trusses & collars
        mats["hall_rigging_steel"],    # 1: bolted steel gussets & splice collars
        mats["watermist_pipe_red"],    # 2: HI-FOG >80 atm ring mains, risers & fire hydrants
        mats["structural_glass_fin"],  # 3: emerald-tinted laminated structural glass fins & balustrades
        mats["brushed_stainless"],     # 4: stainless handrails, stairs, ducts & curtain-wall ladder brackets
        mats["interior_lighting"],     # 5: 3200K warm sky-lobby chandeliers & under-tread accents
    ]
    tf = _resolve_total_frames()
    objs = []
    # Synchronized with 1440-frame climb (Stage 2: 91..210, Stage 3: 211..350, L27..37 cutaway open 265..304)
    for fl_ot, f_on in ((17, 156), (33, 216), (49, 250), (65, 310)):
        objs.append(_build_outrigger_belt_obj(col, fl_ot, f_on, mat_list, total_frames=tf))
    objs.append(_build_l80_diaphragm_obj(col, f_on=330, mat_list=mat_list, total_frames=tf))
    for fl_sl, f_on in ((31, 186), (51, 240)):
        objs.append(_build_skylobby_obj(col, fl_sl, f_on, mat_list, total_frames=tf))
    objs.append(_build_l75_76_restaurant_obj(col, f_on=316, mat_list=mat_list, total_frames=tf))

    # Synchronized with 1440-frame slab pours (L0..45 @ 91..210, L45..86 @ 211..340)
    tier_defs = [
        (0, [6, 8, 12, 14, 17, 20], 152),
        (1, [22, 24, 28, 30, 33, 36], 194),
        (2, [38, 40, 44, 46, 49, 52, 54], 246),
        (3, [56, 60, 62, 65, 68, 70, 74, 76], 314),
    ]
    for t_idx, fl_list, f_on in tier_defs:
        objs.append(_build_facade_brackets_tier_obj(col, t_idx, fl_list, f_on, mat_list, total_frames=tf))

    return objs


# ==============================================================================
# 7. SPECIAL PUBLIC ZONES: ATRIUM (L1-L4), OBSERVATION DECK (L83-86), SPIRE FRAMING
# ==============================================================================

def build_atrium(parent_col, mats: dict) -> bpy.types.Object:
    """
    Constructs the Lower Public Atrium & Main Entrance Lobby (Levels 1-4, 0m to +16.8m):
    - Terrazzo concourse mezzanine gallery rings with smoked-glass & stainless balustrades
      clamped strictly inside the 5-petal star envelope (zero valley protrusion)
    - Sculptural ribbed atrium ceiling arches & warm 3200K lighting coves
    - Monumental curved public entrance stair sweeping from L1 through L2-L3
    """
    col = _get_or_create_collection("Lakhta_Interior_Atrium", parent_col)
    mat_list = [
        mats["lobby_floor"],         # 0
        mats["elevator_stainless"],  # 1
        mats["interior_glass"],      # 2
        mats["interior_lighting"],   # 3
        mats["steel_beam"],          # 4
    ]
    verts, faces, f_mats = [], [], []

    r_core = lg.get_core_radius(4.2)  # 13.05m

    # 1. L2 (+4.20m) & L3 (+8.40m) & L4 (+12.60m) curved mezzanine gallery guardrails & lighted fascia
    # Clamped strictly inside (_petal_radius_at_angle - 1.55m) so valleys never protrude outside glass!
    for z_deck in (1 * FLOOR_HEIGHT, 2 * FLOOR_HEIGHT, 3 * FLOOR_HEIGHT):
        segs = 40
        pts_ring = []
        for s in range(segs):
            a = s * (2.0 * math.pi / segs)
            r_max_safe = _petal_radius_at_angle(z_deck, a) - 1.55
            r_rail = max(r_core + 0.65, min(r_core + 3.80, r_max_safe))
            pts_ring.append((a, (r_rail * math.cos(a), r_rail * math.sin(a))))

        for s in range(segs):
            a0, p0 = pts_ring[s]
            a1, p1 = pts_ring[(s + 1) % segs]
            deg_mid = math.degrees(0.5 * (a0 + (a1 if a1 > a0 else a1 + 2.0 * math.pi))) % 360.0
            if 195.0 <= deg_mid <= 255.0:
                continue
            # Illuminated floor edge fascia soffit
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.22, z_deck - 0.16, z_deck - 0.04, mat_idx=3)
            # Smoked glass balustrade
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.04, z_deck, z_deck + 1.12, mat_idx=2)
            # Brushed stainless top cap rail
            _add_oriented_box(verts, faces, f_mats, p0, p1, 0.09, z_deck + 1.12, z_deck + 1.18, mat_idx=1)

    # 2. Monumental sweeping Atrium Feature Staircase in SW/S public concourse (200..248 deg, L1->L3)
    # Fits within SW petal (216 deg center) cleanly inside perimeter glass!
    n_stair_steps = 30
    a_start = math.radians(202.0)
    a_end = math.radians(244.0)
    for k in range(n_stair_steps):
        t0 = k / n_stair_steps
        t1 = (k + 1) / n_stair_steps
        a0 = a_start + t0 * (a_end - a_start)
        a1 = a_start + t1 * (a_end - a_start)
        zt = t1 * (2.0 * FLOOR_HEIGHT)
        zb = max(0.0, zt - 0.35)
        am = 0.5 * (a0 + a1)
        r_petal_s = _petal_radius_at_angle(zt, am) - 1.60
        r_in_s = r_core + 1.60
        r_out_s = min(r_core + 4.40, max(r_in_s + 1.60, r_petal_s))
        r_mid_s = 0.5 * (r_in_s + r_out_s)
        p_in = (r_mid_s * math.cos(a0), r_mid_s * math.sin(a0))
        p_out = (r_mid_s * math.cos(a1), r_mid_s * math.sin(a1))
        # Terrazzo step tread
        _add_oriented_box(verts, faces, f_mats, p_in, p_out, r_out_s - r_in_s, zb, zt, mat_idx=0)
        # Warm under-tread LED highlight
        _add_oriented_box(verts, faces, f_mats, p_in, p_out, max(0.8, r_out_s - r_in_s - 0.25), zt - 0.08, zt - 0.03, mat_idx=3)
        # Glass & stainless stair balustrades
        for rr in (r_in_s + 0.06, r_out_s - 0.06):
            g0 = (rr * math.cos(a0), rr * math.sin(a0))
            g1 = (rr * math.cos(a1), rr * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.04, zt, zt + 1.05, mat_idx=2)
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.08, zt + 1.05, zt + 1.11, mat_idx=1)

    # 3. Sculptural Brushed-Steel Radial Soffit Ribs beneath L4 ceiling (strictly clipped to petal!)
    z_soffit = 4.0 * FLOOR_HEIGHT - SLAB_THICKNESS - 0.08
    for k in range(20):
        ang = k * (2.0 * math.pi / 20.0)
        r_outer_safe = _petal_radius_at_angle(z_soffit, ang) - 1.65
        if r_outer_safe <= r_core + 1.50:
            continue
        p0 = ((r_core + 0.20) * math.cos(ang), (r_core + 0.20) * math.sin(ang))
        p1 = (r_outer_safe * math.cos(ang), r_outer_safe * math.sin(ang))
        _add_oriented_box(verts, faces, f_mats, p0, p1, 0.18, z_soffit - 0.40, z_soffit, mat_idx=1)
        _add_oriented_box(verts, faces, f_mats, p0, p1, 0.14, z_soffit - 0.45, z_soffit - 0.40, mat_idx=3)

    mesh = _create_multi_mat_mesh("Mesh_Lakhta_Atrium", verts, faces, f_mats, mat_list, smooth=False)
    obj = _link_mesh_object("Lakhta_Interior_Atrium", mesh, collection=col)
    obj["zone"] = "ATRIUM_L1_L4"
    return obj


def build_observation_deck(parent_col, mats: dict) -> bpy.types.Object:
    """
    Constructs the high-altitude Panoramic Observation Deck & Crown Viewing Gallery
    (Levels 83-86, +344.4m to +361.2m, plus L86 Crown Mezzanine +361.2m to +369.1m):
    - Positioned strictly inside `_petal_radius_at_angle` (zero valley protrusion)
    - Honed terrazzo stone floor paving layouts with dark basalt/brass joint seams
    - Brushed stainless radial ceiling acoustic baffle ribs & recessed 3200K linear cove lighting
    - Helical diagrid structural glazing mullions inside perimeter curtain wall
    - Multi-tier clear smoked glass balustrades with brushed stainless cap rails & clamps
    - 10 circular steel gallery columns (smooth shaded) & SW panoramic viewing feature stair
    """
    col = _get_or_create_collection("Lakhta_Interior_Observation", parent_col)
    mat_list = [
        mats["brushed_stainless"],     # 0: handrails, stanchions, baffle spine trim, deck thresholds
        mats["interior_glass"],        # 1: clear smoked glass balustrades
        mats["interior_lighting"],     # 2: soft recessed linear ceiling cove lights (Emission_Controller)
        mats["lobby_floor"],           # 3: honed terrazzo stone paving tiles
        mats["steel_beam"],            # 4: perimeter diagrid structural glazing mullions & transoms
        mats["ceiling_acoustic"],      # 5: matte radial ceiling acoustic baffle blades
        mats["floor_joint"],           # 6: crisp stone paving joints & dark reveal seams
        mats["elevator_stainless"],    # 7: cylindrical gallery columns
        mats["structural_glass_fin"],  # 8: emerald-tinted laminated structural glass facade fins
        mats["hall_rigging_steel"],    # 9: L87 Heavenly Gates BMU hatch frames & hoist tracks
    ]
    verts, faces, f_mats, smooth_flags = [], [], [], []

    def _mark_new(start_idx, is_smooth):
        smooth_flags.extend([is_smooth] * (len(faces) - start_idx))

    def _safe_xy(z_val: float, ang: float, r_target: float, min_margin: float = 0.32):
        r_safe = min(r_target, _petal_radius_at_angle(z_val, ang) - min_margin)
        return r_safe, (r_safe * math.cos(ang), r_safe * math.sin(ang))

    def _add_paving_wing(z_fl: float, phi_k: float, r_in_start: float, u_half: float, n_ang: int, z_top_off: float = 0.011):
        """Adds stone floor joint seams & brushed threshold reveal fanning inside a petal wing."""
        z_j0, z_j1 = z_fl + 0.001, z_fl + z_top_off
        r_max_tip = _petal_radius_at_angle(z_fl + 0.2, phi_k) - 0.65
        if r_max_tip <= r_in_start + 0.40:
            return
        # Concentric architectural stone joint rings spaced every ~0.88m
        r_cur = r_in_start + 0.45
        while r_cur < r_max_tip - 0.20:
            for s in range(n_ang):
                a0 = phi_k - u_half + 2.0 * u_half * (s / n_ang)
                a1 = phi_k - u_half + 2.0 * u_half * ((s + 1) / n_ang)
                r0_e = _petal_radius_at_angle(z_fl + 0.2, a0) - 0.45
                r1_e = _petal_radius_at_angle(z_fl + 0.2, a1) - 0.45
                if r_cur < min(r0_e, r1_e) - 0.15:
                    p0 = (r_cur * math.cos(a0), r_cur * math.sin(a0))
                    p1 = (r_cur * math.cos(a1), r_cur * math.sin(a1))
                    _add_oriented_box(verts, faces, f_mats, p0, p1, 0.032, z_j0, z_j1, mat_idx=6)
            r_cur += 0.88
        # Radial paving seam ribs fanning from core ring out toward perimeter mullions
        for s in range(n_ang + 1):
            ang = phi_k - u_half + 2.0 * u_half * (s / n_ang)
            r_out_j = _petal_radius_at_angle(z_fl + 0.2, ang) - 0.48
            if r_out_j > r_in_start + 0.35:
                p0 = (r_in_start * math.cos(ang), r_in_start * math.sin(ang))
                p1 = (r_out_j * math.cos(ang), r_out_j * math.sin(ang))
                _add_oriented_box(verts, faces, f_mats, p0, p1, 0.032, z_j0, z_j1, mat_idx=6)

    def _add_diagrid_wing(z_fl: float, z_cl: float, phi_fl: float, phi_cl: float, u_half: float, n_bays: int = 4):
        """Adds helical steel diagonal mullions & transoms strictly inside perimeter curtain wall."""
        z_mid = 0.5 * (z_fl + z_cl)
        transom_zs = (z_fl + 0.08, z_mid, z_cl - 0.08)
        bay_pts = []
        for tz in transom_zs:
            th_tz = lg.get_twist_angle(tz)
            # Recover petal index phase from phi_fl at floor elevation
            th_base = lg.get_twist_angle(z_fl + 0.5)
            phi_tz = th_tz + (phi_fl - th_base)
            row = []
            for bi in range(n_bays + 1):
                u = -u_half + 2.0 * u_half * (bi / n_bays)
                ang = phi_tz + u
                r_m, xy_m = _safe_xy(tz, ang, _petal_radius_at_angle(tz, ang) - 0.36, min_margin=0.34)
                row.append((xy_m[0], xy_m[1], tz, ang))
            bay_pts.append(row)

        # Smooth-shaded tubular steel perimeter transoms & diagonal X-mullions
        f_diag0 = len(faces)
        for ti, row in enumerate(bay_pts):
            for bi in range(n_bays):
                p0, p1 = row[bi][:3], row[bi + 1][:3]
                # Check sagitta at midpoint so concave wings never poke envelope
                mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
                if math.hypot(mx, my) <= _petal_radius_at_angle(p0[2], math.atan2(my, mx)) - 0.20:
                    _add_tube_segment(verts, faces, f_mats, p0, p1, radius=0.048, sides=6, mat_idx=4)
        for ti in range(len(bay_pts) - 1):
            r_b, r_t = bay_pts[ti], bay_pts[ti + 1]
            for bi in range(n_bays):
                pairs = ((r_b[bi][:3], r_t[bi + 1][:3]), (r_b[bi + 1][:3], r_t[bi][:3]))
                for pa, pb in pairs:
                    mx, my, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]), 0.5 * (pa[2] + pb[2])
                    if math.hypot(mx, my) <= _petal_radius_at_angle(mz, math.atan2(my, mx)) - 0.20:
                        _add_tube_segment(verts, faces, f_mats, pa, pb, radius=0.052, sides=6, mat_idx=4)
            # Slim vertical edge stanchion framing each wing side
            for edge_i in (0, n_bays):
                _add_tube_segment(verts, faces, f_mats, r_b[edge_i][:3], r_t[edge_i][:3], radius=0.055, sides=6, mat_idx=4)
        _mark_new(f_diag0, True)

        # Structural steel diagrid gusset nodes at intersections sealing pipe junctions cleanly
        f_nod0 = len(faces)
        for row in bay_pts:
            for pt in row:
                _add_box(verts, faces, f_mats, pt[0] - 0.09, pt[0] + 0.09, pt[1] - 0.09, pt[1] + 0.09, pt[2] - 0.09, pt[2] + 0.09, mat_idx=4)
        _mark_new(f_nod0, False)

    def _add_ceiling_baffles_and_cove(z_cl: float, phi_k: float, r_inner: float, u_half: float, n_ribs: int = 7, skip_center_past: float | None = None):
        """Adds radial matte ceiling baffle blades & recessed soft warm linear cove lighting."""
        f_b0 = len(faces)
        for ri in range(n_ribs):
            u = -u_half + 2.0 * u_half * (ri / max(1, n_ribs - 1))
            ang = phi_k + u
            r_env_cl = _petal_radius_at_angle(z_cl, ang)
            r_out_b = r_env_cl - 0.52
            if skip_center_past is not None and abs(u) < 0.05:
                r_out_b = min(r_out_b, skip_center_past)
            if r_out_b <= r_inner + 0.45:
                continue
            sp0 = (r_inner * math.cos(ang), r_inner * math.sin(ang))
            sp1 = (r_out_b * math.cos(ang), r_out_b * math.sin(ang))
            is_center = (ri == n_ribs // 2)
            # Acoustic ceiling baffle rib (deep drop soffit) + brushed stainless lower edge trim
            _add_oriented_box(verts, faces, f_mats, sp0, sp1, 0.09 if is_center else 0.065, z_cl - 0.24, z_cl - 0.02, mat_idx=0 if is_center else 5)
            _add_oriented_box(verts, faces, f_mats, sp0, sp1, 0.045, z_cl - 0.27, z_cl - 0.24, mat_idx=0)
            # Soft linear cove strip tucked neatly beside primary ribs
            if ri % 2 == 1:
                _add_oriented_box(verts, faces, f_mats, sp0, sp1, 0.05, z_cl - 0.06, z_cl - 0.015, mat_idx=2)

        # Inner curved core drum cornice tray + soft warm indirect cove wash
        r_in_arc = min(r_inner + 0.35, _petal_radius_at_angle(z_cl, phi_k) - 0.85)
        for s in range(4):
            a0 = phi_k - 0.18 + 0.09 * s
            a1 = phi_k - 0.18 + 0.09 * (s + 1)
            if min(_petal_radius_at_angle(z_cl, a0), _petal_radius_at_angle(z_cl, a1)) > r_in_arc + 0.30:
                c0 = (r_in_arc * math.cos(a0), r_in_arc * math.sin(a0))
                c1 = (r_in_arc * math.cos(a1), r_in_arc * math.sin(a1))
                _add_oriented_box(verts, faces, f_mats, c0, c1, 0.14, z_cl - 0.14, z_cl - 0.06, mat_idx=0)
                _add_oriented_box(verts, faces, f_mats, c0, c1, 0.08, z_cl - 0.08, z_cl - 0.02, mat_idx=2)
        _mark_new(f_b0, False)

    # --- 1. MAIN OBSERVATION DECK LEVELS L83-L86 (fl 82..85 -> Z = 344.4m..361.2m) ---
    obs_floors = [82, 83, 84, 85]
    for fl in obs_floors:
        z_floor = fl * FLOOR_HEIGHT
        z_ceil = (fl + 1) * FLOOR_HEIGHT - SLAB_THICKNESS
        r_core = lg.get_core_radius(z_floor)
        theta_fl = lg.get_twist_angle(z_floor + 0.5)
        theta_cl = lg.get_twist_angle(z_ceil)

        for k in range(5):
            phi_k = theta_fl + k * (2.0 * math.pi / 5.0)
            phi_cl = theta_cl + k * (2.0 * math.pi / 5.0)
            arc_steps = 8
            u_span = 0.27  # +/- 15.5 deg around each wing tip where facade extends past core
            pts_rail = []
            pts_cove = []
            for s in range(arc_steps + 1):
                u = -u_span + 2.0 * u_span * (s / arc_steps)
                ang = phi_k + u
                r_env = _petal_radius_at_angle(z_floor + 0.5, ang)
                r_ceil_env = _petal_radius_at_angle(z_ceil, ang)
                r_guard = min(r_env - 0.72, max(r_core + 0.35, r_env - 0.92))
                if r_guard <= r_core + 0.15:
                    pts_rail.append(None)
                    pts_cove.append(None)
                else:
                    pts_rail.append((r_guard * math.cos(ang), r_guard * math.sin(ang)))
                    r_halo = min(r_ceil_env - 0.55, r_guard)
                    pts_cove.append((r_halo * math.cos(ang), r_halo * math.sin(ang)))

            f_bal0 = len(faces)
            for s in range(arc_steps):
                if pts_rail[s] is None or pts_rail[s + 1] is None:
                    continue
                p0, p1 = pts_rail[s], pts_rail[s + 1]
                # Brushed stainless floor threshold shoe channel + stanchion clip + glass balustrade + cap rail
                _add_oriented_box(verts, faces, f_mats, p0, p1, 0.08, z_floor + 0.004, z_floor + 0.09, mat_idx=0)
                _add_oriented_box(verts, faces, f_mats, p0, p1, 0.032, z_floor + 0.09, z_floor + 1.12, mat_idx=1)
                _add_oriented_box(verts, faces, f_mats, p0, p1, 0.075, z_floor + 1.12, z_floor + 1.175, mat_idx=0)
                _add_box(verts, faces, f_mats, p0[0] - 0.03, p0[0] + 0.03, p0[1] - 0.03, p0[1] + 0.03, z_floor + 0.09, z_floor + 1.12, mat_idx=0)
                if pts_cove[s] is not None and pts_cove[s + 1] is not None:
                    q0, q1 = pts_cove[s], pts_cove[s + 1]
                    # Refined perimeter linear light cove trough tucked into brushed bezel
                    _add_oriented_box(verts, faces, f_mats, q0, q1, 0.11, z_ceil - 0.11, z_ceil - 0.05, mat_idx=0)
                    _add_oriented_box(verts, faces, f_mats, q0, q1, 0.07, z_ceil - 0.07, z_ceil - 0.015, mat_idx=2)

            # Stone floor joint seams recessed to +4mm on L83-L86 so Sprint 34 triangle terrazzo overlay (+12..20mm) has ZERO z-fighting
            _add_paving_wing(z_floor, phi_k, r_core + 0.25, u_half=0.22, n_ang=6, z_top_off=0.004)
            _mark_new(f_bal0, False)

            # Radial ceiling baffle ribs & inner soffit cove lighting
            _add_ceiling_baffles_and_cove(z_ceil, phi_cl, r_core + 0.12, u_half=0.24, n_ribs=7)

            # Diagonal perimeter structural glazing mullions inside cold-bent curtain wall
            _add_diagrid_wing(z_floor, z_ceil, phi_k, phi_cl, u_half=0.25, n_bays=4)

    # --- 2. UPPER OBSERVATION CROWN MEZZANINE TERRACE (+361.2m to +369.1m beneath F87-88 Crown) ---
    z_cr_fl = NUM_FLOORS * FLOOR_HEIGHT  # 361.20m top of Lakhta_Slab_F86
    z_cr_cl = 369.10
    th_cr_fl = lg.get_twist_angle(z_cr_fl + 0.5)
    th_cr_cl = lg.get_twist_angle(z_cr_cl)
    r_cr_inner = 5.45
    for k in range(5):
        phi_f = th_cr_fl + k * (2.0 * math.pi / 5.0)
        phi_c = th_cr_cl + k * (2.0 * math.pi / 5.0)
        f_cr0 = len(faces)
        # Crown terrace wing paving joints (flush over F86 roof slab) & recessed guardrail strictly inside tip spire col (r_tip - 1.55)
        _add_paving_wing(z_cr_fl, phi_f, r_cr_inner, u_half=0.22, n_ang=6)
        u_cr = 0.24
        for s in range(6):
            a0 = phi_f - u_cr + 2.0 * u_cr * (s / 6)
            a1 = phi_f - u_cr + 2.0 * u_cr * ((s + 1) / 6)
            # Stay cleanly inside L87 spire columns (r_tip - 1.25 at tips, r_val - 0.70 at valleys)
            r0 = min(_petal_radius_at_angle(z_cr_fl + 0.3, a0) - 1.60, 10.35)
            r1 = min(_petal_radius_at_angle(z_cr_fl + 0.3, a1) - 1.60, 10.35)
            if min(r0, r1) > r_cr_inner + 0.80:
                p0 = (r0 * math.cos(a0), r0 * math.sin(a0))
                p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
                _add_oriented_box(verts, faces, f_mats, p0, p1, 0.08, z_cr_fl + 0.005, z_cr_fl + 0.09, mat_idx=0)
                _add_oriented_box(verts, faces, f_mats, p0, p1, 0.032, z_cr_fl + 0.09, z_cr_fl + 1.12, mat_idx=1)
                _add_oriented_box(verts, faces, f_mats, p0, p1, 0.075, z_cr_fl + 1.12, z_cr_fl + 1.175, mat_idx=0)
        _mark_new(f_cr0, False)

        # Crown radial ceiling baffles (stopping short of tip spire column r~9.82m) + diagrid mullions inside F87-88 glazing
        _add_ceiling_baffles_and_cove(z_cr_cl, phi_c, 4.95, u_half=0.22, n_ribs=5, skip_center_past=9.30)
        _add_diagrid_wing(z_cr_fl, z_cr_cl, phi_f, phi_c, u_half=0.24, n_bays=4)

        # Emerald-tinted vertical structural glass fins supporting upper L87-88 curtain bays
        f_fin0 = len(faces)
        for u_fin in (-0.18, +0.18):
            ang_f = 0.5 * (phi_f + phi_c) + u_fin
            r_fin_out = min(
                _petal_radius_at_angle(zz, ang_f)
                for zz in (z_cr_fl + 0.05, 0.5 * (z_cr_fl + z_cr_cl), z_cr_cl - 0.05)
            ) - 0.65
            r_fin_in = max(5.60, r_fin_out - 0.52)
            if r_fin_out - r_fin_in > 0.22:
                _add_oriented_box(
                    verts, faces, f_mats,
                    (r_fin_in * math.cos(ang_f), r_fin_in * math.sin(ang_f)),
                    (r_fin_out * math.cos(ang_f), r_fin_out * math.sin(ang_f)),
                    0.045, z_cr_fl + 0.05, z_cr_cl - 0.05, mat_idx=8,
                )
        _mark_new(f_fin0, False)

    # --- 2B. L87 'HEAVENLY GATES' (НЕБЕСНЫЕ ВРАТА) BMU DEPLOYMENT HATCH & HOIST RUNWAY (+364.8m..+368.5m, Wing k=0) ---
    f_hg0 = len(faces)
    z_hg_fl = z_cr_fl + 3.60    # +364.80m L87 hatch threshold deck
    z_hg_top = z_cr_cl - 0.35   # +368.75m L87 hatch header
    phi_hg = 0.5 * (lg.get_twist_angle(z_cr_fl) + lg.get_twist_angle(z_hg_top))
    r_hg_out = min(
        _petal_radius_at_angle(zz, phi_hg + du)
        for zz in (z_cr_fl, z_hg_fl, z_hg_top)
        for du in (-0.16, 0.0, 0.16)
    ) - 0.55
    r_hg_in = max(5.80, r_hg_out - 3.20)
    ux_h, uy_h = math.cos(phi_hg), math.sin(phi_hg)
    nx_h, ny_h = -uy_h, ux_h
    if r_hg_out > r_hg_in + 1.2:
        # Twin parallel BMU floor crane runway I-rails + overhead monorail beam leading to facade hatch
        for side_off in (-0.68, +0.68):
            r0_xy = (r_hg_in * ux_h + side_off * nx_h, r_hg_in * uy_h + side_off * ny_h)
            r1_xy = (r_hg_out * ux_h + side_off * nx_h, r_hg_out * uy_h + side_off * ny_h)
            _add_oriented_box(verts, faces, f_mats, r0_xy, r1_xy, 0.14, z_cr_fl + 0.02, z_cr_fl + 0.16, mat_idx=9)
            _add_oriented_box(verts, faces, f_mats, r0_xy, r1_xy, 0.14, z_hg_top - 0.22, z_hg_top, mat_idx=9)
            # Hatch portal vertical steel jambs at outer deploy threshold
            p_j0 = ((r_hg_out - 0.09) * ux_h + side_off * 1.12 * nx_h, (r_hg_out - 0.09) * uy_h + side_off * 1.12 * ny_h)
            p_j1 = ((r_hg_out + 0.09) * ux_h + side_off * 1.12 * nx_h, (r_hg_out + 0.09) * uy_h + side_off * 1.12 * ny_h)
            _add_oriented_box(verts, faces, f_mats, p_j0, p_j1, 0.18, z_cr_fl + 0.05, z_hg_top, mat_idx=9)
        # Hatch top lintel & twin articulated folding hatch door leaves
        _add_oriented_box(
            verts, faces, f_mats,
            (r_hg_out * ux_h - 0.85 * nx_h, r_hg_out * uy_h - 0.85 * ny_h),
            (r_hg_out * ux_h + 0.85 * nx_h, r_hg_out * uy_h + 0.85 * ny_h),
            0.18, z_hg_top - 0.22, z_hg_top, mat_idx=9,
        )
        for gate_sgn in (-1.0, +1.0):
            # Twin hinged gate frame panels folded slightly inward (stays strictly inside r_hg_out)
            g_hinge = (r_hg_out * ux_h + gate_sgn * 0.72 * nx_h, r_hg_out * uy_h + gate_sgn * 0.72 * ny_h)
            g_tip = ((r_hg_out - 0.55) * ux_h + gate_sgn * 0.12 * nx_h, (r_hg_out - 0.55) * uy_h + gate_sgn * 0.12 * ny_h)
            _add_oriented_box(verts, faces, f_mats, g_hinge, g_tip, 0.09, z_hg_fl, z_hg_top - 0.24, mat_idx=0)
        # Stowed L87 BMU facade carriage parked inside runway
        c_xy = ((r_hg_in + 1.10) * ux_h, (r_hg_in + 1.10) * uy_h)
        _add_box(verts, faces, f_mats, c_xy[0] - 0.50, c_xy[0] + 0.50, c_xy[1] - 0.50, c_xy[1] + 0.50, z_cr_fl + 0.16, z_cr_fl + 0.95, mat_idx=9)
        _add_box(verts, faces, f_mats, c_xy[0] - 0.26, c_xy[0] + 0.26, c_xy[1] - 0.26, c_xy[1] + 0.26, z_cr_fl + 0.95, z_cr_fl + 1.85, mat_idx=0)
    _mark_new(f_hg0, False)

    # --- 3. 10 CIRCULAR STEEL GALLERY COLUMNS (2 per wing tip sector at phi_k +/- 0.14 rad, L83..L86) ---
    z_obs_b = 82 * FLOOR_HEIGHT
    z_obs_t = 86 * FLOOR_HEIGHT - SLAB_THICKNESS
    f0 = len(faces)
    for k in range(5):
        for off in (-0.14, +0.14):
            ang_b = lg.get_twist_angle(z_obs_b) + k * (2.0 * math.pi / 5.0) + off
            ang_t = lg.get_twist_angle(z_obs_t) + k * (2.0 * math.pi / 5.0) + off
            rb_max = _petal_radius_at_angle(z_obs_b, ang_b) - 0.75
            rt_max = _petal_radius_at_angle(z_obs_t, ang_t) - 0.75
            r_col_b = min(rb_max, lg.get_core_radius(z_obs_b) + 1.25)
            r_col_t = min(rt_max, lg.get_core_radius(z_obs_t) + 1.15)
            if r_col_b > lg.get_core_radius(z_obs_b) + 0.3 and r_col_t > lg.get_core_radius(z_obs_t) + 0.3:
                _add_tube_segment(
                    verts, faces, f_mats,
                    (r_col_b * math.cos(ang_b), r_col_b * math.sin(ang_b), z_obs_b),
                    (r_col_t * math.cos(ang_t), r_col_t * math.sin(ang_t), z_obs_t),
                    radius=0.22, sides=16, mat_idx=7,
                )
    _mark_new(f0, True)

    # --- 4. SWEEPING OBSERVATION DECK FEATURE STAIR IN SW PETAL (azimuth ~219 deg) ---
    f0 = len(faces)
    z_s0 = 82 * FLOOR_HEIGHT
    th_sw = lg.get_twist_angle(z_s0 + 2.0)
    best_phi = min(
        [th_sw + k * (2.0 * math.pi / 5.0) for k in range(5)],
        key=lambda a: abs(((a - math.radians(219.0) + math.pi) % (2.0 * math.pi)) - math.pi),
    )
    sw_a0, sw_a1 = best_phi - 0.17, best_phi + 0.17
    n_st = 16
    for k in range(n_st):
        t0, t1 = k / n_st, (k + 1) / n_st
        a0 = sw_a0 + t0 * (sw_a1 - sw_a0)
        a1 = sw_a0 + t1 * (sw_a1 - sw_a0)
        zt = z_s0 + t1 * (1.8 * FLOOR_HEIGHT)
        zb = zt - 0.16
        am = 0.5 * (a0 + a1)
        r_core_st = lg.get_core_radius(zt)
        r_max_st = _petal_radius_at_angle(zt, am) - 0.80
        r_in_st = r_core_st + 0.35
        r_out_st = min(r_in_st + 1.15, r_max_st)
        if r_out_st <= r_in_st + 0.45:
            continue
        r_mid_st = 0.5 * (r_in_st + r_out_st)
        p0 = (r_mid_st * math.cos(a0), r_mid_st * math.sin(a0))
        p1 = (r_mid_st * math.cos(a1), r_mid_st * math.sin(a1))
        _add_oriented_box(verts, faces, f_mats, p0, p1, r_out_st - r_in_st, zb, zt, mat_idx=3)
        _add_oriented_box(verts, faces, f_mats, p0, p1, r_out_st - r_in_st - 0.10, zt - 0.05, zt - 0.01, mat_idx=2)
        for rr in (r_in_st + 0.04, r_out_st - 0.04):
            g0 = (rr * math.cos(a0), rr * math.sin(a0))
            g1 = (rr * math.cos(a1), rr * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.06, zt - 0.22, zt + 0.02, mat_idx=0)
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.03, zt, zt + 0.96, mat_idx=1)
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.06, zt + 0.96, zt + 1.02, mat_idx=0)
    _mark_new(f0, False)

    # --- 4. L83-L86 CYLINDRICAL PANORAMIC OBSERVATION ELEVATOR IN STEEL TUBE CAGE (NNE Petal Wing k=0 Shoulder) ---
    # Tangentially offset by +0.175 rad from Petal k=0 centerline so it clears central viewing benches cleanly
    z_el_bot = 82 * FLOOR_HEIGHT          # 344.40m (L83)
    z_el_top = 86 * FLOOR_HEIGHT + 3.40   # 364.60m (L86 Crown overhead headframe)
    phi_el = lg.get_twist_angle(352.8) + 0.175
    r_cage = 0.60
    r_cab = 0.48
    # Fit cage footprint (r_bound=0.70m including hoops & headframe beam) strictly inside twisting envelope across L83..L86
    _el_zs = (z_el_bot, 83 * FLOOR_HEIGHT, 352.8, 85 * FLOOR_HEIGHT, 86 * FLOOR_HEIGHT, z_el_top)
    _el_angs = [i * (2.0 * math.pi / 24.0) for i in range(24)]
    r_el_mid = 9.45
    for _step in range(32):
        _r_cand = 10.25 - 0.05 * _step
        _cx_t = _r_cand * math.cos(phi_el)
        _cy_t = _r_cand * math.sin(phi_el)
        if all(
            math.hypot(_cx_t + 0.70 * math.cos(_a), _cy_t + 0.70 * math.sin(_a))
            <= _petal_radius_at_angle(_zz, math.atan2(_cy_t + 0.70 * math.sin(_a), _cx_t + 0.70 * math.cos(_a))) - 0.18
            for _zz in _el_zs
            for _a in _el_angs
        ):
            r_el_mid = _r_cand
            break
    cx_el = r_el_mid * math.cos(phi_el)
    cy_el = r_el_mid * math.sin(phi_el)

    f_el_flat = len(faces)
    # 6 vertical steel perimeter cage posts + horizontal ring hoops every floor/mid-tier
    for p_i in range(6):
        ang_p = phi_el + p_i * (2.0 * math.pi / 6.0)
        px = cx_el + r_cage * math.cos(ang_p)
        py = cy_el + r_cage * math.sin(ang_p)
        _add_box(verts, faces, f_mats, px - 0.035, px + 0.035, py - 0.035, py + 0.035, z_el_bot, z_el_top, mat_idx=4)

    # Opposite vertical elevator T-guide rails on inner/tangential sides
    for sgn in (-1.0, 1.0):
        ang_g = phi_el + sgn * 0.5 * math.pi
        gx = cx_el + (r_cage - 0.05) * math.cos(ang_g)
        gy = cy_el + (r_cage - 0.05) * math.sin(ang_g)
        _add_box(verts, faces, f_mats, gx - 0.025, gx + 0.025, gy - 0.025, gy + 0.025, z_el_bot, z_el_top - 0.15, mat_idx=0)
        # Dual steel hoist ropes running down guide side
        rx = cx_el + (r_cage - 0.11) * math.cos(ang_g + 0.14 * sgn)
        ry = cy_el + (r_cage - 0.11) * math.sin(ang_g + 0.14 * sgn)
        _add_box(verts, faces, f_mats, rx - 0.008, rx + 0.008, ry - 0.008, ry + 0.008, z_el_bot + 0.5, z_el_top - 0.25, mat_idx=4)

    # Ring hoops (landing thresholds + mid-height stiffening rings + top traction crown)
    n_seg_ring = 16
    ring_zs = [z_el_bot + 0.05, 83 * FLOOR_HEIGHT + 0.05, 84 * FLOOR_HEIGHT + 0.05, 85 * FLOOR_HEIGHT + 0.05, 86 * FLOOR_HEIGHT + 0.05, 86 * FLOOR_HEIGHT + 1.85, z_el_top - 0.12]
    for zr in ring_zs:
        is_crown_ring = zr > 86 * FLOOR_HEIGHT + 1.0
        for s in range(n_seg_ring):
            a0 = 2.0 * math.pi * (s / n_seg_ring)
            a1 = 2.0 * math.pi * ((s + 1) / n_seg_ring)
            q0 = (cx_el + r_cage * math.cos(a0), cy_el + r_cage * math.sin(a0))
            q1 = (cx_el + r_cage * math.cos(a1), cy_el + r_cage * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, q0, q1, 0.065 if is_crown_ring else 0.055, zr - 0.04, zr + 0.04, mat_idx=4 if is_crown_ring else 0)

    # Overhead crosshead traction beam & drive motor barrel at shaft crown
    _add_oriented_box(
        verts, faces, f_mats,
        (cx_el - r_cage * math.cos(phi_el + 0.5 * math.pi), cy_el - r_cage * math.sin(phi_el + 0.5 * math.pi)),
        (cx_el + r_cage * math.cos(phi_el + 0.5 * math.pi), cy_el + r_cage * math.sin(phi_el + 0.5 * math.pi)),
        0.18, z_el_top - 0.28, z_el_top + 0.04, mat_idx=4,
    )
    _add_box(verts, faces, f_mats, cx_el - 0.18, cx_el + 0.18, cy_el - 0.18, cy_el + 0.18, z_el_top - 0.45, z_el_top - 0.18, mat_idx=7)
    _mark_new(f_el_flat, False)

    # Curved clear glass shaft enclosure panels & cylindrical panoramic cab parked at L84 (+349.6m..+352.3m)
    f_el_smooth = len(faces)
    for z_lo, z_hi in ((82 * FLOOR_HEIGHT + 0.10, 86 * FLOOR_HEIGHT + 1.80),):
        for s in range(n_seg_ring):
            # Leave radial doorway notch facing the core on the landing sector
            ang_mid = 2.0 * math.pi * ((s + 0.5) / n_seg_ring)
            d_core = abs(math.atan2(math.sin(ang_mid - (phi_el + math.pi)), math.cos(ang_mid - (phi_el + math.pi))))
            if d_core < 0.45:
                continue
            a0 = 2.0 * math.pi * (s / n_seg_ring)
            a1 = 2.0 * math.pi * ((s + 1) / n_seg_ring)
            g0 = (cx_el + (r_cage - 0.025) * math.cos(a0), cy_el + (r_cage - 0.025) * math.sin(a0))
            g1 = (cx_el + (r_cage - 0.025) * math.cos(a1), cy_el + (r_cage - 0.025) * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, g0, g1, 0.018, z_lo, z_hi, mat_idx=1)

    z_cab0 = 83 * FLOOR_HEIGHT + 1.00   # +349.60m (suspended in clear panoramic view)
    z_cab1 = z_cab0 + 2.55              # +352.15m
    for s in range(n_seg_ring):
        a0 = 2.0 * math.pi * (s / n_seg_ring)
        a1 = 2.0 * math.pi * ((s + 1) / n_seg_ring)
        c0 = (cx_el + r_cab * math.cos(a0), cy_el + r_cab * math.sin(a0))
        c1 = (cx_el + r_cab * math.cos(a1), cy_el + r_cab * math.sin(a1))
        # Brushed stainless cab floor skirt & upper header drum
        _add_oriented_box(verts, faces, f_mats, c0, c1, 0.06, z_cab0, z_cab0 + 0.34, mat_idx=7)
        _add_oriented_box(verts, faces, f_mats, c0, c1, 0.06, z_cab1 - 0.32, z_cab1, mat_idx=7)
        # Curved panoramic cabin glass wall + interior warm ceiling halo
        _add_oriented_box(verts, faces, f_mats, c0, c1, 0.022, z_cab0 + 0.34, z_cab1 - 0.32, mat_idx=1)
        l0 = (cx_el + (r_cab - 0.08) * math.cos(a0), cy_el + (r_cab - 0.08) * math.sin(a0))
        l1 = (cx_el + (r_cab - 0.08) * math.cos(a1), cy_el + (r_cab - 0.08) * math.sin(a1))
        _add_oriented_box(verts, faces, f_mats, l0, l1, 0.04, z_cab1 - 0.36, z_cab1 - 0.30, mat_idx=2)
    _mark_new(f_el_smooth, True)

    mesh = _create_multi_mat_mesh("Mesh_Lakhta_Observation_Deck", verts, faces, f_mats, mat_list, smooth_mask=smooth_flags)
    obj = _link_mesh_object("Lakhta_Interior_Observation_Deck", mesh, collection=col)
    obj["zone"] = "OBSERVATION_L83_L86"
    return obj


def build_spire_framing(parent_col, mats: dict) -> bpy.types.Object:
    """
    Constructs the high-altitude Spire Steel Spaceframe, Annular Maintenance Catwalks & Bracing (L87..+449.0m):
    - L87-L88 (+361.2m..+377.35m) 10 circular steel columns & L88 structural transition ring slab
    - 5 helical Ø1020mm tubular columns (+377.35m..+419.5m) with star ring girders,
      dense Tip-to-Valley and Core-to-Perimeter diagonal K/X-bracing struts visible through
      `Lakhta_Spire_Crown_Louver_Glazing`, and 6 multi-tier annular steel maintenance catwalk
      bridges with double guardrails, toe-kick curbs & inter-tier access stairs
    - Internal spiral maintenance stair & guarded rest platforms hugging the Ø1420mm mast (+420m..+449m)
    """
    col = _get_or_create_collection("Lakhta_Interior_Spire", parent_col)
    mat_list = [
        mats["steel_spire"],            # 0: helical Ø1020mm columns & primary spaceframe tubes
        mats["steel_beam"],             # 1: structural I-beams, diagonal bracing, toe-kicks
        mats["brushed_stainless"],      # 2: maintenance catwalk guardrails, stanchions & ladder
        mats["interior_lighting"],      # 3: architectural ring, vertical mast & work uplights (Emission_Controller)
        mats["hall_rigging_steel"],     # 4: L89 BMU dual crane rails, 8.4m bolted collars & +449m ring gussets
        mats["watermist_pipe_red"],     # 5: spire fire-standpipe & BMU crane accents
        mats["catwalk_grating_steel"],  # 6: galvanized open-cell bar-grate catwalk decking (`#92`)
    ]
    verts, faces, f_mats, smooth_flags = [], [], [], []

    def _mark_new(start_idx: int, is_smooth: bool):
        smooth_flags.extend([is_smooth] * (len(faces) - start_idx))

    z_86 = NUM_FLOORS * FLOOR_HEIGHT          # 361.20m
    z_88 = getattr(lg, "L88_ELEVATION", 377.35)

    # --- 1. L87-L88 TRANSITION ZONE (+361.2m to +377.35m): 10 circular columns + star-contoured L88 deck ---
    f0 = len(faces)
    for k in range(10):
        ang_b = lg.get_twist_angle(z_86) + k * (math.pi / 5.0)
        ang_t = lg.get_twist_angle(z_88) + k * (math.pi / 5.0)
        rb_env = _petal_radius_at_angle(z_86, ang_b)
        rt_env = _petal_radius_at_angle(z_88, ang_t)
        rb = rb_env - (1.25 if k % 2 == 0 else 0.70)
        rt = rt_env - (1.05 if k % 2 == 0 else 0.65)
        _add_tube_segment(
            verts, faces, f_mats,
            (rb * math.cos(ang_b), rb * math.sin(ang_b), z_86),
            (rt * math.cos(ang_t), rt * math.sin(ang_t), z_88),
            radius=0.26, sides=8, mat_idx=0,
        )
        # Diagonal stabilization struts across upper L87-88 crown bay (+369..+377.35m)
        kn = (k + 1) % 10
        ang_tn = lg.get_twist_angle(z_88) + kn * (math.pi / 5.0)
        rtn = _petal_radius_at_angle(z_88, ang_tn) - (1.05 if kn % 2 == 0 else 0.65)
        z_mid87 = 369.5
        ang_mb = lg.get_twist_angle(z_mid87) + k * (math.pi / 5.0)
        rmb = _petal_radius_at_angle(z_mid87, ang_mb) - (1.15 if k % 2 == 0 else 0.68)
        _add_tube_segment(
            verts, faces, f_mats,
            (rmb * math.cos(ang_mb), rmb * math.sin(ang_mb), z_mid87),
            (rtn * math.cos(ang_tn), rtn * math.sin(ang_tn), z_88),
            radius=0.10, sides=6, mat_idx=1,
        )
    _mark_new(f0, True)

    # Heavy L88 Structural Transition Ring Platform (+377.35m) hugging star valleys cleanly
    f0 = len(faces)
    th88 = lg.get_twist_angle(z_88)
    for k in range(10):
        a0 = th88 + k * (math.pi / 5.0)
        a1 = th88 + (k + 1) * (math.pi / 5.0)
        r0 = _petal_radius_at_angle(z_88, a0) - (1.05 if k % 2 == 0 else 0.65)
        r1 = _petal_radius_at_angle(z_88, a1) - (1.05 if (k + 1) % 2 == 0 else 0.65)
        p0 = (r0 * math.cos(a0), r0 * math.sin(a0))
        p1 = (r1 * math.cos(a1), r1 * math.sin(a1))
        _add_i_beam(verts, faces, f_mats, p0, p1, z_88 - 0.75, z_88, flange_w=0.32, flange_t=0.045, web_t=0.045, mat_idx=1, add_stiffeners=False)
        c0 = (2.20 * math.cos(a0), 2.20 * math.sin(a0))
        _add_i_beam(verts, faces, f_mats, c0, p0, z_88 - 0.68, z_88, flange_w=0.26, flange_t=0.04, web_t=0.04, mat_idx=1, add_stiffeners=False)

    # --- 1B. L89 DUAL CONCENTRIC RING BMU MANIPULATOR RAILS & CRANE BOGIE (+377.45m..+380.2m, `habr_450836_level89_bmu_manipulator_cad.jpeg`) ---
    z_rail_b = z_88 + 0.08
    z_rail_t = z_rail_b + 0.34
    _, r_val_89 = lg.get_radii(z_rail_t)
    r_rail_out = max(2.80, r_val_89 - 0.75)
    r_rail_in = max(1.75, r_rail_out - 0.96)
    n_rail = 20
    th89 = lg.get_twist_angle(z_rail_b)
    for si in range(n_rail):
        a0 = th89 + si * (2.0 * math.pi / n_rail)
        a1 = th89 + (si + 1) * (2.0 * math.pi / n_rail)
        for rr in (r_rail_in, r_rail_out):
            rp0 = (rr * math.cos(a0), rr * math.sin(a0))
            rp1 = (rr * math.cos(a1), rr * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, rp0, rp1, 0.16, z_rail_b + 0.08, z_rail_t, mat_idx=4)
        if si % 2 == 0:
            # Radial cross-sleeper ties supporting twin circular BMU rails
            s_in = ((r_rail_in - 0.12) * math.cos(a0), (r_rail_in - 0.12) * math.sin(a0))
            s_out = ((r_rail_out + 0.12) * math.cos(a0), (r_rail_out + 0.12) * math.sin(a0))
            _add_oriented_box(verts, faces, f_mats, s_in, s_out, 0.14, z_rail_b, z_rail_b + 0.10, mat_idx=4)

    # Articulated wheeled BMU carriage bogie + stowed telescoping crane boom into Wing k=0 (safely <= r_tip - 1.2m)
    ang_bmu = th89
    r_bmu_mid = 0.5 * (r_rail_in + r_rail_out)
    r_tip_89, _ = lg.get_radii(379.8)
    r_boom_end = min(r_tip_89 - 1.25, r_rail_out + 2.10)
    bx_m, by_m = r_bmu_mid * math.cos(ang_bmu), r_bmu_mid * math.sin(ang_bmu)
    _add_box(verts, faces, f_mats, bx_m - 0.52, bx_m + 0.52, by_m - 0.52, by_m + 0.52, z_rail_t, z_rail_t + 0.65, mat_idx=4)
    _add_box(verts, faces, f_mats, bx_m - 0.34, bx_m + 0.34, by_m - 0.34, by_m + 0.34, z_rail_t + 0.65, z_rail_t + 1.35, mat_idx=5)
    p_pivot = (bx_m, by_m, z_rail_t + 1.25)
    p_elbow = ((r_bmu_mid + 0.90) * math.cos(ang_bmu), (r_bmu_mid + 0.90) * math.sin(ang_bmu), z_rail_t + 2.35)
    p_tip = (r_boom_end * math.cos(ang_bmu), r_boom_end * math.sin(ang_bmu), z_rail_t + 2.05)
    _add_tube_segment(verts, faces, f_mats, p_pivot, p_elbow, radius=0.11, sides=6, mat_idx=4)
    _add_tube_segment(verts, faces, f_mats, p_elbow, p_tip, radius=0.08, sides=6, mat_idx=4)
    # Suspended facade gondola cradle & twin steel hoist cables hanging below stowed boom tip
    gx_t, gy_t = p_tip[0], p_tip[1]
    _add_tube_segment(verts, faces, f_mats, (gx_t, gy_t - 0.25, p_tip[2]), (gx_t, gy_t - 0.25, p_tip[2] - 1.15), radius=0.015, sides=6, mat_idx=2)
    _add_tube_segment(verts, faces, f_mats, (gx_t, gy_t + 0.25, p_tip[2]), (gx_t, gy_t + 0.25, p_tip[2] - 1.15), radius=0.015, sides=6, mat_idx=2)
    _add_box(verts, faces, f_mats, gx_t - 0.26, gx_t + 0.26, gy_t - 0.42, gy_t + 0.42, p_tip[2] - 1.70, p_tip[2] - 1.15, mat_idx=2)
    _mark_new(f0, False)

    # --- 2. ZONE 2: HELICAL COLUMNS Ø1020mm, SPACEFRAME BRACING & ANNULAR CATWALKS (+377.35m..+419.5m) ---
    z_sp_top = 419.5
    n_tiers = 10
    dz_sp = (z_sp_top - z_88) / n_tiers

    def _corner_pt(z_val, k_idx):
        th = lg.get_twist_angle(z_val) + k_idx * (2.0 * math.pi / 5.0)
        r_tip, _ = lg.get_radii(z_val)
        r_safe = max(0.85, r_tip - 0.95)
        return (r_safe * math.cos(th), r_safe * math.sin(th), z_val)

    def _valley_pt(z_val, k_idx):
        th = lg.get_twist_angle(z_val) + k_idx * (2.0 * math.pi / 5.0) + math.pi / 5.0
        _, r_val = lg.get_radii(z_val)
        r_safe = max(0.65, r_val - 0.55)
        return (r_safe * math.cos(th), r_safe * math.sin(th), z_val)

    def _core_pt(z_val, r_ring, k_idx, half_step=False):
        th = lg.get_twist_angle(z_val) + k_idx * (2.0 * math.pi / 5.0) + (math.pi / 5.0 if half_step else 0.0)
        return (r_ring * math.cos(th), r_ring * math.sin(th), z_val)

    def _add_catwalk_ring(z_cw: float, r_mid: float, width: float, spurs_to_tips: bool = True, sides: int = 10):
        """Builds an annular/pentagonal steel catwalk walkway deck with toe-kicks & double tubular guardrails."""
        th_cw = lg.get_twist_angle(z_cw)
        _, r_val_cw = lg.get_radii(z_cw)
        r_mid_safe = min(r_mid, max(0.85, r_val_cw - width * 0.5 - 0.45))
        r_in_e = max(0.75, r_mid_safe - width * 0.5)
        r_out_e = r_mid_safe + width * 0.5

        # Flat grating deck + perimeter toe-kick curbs
        f_d0 = len(faces)
        for si in range(sides):
            a0 = th_cw + si * (2.0 * math.pi / sides)
            a1 = th_cw + (si + 1) * (2.0 * math.pi / sides)
            p0 = (r_mid_safe * math.cos(a0), r_mid_safe * math.sin(a0))
            p1 = (r_mid_safe * math.cos(a1), r_mid_safe * math.sin(a1))
            _add_oriented_box(verts, faces, f_mats, p0, p1, width, z_cw - 0.08, z_cw, mat_idx=6)
            for rr in (r_in_e + 0.02, r_out_e - 0.02):
                k0 = (rr * math.cos(a0), rr * math.sin(a0))
                k1 = (rr * math.cos(a1), rr * math.sin(a1))
                _add_oriented_box(verts, faces, f_mats, k0, k1, 0.04, z_cw, z_cw + 0.14, mat_idx=1)
        if spurs_to_tips:
            r_tip_cw, _ = lg.get_radii(z_cw)
            r_spur_end = r_tip_cw - 1.35
            if r_spur_end > r_out_e + 0.35:
                for k_tip in range(5):
                    at = th_cw + k_tip * (2.0 * math.pi / 5.0)
                    s0 = ((r_out_e - 0.05) * math.cos(at), (r_out_e - 0.05) * math.sin(at))
                    s1 = (r_spur_end * math.cos(at), r_spur_end * math.sin(at))
                    _add_oriented_box(verts, faces, f_mats, s0, s1, 0.62, z_cw - 0.08, z_cw, mat_idx=6)
        _mark_new(f_d0, False)

        # Tubular steel double guardrails & stanchion posts (smooth shaded, crisp silhouette through louvers!)
        f_g0 = len(faces)
        for si in range(sides):
            a0 = th_cw + si * (2.0 * math.pi / sides)
            a1 = th_cw + (si + 1) * (2.0 * math.pi / sides)
            for rr in (r_in_e + 0.03, r_out_e - 0.03):
                q0_xy = (rr * math.cos(a0), rr * math.sin(a0))
                q1_xy = (rr * math.cos(a1), rr * math.sin(a1))
                # Vertical stanchion post at vertex a0
                _add_tube_segment(verts, faces, f_mats, (q0_xy[0], q0_xy[1], z_cw), (q0_xy[0], q0_xy[1], z_cw + 1.08), radius=0.028, sides=6, mat_idx=2)
                # Mid-rail (+0.54m) & Top Handrail (+1.06m)
                _add_tube_segment(verts, faces, f_mats, (q0_xy[0], q0_xy[1], z_cw + 0.54), (q1_xy[0], q1_xy[1], z_cw + 0.54), radius=0.024, sides=6, mat_idx=2)
                _add_tube_segment(verts, faces, f_mats, (q0_xy[0], q0_xy[1], z_cw + 1.06), (q1_xy[0], q1_xy[1], z_cw + 1.06), radius=0.030, sides=6, mat_idx=2)
        if spurs_to_tips:
            r_tip_cw, _ = lg.get_radii(z_cw)
            r_spur_end = r_tip_cw - 1.35
            if r_spur_end > r_out_e + 0.35:
                for k_tip in range(5):
                    at = th_cw + k_tip * (2.0 * math.pi / 5.0)
                    ux, uy = math.cos(at), math.sin(at)
                    nx, ny = -uy * 0.28, ux * 0.28
                    for side_sgn in (-1.0, +1.0):
                        sp_a = (ux * (r_out_e - 0.04) + nx * side_sgn, uy * (r_out_e - 0.04) + ny * side_sgn)
                        sp_b = (ux * r_spur_end + nx * side_sgn, uy * r_spur_end + ny * side_sgn)
                        _add_tube_segment(verts, faces, f_mats, (sp_b[0], sp_b[1], z_cw), (sp_b[0], sp_b[1], z_cw + 1.08), radius=0.026, sides=6, mat_idx=2)
                        _add_tube_segment(verts, faces, f_mats, (sp_a[0], sp_a[1], z_cw + 0.54), (sp_b[0], sp_b[1], z_cw + 0.54), radius=0.022, sides=6, mat_idx=2)
                        _add_tube_segment(verts, faces, f_mats, (sp_a[0], sp_a[1], z_cw + 1.06), (sp_b[0], sp_b[1], z_cw + 1.06), radius=0.026, sides=6, mat_idx=2)
                    # End safety rail closing spur bridge
                    e_l = (ux * r_spur_end - nx, uy * r_spur_end - ny)
                    e_r = (ux * r_spur_end + nx, uy * r_spur_end + ny)
                    _add_tube_segment(verts, faces, f_mats, (e_l[0], e_l[1], z_cw + 0.54), (e_r[0], e_r[1], z_cw + 0.54), radius=0.022, sides=6, mat_idx=2)
                    _add_tube_segment(verts, faces, f_mats, (e_l[0], e_l[1], z_cw + 1.06), (e_r[0], e_r[1], z_cw + 1.06), radius=0.026, sides=6, mat_idx=2)
        _mark_new(f_g0, True)

    catwalk_tiers = (0, 2, 4, 6, 8)
    for s in range(n_tiers):
        zb = z_88 + s * dz_sp
        zt = zb + dz_sp
        r_cb = max(0.85, 2.05 * (1.0 - 0.58 * (s / n_tiers)))
        r_ct = max(0.85, 2.05 * (1.0 - 0.58 * ((s + 1) / n_tiers)))

        f_tr0 = len(faces)
        for k in range(5):
            kn = (k + 1) % 5
            pb = _corner_pt(zb, k)
            pt = _corner_pt(zt, k)
            pbn = _corner_pt(zb, kn)
            ptn = _corner_pt(zt, kn)
            vb = _valley_pt(zb, k)
            vt = _valley_pt(zt, k)
            cb = _core_pt(zb, r_cb, k)
            ct = _core_pt(zt, r_ct, k)
            cbn = _core_pt(zb, r_cb, kn)
            ctn = _core_pt(zt, r_ct, kn)

            # Ø1020mm tubular column segment at petal tip (radius 0.51m tapering cleanly near top)
            r_col = 0.51 * (1.0 - 0.45 * (s / n_tiers))
            _add_tube_segment(verts, faces, f_mats, pb, pt, radius=r_col, sides=10, mat_idx=0)
            # Inner valley vertical tie column hugging skin pinch
            _add_tube_segment(verts, faces, f_mats, vb, vt, radius=0.18 * (1.0 - 0.35 * (s / n_tiers)), sides=8, mat_idx=1)
            # Central spire maintenance truss core column
            _add_tube_segment(verts, faces, f_mats, cb, ct, radius=0.12, sides=6, mat_idx=1)

            # Star-contoured horizontal ring girders: Tip k -> Valley k -> Tip k+1 + inner core ring
            _add_tube_segment(verts, faces, f_mats, pt, vt, radius=0.16, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, vt, ptn, radius=0.16, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, ct, ctn, radius=0.11, sides=6, mat_idx=1)

            # Full Tip-to-Valley faceted X-bracing & Core-to-Perimeter diagonal steel K-braces
            r_x = 0.115 * (1.0 - 0.35 * (s / n_tiers))
            _add_tube_segment(verts, faces, f_mats, pb, vt, radius=r_x, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, vb, pt, radius=r_x, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, vb, ptn, radius=r_x, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, pbn, vt, radius=r_x, sides=6, mat_idx=1)

            # Radial tie-beam + vertical-plane diagonal bracing connecting inner ring to outer perimeter star
            _add_tube_segment(verts, faces, f_mats, ct, pt, radius=0.10, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, cb, pt, radius=0.075, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, pb, ct, radius=0.075, sides=6, mat_idx=1)
            _add_tube_segment(verts, faces, f_mats, cb, ctn, radius=0.07, sides=6, mat_idx=1)

            # Bolted 8.4m bay flanged splice collars + radial gusset ribs on Ø1020mm helical columns (`habr_409937_spire_ring_beams_8400mm_bracing.jpeg`)
            if s in (2, 4, 6, 8):
                r_flange = min(r_col + 0.16, 0.64)
                ang_node = math.atan2(pt[1], pt[0])
                r_node_xy = math.hypot(pt[0], pt[1])
                r_env_node = _petal_radius_at_angle(zt, ang_node)
                # Ensure flanged collar stays strictly inside envelope
                if r_node_xy + r_flange <= r_env_node - 0.14:
                    _add_tube_segment(
                        verts, faces, f_mats,
                        (pt[0], pt[1], zt - 0.16), (pt[0], pt[1], zt + 0.16),
                        radius=r_flange, sides=8, mat_idx=4,
                    )
                    for g_k in range(6):
                        ga = ang_node + g_k * (math.pi / 3.0)
                        gp = (pt[0] + (r_flange + 0.08) * math.cos(ga), pt[1] + (r_flange + 0.08) * math.sin(ga), zt)
                        if math.hypot(gp[0], gp[1]) <= _petal_radius_at_angle(zt, math.atan2(gp[1], gp[0])) - 0.10:
                            _add_tube_segment(verts, faces, f_mats, (pt[0], pt[1], zt - 0.24), gp, radius=0.045, sides=6, mat_idx=4)
        _mark_new(f_tr0, True)

        # Annular steel maintenance catwalk bridges + guardrails at key inspection tiers
        if s == 0:
            _add_catwalk_ring(z_88 + 0.08, r_mid=3.35, width=0.96, spurs_to_tips=True)
        if s in catwalk_tiers:
            r_cw_mid = 3.20 * (1.0 - 0.42 * (s / n_tiers))
            w_cw = max(0.68, 0.94 - 0.26 * (s / n_tiers))
            _add_catwalk_ring(zt, r_mid=r_cw_mid, width=w_cw, spurs_to_tips=True)

            # Inter-catwalk helical access stair stringer + treads connecting tier s -> s+2
            if (s + 2) in catwalk_tiers:
                z_next_cw = z_88 + (s + 3) * dz_sp
                a_st0 = lg.get_twist_angle(zt) + (s * 0.4) * (2.0 * math.pi / 5.0)
                a_st1 = a_st0 + 1.15
                n_steps_cw = 18
                f_st0 = len(faces)
                r_st_cw = max(1.15, r_cw_mid - 0.55)
                for si in range(n_steps_cw):
                    u0, u1 = si / n_steps_cw, (si + 1) / n_steps_cw
                    aa0, aa1 = a_st0 + u0 * (a_st1 - a_st0), a_st0 + u1 * (a_st1 - a_st0)
                    zz = zt + u1 * (z_next_cw - zt)
                    sp0 = (r_st_cw * math.cos(aa0), r_st_cw * math.sin(aa0))
                    sp1 = (r_st_cw * math.cos(aa1), r_st_cw * math.sin(aa1))
                    _add_oriented_box(verts, faces, f_mats, sp0, sp1, 0.52, zz - 0.04, zz, mat_idx=2)
                _mark_new(f_st0, False)

                # Side stair handrails
                f_sr0 = len(faces)
                for dr in (-0.24, +0.24):
                    p_lo = ((r_st_cw + dr) * math.cos(a_st0), (r_st_cw + dr) * math.sin(a_st0), zt + 0.95)
                    p_hi = ((r_st_cw + dr) * math.cos(a_st1), (r_st_cw + dr) * math.sin(a_st1), z_next_cw + 0.95)
                    _add_tube_segment(verts, faces, f_mats, p_lo, p_hi, radius=0.024, sides=6, mat_idx=2)
                _mark_new(f_sr0, True)
            elif s == catwalk_tiers[-1]:
                # Inward transition ladder from top catwalk (415.3m) into Zone 3 mast collar (421.0m, r <= 0.96m)
                ang_lad = lg.get_twist_angle(zt)
                f_lad0 = len(faces)
                for si in range(12):
                    u = (si + 0.5) / 12.0
                    rr_l = (r_cw_mid - 0.45) * (1.0 - u) + 0.92 * u
                    zz_l = zt + u * (421.0 - zt)
                    l0 = ((rr_l - 0.16) * math.cos(ang_lad - 0.18), (rr_l - 0.16) * math.sin(ang_lad - 0.18), zz_l)
                    l1 = ((rr_l + 0.16) * math.cos(ang_lad + 0.18), (rr_l + 0.16) * math.sin(ang_lad + 0.18), zz_l)
                    _add_tube_segment(verts, faces, f_mats, l0, l1, radius=0.024, sides=6, mat_idx=2)
                for side_off in (-0.18, +0.18):
                    p_bot_l = ((r_cw_mid - 0.45) * math.cos(ang_lad + side_off), (r_cw_mid - 0.45) * math.sin(ang_lad + side_off), zt)
                    p_top_l = (0.92 * math.cos(ang_lad + side_off), 0.92 * math.sin(ang_lad + side_off), 421.95)
                    _add_tube_segment(verts, faces, f_mats, p_bot_l, p_top_l, radius=0.028, sides=6, mat_idx=2)
                _mark_new(f_lad0, True)

        # Warm navigation / architectural uplight beacon ring at alternate spire tiers
        if s % 2 == 0:
            f_lt0 = len(faces)
            r_lt = max(0.75, 1.45 * (1.0 - 0.48 * (s / n_tiers)))
            th_lt = lg.get_twist_angle(zt)
            for k in range(5):
                a0 = th_lt + k * (2.0 * math.pi / 5.0)
                a1 = th_lt + (k + 1) * (2.0 * math.pi / 5.0)
                _add_oriented_box(
                    verts, faces, f_mats,
                    (r_lt * math.cos(a0), r_lt * math.sin(a0)),
                    (r_lt * math.cos(a1), r_lt * math.sin(a1)),
                    0.12, zt - 0.08, zt + 0.04, mat_idx=3,
                )
            _mark_new(f_lt0, False)

    # --- 3. ZONE 3: Ø1420mm CENTRAL MAST INTERNAL VERTICAL RUNG LADDER, LED STRIP & GUARDED COLLARS (+420m..+449m) ---
    # (`habr_409811_spire_central_mast_spiral_stair.jpeg` shows vertical ladder + LED strip + flanged rest collars, no spiral steps)
    f0 = len(faces)
    _add_box(verts, faces, f_mats, -0.045, +0.045, +0.54, +0.62, 420.10, 448.55, mat_idx=3)
    _mark_new(f0, False)

    # Periodic aviation & maintenance catwalk collars with open-grate decking & guardrails around mast (+421..+441.5m)
    for z_plat in (421.0, 428.0, 435.0, 441.5):
        r_ring = 0.96 if z_plat < 425.0 else (0.86 if z_plat < 438.0 else 0.78)
        f_p0 = len(faces)
        for s in range(8):
            a0 = s * (2.0 * math.pi / 8.0)
            a1 = (s + 1) * (2.0 * math.pi / 8.0)
            _add_oriented_box(
                verts, faces, f_mats,
                (r_ring * math.cos(a0), r_ring * math.sin(a0)),
                (r_ring * math.cos(a1), r_ring * math.sin(a1)),
                0.22, z_plat, z_plat + 0.08, mat_idx=6,
            )
        _mark_new(f_p0, False)

        # Compact perimeter safety guardrail around maintenance collar (stays <= 1.15m inside upper cone/louver!)
        f_pg0 = len(faces)
        r_rail_c = r_ring + 0.09
        for s in range(8):
            a0 = s * (2.0 * math.pi / 8.0)
            a1 = (s + 1) * (2.0 * math.pi / 8.0)
            q0 = (r_rail_c * math.cos(a0), r_rail_c * math.sin(a0))
            q1 = (r_rail_c * math.cos(a1), r_rail_c * math.sin(a1))
            _add_tube_segment(verts, faces, f_mats, (q0[0], q0[1], z_plat + 0.08), (q0[0], q0[1], z_plat + 1.04), radius=0.022, sides=6, mat_idx=2)
            _add_tube_segment(verts, faces, f_mats, (q0[0], q0[1], z_plat + 1.02), (q1[0], q1[1], z_plat + 1.02), radius=0.022, sides=6, mat_idx=2)
        _mark_new(f_pg0, True)

    # --- 3B. INSIDE Ø1420mm MAST: VERTICAL TWIN-STRINGER RUNG LADDER, 8-FIN STIFFENING RINGS & +449m MOUNTING FLANGE ---
    # (`habr_409811_spire_central_mast_spiral_stair.jpeg` & `habr_409811_spire_449m_top_mounting_ring.jpeg`)
    f_lad_m0 = len(faces)
    lad_y = -0.56
    for sx_l in (-0.18, +0.18):
        _add_tube_segment(verts, faces, f_mats, (sx_l, lad_y, 420.05), (sx_l, lad_y, 448.60), radius=0.024, sides=6, mat_idx=2)
    z_rung = 420.30
    while z_rung <= 448.40:
        _add_tube_segment(verts, faces, f_mats, (-0.18, lad_y, z_rung), (+0.18, lad_y, z_rung), radius=0.015, sides=6, mat_idx=2)
        z_rung += 0.38

    # 8-fin internal radial stiffening diaphragm collars every 4.0m (strictly r <= 0.68m inside Ø1420mm wall!)
    for z_df in (424.0, 428.0, 432.0, 436.0, 440.0, 444.0):
        for s in range(8):
            a0 = s * (2.0 * math.pi / 8.0)
            a1 = (s + 1) * (2.0 * math.pi / 8.0)
            _add_oriented_box(
                verts, faces, f_mats,
                (0.56 * math.cos(a0), 0.56 * math.sin(a0)),
                (0.56 * math.cos(a1), 0.56 * math.sin(a1)),
                0.18, z_df - 0.04, z_df + 0.04, mat_idx=4,
            )
            # Radial vertical gusset plate gripping mast inner shell
            _add_oriented_box(
                verts, faces, f_mats,
                (0.45 * math.cos(a0), 0.45 * math.sin(a0)),
                (0.67 * math.cos(a0), 0.67 * math.sin(a0)),
                0.035, z_df - 0.22, z_df + 0.04, mat_idx=4,
            )

    # Heavy +449.0m Octagonal Pinnacle Mounting Flange Ring with 8 Radial Gussets & Anchor Bolts (r <= 1.15m <= 1.25m limit!)
    z_top_flange = 448.85
    for s in range(8):
        a0 = s * (2.0 * math.pi / 8.0)
        a1 = (s + 1) * (2.0 * math.pi / 8.0)
        _add_oriented_box(
            verts, faces, f_mats,
            (0.86 * math.cos(a0), 0.86 * math.sin(a0)),
            (0.86 * math.cos(a1), 0.86 * math.sin(a1)),
            0.28, z_top_flange, z_top_flange + 0.18, mat_idx=4,
        )
        # 8 Radial gusset brackets & vertical anchor bolt studs gripping 13m pinnacle cone base
        _add_oriented_box(
            verts, faces, f_mats,
            (0.68 * math.cos(a0), 0.68 * math.sin(a0)),
            (1.02 * math.cos(a0), 1.02 * math.sin(a0)),
            0.055, z_top_flange - 0.42, z_top_flange, mat_idx=4,
        )
        bx_a, by_a = 0.90 * math.cos(a0), 0.90 * math.sin(a0)
        _add_tube_segment(verts, faces, f_mats, (bx_a, by_a, z_top_flange - 0.06), (bx_a, by_a, z_top_flange + 0.30), radius=0.035, sides=6, mat_idx=2)
    _mark_new(f_lad_m0, False)

    mesh = _create_multi_mat_mesh("Mesh_Lakhta_Spire_Framing", verts, faces, f_mats, mat_list, smooth_mask=smooth_flags)
    obj = _link_mesh_object("Lakhta_Interior_Spire_Framing", mesh, collection=col)
    obj["zone"] = "SPIRE_L87_L100"
    return obj


# ==============================================================================
# 7B. PHOTO-REFERENCE ARCHITECTURAL REALISM UPGRADES (ENTRANCE #13, MFB, 3F/L83)
# ==============================================================================

def build_interior_realism_upgrades(parent_col, mats: dict) -> bpy.types.Object:
    """
    Upgrades interior architectural realism in non-overlapping zones:
    1. 3F-4F Excursion & L83 Observation Deck: parametric sliced white S-curve rib
       benches, suspended sinuous warm LED ceiling ribbons, exposed dark industrial
       ceiling grids, and two-tone dark-slate / warm-stone floor tiles.
    2. -1 Subterranean Logistics Tunnel: detailed articulated cab-over semi-truck
       (grille, raked windshield, side mirrors, fuel tanks, mudguards, dual-tire
       axles & chrome hubs) + slender yellow steel twin-pipe gantry columns with
       bolted baseplates.
    All elements are placed strictly clear of CAM_03 corridors (>= 1.0m) and do not
    duplicate Entrance #13 / MFB Atrium geometry owned by lakhta_visitor_zones.py.
    """
    col = _get_or_create_collection("Lakhta_Interior_Realism_Upgrades", parent_col)
    mat_list = [
        mats["phytowall_living_green"],         # 0  living botanical wall
        mats["perforated_champagne_triangle"],  # 1  triangular champagne acoustic panels
        mats["outrigger_dark_louver"],          # 2  dark exposed ceiling grid / louvers
        mats["visitor_white_sculpt"],           # 3  white Corian benches, plinths, louvers
        mats["visitor_oak_treads"],             # 4  warm oak vortex collar ribs
        mats["visitor_dark_marble"],            # 5  dark slate floor tiles
        mats["visitor_light_terrazzo"],         # 6  warm stone floor tiles
        mats["exhibition_cobalt_blue"],         # 7  royal-blue tilted exhibition fins
        mats["brass_stanchion"],                # 8  brass stanchion posts
        mats["stanchion_navy_rope"],            # 9  navy velvet stanchion ropes
        mats["visitor_foliage_canopy"],         # 10 Ficus / botanical foliage blades
        mats["visitor_moss_emerald"],           # 11 planter moss / botanical relief
        mats["visitor_tree_bark"],              # 12 tree trunks & branches
        mats["skybridge_warm_led"],             # 13 warm 3200K recessed LED coves
        mats["interior_glass"],                 # 14 tempered glass / vortex glass
        mats["brushed_stainless"],              # 15 stainless handrails, handles & edging
        mats["schindler_port_panel"],           # 16 PORT cyan display panels
        mats["visitor_dark_slot"],              # 17 matte-black mullions, plinths & tracks
        mats["hall_rigging_steel"],             # 18 dark steel trusses & door frames
        mats.get("atrium_corian_white") or mats["visitor_white_sculpt"],   # 19 Block G satin white Corian wave islands & planters
        mats.get("atrium_ivy_mound") or mats["visitor_moss_emerald"],      # 20 Block G lush living botanical ivy mounds
        mats.get("atrium_pebble_gravel") or mats["visitor_light_terrazzo"],# 21 Block G Nordic river-pebble gravel pocket
        mats.get("atrium_smoked_glass") or mats["interior_glass"],         # 22 Block G dark-smoked laminated bridge glass
    ]

    bm = bmesh.new()

    def _mark_faces(vset, mat_idx, smooth=False):
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_idx
                f.smooth = smooth

    def _bm_box(cx, cy, cz, sx, sy, sz, rot_x=0.0, rot_y=0.0, rot_z=0.0, mat_idx=0, smooth=False):
        mat = (
            Matrix.Translation((cx, cy, cz))
            @ Matrix.Rotation(rot_z, 4, "Z")
            @ Matrix.Rotation(rot_y, 4, "Y")
            @ Matrix.Rotation(rot_x, 4, "X")
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        _mark_faces(set(ret["verts"]), mat_idx, smooth=smooth)

    def _bm_cyl(cx, cy, cz, r1, r2, depth, segs=14, rot_x=0.0, rot_y=0.0, rot_z=0.0, mat_idx=0, smooth=True):
        mat = (
            Matrix.Translation((cx, cy, cz))
            @ Matrix.Rotation(rot_z, 4, "Z")
            @ Matrix.Rotation(rot_y, 4, "Y")
            @ Matrix.Rotation(rot_x, 4, "X")
        )
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r1, radius2=r2, depth=depth, matrix=mat,
        )
        _mark_faces(set(ret["verts"]), mat_idx, smooth=smooth)

    def _bm_strut(p0, p1, wx=0.06, wy=0.06, mat_idx=0, smooth=False):
        v0, v1 = Vector(p0), Vector(p1)
        dv = v1 - v0
        L = dv.length
        if L < 1e-4:
            return
        mid = (v0 + v1) * 0.5
        quat = dv.normalized().to_track_quat("Z", "Y")
        mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4() @ Matrix.Diagonal((wx, wy, L, 1.0))
        ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        _mark_faces(set(ret["verts"]), mat_idx, smooth=smooth)

    def _catmull_rom(ctrl_pts, sub=8):
        pts = [Vector(p) for p in ctrl_pts]
        if len(pts) < 2:
            return pts
        ext = [pts[0] - (pts[1] - pts[0])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
        out = []
        for i in range(1, len(ext) - 2):
            p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
            for s in range(sub):
                t = s / sub
                t2, t3 = t * t, t * t * t
                out.append(0.5 * (
                    (2.0 * p1)
                    + (-p0 + p2) * t
                    + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                    + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
                ))
        out.append(pts[-1])
        return out

    def _bm_ribbon(pts, half_w, z0, z1, mat_wall, mat_led=None, led_h=0.05, smooth=True):
        n = len(pts)
        if n < 2:
            return
        rings_b, rings_t = [], []
        for i, p in enumerate(pts):
            if i == 0:
                t = (pts[1] - pts[0]).xy
            elif i == n - 1:
                t = (pts[-1] - pts[-2]).xy
            else:
                t = (pts[i + 1] - pts[i - 1]).xy
            if t.length < 1e-6:
                t = Vector((1.0, 0.0))
            else:
                t.normalize()
            nrm = Vector((-t.y, t.x))
            zb = z0[i] if isinstance(z0, list) else z0
            zt = z1[i] if isinstance(z1, list) else z1
            l0 = Vector((p.x - nrm.x * half_w, p.y - nrm.y * half_w, zb))
            r0 = Vector((p.x + nrm.x * half_w, p.y + nrm.y * half_w, zb))
            l1 = Vector((p.x - nrm.x * half_w, p.y - nrm.y * half_w, zt))
            r1 = Vector((p.x + nrm.x * half_w, p.y + nrm.y * half_w, zt))
            rings_b.append((bm.verts.new(l0), bm.verts.new(r0)))
            rings_t.append((bm.verts.new(l1), bm.verts.new(r1)))
        for i in range(n - 1):
            b0l, b0r = rings_b[i]
            b1l, b1r = rings_b[i + 1]
            t0l, t0r = rings_t[i]
            t1l, t1r = rings_t[i + 1]
            for quad in (
                (b0l, b1l, t1l, t0l),
                (b0r, t0r, t1r, b1r),
                (t0l, t1l, t1r, t0r),
                (b0r, b1r, b1l, b0l),
            ):
                f = bm.faces.new(quad)
                f.material_index = mat_wall
                f.smooth = smooth
        for cap in (
            (rings_b[0][0], rings_t[0][0], rings_t[0][1], rings_b[0][1]),
            (rings_b[-1][1], rings_t[-1][1], rings_t[-1][0], rings_b[-1][0]),
        ):
            f = bm.faces.new(cap)
            f.material_index = mat_wall
            f.smooth = smooth
        if mat_led is not None:
            for i in range(n - 1):
                p0, p1 = pts[i], pts[i + 1]
                zb = z0[i] if isinstance(z0, list) else z0
                _bm_strut((p0.x, p0.y, zb + led_h * 0.5), (p1.x, p1.y, zb + led_h * 0.5),
                          wx=half_w * 1.85, wy=led_h, mat_idx=mat_led, smooth=False)

    def _bm_leaf_blade(xform, length, width, droop, mat_idx):
        """Creates a gracefully arched 2-segment lanceolate botanical leaf blade (zero icosphere blobs)."""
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

    def _bm_quad_ring_strip(ring_a, ring_b, mat_idx, smooth=True, cap_start=False, cap_end=False):
        n_r = len(ring_a)
        for i_r in range(n_r):
            in_r = (i_r + 1) % n_r
            fq = bm.faces.new((ring_a[i_r], ring_b[i_r], ring_b[in_r], ring_a[in_r]))
            fq.material_index = mat_idx
            fq.smooth = smooth
        if cap_start and n_r >= 3:
            fs = bm.faces.new(tuple(reversed(ring_a)))
            fs.material_index = mat_idx
            fs.smooth = False
        if cap_end and n_r >= 3:
            fe = bm.faces.new(tuple(ring_b))
            fe.material_index = mat_idx
            fe.smooth = False

    def _bm_loft_branch(pts, radii, segs, mat_idx, flute_amp=0.0):
        n_p = len(pts)
        if n_p < 2:
            return
        rings = []
        for i_p in range(n_p):
            p = Vector(pts[i_p])
            p_prev = Vector(pts[max(0, i_p - 1)])
            p_next = Vector(pts[min(n_p - 1, i_p + 1)])
            tang = p_next - p_prev
            tang = Vector((0.0, 0.0, 1.0)) if tang.length < 1e-6 else tang.normalized()
            ref = Vector((1.0, 0.0, 0.0)) if abs(tang.x) < 0.85 else Vector((0.0, 1.0, 0.0))
            u_ax = tang.cross(ref).normalized()
            v_ax = tang.cross(u_ax).normalized()
            rad = radii[i_p]
            ring = []
            for s_i in range(segs):
                a = (s_i / segs) * 2.0 * math.pi
                flute = 1.0 + flute_amp * math.sin(5.0 * a + i_p * 0.6)
                rr = max(0.005, rad * flute)
                ring.append(bm.verts.new(p + u_ax * (rr * math.cos(a)) + v_ax * (rr * math.sin(a))))
            rings.append(ring)
        for i_p in range(n_p - 1):
            _bm_quad_ring_strip(rings[i_p], rings[i_p + 1], mat_idx, smooth=True, cap_start=(i_p == 0), cap_end=(i_p == n_p - 2))

    def _bm_ficus_tree(cx, cy, z0, height, bark_idx, leaf_idx, leaf_alt_idx, seed=0.0, canopy_scale=1.0):
        """
        Sculpts a refined architectural Ficus Amstel King indoor atrium tree (ref_g_03 / ref_g_04):
        - Flared fluted multi-stem trunk splitting into 6 ascending curved primary limbs -> 18 forked
          secondary branches -> 36 fine crown twigs + ~460 delicate arched lanceolate leaf blades!
        - ZERO icosphere / clay blobs!
        """
        h = height
        tr_pts = [
            (cx, cy, z0),
            (cx + 0.014 * h * math.cos(seed), cy + 0.014 * h * math.sin(seed), z0 + 0.22 * h),
            (cx - 0.008 * h * math.sin(seed), cy + 0.016 * h * math.cos(seed), z0 + 0.44 * h),
        ]
        _bm_loft_branch(tr_pts, [0.036 * h, 0.023 * h, 0.015 * h], segs=9, mat_idx=bark_idx, flute_amp=0.09)
        for st_i in range(2):
            sa = seed * 1.7 + st_i * 2.55
            s_pts = [
                (cx + math.cos(sa) * 0.018 * h, cy + math.sin(sa) * 0.018 * h, z0),
                (cx + math.cos(sa) * 0.044 * h, cy + math.sin(sa) * 0.044 * h, z0 + 0.26 * h),
                (cx + math.cos(sa) * 0.072 * h, cy + math.sin(sa) * 0.072 * h, z0 + 0.47 * h),
            ]
            _bm_loft_branch(s_pts, [0.016 * h, 0.011 * h, 0.007 * h], segs=7, mat_idx=bark_idx)

        trunk_top = Vector(tr_pts[-1])
        foliage_nodes = []
        n_boughs = 6
        for k in range(n_boughs):
            ang = seed * 1.15 + k * (2.0 * math.pi / n_boughs)
            ca, sa = math.cos(ang), math.sin(ang)
            sp_k = (0.18 + 0.045 * ((k + int(seed * 3)) % 3)) * h * canopy_scale
            p0 = trunk_top + Vector((ca * 0.012 * h, sa * 0.012 * h, -0.02 * h))
            p1 = trunk_top + Vector((ca * sp_k * 0.55, sa * sp_k * 0.55, (0.16 + 0.03 * (k % 2)) * h))
            p2 = trunk_top + Vector((ca * sp_k, sa * sp_k, (0.29 + 0.04 * (k % 2)) * h))
            _bm_loft_branch([p0, p1, p2], [0.013 * h, 0.009 * h, 0.005 * h], segs=6, mat_idx=bark_idx)
            foliage_nodes.append((p1 + Vector((0.0, 0.0, 0.04 * h)), ang, 0.88))

            for fork_s in (-0.48, +0.50):
                ang2 = ang + fork_s
                ca2, sa2 = math.cos(ang2), math.sin(ang2)
                f_mid = p2 + Vector((ca2 * 0.068 * h * canopy_scale, sa2 * 0.068 * h * canopy_scale, 0.095 * h))
                f_tip = p2 + Vector((ca2 * 0.135 * h * canopy_scale, sa2 * 0.135 * h * canopy_scale, 0.17 * h))
                _bm_loft_branch([p2, f_mid, f_tip], [0.0055 * h, 0.0038 * h, 0.0022 * h], segs=5, mat_idx=bark_idx)
                foliage_nodes.append((f_mid, ang2, 0.95))
                foliage_nodes.append((f_tip, ang2, 1.06))

        for c_k in range(5):
            ac = seed * 0.9 + c_k * (2.0 * math.pi / 5.0)
            r_c = (0.055 + 0.048 * (c_k % 2)) * h * canopy_scale
            ap1 = trunk_top + Vector((math.cos(ac) * r_c * 0.6, math.sin(ac) * r_c * 0.6, 0.27 * h))
            ap2 = trunk_top + Vector((math.cos(ac) * r_c, math.sin(ac) * r_c, (0.45 + 0.05 * (c_k % 2)) * h))
            _bm_loft_branch([trunk_top, ap1, ap2], [0.009 * h, 0.006 * h, 0.0028 * h], segs=5, mat_idx=bark_idx)
            foliage_nodes.append((ap1, ac, 0.94))
            foliage_nodes.append((ap2, ac, 1.08))

        # Dense lush Ficus Amstel King leaf-twig sprays (full leafy crown matching ref_g_04 right!)
        for tip_idx, (tpos, tang, node_scale) in enumerate(foliage_nodes):
            for s_idx in range(5):
                phi_s = tang + s_idx * 1.256 + tip_idx * 0.77 + seed
                rr_s = (0.024 + 0.052 * ((s_idx + tip_idx) % 4) / 3.0) * h * canopy_scale * node_scale
                sp_pos = tpos + Vector((
                    rr_s * math.cos(phi_s),
                    rr_s * math.sin(phi_s),
                    (0.045 * math.sin(s_idx * 1.8 + tip_idx) + 0.014 * (s_idx - 2.0)) * h,
                ))
                if s_idx % 2 == 0:
                    _bm_strut(tpos, sp_pos, wx=0.0055, wy=0.0055, mat_idx=bark_idx, smooth=False)
                for lf_i in range(5):
                    lyaw = phi_s + lf_i * (2.0 * math.pi / 5.0) + 0.26 * math.cos(tip_idx + lf_i)
                    lpitch = -0.22 + 0.44 * ((lf_i + s_idx) % 3) / 2.0
                    lroll = 0.36 * math.sin(lf_i * 1.9 + s_idx)
                    lf_len = (0.072 + 0.024 * ((lf_i + tip_idx) % 3)) * h * node_scale
                    lf_wid = lf_len * 0.42
                    xf = (
                        Matrix.Translation(sp_pos + Vector((0.0, 0.0, (lf_i - 2.0) * 0.011 * h)))
                        @ Matrix.Rotation(lyaw, 4, "Z")
                        @ Matrix.Rotation(lpitch, 4, "Y")
                        @ Matrix.Rotation(lroll, 4, "X")
                    )
                    m_lf = leaf_idx if ((tip_idx + lf_i) % 3 != 0) else leaf_alt_idx
                    _bm_leaf_blade(xf, lf_len, lf_wid, droop=lf_len * 0.34, mat_idx=m_lf)

    def _bm_sliced_wave_bench(ctrl_pts, n_ribs=32, rib_w=0.92, rib_t=0.065, z_floor=0.0, clamp_petal=False):
        pts = _catmull_rom(ctrl_pts, sub=6)
        if len(pts) < 4:
            return
        for r_i in range(n_ribs):
            tf = r_i / max(1, n_ribs - 1)
            idx_f = tf * (len(pts) - 1)
            i0 = min(len(pts) - 2, int(idx_f))
            p = pts[i0].lerp(pts[i0 + 1], idx_f - i0)
            tang = (pts[i0 + 1] - pts[i0]).xy.normalized()
            ang_t = math.atan2(tang.y, tang.x)
            # Undulating ergonomic wave height (seat ~0.44m, sculpted crest ~0.82m)
            h_seat = 0.44 + 0.14 * math.sin(tf * math.pi * 2.0)
            h_back = 0.56 + 0.28 * math.sin(tf * math.pi * 1.5 + 0.4)
            w_cur = rib_w * (0.86 + 0.14 * math.sin(tf * math.pi))
            if clamp_petal:
                r_env = _petal_radius_at_angle(z_floor + 0.5, math.atan2(p.y, p.x)) - 0.55
                r_p = math.hypot(p.x, p.y)
                if r_p + w_cur * 0.6 > r_env:
                    scale_r = max(0.5, (r_env - w_cur * 0.6) / max(1e-4, r_p))
                    p = Vector((p.x * scale_r, p.y * scale_r, p.z))
            _bm_box(p.x, p.y, z_floor + h_seat * 0.5, rib_t, w_cur, h_seat, rot_z=ang_t, mat_idx=3, smooth=True)
            # Raised backrest crest on outer edge of rib
            nrm = Vector((-tang.y, tang.x))
            bx = p.x + nrm.x * (w_cur * 0.24)
            by = p.y + nrm.y * (w_cur * 0.24)
            _bm_box(bx, by, z_floor + h_back * 0.5, rib_t, w_cur * 0.44, h_back, rot_z=ang_t, mat_idx=3, smooth=True)

    # ==========================================================================
    # 0. ENTRANCE #1 (EX-ENTRANCE #13) & SPIRAL HALL (X=58..70, Y=-10.5..-7.5)
    #    Sprint 34 (#801/#802): Legacy faceted green icosphere phytowall, low-poly
    #    clay olive tree, stanchions, bench, acoustic triangles, ceiling tracks &
    #    secondary turnstiles removed here so they NEVER poke through
    #    `lakhta_visitor_zones.py`'s new photo-grade Entrance 13 lobby, multi-frond
    #    botanical phytowall, gnarled 6-limb Olive tree & slotted ivory ceiling.
    # ==========================================================================

    # ==========================================================================
    # 0B. SPRINT 37 BLOCK G — 1-TO-1 PHOTO-GRADE АТРИУМ МФЗ ЛАХТА ЦЕНТРА
    #     (ref_g_03_mfz_atrium_sphere_bridges.jpg, ref_g_04_mfz_atrium_bridges_trees_planters.jpg)
    #     - Sculpted white Corian wave seating islands (`atrium_corian_white`, mat 19)
    #     - Recessed organic Nordic river-pebble gravel pocket (`atrium_pebble_gravel`, mat 21)
    #     - Lush curved living-ivy mounds w/ botanical leaf blades (`atrium_ivy_mound`, mat 20)
    #     - 5 faceted trapezoidal white Corian planters + fine-branching Ficus Amstel King trees
    #     - Ground-floor dark-mullioned glass double-door portals w/ handles & CCTV dome cameras
    #     - Razor-thin warm 3200K under-edge LED coves on swooping 2F/bridge soffits
    #     All floor items Z <= 1.2m (or trees |u| >= 6.4m), strictly clear of CAM_03 & arch_06 lens!
    # ==========================================================================
    ax0, ay0 = -98.0, 17.0
    u_dx, u_dy = 52.0, 46.0
    u_len = math.hypot(u_dx, u_dy)
    ux_a, uy_a = u_dx / u_len, u_dy / u_len
    nx_a, ny_a = -uy_a, ux_a
    ang_atr = math.atan2(uy_a, ux_a)

    def _atr(s, u, z):
        return Vector((ax0 + s * ux_a + u * nx_a, ay0 + s * uy_a + u * ny_a, z))

    # 0B-1. Recessed Organic Rounded-Triangular Nordic River-Pebble Gravel Pocket (ref_g_03 center!)
    peb_s0, peb_u0 = -3.0, +0.4
    n_peb = 40
    peb_ring_in, peb_ring_out, peb_curb_b, peb_curb_t = [], [], [], []
    for pi in range(n_peb):
        ang_p = (pi / n_peb) * 2.0 * math.pi
        # Smooth organic rounded triangle / kidney silhouette matching ref_g_03 foreground court
        r_shape = 1.0 + 0.14 * math.cos(3.0 * ang_p - 0.45) + 0.06 * math.sin(2.0 * ang_p + 0.7)
        ps_e = peb_s0 + 4.25 * r_shape * math.cos(ang_p)
        pu_e = peb_u0 + 2.95 * r_shape * math.sin(ang_p)
        ps_c = peb_s0 + (4.25 * r_shape + 0.055) * math.cos(ang_p)
        pu_c = peb_u0 + (2.95 * r_shape + 0.055) * math.sin(ang_p)
        peb_ring_in.append(bm.verts.new(_atr(ps_e, pu_e, 0.114)))
        peb_ring_out.append(bm.verts.new(_atr(ps_e * 0.55 + peb_s0 * 0.45, pu_e * 0.55 + peb_u0 * 0.45, 0.126)))
        peb_curb_b.append(bm.verts.new(_atr(ps_c, pu_c, 0.104)))
        peb_curb_t.append(bm.verts.new(_atr(ps_c, pu_c, 0.120)))
    vc_peb = bm.verts.new(_atr(peb_s0, peb_u0, 0.130))
    _bm_quad_ring_strip(peb_ring_in, peb_ring_out, mat_idx=21, smooth=True)
    for pi in range(n_peb):
        pn = (pi + 1) % n_peb
        fp = bm.faces.new((peb_ring_out[pi], peb_ring_out[pn], vc_peb))
        fp.material_index = 21
        fp.smooth = True
    # Flush brushed-stainless trim curbing framing the gravel pocket cleanly
    _bm_quad_ring_strip(peb_curb_b, peb_curb_t, mat_idx=15, smooth=True)
    _bm_quad_ring_strip(peb_curb_t, peb_ring_in, mat_idx=15, smooth=True)

    # 0B-2. 3 Sweeping Sculpted Faceted White Corian Wave Seating & Planter Ribbon Islands (ref_g_03 / ref_g_04!)
    def _bm_corian_wave_island(ctrl_su, max_hw, crest_h, plant_ends=(0, 1), seed=0.0):
        pts_w = _catmull_rom([_atr(s_c, u_c, 0.105) for s_c, u_c in ctrl_su], sub=7)
        n_w = len(pts_w)
        if n_w < 4:
            return
        # Recessed dark shadow kick-plinth under island
        pl_rings_b, pl_rings_t = [], []
        co_rings = []
        for i_w in range(n_w):
            tf = i_w / (n_w - 1)
            # Razor-sharp cantilevered wedge/prow taper at both ends matching ref_g_03 & ref_g_04
            taper = math.sin(math.pi * tf) ** 0.58
            hw = max(0.08, max_hw * (0.14 + 0.86 * taper))
            h_cur = 0.16 + (crest_h - 0.16) * (math.sin(math.pi * tf) ** 0.65)
            h_in = 0.14 + (0.44 - 0.14) * (math.sin(math.pi * tf) ** 0.50)
            p = pts_w[i_w]
            t_vec = (pts_w[min(n_w - 1, i_w + 1)] - pts_w[max(0, i_w - 1)]).xy
            t_vec = Vector((1.0, 0.0)) if t_vec.length < 1e-6 else t_vec.normalized()
            nrm = Vector((-t_vec.y, t_vec.x))
            # 6-point sculpted faceted Corian cross section: undercut base -> canted outer wall -> sloped top -> inner seat lip
            hw_base = hw * 0.78
            v_ob = bm.verts.new((p.x + nrm.x * hw_base, p.y + nrm.y * hw_base, 0.155))
            v_om = bm.verts.new((p.x + nrm.x * hw, p.y + nrm.y * hw, 0.155 + (h_cur - 0.155) * 0.58))
            v_ot = bm.verts.new((p.x + nrm.x * (hw * 0.72), p.y + nrm.y * (hw * 0.72), h_cur))
            v_it = bm.verts.new((p.x - nrm.x * (hw * 0.42), p.y - nrm.y * (hw * 0.42), h_in + 0.04))
            v_im = bm.verts.new((p.x - nrm.x * hw, p.y - nrm.y * hw, h_in))
            v_ib = bm.verts.new((p.x - nrm.x * hw_base, p.y - nrm.y * hw_base, 0.155))
            co_rings.append([v_ob, v_om, v_ot, v_it, v_im, v_ib])
            pl_rings_b.append((
                bm.verts.new((p.x + nrm.x * (hw_base * 0.88), p.y + nrm.y * (hw_base * 0.88), 0.105)),
                bm.verts.new((p.x - nrm.x * (hw_base * 0.88), p.y - nrm.y * (hw_base * 0.88), 0.105)),
            ))
            pl_rings_t.append((
                bm.verts.new((p.x + nrm.x * (hw_base * 0.88), p.y + nrm.y * (hw_base * 0.88), 0.158)),
                bm.verts.new((p.x - nrm.x * (hw_base * 0.88), p.y - nrm.y * (hw_base * 0.88), 0.158)),
            ))

        for i_w in range(n_w - 1):
            _bm_quad_ring_strip(co_rings[i_w], co_rings[i_w + 1], mat_idx=19, smooth=False, cap_start=(i_w == 0), cap_end=(i_w == n_w - 2))
            for sd in (0, 1):
                f_pl = bm.faces.new((pl_rings_b[i_w][sd], pl_rings_b[i_w + 1][sd], pl_rings_t[i_w + 1][sd], pl_rings_t[i_w][sd]))
                f_pl.material_index = 17
                f_pl.smooth = False

        # Lush botanical ivy bed & dense cascading foliage overflowing out of integrated Corian planter troughs (ref_g_03!)
        for end_k in plant_ends:
            idx_range = list(range(2, min(n_w - 2, n_w // 3 + 3))) if end_k == 0 else list(range(max(2, (2 * n_w) // 3 - 3), n_w - 2))
            if len(idx_range) >= 2:
                bed_pts = [pts_w[i_f] for i_f in idx_range]
                bed_z0 = [0.14 + (crest_h - 0.17) * (math.sin(math.pi * (i_f / (n_w - 1))) ** 0.65) for i_f in idx_range]
                bed_z1 = [zb + 0.14 for zb in bed_z0]
                _bm_ribbon(bed_pts, max_hw * 0.34, bed_z0, bed_z1, mat_wall=20, smooth=True)
            for i_f in idx_range:
                pf = pts_w[i_f]
                tf_f = i_f / (n_w - 1)
                z_bed = 0.16 + (crest_h - 0.16) * (math.sin(math.pi * tf_f) ** 0.65) + 0.09
                for bl_k in range(11):
                    byaw = seed + i_f * 0.95 + bl_k * (2.0 * math.pi / 11.0)
                    rad_b = 0.06 + 0.18 * ((bl_k + i_f) % 3) / 2.0
                    xf_b = (
                        Matrix.Translation((pf.x + rad_b * math.cos(byaw), pf.y + rad_b * math.sin(byaw), z_bed + 0.03 * (bl_k % 2)))
                        @ Matrix.Rotation(byaw, 4, "Z")
                        @ Matrix.Rotation(-0.34 - 0.22 * (bl_k % 3) / 2.0, 4, "Y")
                        @ Matrix.Rotation(0.28 * math.sin(bl_k * 1.7 + i_f), 4, "X")
                    )
                    _bm_leaf_blade(xf_b, 0.32 + 0.09 * (bl_k % 3), 0.14, droop=0.14, mat_idx=20 if (bl_k % 2 == 0) else 10)

    # Island A (SE sweeping wave bench & foreground planter prow — ref_g_03 right foreground!)
    _bm_corian_wave_island([(-9.4, -2.0), (-5.2, -3.9), (+0.6, -3.4), (+4.2, -1.0)], max_hw=0.88, crest_h=0.66, plant_ends=(1,), seed=1.1)
    # Island B (NW curved wave ribbon flanking pebble pocket — ref_g_03 mid-left!)
    _bm_corian_wave_island([(-8.6, +2.6), (-4.4, +4.4), (+0.8, +4.2), (+3.6, +2.1)], max_hw=0.84, crest_h=0.72, plant_ends=(0,), seed=2.7)
    # Island C (SW sculpted faceted wave bench prow facing arrival concourse — ref_g_04 center!)
    _bm_corian_wave_island([(-11.4, -1.2), (-10.2, +0.4), (-9.0, +2.1)], max_hw=0.78, crest_h=0.84, plant_ends=(0,), seed=4.3)

    # 0B-3. 2 Lush Curved Organic Living-Ivy Mounds rising smoothly from terrazzo floor (ref_g_04 left foreground!)
    def _bm_ivy_mound(s_c, u_c, len_s, wid_u, peak_h, rot_off, seed=0.0):
        n_ang, n_rad = 28, 5
        cr_m, sr_m = math.cos(rot_off), math.sin(rot_off)
        rings_m = []
        edge_pts = []
        for ri in range(n_rad):
            rf = 1.0 - (ri / n_rad)
            ring = []
            for ai in range(n_ang):
                a = (ai / n_ang) * 2.0 * math.pi
                # Asymmetric organic kidney hillock
                wob = 1.0 + 0.14 * math.sin(2.0 * a + seed) + 0.08 * math.cos(3.0 * a - seed)
                ls = 0.5 * len_s * rf * wob * math.cos(a)
                lu = 0.5 * wid_u * rf * wob * math.sin(a)
                rs = s_c + ls * cr_m - lu * sr_m
                ru = u_c + ls * sr_m + lu * cr_m
                h_z = 0.110 + peak_h * (math.cos(0.5 * math.pi * rf) ** 1.35) * (0.88 + 0.12 * math.sin(a + seed))
                ring.append(bm.verts.new(_atr(rs, ru, h_z)))
                if ri == 0:
                    edge_pts.append(_atr(rs, ru, 0.110))
            rings_m.append(ring)
        for ri in range(n_rad - 1):
            _bm_quad_ring_strip(rings_m[ri], rings_m[ri + 1], mat_idx=20, smooth=True)
        v_top_m = bm.verts.new(_atr(s_c, u_c, 0.110 + peak_h))
        for ai in range(n_ang):
            an = (ai + 1) % n_ang
            fm = bm.faces.new((rings_m[-1][ai], rings_m[-1][an], v_top_m))
            fm.material_index = 20
            fm.smooth = True
        # Flush white Corian curved border trim around base of ivy mound (ref_g_04!)
        edge_pts.append(edge_pts[0])
        _bm_ribbon(edge_pts, 0.055, 0.104, 0.142, mat_wall=19, smooth=True)
        # ~130 layered botanical ivy leaf blades blanketing mound surface for crisp leafy silhouette!
        for lf_idx in range(130):
            phi_l = lf_idx * 2.39996 + seed
            rf_l = 0.14 + 0.80 * math.sqrt(lf_idx / 130.0)
            wob_l = 1.0 + 0.14 * math.sin(2.0 * phi_l + seed) + 0.08 * math.cos(3.0 * phi_l - seed)
            ls_l = 0.5 * len_s * rf_l * wob_l * math.cos(phi_l)
            lu_l = 0.5 * wid_u * rf_l * wob_l * math.sin(phi_l)
            rs_l = s_c + ls_l * cr_m - lu_l * sr_m
            ru_l = u_c + ls_l * sr_m + lu_l * cr_m
            z_l = 0.115 + peak_h * (math.cos(0.5 * math.pi * rf_l) ** 1.35) * (0.88 + 0.12 * math.sin(phi_l + seed))
            pos_l = _atr(rs_l, ru_l, z_l)
            xf_l = (
                Matrix.Translation(pos_l)
                @ Matrix.Rotation(ang_atr + phi_l + 0.4 * math.sin(lf_idx), 4, "Z")
                @ Matrix.Rotation(-0.22 - 0.30 * rf_l, 4, "Y")
                @ Matrix.Rotation(0.32 * math.sin(lf_idx * 1.7), 4, "X")
            )
            _bm_leaf_blade(xf_l, 0.24 + 0.07 * (lf_idx % 3), 0.14, droop=0.09, mat_idx=20 if (lf_idx % 3 != 0) else 10)

    _bm_ivy_mound(-10.8, +6.4, len_s=6.0, wid_u=3.4, peak_h=0.88, rot_off=+0.22, seed=0.8)
    _bm_ivy_mound(+3.2, -6.2, len_s=5.4, wid_u=3.0, peak_h=0.76, rot_off=-0.28, seed=3.1)

    # 0B-4. 5 Sculpted Faceted White Trapezoidal Corian Planters + Branching Ficus Amstel King Trees (ref_g_04 right!)
    def _bm_trapezoidal_corian_planter(s_c, u_c, len_s, wid_u, h_p, rot_off, tree_h, seed=0.0):
        pc = _atr(s_c, u_c, 0.105)
        rot_tot = ang_atr + rot_off
        cr, sr = math.cos(rot_tot), math.sin(rot_tot)
        # 8-corner chamfered trapezoidal footprint tapering inward cleanly toward top rim (ref_g_04 right!)
        def _oct_ring(sx_h, sy_h, ch, z_v):
            raw = [
                (-sx_h + ch, -sy_h), (+sx_h - ch, -sy_h), (+sx_h, -sy_h + ch), (+sx_h, +sy_h - ch),
                (+sx_h - ch, +sy_h), (-sx_h + ch, +sy_h), (-sx_h, +sy_h - ch), (-sx_h, -sy_h + ch),
            ]
            return [bm.verts.new((pc.x + lx * cr - ly * sr, pc.y + lx * sr + ly * cr, z_v)) for lx, ly in raw]

        r_kick_b = _oct_ring(len_s * 0.45, wid_u * 0.45, 0.30, 0.105)
        r_kick_t = _oct_ring(len_s * 0.45, wid_u * 0.45, 0.30, 0.155)
        r_base = _oct_ring(len_s * 0.50, wid_u * 0.50, 0.36, 0.155)
        r_top_out = _oct_ring(len_s * 0.39, wid_u * 0.39, 0.28, 0.105 + h_p)
        r_top_in = _oct_ring(len_s * 0.34, wid_u * 0.34, 0.24, 0.105 + h_p)
        r_soil = _oct_ring(len_s * 0.33, wid_u * 0.33, 0.23, 0.105 + h_p - 0.10)
        _bm_quad_ring_strip(r_kick_b, r_kick_t, mat_idx=17, smooth=False)
        _bm_quad_ring_strip(r_base, r_top_out, mat_idx=19, smooth=False)
        _bm_quad_ring_strip(r_top_out, r_top_in, mat_idx=19, smooth=False)
        _bm_quad_ring_strip(r_top_in, r_soil, mat_idx=19, smooth=False)
        f_soil = bm.faces.new(tuple(r_soil))
        f_soil.material_index = 20
        f_soil.smooth = False
        # Groundcover botanical fronds nestled around tree trunk base
        z_bed = 0.105 + h_p - 0.08
        for gc_i in range(18):
            ga = seed + (gc_i / 18.0) * 2.0 * math.pi
            gr = 0.38 + 0.38 * ((gc_i * 3) % 4) / 3.0
            gx = pc.x + (gr * cr * math.cos(ga) - gr * 0.72 * sr * math.sin(ga))
            gy = pc.y + (gr * sr * math.cos(ga) + gr * 0.72 * cr * math.sin(ga))
            xf_g = (
                Matrix.Translation((gx, gy, z_bed))
                @ Matrix.Rotation(rot_tot + ga, 4, "Z")
                @ Matrix.Rotation(-0.42, 4, "Y")
            )
            _bm_leaf_blade(xf_g, 0.30, 0.12, droop=0.11, mat_idx=20 if (gc_i % 2 == 0) else 10)
        # Architectural branching Ficus Amstel King indoor tree (ZERO icosphere blobs!)
        _bm_ficus_tree(pc.x, pc.y, z_bed - 0.04, height=tree_h, bark_idx=12, leaf_idx=10, leaf_alt_idx=20, seed=seed, canopy_scale=1.02)

    for s_p, u_p, lp, wp, ro, th, sd in (
        (-17.5, +8.2, 3.6, 2.5, +0.12, 6.2, 0.5),   # SW-NW planter (clear of arch_06 15mm lens!)
        (-4.8,  -7.2, 3.8, 2.6, -0.14, 6.6, 1.9),   # SE planter reflected in Planetarium mirror sphere!
        (+6.8,  +8.4, 3.8, 2.6, +0.10, 6.8, 3.2),   # NE-NW planter matching ref_g_03 left tree!
        (+15.6, -6.6, 3.5, 2.4, -0.20, 6.2, 4.7),   # NE-SE planter matching ref_g_04 right tree!
        (-11.2, -8.4, 3.3, 2.3, -0.08, 5.8, 6.1),   # SW-SE planter framing arch_06 bottom-right!
    ):
        _bm_trapezoidal_corian_planter(s_p, u_p, lp, wp, h_p=0.84, rot_off=ro, tree_h=th, seed=sd)

    # 0B-5. Swooping MFB Cantilevered Bridges & 2F Overhang: Razor-Thin 3200K Under-Edge LED Coves & Smoked Glass (ref_g_03 / ref_g_04)
    for b_ctrl in (
        [_atr(-18.5, +18.2, 14.2), _atr(-13.5, +7.5, 15.2), _atr(-10.2, -2.5, 16.0), _atr(-9.2, -10.5, 16.6), _atr(-10.8, -18.8, 17.0)],
        [_atr(-15.5, -18.5, 19.6), _atr(-9.0, -3.5, 20.6), _atr(-4.5, +5.5, 21.4), _atr(+2.5, +12.5, 22.0), _atr(+11.0, +18.5, 22.6)],
    ):
        b_dense = _catmull_rom(b_ctrl, sub=8)
        n_bd = len(b_dense)
        for side_b in (-1.0, +1.0):
            led_edge_pts = []
            rail_top_pts = []
            for bi in range(n_bd):
                pb = b_dense[bi]
                u_sp = bi / max(1, n_bd - 1)
                hw_b = (1.78 - 0.30 * math.sin(math.pi * u_sp)) * (1.0 + 0.30 * ((2.0 * u_sp - 1.0) ** 4))
                tb = (b_dense[min(n_bd - 1, bi + 1)] - b_dense[max(0, bi - 1)]).xy
                tb = Vector((1.0, 0.0)) if tb.length < 1e-6 else tb.normalized()
                nb = Vector((-tb.y, tb.x))
                led_edge_pts.append(Vector((pb.x + nb.x * side_b * (hw_b + 0.025), pb.y + nb.y * side_b * (hw_b + 0.025), pb.z - 0.14)))
                rail_top_pts.append(Vector((pb.x + nb.x * side_b * (hw_b - 0.10), pb.y + nb.y * side_b * (hw_b - 0.10), pb.z + 1.155)))
            _bm_ribbon(led_edge_pts, 0.018, [p.z for p in led_edge_pts], [p.z + 0.032 for p in led_edge_pts], mat_wall=13, smooth=True)
            _bm_ribbon(rail_top_pts, 0.036, [p.z for p in rail_top_pts], [p.z + 0.042 for p in rail_top_pts], mat_wall=15, smooth=True)

    # 0B-6. Ground-Floor Perimeter Dark-Mullioned Interior Glass Double-Door Portals + White CCTV Dome Cameras (ref_g_03 right, ref_g_04 left!)
    for side_u in (-1.0, +1.0):
        u_portal = side_u * 18.65
        for s_door in (-15.0, -3.5, +8.5):
            pd = _atr(s_door, u_portal, 0.10)
            in_nx, in_ny = -side_u * nx_a, -side_u * ny_a
            # Crisp white matte Corian upper header fascia spanning portal bay (ref_g_03 right!)
            _bm_box(pd.x + in_nx * 0.10, pd.y + in_ny * 0.10, 3.42, 4.60, 0.24, 0.68, rot_z=ang_atr, mat_idx=19, smooth=False)
            # Dark anodized portal jambs, transom & twin smoked-glass interior double doors
            for s_j in (-1.28, 0.0, +1.28):
                pj = _atr(s_door + s_j, u_portal, 1.62)
                _bm_box(pj.x, pj.y, 1.62, 0.09, 0.18, 2.96, rot_z=ang_atr, mat_idx=17, smooth=False)
            _bm_box(pd.x, pd.y, 3.04, 2.66, 0.18, 0.10, rot_z=ang_atr, mat_idx=17, smooth=False)
            _bm_box(pd.x, pd.y, 1.56, 2.48, 0.035, 2.86, rot_z=ang_atr, mat_idx=22, smooth=False)
            # Brushed-stainless vertical architectural door pull handles (paired on both double-door leaves)
            for h_s in (-0.18, +0.18):
                ph = _atr(s_door + h_s, u_portal, 1.24)
                _bm_cyl(ph.x + in_nx * 0.10, ph.y + in_ny * 0.10, 1.24, 0.018, 0.018, 0.92, segs=10, mat_idx=15, smooth=True)
                for z_br in (0.86, 1.62):
                    _bm_strut((ph.x + in_nx * 0.02, ph.y + in_ny * 0.02, z_br), (ph.x + in_nx * 0.10, ph.y + in_ny * 0.10, z_br), wx=0.016, wy=0.016, mat_idx=15)
            # Subtle twin architectural wall-mounted white CCTV dome cameras on slim L-brackets above portal (ref_g_04 left!)
            for cam_off in (-0.42, +0.42):
                pcam = _atr(s_door + cam_off, u_portal, 3.38)
                _bm_strut((pcam.x + in_nx * 0.14, pcam.y + in_ny * 0.14, 3.38), (pcam.x + in_nx * 0.48, pcam.y + in_ny * 0.48, 3.38), wx=0.028, wy=0.028, mat_idx=19)
                _bm_cyl(pcam.x + in_nx * 0.48, pcam.y + in_ny * 0.48, 3.24, 0.095, 0.085, 0.14, segs=14, mat_idx=19, smooth=True)
                _bm_cyl(pcam.x + in_nx * 0.48, pcam.y + in_ny * 0.48, 3.14, 0.082, 0.042, 0.08, segs=14, mat_idx=17, smooth=True)

    # ==========================================================================
    # 1. -1 SUBTERRANEAN LOGISTICS TUNNEL: ARTICULATED SEMI-TRUCK & TWIN-PIPE GANTRY
    # ==========================================================================

    # Slender yellow steel twin-pipe gantry columns with bolted baseplates (u=±0.56, clear of CAM_03 u=-2.6..-3.2)
    mat_yel = mats.get("crane_yellow", mat_list[8])
    if mat_yel not in mat_list:
        mat_list.append(mat_yel)
    idx_yel = mat_list.index(mat_yel)
    for s_g in range(-25, 26, 5):
        for u_g in (-0.56, +0.56):
            for s_p in (s_g - 0.14, s_g + 0.14):
                gp = _atr(float(s_p), u_g, -7.12)
                _bm_cyl(gp.x, gp.y, gp.z, 0.055, 0.055, 4.12, segs=8, mat_idx=idx_yel, smooth=True)
            bp = _atr(float(s_g), u_g, -9.16)
            _bm_box(bp.x, bp.y, bp.z, 0.46, 0.24, 0.06, rot_z=ang_atr, mat_idx=15)
            tp = _atr(float(s_g), u_g, -5.06)
            _bm_box(tp.x, tp.y, tp.z, 0.44, 0.22, 0.08, rot_z=ang_atr, mat_idx=idx_yel)

    # Detailed articulated cab-over semi-truck at u=+4.6, s=-22.5..-8.5 (facing +s toward CAM_03)
    # 1) Refrigerated trailer body + side ribs + rear swing doors + chassis frame
    p_trl = _atr(-17.2, 4.6, -7.18)
    _bm_box(p_trl.x, p_trl.y, p_trl.z, 10.6, 2.48, 2.72, rot_z=ang_atr, mat_idx=3)
    p_chs = _atr(-15.5, 4.6, -8.62)
    _bm_box(p_chs.x, p_chs.y, p_chs.z, 13.4, 1.15, 0.24, rot_z=ang_atr, mat_idx=18)
    for s_rib in range(-22, -12, 1):
        for u_sd in (3.35, 5.85):
            prb = _atr(float(s_rib) + 0.2, u_sd, -7.18)
            _bm_box(prb.x, prb.y, prb.z, 0.06, 0.03, 2.66, rot_z=ang_atr, mat_idx=15)
    # 2) Cab-over tractor unit (s=-11.2..-8.7) with aerodynamic roof fairing, grille, windshield & mirrors
    p_cab = _atr(-9.95, 4.6, -7.45)
    _bm_box(p_cab.x, p_cab.y, p_cab.z, 2.45, 2.42, 2.22, rot_z=ang_atr, mat_idx=3)
    p_fair = _atr(-10.35, 4.6, -6.12)
    _bm_box(p_fair.x, p_fair.y, p_fair.z, 1.65, 2.34, 0.56, rot_y=0.26, rot_z=ang_atr, mat_idx=3)
    p_win = _atr(-8.71, 4.6, -7.08)
    _bm_box(p_win.x, p_win.y, p_win.z, 0.06, 2.22, 0.88, rot_z=ang_atr, mat_idx=14)
    p_grl = _atr(-8.70, 4.6, -8.02)
    _bm_box(p_grl.x, p_grl.y, p_grl.z, 0.08, 1.88, 0.72, rot_z=ang_atr, mat_idx=18)
    for z_sl in (-8.24, -8.08, -7.92, -7.76):
        psl = _atr(-8.66, 4.6, z_sl)
        _bm_box(psl.x, psl.y, psl.z, 0.04, 1.72, 0.04, rot_z=ang_atr, mat_idx=15)
    # Headlights & side-view mirrors
    for u_hl in (3.72, 5.48):
        phl = _atr(-8.68, u_hl, -8.28)
        _bm_box(phl.x, phl.y, phl.z, 0.06, 0.28, 0.16, rot_z=ang_atr, mat_idx=13)
    for u_mir, sgn_m in ((3.26, -1.0), (5.94, +1.0)):
        pmr = _atr(-9.05, u_mir, -7.05)
        _bm_box(pmr.x, pmr.y, pmr.z, 0.14, 0.08, 0.44, rot_z=ang_atr, mat_idx=18)
        parm = _atr(-9.05, u_mir - 0.12 * sgn_m, -7.05)
        _bm_box(parm.x, parm.y, parm.z, 0.05, 0.24, 0.05, rot_z=ang_atr, mat_idx=15)
    # Aluminum side fuel tanks
    for u_tk in (3.58, 5.62):
        ptk = _atr(-10.8, u_tk, -8.65)
        _bm_cyl(ptk.x, ptk.y, ptk.z, 0.28, 0.28, 1.25, segs=12, rot_y=math.pi * 0.5, rot_z=ang_atr, mat_idx=15, smooth=True)
    # Dual-tire rear axles & front steer tires with chrome hubs
    for s_ax in (-21.2, -19.8, -11.4, -9.4):
        for u_wh in (3.42, 5.78):
            pw = _atr(s_ax, u_wh, -8.68)
            _bm_cyl(pw.x, pw.y, pw.z, 0.50, 0.50, 0.36, segs=14, rot_x=math.pi * 0.5, rot_z=ang_atr, mat_idx=17, smooth=True)
            _bm_cyl(pw.x, pw.y, pw.z, 0.24, 0.24, 0.39, segs=10, rot_x=math.pi * 0.5, rot_z=ang_atr, mat_idx=15, smooth=True)

    # ==========================================================================
    # 2. 3F-4F EXCURSION (561..635) & L83 OBSERVATION DECK (1015..1051)
    # ==========================================================================
    # 3A. 3F Excursion Gallery (Z=8.40m floor, Z=12.35m ceiling, clear of CAM_03 at (9.3,-21.9,11.15))
    z_3f = 8.40
    # Two-tone dark-slate / warm-stone floor tiles
    for tx_i in range(6):
        for ty_i in range(5):
            px_t = -3.0 + tx_i * 1.45
            py_t = -21.2 + ty_i * 1.45
            mat_tile = 5 if (tx_i + ty_i) % 2 == 0 or tx_i < 3 else 6
            _bm_box(px_t, py_t, z_3f + 0.015, 1.42, 1.42, 0.03, mat_idx=mat_tile)
    # Parametric Sliced White S-Curve Rib Bench (32 contoured ribs)
    _bm_sliced_wave_bench([
        (-2.2, -16.8, z_3f),
        (-0.6, -18.2, z_3f),
        (+1.2, -17.6, z_3f),
        (+2.4, -19.6, z_3f),
    ], n_ribs=32, rib_w=0.92, rib_t=0.068, z_floor=z_3f, clamp_petal=True)
    # Suspended Sinuous Warm LED Ceiling Ribbon (Z=12.15m, >=1.0m above CAM_03 Z=11.15m)
    rib_3f_pts = _catmull_rom([
        (-2.5, -15.5, 12.15),
        (+1.0, -18.0, 12.15),
        (+4.5, -16.8, 12.15),
        (+7.5, -19.5, 12.15),
    ], sub=8)
    _bm_ribbon(rib_3f_pts, 0.24, 12.10, 12.28, mat_wall=3, mat_led=13, led_h=0.04, smooth=True)
    # Exposed Dark Industrial Ceiling Grid (Z=12.48m)
    for gx_i in range(7):
        gx_c = -3.0 + gx_i * 1.8
        _bm_strut((gx_c, -22.0, 12.48), (gx_c, -14.5, 12.48), wx=0.09, wy=0.14, mat_idx=2)
    for gy_i in range(5):
        gy_c = -21.5 + gy_i * 1.7
        _bm_strut((-3.2, gy_c, 12.48), (8.2, gy_c, 12.48), wx=0.09, wy=0.14, mat_idx=2)

    # 3B. L83 Observation Deck (Z=344.40m, Bay k=1, strictly clamped inside _petal_radius_at_angle)
    z_l83 = 82 * FLOOR_HEIGHT
    th_l83 = lg.get_twist_angle(z_l83 + 0.5)
    ang_b1 = th_l83 + 1 * (2.0 * math.pi / 5.0)
    r_b1 = 9.45
    l83_ctrl = []
    for t_s in (-0.18, -0.06, +0.06, +0.18):
        a_s = ang_b1 + t_s
        r_s = r_b1 + 0.55 * math.sin(t_s * 14.0)
        r_s = min(r_s, _petal_radius_at_angle(z_l83 + 0.5, a_s) - 0.90)
        l83_ctrl.append((r_s * math.cos(a_s), r_s * math.sin(a_s), z_l83))
    _bm_sliced_wave_bench(l83_ctrl, n_ribs=28, rib_w=0.80, rib_t=0.06, z_floor=z_l83, clamp_petal=True)
    # Suspended Sinuous Warm LED Ceiling Ribbon (Z=347.75m) & Exposed Dark Ceiling Grid (Z=348.05m)
    rib_l83_pts = _catmull_rom([(p[0], p[1], z_l83 + 3.35) for p in l83_ctrl], sub=6)
    _bm_ribbon(rib_l83_pts, 0.20, z_l83 + 3.30, z_l83 + 3.46, mat_wall=3, mat_led=13, led_h=0.04, smooth=True)
    for gi in range(5):
        a_g = ang_b1 + (-0.16 + gi * 0.08)
        r_g0 = lg.get_core_radius(z_l83 + 3.65) + 0.45
        r_g1 = _petal_radius_at_angle(z_l83 + 3.65, a_g) - 0.65
        if r_g1 > r_g0 + 0.6:
            _bm_strut(
                (r_g0 * math.cos(a_g), r_g0 * math.sin(a_g), z_l83 + 3.65),
                (r_g1 * math.cos(a_g), r_g1 * math.sin(a_g), z_l83 + 3.65),
                wx=0.08, wy=0.12, mat_idx=2,
            )

    mesh = bpy.data.meshes.new("Mesh_Lakhta_Interior_Realism_Upgrades")
    bm.to_mesh(mesh)
    bm.free()
    for idx_m, m in enumerate(mat_list):
        mesh.materials.append(m)

    obj = _link_mesh_object("Lakhta_Interior_Realism_Upgrades", mesh, collection=col)
    obj["zone"] = "INTERIOR_REALISM_UPGRADES"
    return obj


def _clean_legacy_tunnel_primitives(visitor_dict: dict, mats: dict | None = None):
    """
    Surgically upgrades Lakhta_MFB_Atrium_And_Planetarium_Interior in-place:
    1. Removes the legacy primitive 5-box trailer (u=+3.1..6.1, s=-4.5..11.0)
       and thick square yellow H-columns (|u|<0.72, z=-9.18..-5.28) in -1 Tunnel.
    2. Sprint 37 Block G: Removes the legacy generic MFB Atrium floor pebble disk,
       thin wave arcs & old teardrop planters/trees so ONLY our new 1-to-1 photo-grade
       Corian wave islands, Nordic gravel pocket, living-ivy mounds & faceted trapezoidal
       Ficus planters appear with zero overlap.
    3. Upgrades the swooping MFB cantilevered skybridges (`Z=13..24.5m`) to
       `atrium_corian_white` (satin matte-white Corian) + `atrium_smoked_glass`
       (dark-smoked laminated balustrade glass, ref_g_03/04).
    """
    mfb_obj = bpy.data.objects.get("Lakhta_MFB_Atrium_And_Planetarium_Interior")
    if mfb_obj is None or mfb_obj.type != "MESH":
        return
    ax0, ay0 = -98.0, 17.0
    u_dx, u_dy = 52.0, 46.0
    u_len = math.hypot(u_dx, u_dy)
    ux_a, uy_a = u_dx / u_len, u_dy / u_len
    nx_a, ny_a = -uy_a, ux_a

    # Register Block G skybridge materials on mfb_obj if provided
    idx_corian = None
    idx_smoked = None
    if mats is not None:
        m_cor = mats.get("atrium_corian_white")
        m_smk = mats.get("atrium_smoked_glass")
        if m_cor is not None:
            if m_cor.name in [m.name for m in mfb_obj.data.materials if m]:
                idx_corian = [m.name if m else "" for m in mfb_obj.data.materials].index(m_cor.name)
            else:
                idx_corian = len(mfb_obj.data.materials)
                mfb_obj.data.materials.append(m_cor)
        if m_smk is not None:
            if m_smk.name in [m.name for m in mfb_obj.data.materials if m]:
                idx_smoked = [m.name if m else "" for m in mfb_obj.data.materials].index(m_smk.name)
            else:
                idx_smoked = len(mfb_obj.data.materials)
                mfb_obj.data.materials.append(m_smk)

    bm = bmesh.new()
    bm.from_mesh(mfb_obj.data)
    del_faces = []
    reassigned = 0
    for f in bm.faces:
        c = f.calc_center_median()
        dx, dy = c.x - ax0, c.y - ay0
        s = dx * ux_a + dy * uy_a
        u = dx * nx_a + dy * ny_a

        # 1) Legacy -1 Logistics Tunnel primitives
        if -9.18 <= c.z <= -5.28:
            is_old_trailer = (-4.5 <= s <= 11.0) and (3.1 <= u <= 6.1) and (c.z <= -5.70)
            is_old_col = (-30.0 <= s <= 30.0) and (abs(u) <= 0.72)
            if is_old_trailer or is_old_col:
                del_faces.append(f)
                continue

        # 2) Legacy generic MFB Atrium floor pebble disk, thin wave arcs & old teardrop planters/trees
        # Strictly preserves floor slab (z<=0.109), NW living green wall (u>=12.4), SE exhibition (u<=-9.2) & skybridges (z>=12.5)
        if 0.109 <= c.z <= 10.2:
            in_old_center = (-9.0 <= s <= +4.0) and (-5.8 <= u <= +6.2) and (c.z <= 1.25)
            in_old_p1 = (-19.8 <= s <= -12.4) and (+2.2 <= u <= +9.4)
            in_old_p2 = (-10.0 <= s <= -2.2) and (-9.1 <= u <= -2.0)
            in_old_p3 = (+3.4 <= s <= +11.2) and (+5.8 <= u <= +12.3)
            in_old_p4 = (+13.0 <= s <= +20.2) and (-8.8 <= u <= -2.2)
            if in_old_center or in_old_p1 or in_old_p2 or in_old_p3 or in_old_p4:
                del_faces.append(f)
                continue

        # 3) Upgrade swooping MFB cantilevered skybridges (Z=13.0..24.5m, outside Planetarium sphere & Transformer Hall)
        if 13.0 <= c.z <= 24.5 and (-22.0 <= s <= +14.0) and (abs(u) <= 19.2):
            dist_plan = math.hypot(c.x - (-89.2), c.y - 10.8)
            if dist_plan > 9.8:
                if f.material_index == 5 and idx_corian is not None:
                    f.material_index = idx_corian
                    reassigned += 1
                elif f.material_index == 7 and idx_smoked is not None:
                    f.material_index = idx_smoked
                    reassigned += 1

    if del_faces:
        bmesh.ops.delete(bm, geom=del_faces, context="FACES")
    if del_faces or reassigned:
        bm.to_mesh(mfb_obj.data)
        mfb_obj.data.update()
    bm.free()


# ==============================================================================
# 7B. SPRINT 40 (BLOCK D.3) — FURNISHED PANORAMIC OFFICE FLOORS (F20, F42, F68)
# ==============================================================================

def _safe_floor_r_max(fl: int, world_angle: float, margin: float = 1.10) -> float:
    """Strict tightest twisted 5-petal inner glass radius across the full height of floor `fl`."""
    z0 = fl * FLOOR_HEIGHT
    z1 = (fl + 1) * FLOOR_HEIGHT - SLAB_THICKNESS
    r_min_glass = min(
        _petal_radius_at_angle(z0, world_angle),
        _petal_radius_at_angle(0.5 * (z0 + z1), world_angle),
        _petal_radius_at_angle(z1, world_angle),
    )
    return r_min_glass - margin


def _build_office_primitives(bm):
    """Returns fast O(1) direct BMesh builders (ZERO bmesh.ops primitive calls)."""

    def _box(cx, cy, cz, sx, sy, sz, yaw=0.0, mat_idx=0, top_mat=None):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        ca, sa = math.cos(yaw), math.sin(yaw)
        local = (
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy,  hz), (hx, -hy,  hz), (hx, hy,  hz), (-hx, hy,  hz),
        )
        vs = [bm.verts.new((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, cz + lz)) for (lx, ly, lz) in local]
        quads = (
            (vs[0], vs[3], vs[2], vs[1]),
            (vs[4], vs[5], vs[6], vs[7]),
            (vs[0], vs[1], vs[5], vs[4]),
            (vs[1], vs[2], vs[6], vs[5]),
            (vs[2], vs[3], vs[7], vs[6]),
            (vs[3], vs[0], vs[4], vs[7]),
        )
        for qi, q in enumerate(quads):
            try:
                f = bm.faces.new(q)
                f.material_index = top_mat if (qi == 1 and top_mat is not None) else mat_idx
            except ValueError:
                pass

    def _cyl(cx, cy, z0, z1, r0, r1=None, segs=12, mat_idx=0, smooth=True):
        if z1 <= z0 + 1e-4:
            return
        rt = r0 if r1 is None else r1
        rb = []
        rt_v = []
        step = (2.0 * math.pi) / segs
        for i in range(segs):
            a = i * step
            ca, sa = math.cos(a), math.sin(a)
            rb.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0)))
            rt_v.append(bm.verts.new((cx + rt * ca, cy + rt * sa, z1)))
        for i in range(segs):
            inxt = (i + 1) % segs
            try:
                f = bm.faces.new((rb[i], rb[inxt], rt_v[inxt], rt_v[i]))
                f.material_index = mat_idx
                f.smooth = smooth
            except ValueError:
                pass
        for cap in (tuple(reversed(rb)), tuple(rt_v)):
            try:
                fc = bm.faces.new(cap)
                fc.material_index = mat_idx
            except ValueError:
                pass

    def _strut(p0, p1, r0, r1=None, segs=6, mat_idx=0, smooth=True):
        v0 = Vector(p0)
        v1 = Vector(p1)
        diff = v1 - v0
        ln = diff.length
        if ln < 1e-4:
            return
        ax = diff / ln
        ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        ua = ax.cross(ref).normalized()
        va = ax.cross(ua).normalized()
        rt = r0 if r1 is None else r1
        ring0, ring1 = [], []
        step = (2.0 * math.pi) / segs
        for i in range(segs):
            a = i * step
            ca, sa = math.cos(a), math.sin(a)
            dx = ua.x * ca + va.x * sa
            dy = ua.y * ca + va.y * sa
            dz = ua.z * ca + va.z * sa
            ring0.append(bm.verts.new((v0.x + dx * r0, v0.y + dy * r0, v0.z + dz * r0)))
            ring1.append(bm.verts.new((v1.x + dx * rt, v1.y + dy * rt, v1.z + dz * rt)))
        for i in range(segs):
            inxt = (i + 1) % segs
            try:
                f = bm.faces.new((ring0[i], ring0[inxt], ring1[inxt], ring1[i]))
                f.material_index = mat_idx
                f.smooth = smooth
            except ValueError:
                pass
        for cap in (tuple(reversed(ring0)), tuple(ring1)):
            try:
                fc = bm.faces.new(cap)
                fc.material_index = mat_idx
            except ValueError:
                pass

    def _leaf_spray(center, scale, seed, mat_fol):
        """Multi-angle botanical ovate leaf spray (5 crossed 5-vertex blades, ZERO spheres)."""
        cx, cy, cz = center
        for bi in range(5):
            ang = seed * 6.283 + bi * 1.2566 + 0.22 * math.sin(seed * 4.7 + bi)
            cd, sd = math.cos(ang), math.sin(ang)
            nx, ny = -sd, cd
            pitch = 0.30 + 0.35 * math.sin(seed * 6.1 + bi * 1.7)
            blen = (0.36 + 0.12 * (bi % 2)) * scale
            bw = 0.18 * scale
            lift = (0.08 if bi % 2 == 0 else -0.05) * scale
            v0 = bm.verts.new((cx, cy, cz))
            v1 = bm.verts.new((cx + cd * blen * 0.36 + nx * bw * 0.85, cy + sd * blen * 0.36 + ny * bw * 0.85, cz + blen * 0.34 * pitch + lift + 0.06 * scale))
            v2 = bm.verts.new((cx + cd * blen * 0.72 + nx * bw, cy + sd * blen * 0.72 + ny * bw, cz + blen * 0.46 * pitch + lift + 0.03 * scale))
            v3 = bm.verts.new((cx + cd * blen, cy + sd * blen, cz + blen * 0.28 * pitch + lift - 0.03 * scale))
            v4 = bm.verts.new((cx + cd * blen * 0.54 - nx * bw * 0.90, cy + sd * blen * 0.54 - ny * bw * 0.90, cz + blen * 0.38 * pitch + lift - 0.04 * scale))
            try:
                f = bm.faces.new((v0, v1, v2, v3, v4))
                f.material_index = mat_fol
            except ValueError:
                pass

    def _ficus_planter(cx, cy, z0, yaw, length=2.2, width=0.72, h_box=0.52, n_plants=3, seed=0.0,
                       m_shell=3, m_soil=4, m_bark=10, m_fol=11):
        """Architectural white oblong indoor planter with multi-branch Ficus/palm greenery (ZERO icospheres)."""
        _box(cx, cy, z0 + h_box * 0.5, length, width, h_box, yaw=yaw, mat_idx=m_shell)
        _box(cx, cy, z0 + h_box - 0.03, length - 0.10, width - 0.10, 0.07, yaw=yaw, mat_idx=m_soil)
        ca, sa = math.cos(yaw), math.sin(yaw)
        for pi in range(n_plants):
            u = 0.0 if n_plants == 1 else (-0.36 * length + 0.72 * length * (pi / float(n_plants - 1)))
            px = cx + u * ca
            py = cy + u * sa
            pz = z0 + h_box
            sd = seed + pi * 1.93
            h_tree = 1.25 + 0.32 * ((pi + int(seed)) % 3)
            # Multi-stemmed branching indoor Ficus / Areca palm
            for st_i in range(3):
                ang_s = sd * 2.4 + st_i * 2.094
                p_mid = (px + 0.14 * math.cos(ang_s), py + 0.14 * math.sin(ang_s), pz + h_tree * 0.48)
                p_top = (px + 0.28 * math.cos(ang_s + 0.2), py + 0.28 * math.sin(ang_s + 0.2), pz + h_tree * (0.85 + 0.15 * (st_i % 2)))
                _strut((px, py, pz - 0.04), p_mid, 0.024, 0.016, segs=5, mat_idx=m_bark)
                _strut(p_mid, p_top, 0.016, 0.008, segs=4, mat_idx=m_bark)
                _leaf_spray(p_mid, scale=0.88, seed=sd + st_i * 1.3, mat_fol=m_fol)
                _leaf_spray(p_top, scale=1.05, seed=sd + st_i * 2.7 + 0.4, mat_fol=m_fol)
            _leaf_spray((px, py, pz + h_tree * 0.96), scale=0.95, seed=sd + 5.1, mat_fol=m_fol)

    def _ergo_chair(cx, cy, z0, yaw, m_mesh=13, m_metal=5, m_dark=4):
        """Sculpted ergonomic light-grey mesh task chair w/ reclined lumbar backrest & 5-star base (ref_d3_08)."""
        ca, sa = math.cos(yaw), math.sin(yaw)
        nx, ny = -sa, ca
        # 5-star caster base + gas-lift stem
        _cyl(cx, cy, z0 + 0.08, z0 + 0.44, 0.028, 0.024, segs=8, mat_idx=m_metal)
        for k in range(5):
            ka = yaw + k * (2.0 * math.pi / 5.0)
            lx = cx + 0.29 * math.cos(ka)
            ly = cy + 0.29 * math.sin(ka)
            _strut((cx, cy, z0 + 0.10), (lx, ly, z0 + 0.05), 0.018, 0.014, segs=5, mat_idx=m_metal)
            _cyl(lx, ly, z0, z0 + 0.05, 0.025, 0.025, segs=6, mat_idx=m_dark)
        # Contoured waterfall seat cushion
        _box(cx + 0.02 * ca, cy + 0.02 * sa, z0 + 0.46, 0.48, 0.46, 0.062, yaw=yaw, mat_idx=m_mesh)
        # Reclined 3-segment ergonomic mesh backrest (lumbar curve + tapered upper shoulder frame)
        _box(cx - 0.21 * ca, cy - 0.21 * sa, z0 + 0.62, 0.048, 0.44, 0.24, yaw=yaw, mat_idx=m_mesh)
        _box(cx - 0.245 * ca, cy - 0.245 * sa, z0 + 0.84, 0.044, 0.42, 0.24, yaw=yaw, mat_idx=m_mesh)
        _box(cx - 0.275 * ca, cy - 0.275 * sa, z0 + 1.00, 0.038, 0.36, 0.12, yaw=yaw, mat_idx=m_mesh)
        # Sculpted brushed-aluminum rear Y-spine & side frame rails
        _strut((cx - 0.12 * ca, cy - 0.12 * sa, z0 + 0.45), (cx - 0.26 * ca, cy - 0.26 * sa, z0 + 0.78), 0.022, 0.018, segs=6, mat_idx=m_metal)
        for s_rail in (-0.215, +0.215):
            _strut(
                (cx - 0.21 * ca + s_rail * nx, cy - 0.21 * sa + s_rail * ny, z0 + 0.50),
                (cx - 0.275 * ca + s_rail * 0.85 * nx, cy - 0.275 * sa + s_rail * 0.85 * ny, z0 + 1.05),
                0.014, 0.012, segs=5, mat_idx=m_metal,
            )
        # Twin T-armrests
        for s_arm in (-0.25, +0.25):
            ax = cx - 0.02 * ca + s_arm * nx
            ay = cy - 0.02 * sa + s_arm * ny
            _strut((ax, ay, z0 + 0.46), (ax, ay, z0 + 0.65), 0.015, 0.013, segs=5, mat_idx=m_metal)
            _box(ax + 0.02 * ca, ay + 0.02 * sa, z0 + 0.665, 0.26, 0.055, 0.026, yaw=yaw, mat_idx=m_dark)

    def _workstation_pair(cx, cy, z0, yaw, m_white=3, m_felt=0, m_dark=4, m_metal=5, m_mesh=13):
        """Back-to-back pair of matte-white collaborative desks with dual matte-black monitors,
        keyboards, heather-grey acoustic felt divider, mobile pedestals & ergonomic mesh chairs (ref_d3_08)."""
        ca, sa = math.cos(yaw), math.sin(yaw)
        nx, ny = -sa, ca
        desk_w, desk_d, desk_h = 1.62, 0.78, 0.74
        # Central heather-grey acoustic felt desk privacy divider (`office_acoustic_felt`)
        _box(cx, cy, z0 + desk_h + 0.20, desk_w - 0.04, 0.045, 0.44, yaw=yaw, mat_idx=m_felt)
        for side in (-1.0, +1.0):
            # Desk center offset ±0.41m from divider
            dx = cx + side * 0.41 * nx
            dy = cy + side * 0.41 * ny
            # Matte-white desktop + 4 slender brushed-steel legs
            _box(dx, dy, z0 + desk_h, desk_w, desk_d, 0.035, yaw=yaw, mat_idx=m_white)
            for lx_o in (-0.74, +0.74):
                for ly_o in (-0.32, +0.32):
                    px = dx + lx_o * ca + ly_o * nx
                    py = dy + lx_o * sa + ly_o * ny
                    _cyl(px, py, z0, z0 + desk_h - 0.01, 0.022, 0.022, segs=6, mat_idx=m_metal)
            # Dual angled 27" matte-black monitors on slim stands facing the seated user
            for m_off in (-0.34, +0.34):
                mx = dx + m_off * ca - side * 0.20 * nx
                my = dy + m_off * sa - side * 0.20 * ny
                m_yaw = yaw + (0.08 if m_off < 0 else -0.08) * side
                _cyl(mx, my, z0 + desk_h + 0.01, z0 + desk_h + 0.22, 0.018, 0.016, segs=6, mat_idx=m_dark)
                _box(mx, my, z0 + desk_h + 0.02, 0.18, 0.14, 0.015, yaw=yaw, mat_idx=m_dark)
                _box(mx, my, z0 + desk_h + 0.34, 0.58, 0.026, 0.34, yaw=m_yaw, mat_idx=m_dark)
            # Slim keyboard + mouse pad + IP phone
            kx = dx + side * 0.14 * nx
            ky = dy + side * 0.14 * ny
            _box(kx, ky, z0 + desk_h + 0.024, 0.42, 0.14, 0.014, yaw=yaw, mat_idx=m_dark)
            _box(kx + 0.36 * ca, ky + 0.36 * sa, z0 + desk_h + 0.022, 0.14, 0.16, 0.012, yaw=yaw, mat_idx=m_dark)
            # Mobile white pedestal drawer with heather-grey acoustic felt top pad (`ref_d3_08`)
            px_p = dx + 0.52 * ca + side * 0.05 * nx
            py_p = dy + 0.52 * sa + side * 0.05 * ny
            _box(px_p, py_p, z0 + 0.29, 0.42, 0.54, 0.54, yaw=yaw, mat_idx=m_white, top_mat=m_felt)
            # Ergonomic light-grey mesh task chair facing inward toward desk
            ch_x = dx - 0.08 * ca + side * 0.62 * nx
            ch_y = dy - 0.08 * sa + side * 0.62 * ny
            ch_yaw = yaw + (math.pi * 0.5 if side < 0 else -math.pi * 0.5)
            _ergo_chair(ch_x, ch_y, z0, ch_yaw, m_mesh=m_mesh, m_metal=m_metal, m_dark=m_dark)

    def _wingback_chair(cx, cy, z0, yaw, m_shell=0, m_cushion=13, m_metal=5):
        """Sculpted Scandinavian high-back upholstered wingback lounge chair on 4-star pedestal (ref_d3_09)."""
        ca, sa = math.cos(yaw), math.sin(yaw)
        nx, ny = -sa, ca
        # 4-star brushed-steel pedestal
        _cyl(cx, cy, z0 + 0.10, z0 + 0.40, 0.030, 0.026, segs=8, mat_idx=m_metal)
        for k in range(4):
            ka = yaw + math.pi * 0.25 + k * (math.pi * 0.5)
            _strut((cx, cy, z0 + 0.10), (cx + 0.35 * math.cos(ka), cy + 0.35 * math.sin(ka), z0 + 0.02), 0.019, 0.014, segs=5, mat_idx=m_metal)
        # Rounded lounge seat deck + plush inner cushion
        _box(cx + 0.04 * ca, cy + 0.04 * sa, z0 + 0.43, 0.62, 0.64, 0.10, yaw=yaw, mat_idx=m_shell)
        _box(cx + 0.05 * ca, cy + 0.05 * sa, z0 + 0.50, 0.56, 0.56, 0.09, yaw=yaw, mat_idx=m_cushion)
        # Reclined 3-tier sculpted high wingback spine (tapers elegantly from lumbar to winged headrest)
        _box(cx - 0.25 * ca, cy - 0.25 * sa, z0 + 0.68, 0.09, 0.68, 0.34, yaw=yaw, mat_idx=m_shell)
        _box(cx - 0.21 * ca, cy - 0.21 * sa, z0 + 0.68, 0.06, 0.58, 0.30, yaw=yaw, mat_idx=m_cushion)
        _box(cx - 0.30 * ca, cy - 0.30 * sa, z0 + 0.96, 0.085, 0.72, 0.30, yaw=yaw, mat_idx=m_shell)
        _box(cx - 0.26 * ca, cy - 0.26 * sa, z0 + 0.96, 0.055, 0.62, 0.26, yaw=yaw, mat_idx=m_cushion)
        _box(cx - 0.34 * ca, cy - 0.34 * sa, z0 + 1.19, 0.08, 0.78, 0.22, yaw=yaw, mat_idx=m_shell)
        _box(cx - 0.30 * ca, cy - 0.30 * sa, z0 + 1.19, 0.05, 0.66, 0.18, yaw=yaw, mat_idx=m_cushion)
        # Swept low armrests + contoured upper ear-wings (stepped cleanly inward like ref_d3_09!)
        for side in (-1.0, +1.0):
            # Lower upholstered armrest
            ax = cx + 0.02 * ca + side * 0.32 * nx
            ay = cy + 0.02 * sa + side * 0.32 * ny
            _box(ax, ay, z0 + 0.58, 0.54, 0.075, 0.22, yaw=yaw, mat_idx=m_shell)
            # Upper flared head wing cheek angled outward by 14 degrees
            wx = cx - 0.19 * ca + side * 0.37 * nx
            wy = cy - 0.19 * sa + side * 0.37 * ny
            _box(wx, wy, z0 + 1.08, 0.28, 0.07, 0.42, yaw=yaw + side * 0.24, mat_idx=m_shell)

    def _exec_chair(cx, cy, z0, yaw, m_uphol=0, m_metal=5):
        """Sleek sculpted reclined executive conference chair for F42 boardroom."""
        ca, sa = math.cos(yaw), math.sin(yaw)
        nx, ny = -sa, ca
        _cyl(cx, cy, z0 + 0.08, z0 + 0.44, 0.028, 0.024, segs=8, mat_idx=m_metal)
        for k in range(5):
            ka = yaw + k * (2.0 * math.pi / 5.0)
            _strut((cx, cy, z0 + 0.09), (cx + 0.29 * math.cos(ka), cy + 0.29 * math.sin(ka), z0 + 0.03), 0.017, 0.013, segs=5, mat_idx=m_metal)
        _box(cx + 0.02 * ca, cy + 0.02 * sa, z0 + 0.47, 0.50, 0.48, 0.085, yaw=yaw, mat_idx=m_uphol)
        # Reclined 3-segment contoured high executive backrest
        _box(cx - 0.22 * ca, cy - 0.22 * sa, z0 + 0.65, 0.07, 0.48, 0.28, yaw=yaw, mat_idx=m_uphol)
        _box(cx - 0.26 * ca, cy - 0.26 * sa, z0 + 0.90, 0.065, 0.46, 0.26, yaw=yaw, mat_idx=m_uphol)
        _box(cx - 0.29 * ca, cy - 0.29 * sa, z0 + 1.10, 0.06, 0.38, 0.16, yaw=yaw, mat_idx=m_uphol)
        for side in (-0.25, +0.25):
            ax = cx + side * nx
            ay = cy + side * ny
            _strut((ax - 0.12 * ca, ay - 0.12 * sa, z0 + 0.48), (ax - 0.12 * ca, ay - 0.12 * sa, z0 + 0.66), 0.015, 0.013, segs=5, mat_idx=m_metal)
            _box(ax - 0.01 * ca, ay - 0.01 * sa, z0 + 0.675, 0.30, 0.048, 0.028, yaw=yaw, mat_idx=m_metal)

    def _cafe_chair(cx, cy, z0, yaw, m_seat=12, m_metal=5):
        """Modern Gazprom-blue bucket café chair on angled 4-leg frame (ref_d3_09)."""
        ca, sa = math.cos(yaw), math.sin(yaw)
        nx, ny = -sa, ca
        for sx in (-0.19, +0.19):
            for sy in (-0.19, +0.19):
                tx = cx + sx * ca + sy * nx
                ty = cy + sx * sa + sy * ny
                bx = cx + sx * 1.25 * ca + sy * 1.25 * nx
                by = cy + sx * 1.25 * sa + sy * 1.25 * ny
                _strut((bx, by, z0), (tx, ty, z0 + 0.44), 0.014, 0.014, segs=5, mat_idx=m_metal)
        _box(cx, cy, z0 + 0.46, 0.46, 0.46, 0.06, yaw=yaw, mat_idx=m_seat)
        _box(cx - 0.21 * ca, cy - 0.21 * sa, z0 + 0.66, 0.06, 0.46, 0.38, yaw=yaw, mat_idx=m_seat)

    def _focus_pod(cx, cy, z0, yaw, m_oak=6, m_dark=4, m_glass=8, m_felt=0, m_led=2):
        """Glazed acoustic quiet focus booth (2.1 x 1.45 x 2.30m) with internal desk & bench (ref_d3_09)."""
        ca, sa = math.cos(yaw), math.sin(yaw)
        nx, ny = -sa, ca
        pw, pd, ph = 2.10, 1.45, 2.30
        # Warm architectural oak outer shell (floor, ceiling, rear & side walls)
        _box(cx, cy, z0 + 0.05, pw, pd, 0.10, yaw=yaw, mat_idx=m_oak)
        _box(cx, cy, z0 + ph - 0.06, pw, pd, 0.12, yaw=yaw, mat_idx=m_oak)
        _box(cx - (pd * 0.5 - 0.05) * nx, cy - (pd * 0.5 - 0.05) * ny, z0 + ph * 0.5, pw, 0.10, ph, yaw=yaw, mat_idx=m_felt)
        for side in (-1.0, +1.0):
            _box(cx + side * (pw * 0.5 - 0.05) * ca, cy + side * (pw * 0.5 - 0.05) * sa, z0 + ph * 0.5, 0.10, pd, ph, yaw=yaw, mat_idx=m_oak)
        # Front frameless dark-framed glass door panel
        fx = cx + (pd * 0.5 - 0.04) * nx
        fy = cy + (pd * 0.5 - 0.04) * ny
        _box(fx, fy, z0 + ph * 0.5, pw - 0.18, 0.03, ph - 0.20, yaw=yaw, mat_idx=m_glass)
        for j_o in (-pw * 0.46, 0.0, +pw * 0.46):
            _box(fx + j_o * ca, fy + j_o * sa, z0 + ph * 0.5, 0.045, 0.06, ph - 0.16, yaw=yaw, mat_idx=m_dark)
        # Internal compact oak shelf desk, felt bench & warm 3500K ceiling strip
        _box(cx - 0.52 * ca, cy - 0.52 * sa, z0 + 0.74, 0.55, 0.90, 0.04, yaw=yaw, mat_idx=m_oak)
        _box(cx + 0.52 * ca, cy + 0.52 * sa, z0 + 0.45, 0.52, 0.95, 0.10, yaw=yaw, mat_idx=m_felt)
        _box(cx, cy, z0 + ph - 0.13, 1.15, 0.22, 0.03, yaw=yaw, mat_idx=m_led)

    return {
        "box": _box, "cyl": _cyl, "strut": _strut, "leaf_spray": _leaf_spray,
        "ficus_planter": _ficus_planter, "ergo_chair": _ergo_chair,
        "workstation_pair": _workstation_pair, "wingback_chair": _wingback_chair,
        "exec_chair": _exec_chair, "cafe_chair": _cafe_chair, "focus_pod": _focus_pod,
    }


def _add_office_carpet_and_plenum(bm, fl: int, z_fl: float, r_in: float, m_carpet: int, m_corr: int, m_plenum: int, m_blind: int):
    """Emits continuous 5-petal-following office carpet floor, corridor ring, dark ceiling plenum & perimeter blind pockets."""
    n_seg = 90
    z_c = z_fl + 0.015
    z_pl = z_fl + 3.04
    z_bl0 = z_fl + 2.82
    r_mid = r_in + 2.10
    ring_in = []
    ring_mid = []
    ring_out = []
    pl_in = []
    pl_out = []
    bl_out_bot = []
    bl_out_top = []
    for i in range(n_seg):
        a = (2.0 * math.pi * i) / n_seg
        ca, sa = math.cos(a), math.sin(a)
        r_out = max(r_mid + 0.5, _safe_floor_r_max(fl, a, margin=0.85))
        ring_in.append(bm.verts.new((r_in * ca, r_in * sa, z_c)))
        ring_mid.append(bm.verts.new((min(r_mid, r_out - 0.3) * ca, min(r_mid, r_out - 0.3) * sa, z_c)))
        ring_out.append(bm.verts.new((r_out * ca, r_out * sa, z_c)))
        pl_in.append(bm.verts.new((r_in * ca, r_in * sa, z_pl)))
        pl_out.append(bm.verts.new((r_out * ca, r_out * sa, z_pl)))
        bl_out_bot.append(bm.verts.new(((r_out - 0.06) * ca, (r_out - 0.06) * sa, z_bl0)))
        bl_out_top.append(bm.verts.new(((r_out - 0.06) * ca, (r_out - 0.06) * sa, z_pl)))
    for i in range(n_seg):
        inxt = (i + 1) % n_seg
        try:
            f0 = bm.faces.new((ring_in[i], ring_mid[i], ring_mid[inxt], ring_in[inxt]))
            f0.material_index = m_corr
            f1 = bm.faces.new((ring_mid[i], ring_out[i], ring_out[inxt], ring_mid[inxt]))
            f1.material_index = m_carpet
            # Dark acoustic ceiling plenum facing downward
            f2 = bm.faces.new((pl_in[i], pl_in[inxt], pl_out[inxt], pl_out[i]))
            f2.material_index = m_plenum
            # Charcoal roller-blind pelmet skirt along tilted perimeter glass head
            f3 = bm.faces.new((bl_out_bot[i], bl_out_bot[inxt], bl_out_top[inxt], bl_out_top[i]))
            f3.material_index = m_blind
        except ValueError:
            pass


def _add_office_area_light(col, name: str, loc, energy: float, size_x: float, size_y: float,
                           color=(1.0, 0.94, 0.84), f_on: int = 480, total_frames: int = 1440):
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
    lobj.location = Vector(loc)
    lobj.rotation_euler = (0.0, 0.0, 0.0)
    lobj.visible_camera = False
    lobj.visible_glossy = False
    lobj.visible_transmission = False
    if lobj.name not in col.objects:
        col.objects.link(lobj)
    _keyframe_visibility(lobj, [(f_on, total_frames)], total_frames=total_frames)
    return lobj


def build_panoramic_office_floors(parent_col, mats: dict) -> list[bpy.types.Object]:
    """
    Sprint 40 (Block D.3): Builds 3 1-to-1 photo-grade furnished panoramic office floors
    inside Lakhta Tower (`F20` Open-Plan HQ `ref_d3_08`, `F42` Executive Boardroom &
    Gazprom Blue Lounge `ref_d3_09`, and `F68` High-Altitude Sky-Office `ref_d3_07`).
    Every element is strictly clamped inside `_safe_floor_r_max` (>=1.0m inside twisted
    outer glass curtain wall, >=0.85m outside concrete core & clear of perimeter columns).
    """
    col = _get_or_create_collection("Lakhta_Interior_Panoramic_Offices", parent_col)
    tf = _resolve_total_frames()
    f_on = 480

    # Unified 14-slot material palette (all procedural Cycles PBR, 0 TEX_IMAGE, 0 None)
    office_mats = [
        mats["office_acoustic_felt"],        # 0: heather-grey acoustic felt (dividers, wingback, cushions)
        mats["office_gazprom_coffer_blue"],  # 1: signature Gazprom deep navy-cobalt ceiling coffers
        mats["office_baffle_led_3500k"],     # 2: luminous 3500K diurnal suspended LED baffles/discs
        mats["visitor_white_sculpt"],        # 3: matte-white desk tops, white acoustic ceiling clouds, planters
        mats["visitor_dark_slot"],           # 4: dark ceiling plenum, HVAC ducts, monitors, charcoal shells
        mats["brushed_stainless"],           # 5: desk legs, chair bases, glass mullions, coffee bar chrome
        mats["visitor_oak_treads"],          # 6: warm architectural oak (boardroom table, focus pods, café)
        mats["visitor_dark_marble"],         # 7: dark veined marble (boardroom spine inlay, coffee bar counter)
        mats["interior_glass"],              # 8: frameless acoustic conference & focus-pod glass
        mats["visitor_light_terrazzo"],      # 9: pale-grey architectural carpet tile & executive corridor
        mats["visitor_tree_bark"],           # 10: branching Ficus / palm stems
        mats["visitor_foliage_canopy"],      # 11: indoor botanical leaf sprays (ZERO icospheres!)
        mats["exhibition_cobalt_blue"],      # 12: vibrant Gazprom azure lounge rug & café chairs
        mats["ceiling_acoustic"],            # 13: soft light-grey mesh task chair upholstery
    ]

    def _make_clearance_fn(fl: int, r_core_val: float):
        col_xy = [(cx, cy) for (cx, cy, _) in lg.get_column_positions(fl)]
        def _is_clear(x: float, y: float, item_r: float = 0.85, glass_margin: float = 1.05) -> bool:
            r = math.hypot(x, y)
            if r < r_core_val + 0.80 + item_r:
                return False
            ang = math.atan2(y, x)
            if r + item_r > _safe_floor_r_max(fl, ang, margin=glass_margin):
                return False
            for cx, cy in col_xy:
                if math.hypot(x - cx, y - cy) < 1.05 + item_r:
                    return False
            return True
        return _is_clear

    def _finalize(bm, mesh_name: str, obj_name: str, fl_num: int):
        mesh = bpy.data.meshes.get(mesh_name)
        if mesh is None:
            mesh = bpy.data.meshes.new(mesh_name)
        mesh.materials.clear()
        for m in office_mats:
            mesh.materials.append(m)
        bm.to_mesh(mesh)
        bm.free()
        obj = _link_mesh_object(obj_name, mesh, collection=col)
        obj["zone"] = f"TOWER_OFFICE_F{fl_num}"
        obj["floor_number"] = fl_num
        _keyframe_visibility(obj, [(f_on, tf)], total_frames=tf)
        return obj

    created = []

    # ==========================================================================
    # FLOOR 1: F20 — OPEN-PLAN HQ FLOOR (Z = 84.00m, ref_d3_08)
    # ==========================================================================
    fl20 = 20
    z20 = fl20 * FLOOR_HEIGHT
    r_core20 = lg.get_core_radius(z20)
    is_clear20 = _make_clearance_fn(fl20, r_core20)
    th20 = lg.get_twist_angle(z20)
    bm20 = bmesh.new()
    P20 = _build_office_primitives(bm20)

    _add_office_carpet_and_plenum(bm20, fl20, z20, r_core20 + 0.55, m_carpet=9, m_corr=0, m_plenum=4, m_blind=4)

    # Exposed circular black ceiling HVAC trunk ducts hugging inner ring + radial petal branches
    for di in range(25):
        a0 = (2.0 * math.pi * di) / 25.0
        a1 = (2.0 * math.pi * (di + 1)) / 25.0
        r_d = r_core20 + 4.2
        P20["strut"]((r_d * math.cos(a0), r_d * math.sin(a0), z20 + 2.94),
                     (r_d * math.cos(a1), r_d * math.sin(a1), z20 + 2.94), 0.16, 0.16, segs=8, mat_idx=4)

    for k in range(5):
        ang_p = th20 + k * (2.0 * math.pi / 5.0)
        ux, uy = math.cos(ang_p), math.sin(ang_p)
        tx, ty = -uy, ux
        # Radial ceiling HVAC duct + 30 collaborative workstations (3 back-to-back pairs = 6 desks per petal!)
        P20["strut"](((r_core20 + 3.8) * ux, (r_core20 + 3.8) * uy, z20 + 2.94),
                     (26.5 * ux, 26.5 * uy, z20 + 2.94), 0.15, 0.15, segs=8, mat_idx=4)
        # 2 parallel workstation benches per petal bay (r = 19.6m & 23.6m, 3 desks along tangent = 6 desks/petal -> 30 total!)
        for r_row, n_pairs in ((19.6, 2), (23.4, 1)):
            for pi in range(n_pairs):
                t_off = 0.0 if n_pairs == 1 else (-1.85 + pi * 3.70)
                wx = r_row * ux + t_off * tx
                wy = r_row * uy + t_off * ty
                if is_clear20(wx, wy, item_r=1.35):
                    P20["workstation_pair"](wx, wy, z20 + 0.015, yaw=ang_p + math.pi * 0.5)

        # Suspended matte-white square acoustic ceiling panels rimmed with glowing 3500K LED strips (`ref_d3_08`!)
        for r_cld, t_list in ((17.4, (-4.2, 0.0, 4.2)), (20.8, (-5.2, -1.8, 1.8, 5.2)), (24.2, (-3.4, 0.0, 3.4)), (27.2, (-1.6, 1.6))):
            for t_c in t_list:
                cx_c = r_cld * ux + t_c * tx
                cy_c = r_cld * uy + t_c * ty
                if is_clear20(cx_c, cy_c, item_r=1.15, glass_margin=1.15):
                    # Thin matte-white suspended acoustic cloud (`2.1 x 2.1m`) + glowing 3500K perimeter LED strips
                    P20["box"](cx_c, cy_c, z20 + 2.84, 2.05, 2.05, 0.05, yaw=ang_p, mat_idx=3)
                    P20["box"](cx_c + 1.06 * ux, cy_c + 1.06 * uy, z20 + 2.835, 0.07, 2.08, 0.038, yaw=ang_p, mat_idx=2)
                    P20["box"](cx_c - 1.06 * ux, cy_c - 1.06 * uy, z20 + 2.835, 0.07, 2.08, 0.038, yaw=ang_p, mat_idx=2)
                    # Slim suspension rods up to plenum
                    for su in (-0.85, 0.85):
                        rx = cx_c + su * ux
                        ry = cy_c + su * uy
                        P20["cyl"](rx, ry, z20 + 2.86, z20 + 3.04, 0.008, 0.008, segs=4, mat_idx=5)

        # 2 Architectural white indoor Ficus planters per petal framing inner corridor & flank vista
        for r_pl, t_pl, p_yaw_off, sd_p in ((17.2, -5.2, 0.0, k * 3.1), (17.2, +5.2, 0.0, k * 3.1 + 1.7)):
            px_f = r_pl * ux + t_pl * tx
            py_f = r_pl * uy + t_pl * ty
            if is_clear20(px_f, py_f, item_r=0.95):
                P20["ficus_planter"](px_f, py_f, z20 + 0.015, yaw=ang_p + math.pi * 0.5 + p_yaw_off,
                                     length=2.1, width=0.68, h_box=0.52, n_plants=3, seed=sd_p)

        # Glazed acoustic phone/focus booth tucked in each petal valley (ang_p + 36 deg)
        ang_v = ang_p + math.radians(36.0)
        vx_f, vy_f = 18.2 * math.cos(ang_v), 18.2 * math.sin(ang_v)
        if is_clear20(vx_f, vy_f, item_r=1.25):
            P20["focus_pod"](vx_f, vy_f, z20 + 0.015, yaw=ang_v - math.pi * 0.5)

    created.append(_finalize(bm20, "Mesh_Lakhta_Tower_Office_F20_OpenPlan", "Lakhta_Tower_Office_F20_OpenPlan", fl20))
    # Crisp 3500K open-plan office fill lights in Hero Petals 0 & 1 of F20
    for k_l in range(2):
        al = th20 + k_l * (2.0 * math.pi / 5.0)
        _add_office_area_light(col, f"Lakhta_Office_F20_Light_P{k_l}", (21.5 * math.cos(al), 21.5 * math.sin(al), z20 + 2.74),
                               energy=920.0, size_x=5.2, size_y=5.2, color=(1.0, 0.95, 0.88), f_on=f_on, total_frames=tf)

    # ==========================================================================
    # FLOOR 2: F42 — EXECUTIVE BOARDROOM & GAZPROM BLUE LOUNGE (Z = 176.40m, ref_d3_09)
    # ==========================================================================
    fl42 = 42
    z42 = fl42 * FLOOR_HEIGHT
    r_core42 = lg.get_core_radius(z42)
    is_clear42 = _make_clearance_fn(fl42, r_core42)
    th42 = lg.get_twist_angle(z42)
    bm42 = bmesh.new()
    P42 = _build_office_primitives(bm42)

    _add_office_carpet_and_plenum(bm42, fl42, z42, r_core42 + 0.55, m_carpet=0, m_corr=9, m_plenum=4, m_blind=4)

    # --- HERO ZONE A (Petal 0): GAZPROM-BLUE GEOMETRIC COFFER EXECUTIVE LOUNGE (`ref_d3_09`) ---
    ang_l0 = th42
    ulx, uly = math.cos(ang_l0), math.sin(ang_l0)
    tlx, tly = -uly, ulx

    # Circular Gazprom-blue lounge rug (`r=3.1m`, Z=z42+0.022m) centered at r=21.2m
    rg_x, rg_y = 21.2 * ulx, 21.2 * uly
    P42["cyl"](rg_x, rg_y, z42 + 0.015, z42 + 0.028, 3.15, 3.15, segs=32, mat_idx=12, smooth=False)

    # Signature Gazprom-Blue Geometric Triangular Acoustic Ceiling Coffers (`office_gazprom_coffer_blue`, `ref_d3_09`!)
    # Radial + diagonal criss-cross deep navy-cobalt structural coffer ribs at Z = z42 + 2.74..3.02m!
    coffer_nodes = []
    for r_cg, t_vals in ((16.8, (-5.4, -1.8, 1.8, 5.4)), (20.4, (-6.2, -2.0, 2.0, 6.2)), (24.0, (-4.2, 0.0, 4.2))):
        row_n = []
        for tv in t_vals:
            nx_c = r_cg * ulx + tv * tlx
            ny_c = r_cg * uly + tv * tly
            if is_clear42(nx_c, ny_c, item_r=0.45, glass_margin=1.10):
                row_n.append((nx_c, ny_c))
        coffer_nodes.append(row_n)
    # Connect adjacent nodes into crisp deep blue architectural triangular coffer beams (`H=0.28m, W=0.14m`)
    def _coffer_rib(pa, pb):
        dx_r, dy_r = pb[0] - pa[0], pb[1] - pa[1]
        ln_r = math.hypot(dx_r, dy_r)
        if ln_r < 0.2:
            return
        P42["box"](0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]), z42 + 2.86, ln_r + 0.08, 0.14, 0.28,
                   yaw=math.atan2(dy_r, dx_r), mat_idx=1)
    for row in coffer_nodes:
        for i in range(len(row) - 1):
            _coffer_rib(row[i], row[i + 1])
    for ri in range(len(coffer_nodes) - 1):
        r0, r1 = coffer_nodes[ri], coffer_nodes[ri + 1]
        for i, p0 in enumerate(r0):
            for j, p1 in enumerate(r1):
                if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) <= 6.8:
                    _coffer_rib(p0, p1)
    # Circular suspended 3500K white LED disc luminaires (`office_baffle_led_3500k`) + dark swirl HVAC diffusers
    for r_d, t_d, rad_d in ((18.6, -3.6, 0.62), (18.6, +3.6, 0.62), (21.6, 0.0, 0.78), (22.8, -3.8, 0.58), (22.8, +3.8, 0.58), (25.2, 0.0, 0.58)):
        dx_d = r_d * ulx + t_d * tlx
        dy_d = r_d * uly + t_d * tly
        if is_clear42(dx_d, dy_d, item_r=rad_d + 0.2, glass_margin=1.15):
            P42["cyl"](dx_d, dy_d, z42 + 2.66, z42 + 2.74, rad_d, rad_d, segs=20, mat_idx=3)
            P42["cyl"](dx_d, dy_d, z42 + 2.64, z42 + 2.67, rad_d * 0.90, rad_d * 0.90, segs=20, mat_idx=2)
            P42["cyl"](dx_d, dy_d, z42 + 2.74, z42 + 3.04, 0.015, 0.015, segs=6, mat_idx=5)

    # 6 Sculptural Charcoal & Heather-Grey Wingback Lounge Chairs around 3 Round Oak Café Tables on/near Blue Rug!
    lounge_groups = [
        (20.6, -0.4, 0, 1),   # Foreground hero pair on blue rug (heather-grey felt & deep navy wingbacks!)
        (22.4, +2.0, 0, 13),  # Midground pair overlooking perimeter window
        (22.6, -2.4, 1, 0),   # Left conversational pair
    ]
    for r_lg, t_lg, m_sh_a, m_sh_b in lounge_groups:
        tx_t = r_lg * ulx + t_lg * tlx
        ty_t = r_lg * uly + t_lg * tly
        if not is_clear42(tx_t, ty_t, item_r=1.35):
            continue
        # Round oak-and-dark-steel pedestal café/meeting table
        P42["cyl"](tx_t, ty_t, z42 + 0.025, z42 + 0.055, 0.28, 0.24, segs=12, mat_idx=5)
        P42["cyl"](tx_t, ty_t, z42 + 0.055, z42 + 0.66, 0.036, 0.032, segs=8, mat_idx=5)
        P42["cyl"](tx_t, ty_t, z42 + 0.66, z42 + 0.70, 0.48, 0.48, segs=18, mat_idx=6)
        # Paired angled wingback lounge chairs facing across the round table
        for s_wb, m_sh in ((-1.0, m_sh_a), (+1.0, m_sh_b)):
            wx = tx_t + s_wb * 0.88 * tlx - 0.18 * ulx
            wy = ty_t + s_wb * 0.88 * tly - 0.18 * uly
            w_yaw = math.atan2(ty_t - wy, tx_t - wx)
            P42["wingback_chair"](wx, wy, z42 + 0.025, yaw=w_yaw, m_shell=m_sh, m_cushion=(13 if m_sh != 13 else 0))

    # Signature Floor Arc Lamp with Charcoal Drum Shade beside Hero Wingback (`ref_d3_09`)
    al_x = 19.6 * ulx + 1.8 * tlx
    al_y = 19.6 * uly + 1.8 * tly
    if is_clear42(al_x, al_y, item_r=0.5):
        P42["cyl"](al_x, al_y, z42 + 0.02, z42 + 0.06, 0.24, 0.24, segs=12, mat_idx=4)
        P42["strut"]((al_x, al_y, z42 + 0.06), (al_x, al_y, z42 + 1.95), 0.018, 0.014, segs=6, mat_idx=4)
        sh_x, sh_y = al_x - 0.55 * tlx, al_y - 0.55 * tly
        P42["strut"]((al_x, al_y, z42 + 1.95), (sh_x, sh_y, z42 + 2.02), 0.014, 0.012, segs=6, mat_idx=4)
        P42["cyl"](sh_x, sh_y, z42 + 1.66, z42 + 1.96, 0.28, 0.25, segs=14, mat_idx=4)
        P42["cyl"](sh_x, sh_y, z42 + 1.68, z42 + 1.72, 0.22, 0.22, segs=12, mat_idx=2)

    # 2 Café Tables with 4 Gazprom-Blue Bucket Chairs + 2 Glazed Acoustic Quiet Focus Pods (`ref_d3_09`!)
    for r_cf, t_cf in ((18.6, -4.6), (18.6, +4.4)):
        cx_cf = r_cf * ulx + t_cf * tlx
        cy_cf = r_cf * uly + t_cf * tly
        if is_clear42(cx_cf, cy_cf, item_r=1.05):
            P42["cyl"](cx_cf, cy_cf, z42 + 0.015, z42 + 0.72, 0.032, 0.032, segs=8, mat_idx=5)
            P42["box"](cx_cf, cy_cf, z42 + 0.73, 0.80, 0.80, 0.035, yaw=ang_l0, mat_idx=6)
            for s_ch in (-0.72, +0.72):
                chx = cx_cf + s_ch * ulx
                chy = cy_cf + s_ch * uly
                P42["cafe_chair"](chx, chy, z42 + 0.015, yaw=math.atan2(cy_cf - chy, cx_cf - chx), m_seat=12)

    # Executive Coffee Bar Counter (dark marble + oak front + chrome espresso machine) on NE inner curve of Petal 0
    cb_x = 16.0 * ulx + 3.4 * tlx
    cb_y = 16.0 * uly + 3.4 * tly
    if is_clear42(cb_x, cb_y, item_r=1.15):
        P42["box"](cb_x, cb_y, z42 + 0.48, 3.6, 0.82, 0.94, yaw=ang_l0 + math.pi * 0.5, mat_idx=6, top_mat=7)
        # Chrome espresso machine + cup warmer on counter
        P42["box"](cb_x - 0.6 * tlx, cb_y - 0.6 * tly, z42 + 1.15, 0.72, 0.48, 0.44, yaw=ang_l0 + math.pi * 0.5, mat_idx=5)
        P42["cyl"](cb_x + 0.7 * tlx, cb_y + 0.7 * tly, z42 + 0.96, z42 + 1.32, 0.14, 0.12, segs=10, mat_idx=4)

    # 2 Lush White Oblong Indoor Greenery Planters (multi-branch Ficus/palms, ZERO icospheres!)
    for r_pl42, t_pl42, sd42 in ((17.5, -2.0, 11.3), (17.5, +1.8, 17.9)):
        px42 = r_pl42 * ulx + t_pl42 * tlx
        py42 = r_pl42 * uly + t_pl42 * tly
        if is_clear42(px42, py42, item_r=0.90):
            P42["ficus_planter"](px42, py42, z42 + 0.015, yaw=ang_l0 + math.pi * 0.5,
                                 length=2.4, width=0.76, h_box=0.52, n_plants=3, seed=sd42)

    # 2 Acoustic Focus Pods in the Valley Alcove between Lounge (Petal 0) and Boardroom (Petal 1)
    ang_v01 = th42 + math.radians(36.0)
    for t_pd in (-1.25, +1.25):
        pvx = 17.4 * math.cos(ang_v01) - t_pd * math.sin(ang_v01)
        pvy = 17.4 * math.sin(ang_v01) + t_pd * math.cos(ang_v01)
        if is_clear42(pvx, pvy, item_r=1.15):
            P42["focus_pod"](pvx, pvy, z42 + 0.015, yaw=ang_v01 - math.pi * 0.5)

    # --- HERO ZONE B (Petal 1): GLASS-WALLED PANORAMIC EXECUTIVE BOARDROOM (14 Chairs + Marble-Oak Table!) ---
    ang_b1 = th42 + 1 * (2.0 * math.pi / 5.0)
    ubx, uby = math.cos(ang_b1), math.sin(ang_b1)
    tbx, tby = -uby, ubx
    br_r = 21.0
    br_x, br_y = br_r * ubx, br_r * uby

    # Glass-walled panoramic executive boardroom enclosure (`9.8m x 5.8m`, floor-to-ceiling frameless glass + dark mullions!)
    bw_len, bw_wid = 9.8, 5.8
    # Core-side back glass wall (at r = br_r - 2.9m) with central double-door opening & side glass walls
    for wall_s in (-bw_wid * 0.5, +bw_wid * 0.5):
        # Inner wall (wall_s < 0) has open entry doorway; outer wall faces panoramic glass (left open for unobstructed view!)
        if wall_s < 0:
            for seg_t in (-3.1, +3.1):
                wx = (br_r + wall_s) * ubx + seg_t * tbx
                wy = (br_r + wall_s) * uby + seg_t * tby
                P42["box"](wx, wy, z42 + 1.50, 3.4, 0.03, 2.96, yaw=ang_b1 + math.pi * 0.5, mat_idx=8)
                P42["box"](wx, wy, z42 + 2.98, 3.4, 0.07, 0.08, yaw=ang_b1 + math.pi * 0.5, mat_idx=4)
                P42["box"](wx, wy, z42 + 0.04, 3.4, 0.07, 0.06, yaw=ang_b1 + math.pi * 0.5, mat_idx=4)
            # Slim vertical dark mullions framing entrance doorway
            for m_t in (-4.8, -1.4, +1.4, +4.8):
                mx = (br_r + wall_s) * ubx + m_t * tbx
                my = (br_r + wall_s) * uby + m_t * tby
                P42["box"](mx, my, z42 + 1.50, 0.06, 0.08, 2.98, yaw=ang_b1 + math.pi * 0.5, mat_idx=4)
    # Left & Right glazed partition walls of boardroom (`t = ±4.9m`)
    for side_t in (-bw_len * 0.5, +bw_len * 0.5):
        wx = br_x + side_t * tbx
        wy = br_y + side_t * tby
        if is_clear42(wx, wy, item_r=0.4, glass_margin=0.95):
            P42["box"](wx, wy, z42 + 1.50, bw_wid, 0.03, 2.96, yaw=ang_b1, mat_idx=8)
            P42["box"](wx, wy, z42 + 2.98, bw_wid, 0.07, 0.08, yaw=ang_b1, mat_idx=4)
            for m_r in (-2.8, 0.0, +2.8):
                P42["box"](wx + m_r * ubx, wy + m_r * uby, z42 + 1.50, 0.06, 0.08, 2.98, yaw=ang_b1, mat_idx=4)

    # Long Sculptural Marble-and-Oak Executive Boardroom Table (`7.4 x 2.05 x 0.75m`)
    P42["box"](br_x, br_y, z42 + 0.75, 7.4, 2.05, 0.065, yaw=ang_b1 + math.pi * 0.5, mat_idx=6)
    P42["box"](br_x, br_y, z42 + 0.785, 6.4, 0.68, 0.016, yaw=ang_b1 + math.pi * 0.5, mat_idx=7)
    # 3 Sculpted Brushed-Steel & Dark-Marble Pedestal Plinths
    for ped_t in (-2.4, 0.0, +2.4):
        P42["box"](br_x + ped_t * tbx, br_y + ped_t * tby, z42 + 0.37, 0.65, 0.88, 0.71, yaw=ang_b1 + math.pi * 0.5, mat_idx=7)
        P42["box"](br_x + ped_t * tbx, br_y + ped_t * tby, z42 + 0.04, 0.78, 1.02, 0.06, yaw=ang_b1 + math.pi * 0.5, mat_idx=5)
    # 14 High-Back Executive Conference Chairs (6 per long side + 1 at each end!)
    for side_r in (-1.38, +1.38):
        for ci in range(6):
            ct = -2.85 + ci * 1.14
            chx = br_x + side_r * ubx + ct * tbx
            chy = br_y + side_r * uby + ct * tby
            P42["exec_chair"](chx, chy, z42 + 0.015, yaw=(ang_b1 if side_r < 0 else ang_b1 + math.pi))
    for side_end in (-4.10, +4.10):
        chx = br_x + side_end * tbx
        chy = br_y + side_end * tby
        P42["exec_chair"](chx, chy, z42 + 0.015, yaw=(ang_b1 + math.pi * 0.5 if side_end < 0 else ang_b1 - math.pi * 0.5))

    # Executive Media Presentation Wall (oak acoustic slats + 98" matte-black display screen) on right end
    mw_x = br_x - 4.72 * tbx
    mw_y = br_y - 4.72 * tby
    P42["box"](mw_x, mw_y, z42 + 1.55, 3.6, 0.14, 2.85, yaw=ang_b1, mat_idx=6)
    P42["box"](mw_x + 0.10 * tbx, mw_y + 0.10 * tby, z42 + 1.62, 2.45, 0.06, 1.38, yaw=ang_b1, mat_idx=4)
    P42["box"](mw_x + 0.07 * tbx, mw_y + 0.07 * tby, z42 + 1.62, 2.55, 0.04, 1.48, yaw=ang_b1, mat_idx=2)

    # Suspended Architectural Linear 3500K LED Chandelier & Gazprom-Blue Acoustic Coffer Ring over Boardroom Table
    P42["box"](br_x, br_y, z42 + 2.82, 7.6, 2.35, 0.14, yaw=ang_b1 + math.pi * 0.5, mat_idx=1)
    P42["box"](br_x, br_y, z42 + 2.74, 7.1, 1.85, 0.045, yaw=ang_b1 + math.pi * 0.5, mat_idx=2)
    P42["box"](br_x, br_y, z42 + 2.73, 6.5, 1.35, 0.055, yaw=ang_b1 + math.pi * 0.5, mat_idx=3)

    # --- PETALS 2, 3, 4 on F42: Additional Executive Lounges & Coffer Lights for 360-degree Twilight Glow ---
    for k_ex in (2, 3, 4):
        ak = th42 + k_ex * (2.0 * math.pi / 5.0)
        ux_e, uy_e = math.cos(ak), math.sin(ak)
        tx_e, ty_e = -uy_e, ux_e
        for r_l, t_l in ((20.5, -2.2), (20.5, +2.2), (23.8, 0.0)):
            lx_e = r_l * ux_e + t_l * tx_e
            ly_e = r_l * uy_e + t_l * ty_e
            if is_clear42(lx_e, ly_e, item_r=1.1):
                P42["cyl"](lx_e, ly_e, z42 + 2.68, z42 + 2.76, 0.72, 0.72, segs=16, mat_idx=1)
                P42["cyl"](lx_e, ly_e, z42 + 2.65, z42 + 2.69, 0.62, 0.62, segs=16, mat_idx=2)
                P42["cyl"](lx_e, ly_e, z42 + 0.015, z42 + 0.68, 0.032, 0.032, segs=6, mat_idx=5)
                P42["cyl"](lx_e, ly_e, z42 + 0.68, z42 + 0.72, 0.52, 0.52, segs=14, mat_idx=6)
                P42["wingback_chair"](lx_e - 0.85 * tx_e, ly_e - 0.85 * ty_e, z42 + 0.015, yaw=ak + math.pi * 0.5)
                P42["wingback_chair"](lx_e + 0.85 * tx_e, ly_e + 0.85 * ty_e, z42 + 0.015, yaw=ak - math.pi * 0.5, m_shell=0, m_cushion=4)

    created.append(_finalize(bm42, "Mesh_Lakhta_Tower_Office_F42_Boardroom_Lounge", "Lakhta_Tower_Office_F42_Boardroom_Lounge", fl42))
    # Focused 3500K executive lighting in Petal 0 Lounge (+ soft upward wash onto Gazprom-blue coffers!) & Petal 1 Boardroom
    _add_office_area_light(col, "Lakhta_Office_F42_Light_Lounge", (21.2 * ulx, 21.2 * uly, z42 + 2.58),
                           energy=980.0, size_x=5.4, size_y=5.4, color=(1.0, 0.94, 0.85), f_on=f_on, total_frames=tf)
    up_coffer = _add_office_area_light(col, "Lakhta_Office_F42_Light_CofferUp", (20.8 * ulx, 20.8 * uly, z42 + 1.95),
                                       energy=360.0, size_x=4.2, size_y=4.2, color=(0.95, 0.96, 1.0), f_on=f_on, total_frames=tf)
    up_coffer.rotation_euler = (math.pi, 0.0, 0.0)
    _add_office_area_light(col, "Lakhta_Office_F42_Light_Boardroom", (br_x, br_y, z42 + 2.64),
                           energy=920.0, size_x=7.0, size_y=2.4, color=(1.0, 0.95, 0.86), f_on=f_on, total_frames=tf)

    # ==========================================================================
    # FLOOR 3: F68 — HIGH-ALTITUDE SKY-OFFICE FLOOR (Z = 285.60m, ref_d3_07)
    # ==========================================================================
    fl68 = 68
    z68 = fl68 * FLOOR_HEIGHT
    r_core68 = lg.get_core_radius(z68)
    is_clear68 = _make_clearance_fn(fl68, r_core68)
    th68 = lg.get_twist_angle(z68)
    bm68 = bmesh.new()
    P68 = _build_office_primitives(bm68)

    _add_office_carpet_and_plenum(bm68, fl68, z68, r_core68 + 0.55, m_carpet=9, m_corr=0, m_plenum=4, m_blind=4)

    for k in range(5):
        ang_s = th68 + k * (2.0 * math.pi / 5.0)
        ux_s, uy_s = math.cos(ang_s), math.sin(ang_s)
        tx_s, ty_s = -uy_s, ux_s

        # 2 Back-to-back collaborative sky-workstations per petal (20 desks across 5 petals!)
        for t_sk in (-1.45, +1.45):
            wx = 16.4 * ux_s + t_sk * tx_s
            wy = 16.4 * uy_s + t_sk * ty_s
            if is_clear68(wx, wy, item_r=1.25, glass_margin=1.05):
                P68["workstation_pair"](wx, wy, z68 + 0.015, yaw=ang_s + math.pi * 0.5)

        # Panoramic Executive Sky-Lounge Pair at Petal Tip Overlook (`r = 18.8m`) + Ficus Planter
        lx_s, ly_s = 18.8 * ux_s, 18.8 * uy_s
        if is_clear68(lx_s, ly_s, item_r=1.15, glass_margin=1.05):
            P68["cyl"](lx_s, ly_s, z68 + 0.015, z68 + 0.66, 0.032, 0.032, segs=6, mat_idx=5)
            P68["cyl"](lx_s, ly_s, z68 + 0.66, z68 + 0.70, 0.45, 0.45, segs=14, mat_idx=6)
            P68["wingback_chair"](lx_s - 0.85 * tx_s, ly_s - 0.85 * ty_s, z68 + 0.015, yaw=ang_s + math.pi * 0.35)
            P68["wingback_chair"](lx_s + 0.85 * tx_s, ly_s + 0.85 * ty_s, z68 + 0.015, yaw=ang_s - math.pi * 0.35, m_shell=0, m_cushion=4)

        px_s = 15.0 * ux_s + 3.2 * tx_s
        py_s = 15.0 * uy_s + 3.2 * ty_s
        if is_clear68(px_s, py_s, item_r=0.80):
            P68["ficus_planter"](px_s, py_s, z68 + 0.015, yaw=ang_s + math.pi * 0.5,
                                 length=1.8, width=0.62, h_box=0.50, n_plants=2, seed=30.0 + k * 2.3)

        # Continuous luminous 3500K suspended sky-office ceiling baffle luminaires shining through curved glass (`ref_d3_07`!)
        for r_b, t_vals_b in ((14.6, (-2.6, 0.0, 2.6)), (16.8, (-3.0, -1.0, 1.0, 3.0)), (19.0, (-1.2, 1.2))):
            for tb in t_vals_b:
                bx_b = r_b * ux_s + tb * tx_s
                by_b = r_b * uy_s + tb * ty_s
                if is_clear68(bx_b, by_b, item_r=0.85, glass_margin=1.05):
                    P68["box"](bx_b, by_b, z68 + 2.86, 1.55, 0.42, 0.06, yaw=ang_s, mat_idx=3)
                    P68["box"](bx_b, by_b, z68 + 2.82, 1.48, 0.32, 0.035, yaw=ang_s, mat_idx=2)

        # Glazed sky-focus pod tucked in each valley
        ang_vs = ang_s + math.radians(36.0)
        fx_s, fy_s = 14.3 * math.cos(ang_vs), 14.3 * math.sin(ang_vs)
        if is_clear68(fx_s, fy_s, item_r=1.10, glass_margin=0.95):
            P68["focus_pod"](fx_s, fy_s, z68 + 0.015, yaw=ang_vs - math.pi * 0.5)

    created.append(_finalize(bm68, "Mesh_Lakhta_Tower_Office_F68_SkyOffice", "Lakhta_Tower_Office_F68_SkyOffice", fl68))
    for k_s in range(5):
        as_l = th68 + k_s * (2.0 * math.pi / 5.0)
        _add_office_area_light(col, f"Lakhta_Office_F68_Light_P{k_s}", (17.0 * math.cos(as_l), 17.0 * math.sin(as_l), z68 + 2.74),
                               energy=320.0, size_x=3.4, size_y=3.4, color=(1.0, 0.94, 0.84), f_on=f_on, total_frames=tf)

    return created


# ==============================================================================
# 8. MASTER INTERIOR ENTRY POINT
# ==============================================================================

def build_lakhta_interior(materials_dict=None, parent_col=None, geo_dict=None) -> dict:
    """
    Master builder for the complete Lakhta Center interior system.

    Parameters
    ----------
    materials_dict : dict, optional
        Dictionary returned by `lakhta_materials.create_all_materials()`.
    parent_col : bpy.types.Collection, optional
        Master scene collection (falls back to `geo_dict['master_collection']` or scene root).
    geo_dict : dict, optional
        Dictionary returned by `lakhta_geometry.build_lakhta_geometry(...)`.

    Returns
    -------
    dict matching `lakhta_animation.animate_interior_elements`:
        - "core_slabs": list[bpy.types.Object] (87 objects, floor 0..86)
        - "core_partitions": list[bpy.types.Object] (87 objects, floor 0..86)
        - "stairs": list[bpy.types.Object] (87 objects, floor 0..86)
        - "elevator_shafts": list[bpy.types.Object] (87 per-floor objects matching core growth)
        - "elevator_cars": list[dict] (16 animatable 3D elevator cars with zone/z_min/z_max)
        - "floor_beams": list[bpy.types.Object] (86 per-floor steel beam objects matching slabs)
        - "atrium": bpy.types.Object (L1-L4 grand atrium interior)
        - "observation_deck": bpy.types.Object (L83-L86 observation viewing gallery)
        - "spire_framing": bpy.types.Object (L87-L100 & Ø1420mm mast framing)
        - "interior_lighting": bpy.types.Material (with Emission_Controller node for twilight glow)
        - "interior_materials": dict of all interior materials
    """
    print("[lakhta_interior] Reconstructing Lakhta Center structural & architectural interior...")
    if parent_col is None and isinstance(geo_dict, dict):
        parent_col = geo_dict.get("master_collection")
    master_col = _get_or_create_collection("Lakhta_Interior", parent_col)

    mats = ensure_interior_materials(materials_dict)
    core_mat_list = [mats[k] for k in CORE_MAT_KEYS]
    cab_mat_list = core_mat_list + [mats["elevator_cab_light"]]

    col_core_slabs = _get_or_create_collection("Lakhta_Interior_Core_Slabs", master_col)
    col_core_parts = _get_or_create_collection("Lakhta_Interior_Core_Partitions", master_col)
    col_stairs = _get_or_create_collection("Lakhta_Interior_Stairs", master_col)
    col_shafts = _get_or_create_collection("Lakhta_Interior_Elevator_Shafts", master_col)

    core_slabs = []
    core_partitions = []
    stairs = []
    elevator_shafts = []

    # Cache shared bpy.data.meshes by (zone_signature, fl_is_basement, round(r_in, 2), round(r_out, 2))
    # so identical floor levels (e.g., L8-L34, L35-L54, L55-L58) share zero-duplication GPU meshes!
    slab_mesh_cache = {}
    part_mesh_cache = {}
    stair_mesh_cache = {}
    shaft_mesh_cache = {}

    for i in range(NUM_FLOORS + 1):
        if i == 0:
            z_b = -17.65
            z_t = 0.0
            floor_h = 17.65
            r_out = lg.get_core_radius(0.0)
            t_wall = lg.get_core_wall_thickness(-0.5)
            r_in = r_out - t_wall
            fl = 0
            label = "Basement"
        else:
            fl = i
            z_b = (i - 1) * FLOOR_HEIGHT
            z_t = i * FLOOR_HEIGHT
            floor_h = FLOOR_HEIGHT
            r_out = lg.get_core_radius(z_t)
            t_wall = lg.get_core_wall_thickness(z_t)
            r_in = r_out - t_wall
            label = f"F{fl:02d}"

        # Safe clear envelope radius strictly inside 16-sided polygon walls
        r_clear = get_core_clear_radius(fl)
        active_mask = tuple(1 if (sh["fl_min"] <= fl <= sh["fl_max"]) else 0 for sh in CORE_SHAFTS)
        stair_mode = 0 if fl == 0 else (1 if fl <= 80 else 2)

        slab_key = (fl == 0, stair_mode, round(r_clear, 2), active_mask)
        if slab_key not in slab_mesh_cache:
            slab_mesh_cache[slab_key] = _build_core_slab_mesh(
                f"Mesh_Core_Slab_{label}", fl, r_clear, floor_h, core_mat_list
            )
        slab_obj = _link_mesh_object(
            f"Lakhta_Core_Slab_{label}", slab_mesh_cache[slab_key],
            location=(0.0, 0.0, z_b), rotation_z=PLAN_ROT_RAD, collection=col_core_slabs,
        )
        slab_obj["floor_number"] = fl
        slab_obj["elevation"] = z_t
        core_slabs.append(slab_obj)

        is_skylobby = fl in (31, 32, 51, 52)
        is_tech = fl in (0, 17, 33, 49, 65)
        part_key = (fl == 0, stair_mode, is_skylobby, is_tech, round(r_clear, 2), round(r_out, 2), active_mask)
        if part_key not in part_mesh_cache:
            part_mesh_cache[part_key] = _build_core_partition_mesh(
                f"Mesh_Core_Part_{label}", fl, r_clear, r_out, floor_h, core_mat_list
            )
        part_obj = _link_mesh_object(
            f"Lakhta_Core_Partition_{label}", part_mesh_cache[part_key],
            location=(0.0, 0.0, z_b), rotation_z=PLAN_ROT_RAD, collection=col_core_parts,
        )
        part_obj["floor_number"] = fl
        part_obj["elevation"] = z_t
        core_partitions.append(part_obj)

        stair_key = (stair_mode, round(floor_h, 2))
        if stair_key not in stair_mesh_cache:
            stair_mesh_cache[stair_key] = _build_stairwell_mesh(
                f"Mesh_Core_Stairs_{label}", fl, floor_h, core_mat_list
            )
        stair_obj = _link_mesh_object(
            f"Lakhta_Core_Stairs_{label}", stair_mesh_cache[stair_key],
            location=(0.0, 0.0, z_b), rotation_z=PLAN_ROT_RAD, collection=col_stairs,
        )
        stair_obj["floor_number"] = fl
        stair_obj["elevation"] = z_t
        stairs.append(stair_obj)

        shaft_key = (fl == 0, round(floor_h, 2), active_mask)
        if shaft_key not in shaft_mesh_cache:
            shaft_mesh_cache[shaft_key] = _build_elevator_shaft_mesh(
                f"Mesh_Core_Shafts_{label}", fl, floor_h, core_mat_list
            )
        shaft_obj = _link_mesh_object(
            f"Lakhta_Elevator_Shafts_{label}", shaft_mesh_cache[shaft_key],
            location=(0.0, 0.0, z_b), rotation_z=PLAN_ROT_RAD, collection=col_shafts,
        )
        shaft_obj["floor_number"] = fl
        shaft_obj["elevation"] = z_t
        elevator_shafts.append(shaft_obj)

    # Animatable elevator cabs (16 showcase cars across 4 shared cab template meshes)
    elevator_cars = build_elevator_cars(master_col, cab_mat_list)

    # Outer structural radial cellular I-beams + chord beams + ceiling coves (86 floors)
    floor_beams = build_floor_beams(master_col, mats)

    # Multi-story Outrigger Belts (L17-18/33-34/49-50/65-66), L80 Diaphragm, Sky-Lobbies & Facade Brackets
    structural_belts = build_structural_belts_and_skylobbies(master_col, mats)

    # Public & upper special zones
    atrium_obj = build_atrium(master_col, mats)
    obs_obj = build_observation_deck(master_col, mats)
    spire_obj = build_spire_framing(master_col, mats)

    # Visitor public route spaces (Entrance #13, WC Restroom, 3F-4F Excursion Table, Planetarium Auditorium)
    visitor_dict = {}
    try:
        import lakhta_visitor_zones
        visitor_dict = lakhta_visitor_zones.build_all_visitor_zones(master_col, mats)
        _clean_legacy_tunnel_primitives(visitor_dict, mats=mats)
    except Exception as e:
        print(f"[lakhta_interior] Note building visitor zones: {e}")

    realism_obj = build_interior_realism_upgrades(master_col, mats)
    panoramic_offices = build_panoramic_office_floors(master_col, mats)

    print(
        f"[lakhta_interior] Built {len(core_slabs)} core levels ({len(slab_mesh_cache)} unique slab meshes), "
        f"40 shafts ({len(elevator_shafts)} per-floor modules), {len(elevator_cars)} animated cabs, "
        f"{len(floor_beams)} radial steel beam floors, {len(structural_belts)} structural belt/skylobby modules, "
        f"Atrium, Observation Deck, Spire framing, {len(panoramic_offices)} furnished panoramic office floors, "
        f"and {len(visitor_dict)} public visitor showcase zones."
    )

    return {
        "master_collection": master_col,
        "core_slabs": core_slabs,
        "core_partitions": core_partitions,
        "stairs": stairs,
        "elevator_shafts": elevator_shafts,
        "elevator_cars": elevator_cars,
        "floor_beams": floor_beams,
        "architectural_belts": structural_belts,
        "atrium": atrium_obj,
        "observation_deck": obs_obj,
        "spire_framing": spire_obj,
        "realism_upgrades": realism_obj,
        "panoramic_offices": panoramic_offices,
        "interior_lighting": mats["interior_lighting"],
        "interior_materials": mats,
        **visitor_dict,
    }


if __name__ == "__main__":
    import lakhta_materials
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = lakhta_materials.create_all_materials()
    geo = lg.build_lakhta_geometry(mats)
    build_lakhta_interior(materials_dict=mats, geo_dict=geo)
    print("[lakhta_interior] Standalone execution succeeded.")
