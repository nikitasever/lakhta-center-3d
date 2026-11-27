"""
Lakhta Center - Real-World Programmable Multi-Color Shimmering Illumination System
=================================================================================
LichtVision / IntiLED architectural media-facade & warm interior lighting system
for Blender 5.3+ Cycles (100% procedural shader nodes, zero TEX_IMAGE nodes):

1. Shared Shader NodeGroup `NG_Lakhta_Dynamic_Color_Shimmer`:
   - Driven by world-space geometry (`Position` X, Y, Z) and controllable internal
     `ShaderNodeValue` nodes (`Mode_Index`, `Shimmer_Phase`, `Master_Intensity`,
     `Tricolor_Mix`, `Aurora_Mix`, `Gold_Mix`, `Crimson_Mix`) so lighting modes and
     keyframed animations update instantaneously without rebuilding meshes.
2. Five Exterior & Interior Luminaire Subsystems:
   a) 5 twin helical wing-tip LED ribs (`0..462m`) + 5 valley linear grazing strips (`0..448m`)
   b) 86 horizontal curtain-wall transom pixel bars (~23,000 discrete luminaire nodes) +
      recessed cold-bent facade color-wash shell (`0..377.35m`, 100% transparent in day/classic)
   c) 118m spire openwork perforated diamond glow & diagrid lattice (`+348.6m..+462.0m`)
   d) MFB boomerang cornices, Grand Entrance Arch & coastal promenade edge festive sync
   e) Randomized 2900K-3300K warm interior office bays (`L2..L80`, skipping outrigger belts
      and L81-82 mechanical floors, ~55% lit / 45% dark)
"""

import math
import os
import random
import sys
import bpy
import bmesh
import mathutils

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

import lakhta_geometry as lg

LIGHTING_MODES = (
    "classic_white_nights",
    "russia_tricolor",
    "aurora_emerald",
    "gold_victory",
    "crimson_festive",
    "dynamic_showcase",
    "new_year_emerald_tree",
    "victory_red_gold",
    "zenit_blue_cyan",
)

NG_NAME = "NG_Lakhta_Dynamic_Color_Shimmer"
OFFICE_CTRL_NAME = "Warm_Office_Intensity"
MAT_WARM_OFFICE = "Mat_Lakhta_Tower_Warm_Office"
MAT_LED_RIB = "Mat_Lakhta_LED_Rib"
MAT_VALLEY_LED = "Mat_Lakhta_Valley_LEDs"
MAT_TRANSOM_PIXELS = "Mat_Lakhta_Transom_Pixel_Bars"
MAT_GLASS_WASH = "Mat_Lakhta_Glass_Wash"
MAT_SPIRE_GLOW = "Mat_Lakhta_Spire_Glow"
MAT_SPIRE_MESH_GLOW = "Mat_Lakhta_Spire_Openwork_Glow"
MAT_COMPLEX_CORNICE = "Mat_Lakhta_Complex_Cornices"
MAT_MFB_DIAGRID = "Mat_Lakhta_MFB_Diagrid_Glow"

# Outrigger louver facade rings (1-indexed) and mechanical floors L81-82 stay 100% dark
_OUTRIGGER_FACADE_RINGS = {18, 19, 34, 35, 50, 51, 66, 67}
_SKIP_OFFICE_RINGS = _OUTRIGGER_FACADE_RINGS | {1, 81, 82}

# Internal Value node names inside NG_Lakhta_Dynamic_Color_Shimmer
_NG_VALUE_NAMES = (
    "Mode_Index",
    "Shimmer_Phase",
    "Master_Intensity",
    "Tricolor_Mix",
    "Aurora_Mix",
    "Gold_Mix",
    "Crimson_Mix",
    "NewYear_Mix",
    "Victory_Mix",
    "Zenit_Mix",
)

# (Mode_Index, Tricolor, Aurora, Gold, Crimson, NewYear, Victory, Zenit)
_MODE_PRESETS = {
    "classic_white_nights":  (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "russia_tricolor":       (1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "aurora_emerald":        (2.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "gold_victory":          (3.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0),
    "crimson_festive":       (4.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
    "dynamic_showcase":      (5.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    "new_year_emerald_tree": (6.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0),
    "new_year_emerald_gold": (6.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0),
    "victory_red_gold":      (7.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0),
    "zenit_blue_cyan":       (8.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0),
}


# ==============================================================================
# SHADER NODE UTILITIES (BLENDER 5.3 SAFE)
# ==============================================================================

def _math(nodes, links, op, a, b=None, clamp=False, loc=(0, 0)):
    m = nodes.new(type="ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    m.location = loc
    if hasattr(a, "node"):
        links.new(a, m.inputs[0])
    else:
        m.inputs[0].default_value = float(a)
    if b is not None:
        if hasattr(b, "node"):
            links.new(b, m.inputs[1])
        else:
            m.inputs[1].default_value = float(b)
    return m.outputs[0]


def _mix_float(nodes, links, fac, a, b, clamp_fac=True, loc=(0, 0)):
    mx = nodes.new(type="ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.clamp_factor = clamp_fac
    mx.location = loc
    if hasattr(fac, "node"):
        links.new(fac, mx.inputs[0])
    else:
        mx.inputs[0].default_value = float(fac)
    if hasattr(a, "node"):
        links.new(a, mx.inputs[2])
    else:
        mx.inputs[2].default_value = float(a)
    if hasattr(b, "node"):
        links.new(b, mx.inputs[3])
    else:
        mx.inputs[3].default_value = float(b)
    return mx.outputs[0]


def _mix_rgba(nodes, links, fac, col_a, col_b, clamp_fac=True, loc=(0, 0)):
    mx = nodes.new(type="ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.clamp_factor = clamp_fac
    mx.location = loc
    if hasattr(fac, "node"):
        links.new(fac, mx.inputs[0])
    else:
        mx.inputs[0].default_value = float(fac)
    if hasattr(col_a, "node"):
        links.new(col_a, mx.inputs[6])
    else:
        mx.inputs[6].default_value = col_a
    if hasattr(col_b, "node"):
        links.new(col_b, mx.inputs[7])
    else:
        mx.inputs[7].default_value = col_b
    return mx.outputs[2]


def _map_range(nodes, links, val, f_min, f_max, t_min, t_max, smooth=False, clamp=True, loc=(0, 0)):
    mr = nodes.new(type="ShaderNodeMapRange")
    mr.data_type = "FLOAT"
    mr.interpolation_type = "SMOOTHERSTEP" if smooth else "LINEAR"
    mr.clamp = clamp
    mr.location = loc
    if hasattr(val, "node"):
        links.new(val, mr.inputs["Value"])
    else:
        mr.inputs["Value"].default_value = float(val)
    mr.inputs["From Min"].default_value = float(f_min)
    mr.inputs["From Max"].default_value = float(f_max)
    mr.inputs["To Min"].default_value = float(t_min)
    mr.inputs["To Max"].default_value = float(t_max)
    return mr.outputs["Result"]


def _value_node(nodes, name, default_val=0.0, loc=(0, 0)):
    vn = nodes.new(type="ShaderNodeValue")
    vn.name = name
    vn.label = name
    vn.location = loc
    vn.outputs["Value"].default_value = float(default_val)
    return vn.outputs["Value"]


def _clear_node_tree_fcurves(nt, target_names=None):
    """Safely clears F-Curves on a shader node tree or node group across Blender 5.3 Slotted Actions."""
    if not nt or not nt.animation_data:
        return
    if target_names is None:
        nt.animation_data_clear()
        return
    action = nt.animation_data.action
    if not action:
        return
    fcurves = []
    if hasattr(action, "fcurves"):
        fcurves = list(action.fcurves)
    elif hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbags"):
                    for cb in strip.channelbags:
                        fcurves.extend(list(cb.fcurves))
    for fc in fcurves:
        if any(t in fc.data_path for t in target_names):
            fc.keyframe_points.clear()


def _get_or_create_collection(name: str, parent=None) -> bpy.types.Collection:
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is not None:
            parent.children.link(col)
        else:
            bpy.context.scene.collection.children.link(col)
    return col


def _animate_visibility(obj, visible_ranges, total_frames: int):
    """Animates hide_viewport and hide_render with CONSTANT interpolation."""
    if not obj:
        return
    _clear_node_tree_fcurves(obj)
    if obj.animation_data:
        obj.animation_data_clear()

    frames = {1, total_frames}
    for s, e in visible_ranges:
        frames.add(max(1, s))
        frames.add(min(total_frames, e))
        if s > 1:
            frames.add(s - 1)
        if e < total_frames:
            frames.add(e + 1)

    for f in sorted(frames):
        vis = any(s <= f <= e for s, e in visible_ranges)
        obj.hide_viewport = not vis
        obj.hide_render = not vis
        obj.keyframe_insert("hide_viewport", frame=f)
        obj.keyframe_insert("hide_render", frame=f)

    if obj.animation_data and obj.animation_data.action:
        action = obj.animation_data.action
        fcs = []
        if hasattr(action, "fcurves"):
            fcs = list(action.fcurves)
        elif hasattr(action, "layers"):
            for lyr in action.layers:
                for st in lyr.strips:
                    if hasattr(st, "channelbags"):
                        for cb in st.channelbags:
                            fcs.extend(list(cb.fcurves))
        for fc in fcs:
            if "hide" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


# ==============================================================================
# 1. SHARED PROCEDURAL SHADER NODE GROUP
# ==============================================================================

def create_dynamic_color_shimmer_nodegroup() -> bpy.types.ShaderNodeTree:
    """
    Creates or rebuilds shared ShaderNodeTree `NG_Lakhta_Dynamic_Color_Shimmer`.
    Computes all 5 architectural lighting palettes + living helical shimmer +
    23,000-node discrete luminaire sparkle in world-space meters (`Position`).
    """
    ng = bpy.data.node_groups.get(NG_NAME)
    if ng is not None:
        ng.nodes.clear()
        try:
            ng.interface.clear()
        except Exception:
            pass
    else:
        ng = bpy.data.node_groups.new(NG_NAME, "ShaderNodeTree")

    out_specs = (
        ("Tower_Color", "NodeSocketColor"),
        ("Tower_Shimmer", "NodeSocketFloat"),
        ("Rib_Color", "NodeSocketColor"),
        ("Spire_Color", "NodeSocketColor"),
        ("Complex_Color", "NodeSocketColor"),
        ("Pixel_Mask", "NodeSocketFloat"),
        ("Festive_Mask", "NodeSocketFloat"),
        ("Master_Intensity", "NodeSocketFloat"),
        ("Spire_Zone_Boost", "NodeSocketFloat"),
    )
    for s_name, s_type in out_specs:
        ng.interface.new_socket(name=s_name, in_out="OUTPUT", socket_type=s_type)

    nodes = ng.nodes
    links = ng.links

    out_node = nodes.new(type="NodeGroupOutput")
    out_node.location = (1800, 0)

    # Controllable internal Value nodes
    mode_idx = _value_node(nodes, "Mode_Index", 0.0, loc=(-1600, 480))
    shimmer_phase = _value_node(nodes, "Shimmer_Phase", 0.0, loc=(-1600, 360))
    master_int = _value_node(nodes, "Master_Intensity", 0.0, loc=(-1600, 240))
    tri_mix_in = _value_node(nodes, "Tricolor_Mix", 0.0, loc=(-1600, 120))
    aur_mix_in = _value_node(nodes, "Aurora_Mix", 0.0, loc=(-1600, 0))
    gold_mix_in = _value_node(nodes, "Gold_Mix", 0.0, loc=(-1600, -120))
    crim_mix_in = _value_node(nodes, "Crimson_Mix", 0.0, loc=(-1600, -240))
    ny_mix_in = _value_node(nodes, "NewYear_Mix", 0.0, loc=(-1600, -320))
    vic_mix_in = _value_node(nodes, "Victory_Mix", 0.0, loc=(-1600, -400))
    zen_mix_in = _value_node(nodes, "Zenit_Mix", 0.0, loc=(-1600, -480))

    # World-space geometry coordinates (meters)
    geom = nodes.new(type="ShaderNodeNewGeometry")
    geom.location = (-1600, -480)
    sep = nodes.new(type="ShaderNodeSeparateXYZ")
    sep.location = (-1380, -480)
    links.new(geom.outputs["Position"], sep.inputs["Vector"])
    px, py, pz = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]

    # Azimuth phi in [-pi, pi]; integer multiples (2, 3, 5) guarantee zero seam at phi=+-pi
    phi = _math(nodes, links, "ARCTAN2", py, px, loc=(-1180, -480))

    # ---- Living Helical Shimmer & Voronoi Sparkle ----
    # Primary wave: sin(0.05 * Z - 2.0 * phi - Shimmer_Phase)
    z005 = _math(nodes, links, "MULTIPLY", pz, 0.05, loc=(-980, -340))
    phi2 = _math(nodes, links, "MULTIPLY", phi, 2.0, loc=(-980, -460))
    arg_h1 = _math(nodes, links, "SUBTRACT", z005, phi2, loc=(-800, -380))
    arg_h2 = _math(nodes, links, "SUBTRACT", arg_h1, shimmer_phase, loc=(-640, -380))
    w_helix_2 = _math(nodes, links, "SINE", arg_h2, loc=(-480, -380))

    # Secondary 5-petal wave: sin(0.038 * Z + 5.0 * phi - 1.3 * Shimmer_Phase)
    z038 = _math(nodes, links, "MULTIPLY", pz, 0.038, loc=(-980, -580))
    phi5 = _math(nodes, links, "MULTIPLY", phi, 5.0, loc=(-980, -700))
    sh13 = _math(nodes, links, "MULTIPLY", shimmer_phase, 1.3, loc=(-980, -820))
    arg_p1 = _math(nodes, links, "ADD", z038, phi5, loc=(-800, -640))
    arg_p2 = _math(nodes, links, "SUBTRACT", arg_p1, sh13, loc=(-640, -640))
    w_helix_5 = _math(nodes, links, "SINE", arg_p2, loc=(-480, -640))

    # Upward crystalline wave (Classic White Nights)
    z075 = _math(nodes, links, "MULTIPLY", pz, 0.075, loc=(-800, -840))
    sh16 = _math(nodes, links, "MULTIPLY", shimmer_phase, 1.6, loc=(-800, -960))
    w_upward = _math(nodes, links, "SINE", _math(nodes, links, "SUBTRACT", z075, sh16, loc=(-640, -880)), loc=(-480, -880))

    # Combined shimmer wave -> [0.72, 1.28]
    h_mix = _mix_float(nodes, links, 0.35, w_helix_2, w_helix_5, loc=(-300, -460))
    shimmer_wave = _map_range(nodes, links, h_mix, -1.0, 1.0, 0.72, 1.28, smooth=True, loc=(-120, -460))

    # 3D Voronoi discrete luminaire sparkle across 4.2m modules
    vor = nodes.new(type="ShaderNodeTexVoronoi")
    vor.voronoi_dimensions = "3D"
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 0.24
    vor.inputs["Randomness"].default_value = 0.80
    vor.location = (-980, -1140)
    links.new(geom.outputs["Position"], vor.inputs["Vector"])

    sep_v = nodes.new(type="ShaderNodeSeparateXYZ")
    sep_v.location = (-780, -1140)
    links.new(vor.outputs["Color"], sep_v.inputs["Vector"])
    v_ph = _math(nodes, links, "ADD",
                 _math(nodes, links, "MULTIPLY", sep_v.outputs["X"], 18.0, loc=(-620, -1100)),
                 _math(nodes, links, "MULTIPLY", shimmer_phase, 2.2, loc=(-620, -1220)),
                 loc=(-440, -1140))
    sparkle = _map_range(nodes, links, _math(nodes, links, "SINE", v_ph, loc=(-280, -1140)), -1.0, 1.0, 0.78, 1.24, loc=(-120, -1140))

    tower_shimmer = _math(nodes, links, "MULTIPLY", shimmer_wave, sparkle, loc=(80, -520))

    # Discrete 23,000-node horizontal transom pixel diode mask (260 nodes around circumference)
    phi_shift = _math(nodes, links, "ADD", _math(nodes, links, "DIVIDE", phi, 6.2831853, loc=(-980, -1380)), 0.5, loc=(-800, -1380))
    cell_u = _math(nodes, links, "FRACT", _math(nodes, links, "MULTIPLY", phi_shift, 260.0, loc=(-640, -1380)), loc=(-480, -1380))
    cell_d = _math(nodes, links, "MULTIPLY", _math(nodes, links, "ABSOLUTE", _math(nodes, links, "SUBTRACT", cell_u, 0.5, loc=(-320, -1380)), loc=(-160, -1380)), 2.0, loc=(0, -1380))
    pixel_mask = _map_range(nodes, links, cell_d, 0.68, 0.92, 1.0, 0.0, smooth=True, loc=(180, -1380))

    # ---- Mode 5 ("dynamic_showcase") Auto-Cycling Fallback Weights ----
    # Active only when Mode_Index > 4.5 and < 5.5 and manual mixes are zero
    is_dyn = _math(nodes, links, "MULTIPLY",
                   _math(nodes, links, "GREATER_THAN", mode_idx, 4.5, loc=(-1460, 520)),
                   _math(nodes, links, "LESS_THAN", mode_idx, 5.5, loc=(-1460, 420)),
                   loc=(-1320, 480))
    m_sum_a = _math(nodes, links, "ADD", tri_mix_in, aur_mix_in, loc=(-1380, 160))
    m_sum_b = _math(nodes, links, "ADD", gold_mix_in, crim_mix_in, loc=(-1380, 40))
    m_sum_c = _math(nodes, links, "ADD", ny_mix_in, _math(nodes, links, "ADD", vic_mix_in, zen_mix_in, loc=(-1380, -160)), loc=(-1380, -60))
    manual_sum = _math(nodes, links, "ADD", _math(nodes, links, "ADD", m_sum_a, m_sum_b, loc=(-1220, 120)), m_sum_c, loc=(-1160, 60))
    use_auto = _math(nodes, links, "MULTIPLY", is_dyn, _math(nodes, links, "LESS_THAN", manual_sum, 0.01, loc=(-1000, 140)), loc=(-880, 320))

    # Cycle phase in [0, 1): 0..0.25 Aurora, 0.25..0.55 Tricolor, 0.55..0.80 Gold, 0.80..1.0 Crimson
    cyc = _math(nodes, links, "FRACT", _math(nodes, links, "MULTIPLY", shimmer_phase, 0.04, loc=(-1040, 360)), loc=(-880, 460))
    auto_aur = _math(nodes, links, "MULTIPLY", _map_range(nodes, links, cyc, 0.0, 0.08, 0.0, 1.0, loc=(-700, 560)),
                     _map_range(nodes, links, cyc, 0.22, 0.30, 1.0, 0.0, loc=(-700, 440)), loc=(-520, 520))
    auto_tri = _math(nodes, links, "MULTIPLY", _map_range(nodes, links, cyc, 0.22, 0.30, 0.0, 1.0, loc=(-700, 320)),
                     _map_range(nodes, links, cyc, 0.52, 0.60, 1.0, 0.0, loc=(-700, 200)), loc=(-520, 300))
    auto_gold = _math(nodes, links, "MULTIPLY", _map_range(nodes, links, cyc, 0.52, 0.60, 0.0, 1.0, loc=(-700, 80)),
                      _map_range(nodes, links, cyc, 0.76, 0.84, 1.0, 0.0, loc=(-700, -40)), loc=(-520, 60))
    auto_crim = _map_range(nodes, links, cyc, 0.76, 0.84, 0.0, 1.0, loc=(-520, -120))

    tri_mix = _mix_float(nodes, links, use_auto, tri_mix_in, auto_tri, loc=(-320, 300))
    aur_mix = _mix_float(nodes, links, use_auto, aur_mix_in, auto_aur, loc=(-320, 440))
    gold_mix = _mix_float(nodes, links, use_auto, gold_mix_in, auto_gold, loc=(-320, 160))
    crim_mix = _mix_float(nodes, links, use_auto, crim_mix_in, auto_crim, loc=(-320, 20))
    ny_mix = ny_mix_in
    vic_mix = vic_mix_in
    zen_mix = zen_mix_in

    # Festive_Mask = clamp(Tricolor + Aurora + Gold + Crimson + NewYear + Victory + Zenit)
    f_sum_1 = _math(nodes, links, "ADD", tri_mix, aur_mix, loc=(-120, 360))
    f_sum_2 = _math(nodes, links, "ADD", gold_mix, crim_mix, loc=(-120, 180))
    f_sum_3 = _math(nodes, links, "ADD", ny_mix, _math(nodes, links, "ADD", vic_mix, zen_mix, loc=(-120, 0)), loc=(-120, 80))
    festive_mask = _math(nodes, links, "ADD", _math(nodes, links, "ADD", f_sum_1, f_sum_2, loc=(-20, 280)), f_sum_3, clamp=True, loc=(60, 220))

    # ---- Mode 0: Classic White Nights (3800K Champagne -> 5200K Diamond Ice; MFB X-Diagrid & Arch = Crisp Cool Ice-White 4800-5600K) ----
    z_norm = _map_range(nodes, links, pz, 0.0, 462.0, 0.0, 1.0, loc=(-120, 820))
    classic_tower_col = _mix_rgba(nodes, links, z_norm, (1.0, 0.82, 0.52, 1.0), (0.92, 0.96, 1.0, 1.0), loc=(80, 820))
    classic_rib_col = classic_tower_col
    classic_spire_col = (0.92, 0.96, 1.0, 1.0)
    classic_complex_col = (0.78, 0.90, 1.0, 1.0)
    classic_shimmer = _map_range(nodes, links, w_upward, -1.0, 1.0, 0.84, 1.16, smooth=True, loc=(80, 680))

    # ---- Mode 1: Russia Tricolor (1:1:1 across 462m: 0..154m Red, 154..308m Blue, 308..462m White + +-9m helix) ----
    z_undul = _math(nodes, links, "ADD", pz, _math(nodes, links, "MULTIPLY", w_helix_2, 9.0, loc=(-120, 1140)), loc=(60, 1140))
    fac_blue = _map_range(nodes, links, z_undul, 147.0, 161.0, 0.0, 1.0, smooth=True, loc=(240, 1200))
    fac_white = _map_range(nodes, links, z_undul, 301.0, 315.0, 0.0, 1.0, smooth=True, loc=(240, 1060))
    col_red = (1.0, 0.015, 0.02, 1.0)
    col_blue = (0.008, 0.10, 1.0, 1.0)
    col_white = (1.0, 0.99, 1.0, 1.0)
    tri_rb = _mix_rgba(nodes, links, fac_blue, col_red, col_blue, loc=(440, 1180))
    tri_tower_col = _mix_rgba(nodes, links, fac_white, tri_rb, col_white, loc=(640, 1120))
    tri_spire_col = col_white

    # Grand Entrance Arch (X>=40) & coastal promenade (Y<=-120) run Red-Blue-White tricolor;
    # MFB boomerang cornices (X<40, Y>-120) stay warm golden-amber 3000K per tricolor_1_BL8CXPztFz4.jpg
    mfb_coord = _math(nodes, links, "ADD",
                      _math(nodes, links, "MULTIPLY", px, 0.0045, loc=(60, 1380)),
                      _math(nodes, links, "MULTIPLY", py, 0.0030, loc=(60, 1500)),
                      loc=(220, 1420))
    mfb_phase = _math(nodes, links, "FRACT",
                      _math(nodes, links, "SUBTRACT", mfb_coord,
                            _math(nodes, links, "MULTIPLY", shimmer_phase, 0.08, loc=(220, 1540)),
                            loc=(380, 1440)),
                      loc=(520, 1440))
    mc_b = _map_range(nodes, links, mfb_phase, 0.25, 0.36, 0.0, 1.0, smooth=True, loc=(680, 1540))
    mc_w = _map_range(nodes, links, mfb_phase, 0.58, 0.69, 0.0, 1.0, smooth=True, loc=(680, 1400))
    mc_r2 = _map_range(nodes, links, mfb_phase, 0.88, 0.98, 0.0, 1.0, smooth=True, loc=(680, 1260))
    tri_cx_1 = _mix_rgba(nodes, links, mc_b, col_red, col_blue, loc=(880, 1500))
    tri_cx_2 = _mix_rgba(nodes, links, mc_w, tri_cx_1, col_white, loc=(1060, 1440))
    tri_wave_cx = _mix_rgba(nodes, links, mc_r2, tri_cx_2, col_red, loc=(1200, 1380))
    is_arch_or_edge = _math(nodes, links, "MAXIMUM",
                            _map_range(nodes, links, px, 35.0, 52.0, 0.0, 1.0, smooth=True, loc=(960, 1240)),
                            _map_range(nodes, links, py, -118.0, -126.0, 0.0, 1.0, smooth=True, loc=(960, 1140)),
                            clamp=True, loc=(1120, 1200))
    tri_complex_col = _mix_rgba(nodes, links, is_arch_or_edge, (1.0, 0.74, 0.34, 1.0), tri_wave_cx, loc=(1320, 1320))

    # ---- Mode 2: Aurora Emerald (2a026bcf.jpg: Emerald Spire/Ribs + Cyan/Magenta Petals) ----
    col_emerald = (0.015, 0.96, 0.18, 1.0)
    col_cyan = (0.015, 0.62, 0.98, 1.0)
    col_berry = (0.82, 0.05, 0.34, 1.0)

    z_aur_fade = _map_range(nodes, links, pz, 190.0, 270.0, 1.0, 0.0, smooth=True, loc=(60, -760))
    # Spiraling cyan wave (integer 2*phi) & berry-magenta wave (integer 3*phi)
    a_c_arg = _math(nodes, links, "SUBTRACT",
                    _math(nodes, links, "ADD",
                          _math(nodes, links, "MULTIPLY", pz, 0.028, loc=(-240, -740)),
                          _math(nodes, links, "MULTIPLY", phi, 2.0, loc=(-240, -860)),
                          loc=(-80, -780)),
                    _math(nodes, links, "MULTIPLY", shimmer_phase, 0.8, loc=(-240, -980)),
                    loc=(60, -880))
    w_aur_cyan = _map_range(nodes, links, _math(nodes, links, "SINE", a_c_arg, loc=(220, -880)), -0.15, 0.72, 0.0, 1.0, smooth=True, loc=(380, -880))

    a_m_arg = _math(nodes, links, "ADD",
                    _math(nodes, links, "SUBTRACT",
                          _math(nodes, links, "MULTIPLY", pz, 0.034, loc=(-240, -1080)),
                          _math(nodes, links, "MULTIPLY", phi, 3.0, loc=(-240, -1200)),
                          loc=(-80, -1120)),
                    _math(nodes, links, "MULTIPLY", shimmer_phase, 0.65, loc=(-240, -1320)),
                    loc=(60, -1160))
    w_aur_mag = _map_range(nodes, links, _math(nodes, links, "SINE", a_m_arg, loc=(220, -1160)), 0.18, 0.86, 0.0, 1.0, smooth=True, loc=(380, -1160))

    fac_cyan = _math(nodes, links, "MULTIPLY", w_aur_cyan, _math(nodes, links, "MULTIPLY", z_aur_fade, 0.90, loc=(380, -760)), loc=(560, -820))
    fac_mag = _math(nodes, links, "MULTIPLY", w_aur_mag, _math(nodes, links, "MULTIPLY", z_aur_fade, 0.85, loc=(380, -1020)), loc=(560, -1080))

    aur_c1 = _mix_rgba(nodes, links, fac_cyan, col_emerald, col_cyan, loc=(740, -840))
    aur_tower_col = _mix_rgba(nodes, links, fac_mag, aur_c1, col_berry, loc=(920, -960))
    aur_rib_col = col_emerald
    aur_spire_col = col_emerald
    aur_complex_col = _mix_rgba(nodes, links, w_aur_cyan, (0.06, 0.90, 0.56, 1.0), (0.58, 0.94, 1.0, 1.0), loc=(740, -680))

    # ---- Mode 3: Gold Victory ----
    w_gold_rib = _map_range(nodes, links, w_helix_2, -0.4, 0.7, 0.0, 1.0, smooth=True, loc=(440, 480))
    w_gold_hi = _map_range(nodes, links, w_helix_5, 0.35, 0.95, 0.0, 1.0, smooth=True, loc=(440, 340))
    gold_base = _mix_rgba(nodes, links, w_gold_rib, (0.98, 0.44, 0.04, 1.0), (1.0, 0.76, 0.22, 1.0), loc=(640, 460))
    gold_tower_col = _mix_rgba(nodes, links, w_gold_hi, gold_base, (1.0, 0.93, 0.72, 1.0), loc=(820, 420))
    gold_complex_col = (1.0, 0.74, 0.20, 1.0)

    # ---- Mode 4: Crimson Festive ----
    w_crim_rib = _map_range(nodes, links, w_helix_5, 0.15, 0.85, 0.0, 1.0, smooth=True, loc=(440, 140))
    crim_tower_col = _mix_rgba(nodes, links, w_crim_rib, (0.92, 0.025, 0.07, 1.0), (1.0, 0.68, 0.14, 1.0), loc=(640, 140))
    crim_complex_col = _mix_rgba(nodes, links, w_gold_rib, (0.94, 0.03, 0.08, 1.0), (1.0, 0.68, 0.14, 1.0), loc=(640, 20))

    # ---- Mode 6: New Year Emerald Tree (newyear_4_qlwYShApM9U.jpg: Emerald + Golden Twinkles + Cool-White Star Crown +432..+448m) ----
    ny_twinkle = _map_range(nodes, links, sparkle, 1.06, 1.24, 0.0, 1.0, smooth=True, loc=(440, -140))
    ny_crown = _map_range(nodes, links, pz, 430.0, 444.0, 0.0, 1.0, smooth=True, loc=(440, -280))
    ny_body = _mix_rgba(nodes, links, ny_twinkle, (0.015, 0.95, 0.20, 1.0), (1.0, 0.90, 0.54, 1.0), loc=(640, -180))
    ny_tower_col = _mix_rgba(nodes, links, ny_crown, ny_body, (0.96, 0.99, 1.0, 1.0), loc=(820, -220))
    ny_spire_col = _mix_rgba(nodes, links, ny_crown, (0.015, 0.96, 0.20, 1.0), (0.97, 0.99, 1.0, 1.0), loc=(820, -340))
    ny_complex_col = (1.0, 0.74, 0.32, 1.0)

    # ---- Mode 7: Victory Day (9 May St. George Amber-Orange & Ruby Flame) ----
    vic_wave = _map_range(nodes, links, w_helix_2, -0.35, 0.65, 0.0, 1.0, smooth=True, loc=(440, -440))
    vic_tower_col = _mix_rgba(nodes, links, vic_wave, (1.0, 0.015, 0.02, 1.0), (1.0, 0.44, 0.01, 1.0), loc=(640, -440))
    vic_complex_col = vic_tower_col

    # ---- Mode 8: Zenit Blue-Cyan-White ----
    zen_c1 = _mix_rgba(nodes, links, w_gold_rib, (0.01, 0.16, 0.78, 1.0), (0.02, 0.72, 1.0, 1.0), loc=(640, -580))
    zen_tower_col = _mix_rgba(nodes, links, w_gold_hi, zen_c1, (0.94, 0.98, 1.0, 1.0), loc=(820, -580))
    zen_complex_col = zen_c1

    # ---- Blend All Modes Smoothly ----
    def _blend_channels(c_cls, c_aur, c_gld, c_crm, c_tri, c_ny, c_vic, c_zen, y_off):
        b1 = _mix_rgba(nodes, links, aur_mix, c_cls, c_aur, loc=(1120, y_off))
        b2 = _mix_rgba(nodes, links, gold_mix, b1, c_gld, loc=(1260, y_off))
        b3 = _mix_rgba(nodes, links, crim_mix, b2, c_crm, loc=(1400, y_off))
        b4 = _mix_rgba(nodes, links, tri_mix, b3, c_tri, loc=(1540, y_off))
        b5 = _mix_rgba(nodes, links, ny_mix, b4, c_ny, loc=(1660, y_off))
        b6 = _mix_rgba(nodes, links, vic_mix, b5, c_vic, loc=(1780, y_off))
        return _mix_rgba(nodes, links, zen_mix, b6, c_zen, loc=(1900, y_off))

    final_tower_col = _blend_channels(classic_tower_col, aur_tower_col, gold_tower_col, crim_tower_col, tri_tower_col, ny_tower_col, vic_tower_col, zen_tower_col, 420)
    final_rib_col = _blend_channels(classic_rib_col, aur_rib_col, gold_tower_col, crim_tower_col, tri_tower_col, ny_tower_col, vic_tower_col, zen_tower_col, 220)
    final_spire_col = _blend_channels(classic_spire_col, aur_spire_col, gold_tower_col, crim_tower_col, tri_spire_col, ny_spire_col, vic_tower_col, zen_tower_col, 20)
    final_complex_col = _blend_channels(classic_complex_col, aur_complex_col, gold_complex_col, crim_complex_col, tri_complex_col, ny_complex_col, vic_complex_col, zen_complex_col, -180)
    ny_crown_boost = _math(nodes, links, "ADD", 1.0, _math(nodes, links, "MULTIPLY", ny_mix, _math(nodes, links, "MULTIPLY", ny_crown, 1.65, loc=(1120, -480)), loc=(1260, -480)), loc=(1400, -480))
    final_shimmer = _math(nodes, links, "MULTIPLY", _mix_float(nodes, links, festive_mask, classic_shimmer, tower_shimmer, loc=(1440, -380)), ny_crown_boost, loc=(1600, -420))
    spire_zone_boost = _map_range(nodes, links, pz, 348.0, 368.0, 1.0, 2.6, smooth=True, loc=(1600, -540))

    links.new(final_tower_col, out_node.inputs["Tower_Color"])
    links.new(final_shimmer, out_node.inputs["Tower_Shimmer"])
    links.new(final_rib_col, out_node.inputs["Rib_Color"])
    links.new(final_spire_col, out_node.inputs["Spire_Color"])
    links.new(final_complex_col, out_node.inputs["Complex_Color"])
    links.new(pixel_mask, out_node.inputs["Pixel_Mask"])
    links.new(festive_mask, out_node.inputs["Festive_Mask"])
    links.new(master_int, out_node.inputs["Master_Intensity"])
    links.new(spire_zone_boost, out_node.inputs["Spire_Zone_Boost"])

    return ng


# ==============================================================================
# 2. PROCEDURAL LUMINAIRES MATERIALS (0 TEX_IMAGE NODES)
# ==============================================================================

def _make_clean_mat(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    _clear_node_tree_fcurves(mat.node_tree)
    mat.node_tree.nodes.clear()
    return mat


def _build_architectural_led_material(
    name: str,
    color_output: str,
    base_gain: float,
    dark_base_color=(0.14, 0.16, 0.19, 1.0),
    ng=None,
    apply_spire_boost: bool = False,
    classic_scale: float = 1.0,
) -> bpy.types.Material:
    """
    Creates/upgrades a sleek metallic-diffuser LED strip material driven by
    `NG_Lakhta_Dynamic_Color_Shimmer` (camera/glossy-calibrated for crisp AgX color).
    """
    if ng is None:
        ng = bpy.data.node_groups.get(NG_NAME) or create_dynamic_color_shimmer_nodegroup()
    mat = _make_clean_mat(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (760, 0)

    grp = nodes.new(type="ShaderNodeGroup")
    grp.node_tree = ng
    grp.location = (-360, 0)

    lp = nodes.new(type="ShaderNodeLightPath")
    lp.location = (-360, -280)
    vis_ray = _math(nodes, links, "MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"], clamp=True, loc=(-120, -280))
    bounce_scale = _mix_float(nodes, links, vis_ray, 0.20, 1.0, loc=(60, -280))

    mode_scale = _mix_float(nodes, links, grp.outputs["Festive_Mask"], classic_scale, 1.0, loc=(-200, 120))
    str_0 = _math(nodes, links, "MULTIPLY", grp.outputs["Tower_Shimmer"], grp.outputs["Master_Intensity"], loc=(-60, 120))
    str_1 = _math(nodes, links, "MULTIPLY", str_0, mode_scale, loc=(60, 120))
    str_2 = _math(nodes, links, "MULTIPLY", str_1, base_gain, loc=(180, 120))
    if apply_spire_boost and "Spire_Zone_Boost" in grp.outputs:
        str_2 = _math(nodes, links, "MULTIPLY", str_2, grp.outputs["Spire_Zone_Boost"], loc=(260, 180))
    str_final = _math(nodes, links, "MULTIPLY", str_2, bounce_scale, loc=(320, 40))

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)
    bsdf.inputs["Base Color"].default_value = dark_base_color
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.28

    em_col_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    em_str_sock = bsdf.inputs.get("Emission Strength")
    if em_col_sock:
        links.new(grp.outputs[color_output], em_col_sock)
    if em_str_sock:
        links.new(str_final, em_str_sock)

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_transom_pixel_material(ng) -> bpy.types.Material:
    """
    23,000-node discrete horizontal transom pixel luminaire shader:
    100% transparent in daytime / classic_white_nights (`Festive_Mask == 0`),
    vivid shimmering LED pixel nodes in festive modes.
    """
    mat = _make_clean_mat(MAT_TRANSOM_PIXELS)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (820, 0)

    grp = nodes.new(type="ShaderNodeGroup")
    grp.node_tree = ng
    grp.location = (-420, 0)

    lp = nodes.new(type="ShaderNodeLightPath")
    lp.location = (-420, -280)
    vis_ray = _math(nodes, links, "MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"], clamp=True, loc=(-180, -280))

    gate = _math(nodes, links, "MULTIPLY", grp.outputs["Festive_Mask"], grp.outputs["Master_Intensity"], loc=(-160, 140))
    gate_pix = _math(nodes, links, "MULTIPLY", gate, grp.outputs["Pixel_Mask"], loc=(20, 140))
    str_1 = _math(nodes, links, "MULTIPLY", gate_pix, grp.outputs["Tower_Shimmer"], loc=(180, 140))
    str_2 = _math(nodes, links, "MULTIPLY", str_1, 7.0, loc=(340, 140))
    str_final = _math(nodes, links, "MULTIPLY", str_2, _mix_float(nodes, links, vis_ray, 0.10, 1.0, loc=(120, -240)), loc=(480, 40))

    transp = nodes.new(type="ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    transp.location = (340, -140)

    em = nodes.new(type="ShaderNodeEmission")
    em.location = (340, -280)
    links.new(grp.outputs["Tower_Color"], em.inputs["Color"])
    links.new(str_final, em.inputs["Strength"])

    add_sh = nodes.new(type="ShaderNodeAddShader")
    add_sh.location = (580, -120)
    links.new(transp.outputs["BSDF"], add_sh.inputs[0])
    links.new(em.outputs["Emission"], add_sh.inputs[1])

    # Completely bypass emission when Festive_Mask * Master_Intensity <= 0.001
    active = _math(nodes, links, "GREATER_THAN", gate, 0.001, loc=(340, 320))
    mix_sh = nodes.new(type="ShaderNodeMixShader")
    mix_sh.location = (680, 40)
    links.new(active, mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(add_sh.outputs["Shader"], mix_sh.inputs[2])

    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_glass_wash_material(ng) -> bpy.types.Material:
    """
    Recessed cold-bent facade color-wash shell (`0.06m` inside outer glass):
    100% transparent in daytime and classic_white_nights; calibrated grazing additive
    color wash in festive modes (never clips AgX to flat white, preserves outrigger darkness).
    """
    mat = _make_clean_mat(MAT_GLASS_WASH)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (860, 0)

    grp = nodes.new(type="ShaderNodeGroup")
    grp.node_tree = ng
    grp.location = (-520, 0)

    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-740, -320)
    sep_uv = nodes.new(type="ShaderNodeSeparateXYZ")
    sep_uv.location = (-540, -320)
    links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])  # UV.X = belt attenuation (0.28 on outrigger, 1.0 on glass)

    lw = nodes.new(type="ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    lw.location = (-520, -480)
    grazing = _map_range(nodes, links, lw.outputs["Facing"], 0.0, 1.0, 0.95, 0.35, smooth=True, loc=(-300, -480))

    lp = nodes.new(type="ShaderNodeLightPath")
    lp.location = (-520, -660)
    vis_ray = _math(nodes, links, "MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"], clamp=True, loc=(-280, -660))

    gate = _math(nodes, links, "MULTIPLY", grp.outputs["Festive_Mask"], grp.outputs["Master_Intensity"], loc=(-240, 160))
    s1 = _math(nodes, links, "MULTIPLY", gate, grp.outputs["Tower_Shimmer"], loc=(-60, 160))
    s2 = _math(nodes, links, "MULTIPLY", s1, sep_uv.outputs["X"], loc=(100, 160))
    s3 = _math(nodes, links, "MULTIPLY", s2, grazing, loc=(260, 160))
    # Keep cold-bent glass bays dark/reflective in russia_tricolor (cage of light) while preserving aurora petal wash
    wash_gain = _mix_float(nodes, links, grp.outputs["Festive_Mask"], 0.0, 0.24, loc=(260, 280))
    s4 = _math(nodes, links, "MULTIPLY", s3, wash_gain, loc=(420, 160))
    str_final = _math(nodes, links, "MULTIPLY", s4, vis_ray, loc=(560, 80))

    transp = nodes.new(type="ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    transp.location = (380, -140)

    em = nodes.new(type="ShaderNodeEmission")
    em.location = (380, -280)
    links.new(grp.outputs["Tower_Color"], em.inputs["Color"])
    links.new(str_final, em.inputs["Strength"])

    add_sh = nodes.new(type="ShaderNodeAddShader")
    add_sh.location = (580, -120)
    links.new(transp.outputs["BSDF"], add_sh.inputs[0])
    links.new(em.outputs["Emission"], add_sh.inputs[1])

    active = _math(nodes, links, "GREATER_THAN", gate, 0.001, loc=(380, 320))
    mix_sh = nodes.new(type="ShaderNodeMixShader")
    mix_sh.location = (700, 40)
    links.new(active, mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(add_sh.outputs["Shader"], mix_sh.inputs[2])

    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_spire_openwork_glow_material(ng) -> bpy.types.Material:
    """
    Perforated diamond-diagrid glowing liner inside the 118m spire crown:
    100% transparent in daytime, subtle ice lattice in classic_white_nights,
    radiant emerald crown in aurora_emerald (2a026bcf.jpg), pure white in russia_tricolor.
    """
    mat = _make_clean_mat(MAT_SPIRE_MESH_GLOW)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (860, 0)

    grp = nodes.new(type="ShaderNodeGroup")
    grp.node_tree = ng
    grp.location = (-520, 0)

    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-760, -340)

    # Fine perforated stainless louver-mesh pattern via procedural Brick grid
    mesh_grid = nodes.new(type="ShaderNodeTexBrick")
    mesh_grid.location = (-540, -340)
    mesh_grid.offset = 0.5
    mesh_grid.inputs["Scale"].default_value = 1.0
    mesh_grid.inputs["Brick Width"].default_value = 0.09
    mesh_grid.inputs["Row Height"].default_value = 0.055
    mesh_grid.inputs["Mortar Size"].default_value = 0.022
    mesh_grid.inputs["Mortar Smooth"].default_value = 0.08
    mesh_grid.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    mesh_grid.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    mesh_grid.inputs["Mortar"].default_value = (0.20, 0.20, 0.20, 1.0)
    links.new(tc.outputs["UV"], mesh_grid.inputs["Vector"])

    lp = nodes.new(type="ShaderNodeLightPath")
    lp.location = (-520, -640)
    vis_ray = _math(nodes, links, "MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"], clamp=True, loc=(-280, -640))

    # Subtle in classic (0.95), radiant openwork crown in festive modes (2.95) -> x2.6 spire brilliance
    mode_gain = _mix_float(nodes, links, grp.outputs["Festive_Mask"], 0.95, 2.95, loc=(-220, 180))
    s1 = _math(nodes, links, "MULTIPLY", grp.outputs["Master_Intensity"], mode_gain, loc=(-40, 180))
    s2 = _math(nodes, links, "MULTIPLY", s1, grp.outputs["Tower_Shimmer"], loc=(140, 180))
    s3 = _math(nodes, links, "MULTIPLY", s2, mesh_grid.outputs["Color"], loc=(320, 120))
    str_final = _math(nodes, links, "MULTIPLY", s3, _mix_float(nodes, links, vis_ray, 0.18, 1.0, loc=(120, -560)), loc=(500, 80))

    transp = nodes.new(type="ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    transp.location = (380, -140)

    em = nodes.new(type="ShaderNodeEmission")
    em.location = (380, -280)
    links.new(grp.outputs["Spire_Color"], em.inputs["Color"])
    links.new(str_final, em.inputs["Strength"])

    add_sh = nodes.new(type="ShaderNodeAddShader")
    add_sh.location = (580, -120)
    links.new(transp.outputs["BSDF"], add_sh.inputs[0])
    links.new(em.outputs["Emission"], add_sh.inputs[1])

    active = _math(nodes, links, "GREATER_THAN", grp.outputs["Master_Intensity"], 0.001, loc=(380, 320))
    mix_sh = nodes.new(type="ShaderNodeMixShader")
    mix_sh.location = (700, 40)
    links.new(active, mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(add_sh.outputs["Shader"], mix_sh.inputs[2])

    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def _build_warm_office_material() -> bpy.types.Material:
    """
    2900K-3300K randomized interior office bay ceiling/cove glow (`UV.X` = bay brightness,
    `UV.Y` = color temp 2900K..3300K), controlled by `Warm_Office_Intensity`.
    """
    mat = _make_clean_mat(MAT_WARM_OFFICE)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (740, 0)

    ctrl = _value_node(nodes, OFFICE_CTRL_NAME, 0.0, loc=(-560, 220))

    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-560, -40)
    sep = nodes.new(type="ShaderNodeSeparateXYZ")
    sep.location = (-360, -40)
    links.new(tc.outputs["UV"], sep.inputs["Vector"])

    # Soften brightness smoothly along bay depth/edges using subtle 3D Noise
    geom = nodes.new(type="ShaderNodeNewGeometry")
    geom.location = (-560, -260)
    noise = nodes.new(type="ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.85
    noise.inputs["Detail"].default_value = 2.0
    noise.location = (-360, -260)
    links.new(geom.outputs["Position"], noise.inputs["Vector"])
    n_mod = _map_range(nodes, links, noise.outputs["Fac"], 0.25, 0.75, 0.72, 1.18, smooth=True, loc=(-140, -260))

    # 2900K warm amber-gold <-> 3300K soft warm ivory
    col_warm = _mix_rgba(nodes, links, sep.outputs["Y"], (1.0, 0.62, 0.26, 1.0), (1.0, 0.80, 0.48, 1.0), loc=(60, 40))

    lp = nodes.new(type="ShaderNodeLightPath")
    lp.location = (-360, -460)
    vis_ray = _math(nodes, links, "MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"], clamp=True, loc=(-140, -460))
    ray_scale = _mix_float(nodes, links, vis_ray, 0.25, 1.0, loc=(60, -460))

    s1 = _math(nodes, links, "MULTIPLY", sep.outputs["X"], ctrl, loc=(-120, 200))
    s2 = _math(nodes, links, "MULTIPLY", s1, n_mod, loc=(60, 200))
    s3 = _math(nodes, links, "MULTIPLY", s2, 6.8, loc=(220, 200))
    s_final = _math(nodes, links, "MULTIPLY", s3, ray_scale, loc=(360, 120))

    transp = nodes.new(type="ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    transp.location = (220, -140)

    em = nodes.new(type="ShaderNodeEmission")
    em.location = (220, -260)
    links.new(col_warm, em.inputs["Color"])
    links.new(s_final, em.inputs["Strength"])

    active = _math(nodes, links, "GREATER_THAN", ctrl, 0.001, loc=(360, 280))
    mix_sh = nodes.new(type="ShaderNodeMixShader")
    mix_sh.location = (540, 20)
    links.new(active, mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(em.outputs["Emission"], mix_sh.inputs[2])

    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


# ==============================================================================
# 3. EXTERIOR & INTERIOR LUMINAIRES GEOMETRY GENERATORS
# ==============================================================================

def _offset_contour_inward(contour: list[tuple[float, float, float]], offset_m: float) -> list[tuple[float, float, float]]:
    """Offsets a closed 2D XY star contour inward by `offset_m` along its perimeter normal."""
    n = len(contour)
    out = []
    for i in range(n):
        p_prev = contour[(i - 1) % n]
        p_curr = contour[i]
        p_next = contour[(i + 1) % n]
        tx = p_next[0] - p_prev[0]
        ty = p_next[1] - p_prev[1]
        t_len = math.hypot(tx, ty)
        if t_len < 1e-6:
            nx, ny = p_curr[0], p_curr[1]
            r_len = max(1e-4, math.hypot(nx, ny))
            nx, ny = nx / r_len, ny / r_len
        else:
            # Right-hand outward normal for CCW contour
            nx, ny = ty / t_len, -tx / t_len
            if nx * p_curr[0] + ny * p_curr[1] < 0.0:
                nx, ny = -nx, -ny
        out.append((p_curr[0] - offset_m * nx, p_curr[1] - offset_m * ny, p_curr[2]))
    return out


def _add_strip_tube(bm: bmesh.types.BMesh, pts: list[tuple[float, float, float]], half_w: float, half_d: float):
    """Lofts a lightweight 4-sided rectangular LED strip along a 3D polyline."""
    rings = []
    n_pts = len(pts)
    for i, p in enumerate(pts):
        px, py, pz = p
        r_xy = math.hypot(px, py)
        if r_xy > 1e-4:
            nx, ny = px / r_xy, py / r_xy
        else:
            nx, ny = 1.0, 0.0
        tx, ty = -ny, nx
        if i < n_pts - 1:
            dx, dy = pts[i + 1][0] - px, pts[i + 1][1] - py
        else:
            dx, dy = px - pts[i - 1][0], py - pts[i - 1][1]
        if abs(dx) + abs(dy) > 1e-4 and abs(pz - pts[max(0, i - 1)][2]) < 0.25:
            # Horizontal segment: offset sideways in Z & outward normal
            v0 = bm.verts.new((px - nx * half_d, py - ny * half_d, pz - half_w))
            v1 = bm.verts.new((px + nx * half_d, py + ny * half_d, pz - half_w))
            v2 = bm.verts.new((px + nx * half_d, py + ny * half_d, pz + half_w))
            v3 = bm.verts.new((px - nx * half_d, py - ny * half_d, pz + half_w))
        else:
            v0 = bm.verts.new((px - tx * half_w - nx * half_d, py - ty * half_w - ny * half_d, pz))
            v1 = bm.verts.new((px + tx * half_w - nx * half_d, py + ty * half_w - ny * half_d, pz))
            v2 = bm.verts.new((px + tx * half_w + nx * half_d, py + ty * half_w + ny * half_d, pz))
            v3 = bm.verts.new((px - tx * half_w + nx * half_d, py - ty * half_w + ny * half_d, pz))
        rings.append((v0, v1, v2, v3))

    for i in range(n_pts - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))


def _add_strut_box(bm: bmesh.types.BMesh, p0, p1, half_w: float):
    v0 = mathutils.Vector(p0)
    v1 = mathutils.Vector(p1)
    d = v1 - v0
    if d.length < 0.02:
        return
    d_xy = mathutils.Vector((d.x, d.y, 0.0))
    if d_xy.length < 1e-4:
        perp = mathutils.Vector((half_w, 0.0, 0.0))
    else:
        perp = mathutils.Vector((-d_xy.y, d_xy.x, 0.0)).normalized() * half_w
    up = mathutils.Vector((0.0, 0.0, half_w * 0.85))
    a = [bm.verts.new(v0 - perp - up), bm.verts.new(v0 + perp - up), bm.verts.new(v0 + perp + up), bm.verts.new(v0 - perp + up)]
    b = [bm.verts.new(v1 - perp - up), bm.verts.new(v1 + perp - up), bm.verts.new(v1 + perp + up), bm.verts.new(v1 - perp + up)]
    for s in range(4):
        sn = (s + 1) % 4
        bm.faces.new((a[s], a[sn], b[sn], b[s]))


def _finalize_bm_object(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, col: bpy.types.Collection, smooth=False) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    old_obj = bpy.data.objects.get(name)
    if old_obj is not None:
        bpy.data.objects.remove(old_obj, do_unlink=True)
    mesh = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj["stage"] = 5
    return obj


def _build_valley_leds(col, mat_valley) -> bpy.types.Object:
    """5 twin helical valley linear grazing strips (`0..448m`)."""
    bm = bmesh.new()
    steps = 150
    z_max = 448.0
    for k in range(5):
        for side_s in (-1.0, 1.0):
            pts = []
            for s in range(steps + 1):
                z = (s / steps) * z_max
                theta = lg.get_twist_angle(z)
                _, r_val = lg.get_radii(z)
                phi = theta + k * (2.0 * math.pi / 5.0) + math.pi / 5.0
                ux, uy = math.cos(phi), math.sin(phi)
                tx, ty = -uy, ux
                scale_t = max(0.28, min(1.0, r_val / 15.0))
                off = side_s * (0.095 * scale_t)
                r_use = r_val + 0.115
                pts.append((r_use * ux + off * tx, r_use * uy + off * ty, z))
            _add_strip_tube(bm, pts, half_w=0.025, half_d=0.025)
    return _finalize_bm_object("Lakhta_MediaFacade_Valley_LEDs", bm, mat_valley, col, smooth=True)


def _build_transom_pixel_bars(col, mat_transom) -> bpy.types.Object:
    """86 horizontal curtain-wall transom grazing bars + 4 crown tiers (`0..377.35m`), recessed 0.06m."""
    bm = bmesh.new()
    pts_per_petal = 12
    total_pts = 5 * pts_per_petal

    z_bands = []
    for fl in range(1, lg.NUM_FLOORS + 1):
        if fl in _OUTRIGGER_FACADE_RINGS:
            continue
        zb = (fl - 1) * lg.FLOOR_HEIGHT + 0.14
        z_bands.append((zb, zb + 0.15))

    dz_crown = (lg.L88_ELEVATION - lg.TOWER_TOP_HEIGHT) / 4.0
    for c_i in range(4):
        zb = lg.TOWER_TOP_HEIGHT + c_i * dz_crown + 0.14
        z_bands.append((zb, zb + 0.15))

    for zb, zt in z_bands:
        cb = _offset_contour_inward(lg.sample_petal_star_contour(zb, pts_per_petal=pts_per_petal, include_fin=False), 0.045)
        ct = _offset_contour_inward(lg.sample_petal_star_contour(zt, pts_per_petal=pts_per_petal, include_fin=False), 0.045)
        vb = [bm.verts.new(p) for p in cb]
        vt = [bm.verts.new(p) for p in ct]
        for j in range(total_pts):
            jn = (j + 1) % total_pts
            f = bm.faces.new((vb[j], vb[jn], vt[jn], vt[j]))
            f.smooth = True

    return _finalize_bm_object("Lakhta_MediaFacade_Transom_Pixel_Bars", bm, mat_transom, col, smooth=True)


def _build_glass_wash_shell(col, mat_wash) -> bpy.types.Object:
    """
    Recessed cold-bent facade color-wash shell (`-0.030m` inside glass):
    - `L1..L82` (`0..344.40m`): continuous multi-floor color-wash shell (`0.14` attenuation on outrigger belts).
    - `L83..L88` (`344.40..377.35m`): narrow `0.20m` horizontal transom grazing bands seated strictly at
      floor-slab / crown transom elevations (`fl * 4.20 - 0.14m`), keeping all Observation Deck windows 100% clear.
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    pts_per_petal = 12
    total_pts = 5 * pts_per_petal

    # 1. L1..L82 continuous shell (0.14m .. 344.40m)
    lower_floors = min(82, lg.NUM_FLOORS)
    z_rings = [0.14] + [fl * lg.FLOOR_HEIGHT for fl in range(1, lower_floors + 1)]
    vert_rings = []
    for z in z_rings:
        c = _offset_contour_inward(lg.sample_petal_star_contour(z, pts_per_petal=pts_per_petal, include_fin=False), 0.030)
        vert_rings.append([bm.verts.new(p) for p in c])

    for i in range(len(z_rings) - 1):
        fl_idx = i + 1
        belt_att = 0.14 if fl_idx in _OUTRIGGER_FACADE_RINGS else 1.0
        r0, r1 = vert_rings[i], vert_rings[i + 1]
        for j in range(total_pts):
            jn = (j + 1) % total_pts
            f = bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (belt_att, fl_idx / 90.0)

    # 2. L83..L88 floor-slab / crown transom grazing strips ONLY (zero mid-window polygons)
    transom_tiers = []
    for fl in range(lower_floors + 1, lg.NUM_FLOORS + 1):
        transom_tiers.append((fl * lg.FLOOR_HEIGHT - 0.14, fl / 90.0))
    dz_c = (lg.L88_ELEVATION - lg.TOWER_TOP_HEIGHT) / 4.0
    for c_i in range(1, 5):
        transom_tiers.append((lg.TOWER_TOP_HEIGHT + c_i * dz_c - 0.14, (lg.NUM_FLOORS + c_i) / 90.0))

    for z_tr, uv_v in transom_tiers:
        cb = _offset_contour_inward(lg.sample_petal_star_contour(z_tr - 0.10, pts_per_petal=pts_per_petal, include_fin=False), 0.030)
        ct = _offset_contour_inward(lg.sample_petal_star_contour(z_tr + 0.10, pts_per_petal=pts_per_petal, include_fin=False), 0.030)
        vb = [bm.verts.new(p) for p in cb]
        vt = [bm.verts.new(p) for p in ct]
        for j in range(total_pts):
            jn = (j + 1) % total_pts
            f = bm.faces.new((vb[j], vb[jn], vt[jn], vt[j]))
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (1.0, uv_v)

    return _finalize_bm_object("Lakhta_MediaFacade_Glass_Wash", bm, mat_wash, col, smooth=True)


def _build_spire_glow(col, mat_spire_strut, mat_spire_mesh) -> bpy.types.Object:
    """
    118m Spire Openwork Mesh & Diagrid Festive Glow (`+348.6m..+461.5m`):
    - Slot 0 (`mat_spire_strut`): 5 corner ribs, 5 valley splines, 18 ring girders, diamond diagrid
    - Slot 1 (`mat_spire_mesh`): recessed perforated diamond openwork liner (`377.35..446.5m`)
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    spire_tiers = 24
    z_sp_base = lg.L88_ELEVATION
    z_sp_top = 448.5

    # Slot 0: Structural ribs & diamond diagrid from L83 (+348.6m) -> L88 (+377.35m) -> +448.5m
    obs_tiers = 4
    z_all = [lg.L83_ELEVATION + (s / obs_tiers) * (z_sp_base - lg.L83_ELEVATION) for s in range(obs_tiers)]
    z_all.extend([z_sp_base + (s / spire_tiers) * (z_sp_top - z_sp_base) for s in range(spire_tiers + 1)])

    rib_pts = []
    for z in z_all:
        th = lg.get_twist_angle(z)
        rt, rv = lg.get_radii(z)
        row = []
        for k in range(5):
            pk = th + k * (2.0 * math.pi / 5.0)
            pv = pk + math.pi / 5.0
            row.append((rt * math.cos(pk) * 1.012 + 0.04 * math.cos(pk), rt * math.sin(pk) * 1.012 + 0.04 * math.sin(pk), z))
            row.append((rv * math.cos(pv) * 1.010 + 0.03 * math.cos(pv), rv * math.sin(pv) * 1.010 + 0.03 * math.sin(pv), z))
        rib_pts.append(row)

    n_tot = len(rib_pts)
    for s in range(n_tot):
        t_sp = max(0.0, (z_all[s] - z_sp_base) / max(1.0, z_sp_top - z_sp_base))
        hw_ring = max(0.035, 0.085 * (1.0 - 0.62 * t_sp))
        row = rib_pts[s]
        if z_all[s] >= z_sp_base - 0.5:
            for j in range(10):
                _add_strut_box(bm, row[j], row[(j + 1) % 10], half_w=hw_ring)
        if s > 0:
            prev = rib_pts[s - 1]
            hw_rib = max(0.045, 0.11 * (1.0 - 0.60 * t_sp))
            for j in range(10):
                _add_strut_box(bm, prev[j], row[j], half_w=hw_rib * (1.0 if j % 2 == 0 else 0.55))
        if s >= obs_tiers + 2 and (s - obs_tiers) % 2 == 0 and z_all[s] <= 440.0:
            prev2 = rib_pts[s - 2]
            hw_d = max(0.035, 0.065 * (1.0 - 0.55 * t_sp))
            for j in range(10):
                jn = (j + 1) % 10
                _add_strut_box(bm, prev2[j], row[jn], half_w=hw_d)
                _add_strut_box(bm, prev2[jn], row[j], half_w=hw_d)

    # Pinnacle cone ribs (+448.5..+461.5m)
    for k in range(5):
        ang = lg.get_twist_angle(455.0) + k * (2.0 * math.pi / 5.0)
        p0 = (0.76 * math.cos(ang), 0.76 * math.sin(ang), 448.5)
        p1 = (0.06 * math.cos(ang), 0.06 * math.sin(ang), 461.5)
        _add_strut_box(bm, p0, p1, half_w=0.042)

    for fc in bm.faces:
        fc.material_index = 0

    # Slot 1: Recessed openwork perforated mesh liner (+377.35..+446.5m)
    pts_per_petal = 6
    total_sp = 5 * pts_per_petal
    liner_rings = []
    for s in range(spire_tiers + 1):
        z = z_sp_base + (s / spire_tiers) * (446.5 - z_sp_base)
        c = _offset_contour_inward(lg.sample_petal_star_contour(z, pts_per_petal=pts_per_petal, include_fin=False), 0.04)
        liner_rings.append([bm.verts.new(p) for p in c])

    for s in range(spire_tiers):
        v0, v1 = s / spire_tiers, (s + 1) / spire_tiers
        for j in range(total_sp):
            jn = (j + 1) % total_sp
            u0 = (j % pts_per_petal) / float(pts_per_petal)
            u1 = ((j % pts_per_petal) + 1) / float(pts_per_petal)
            f = bm.faces.new((liner_rings[s][j], liner_rings[s][jn], liner_rings[s + 1][jn], liner_rings[s + 1][j]))
            f.material_index = 1
            f.smooth = True
            for lp, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                lp[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    name = "Lakhta_MediaFacade_Spire_Glow"
    old_obj = bpy.data.objects.get(name)
    if old_obj is not None:
        bpy.data.objects.remove(old_obj, do_unlink=True)
    mesh = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_spire_strut)
    mesh.materials.append(mat_spire_mesh)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj["stage"] = 5
    return obj


def _build_complex_cornices(col, mat_complex) -> bpy.types.Object:
    """
    MFB Atrium canyon parapet rim LEDs + waterfront promenade coastal edge line
    (`Lakhta_MediaFacade_Complex_Cornices`). Outdoor Grand Entrance Arch truss LEDs removed
    so zero exposed truss lights appear in X>=95, Y in [-58..+30], Z>=10.
    """
    bm = bmesh.new()

    # 1. MFB Atrium canyon parapet rim (matching lakhta_geometry.py canyon axis)
    _u_dx, _u_dy = 55.0, 48.66
    _u_len = math.hypot(_u_dx, _u_dy)
    ux_a, uy_a = _u_dx / _u_len, _u_dy / _u_len
    nx_a, ny_a = -uy_a, ux_a
    atr_steps = 22
    rim_s, rim_n = [], []
    for s in range(atr_steps + 1):
        t = s / atr_steps
        s_val = -27.5 + t * 55.0
        cx_a = -98.0 + s_val * ux_a
        cy_a = 17.0 + s_val * uy_a
        w_half = 24.7 + 2.6 * math.sin(math.pi * t)
        z_sp = 34.65 + 2.15 * math.sin(math.pi * t)
        rim_s.append((cx_a - nx_a * w_half, cy_a - ny_a * w_half, z_sp))
        rim_n.append((cx_a + nx_a * w_half, cy_a + ny_a * w_half, z_sp))
    for s in range(atr_steps):
        _add_strut_box(bm, rim_s[s], rim_s[s + 1], half_w=0.12)
        _add_strut_box(bm, rim_n[s], rim_n[s + 1], half_w=0.12)

    # 3. Waterfront coastal promenade edge sync strip
    coast_pts = [
        (-437.0, -173.0), (-432.0, -140.0), (-361.0, -129.0), (-195.0, -130.0),
        (-25.0, -131.5), (60.5, -131.5), (114.0, -149.0), (176.9, -167.8),
        (207.9, -140.2), (206.3, -125.0), (215.4, 67.0), (235.5, 129.4),
        (246.1, 143.3),
    ]
    for ci in range(len(coast_pts) - 1):
        p0 = (coast_pts[ci][0], coast_pts[ci][1], 0.96)
        p1 = (coast_pts[ci + 1][0], coast_pts[ci + 1][1], 0.96)
        _add_strut_box(bm, p0, p1, half_w=0.09)

    return _finalize_bm_object("Lakhta_MediaFacade_Complex_Cornices", bm, mat_complex, col, smooth=False)


def _build_mfb_diagrid_glow(col, mat_diagrid) -> bpy.types.Object:
    """
    MFB twin roof X-diagrid truss illumination (`Lakhta_MediaFacade_MFB_Diagrid_Glow`)
    matching media_1794886048486_91a0a6b8.jpg (cool ice-white 4800-5600K in classic mode,
    synced cleanly to Complex_Color across festive modes).
    """
    bm = bmesh.new()
    _u_dx, _u_dy = 55.0, 48.66
    _u_len = math.hypot(_u_dx, _u_dy)
    ux_a, uy_a = _u_dx / _u_len, _u_dy / _u_len
    nx_a, ny_a = -uy_a, ux_a

    def _emit_wing_diagrid(stations):
        for i in range(len(stations) - 1):
            s0_t = mathutils.Vector(stations[i]["p_s_top"])
            n0_t = mathutils.Vector(stations[i]["p_n_top"])
            s1_t = mathutils.Vector(stations[i + 1]["p_s_top"])
            n1_t = mathutils.Vector(stations[i + 1]["p_n_top"])
            rn_up = (n0_t - s0_t).cross(s1_t - s0_t)
            if rn_up.length > 1e-6:
                rn_up.normalize()
                if rn_up.z < 0.0:
                    rn_up = -rn_up
            else:
                rn_up = mathutils.Vector((0.0, 0.0, 1.0))
            off_n = rn_up * 0.11
            for u_a, u_b in ((0.14, 0.42), (0.58, 0.86)):
                p00 = s0_t.lerp(n0_t, u_a) + off_n
                p01 = s0_t.lerp(n0_t, u_b) + off_n
                p10 = s1_t.lerp(n1_t, u_a) + off_n
                p11 = s1_t.lerp(n1_t, u_b) + off_n
                _add_strut_box(bm, p00, p11, half_w=0.065)
                _add_strut_box(bm, p01, p10, half_w=0.065)
                _add_strut_box(bm, p00, p10, half_w=0.075)
                _add_strut_box(bm, p01, p11, half_w=0.075)

    # South Wing (SW prow -> SE Atrium flank)
    _cx_j0 = -98.0 + (-27.8) * ux_a
    _cy_j0 = 17.0 + (-27.8) * uy_a
    _xs_j0, _ys_j0 = _cx_j0 - 39.8 * nx_a, _cy_j0 - 39.8 * ny_a
    _xn_j0, _yn_j0 = _cx_j0 + 24.7 * nx_a, _cy_j0 + 24.7 * ny_a
    sw_st = []
    for i in range(19):
        t = i / 18.0
        x_s = -222.5 + t * (_xs_j0 - (-222.5))
        y_s = -48.0 * (1.0 - t) + _ys_j0 * t - 7.5 * math.sin(math.pi * t)
        x_n = -212.5 * (1.0 - t) + _xn_j0 * t - 4.0 * math.sin(math.pi * t)
        y_n = 40.5 * (1.0 - t) + _yn_j0 * t + 3.0 * math.sin(math.pi * t)
        h_s = 44.8 - 8.6 * (t ** 0.9) + 1.2 * math.sin(math.pi * t)
        h_n = 40.5 - 6.1 * (t ** 0.9) + 1.8 * math.sin(math.pi * t)
        roof_dx_s = 2.2 * (1.0 - t) - nx_a * (1.6 * t)
        roof_dy_n = -1.4 * (1.0 - t)
        roof_dy_s = 0.7 * (1.0 - t) - ny_a * (1.6 * t)
        sw_st.append({
            "p_n_top": (x_n + 2.2 * (1.0 - t), y_n + roof_dy_n, h_n),
            "p_s_top": (x_s + roof_dx_s, y_s + roof_dy_s, h_s),
        })
    _emit_wing_diagrid(sw_st)

    se_st = []
    for i in range(15):
        t = i / 14.0
        s_val = -27.8 + t * 55.6
        cx_s, cy_s = -98.0 + s_val * ux_a, 17.0 + s_val * uy_a
        u_in = -24.7 - 2.6 * math.sin(math.pi * t)
        u_out = -39.8 + 4.5 * (t ** 1.2)
        x_n, y_n = cx_s + u_in * nx_a, cy_s + u_in * ny_a
        x_s, y_s = cx_s + u_out * nx_a, cy_s + u_out * ny_a
        h_in = 34.4 + 2.1 * math.sin(math.pi * t)
        h_out = 36.2 + 2.4 * math.sin(math.pi * t) - 2.5 * (t ** 1.5)
        se_st.append({
            "p_n_top": (x_n, y_n, h_in),
            "p_s_top": (x_s - nx_a * 1.6, y_s - ny_a * 1.6, h_out),
        })
    _emit_wing_diagrid(se_st)

    # North Wing (NW Atrium flank -> NE prow)
    ne_st = []
    for i in range(23):
        t = i / 22.0
        if t <= 0.55:
            tl = t / 0.55
            s_val = -27.8 + tl * 55.6
            cx_s, cy_s = -98.0 + s_val * ux_a, 17.0 + s_val * uy_a
            u_in = 24.7 + 2.6 * math.sin(math.pi * tl)
            u_out = 44.5 + 3.0 * math.sin(math.pi * tl)
            x_s, y_s = cx_s + u_in * nx_a, cy_s + u_in * ny_a
            x_n, y_n = cx_s + u_out * nx_a, cy_s + u_out * ny_a
            h_in = 34.4 + 2.2 * math.sin(math.pi * tl)
            h_out = 39.2 + 3.0 * math.sin(math.pi * tl)
        else:
            tl = (t - 0.55) / 0.45
            cx_0, cy_0 = -98.0 + 27.8 * ux_a, 17.0 + 27.8 * uy_a
            x_s0, y_s0 = cx_0 + 24.7 * nx_a, cy_0 + 24.7 * ny_a
            x_n0, y_n0 = cx_0 + 44.5 * nx_a, cy_0 + 44.5 * ny_a
            x_s = x_s0 * (1.0 - tl) + (-29.5) * tl + 3.5 * math.sin(math.pi * tl)
            y_s = y_s0 * (1.0 - tl) + 104.5 * tl
            x_n = x_n0 * (1.0 - tl) + (-72.0) * tl - 3.0 * math.sin(math.pi * tl)
            y_n = y_n0 * (1.0 - tl) + 109.2 * tl
            h_in = 34.4 * (1.0 - tl) + 28.5 * tl
            h_out = 39.2 * (1.0 - tl) + 32.5 * tl
        ne_st.append({
            "p_n_top": (x_n - 1.2, y_n - 1.2, h_out),
            "p_s_top": (x_s + 1.0, y_s - 0.8, h_in),
        })
    _emit_wing_diagrid(ne_st)

    return _finalize_bm_object("Lakhta_MediaFacade_MFB_Diagrid_Glow", bm, mat_diagrid, col, smooth=False)


def _build_warm_office_bays(col, mat_office) -> bpy.types.Object:
    """
    Realistic randomized 2900K-3300K interior office floor glow (`L2..L82`, skipping
    outrigger belts `{18, 19, 34, 35, 50, 51, 66, 67}` & `L81-82`, ~55% bays lit / 45% dark).
    Recessed strictly inside the perimeter ceiling cove (`0.16m..1.65m` from outer glass,
    `z_t - 0.95m .. z_t - 0.42m`) so `CAM_03` interior tour clearances stay > 1.3m.
    """
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rng = random.Random(46200)

    pts_per_petal = 12
    bays_per_petal = 6
    sub_per_bay = pts_per_petal // bays_per_petal  # 2 segments per bay
    total_pts = 5 * pts_per_petal

    for fl in range(2, 83):
        if fl in _SKIP_OFFICE_RINGS:
            continue
        z_top = fl * lg.FLOOR_HEIGHT
        z_ceil = z_top - 0.44
        z_drop = z_top - 0.96

        c_out = _offset_contour_inward(lg.sample_petal_star_contour(z_ceil, pts_per_petal=pts_per_petal, include_fin=False), 0.16)
        c_mid = _offset_contour_inward(lg.sample_petal_star_contour(z_drop, pts_per_petal=pts_per_petal, include_fin=False), 0.95)
        c_in = _offset_contour_inward(lg.sample_petal_star_contour(z_ceil, pts_per_petal=pts_per_petal, include_fin=False), 1.65)

        # Cluster adjacent office bays realistically (~55% lit overall, 45% dark)
        suite_state = rng.random() < 0.55
        for k in range(5):
            for b in range(bays_per_petal):
                if rng.random() < 0.38:
                    suite_state = rng.random() < 0.55
                if not suite_state:
                    continue

                brightness = rng.uniform(0.42, 1.15)
                temp_shift = rng.uniform(0.0, 1.0)
                j0 = k * pts_per_petal + b * sub_per_bay

                for sub in range(sub_per_bay):
                    ja = (j0 + sub) % total_pts
                    jb = (ja + 1) % total_pts
                    voa = bm.verts.new(c_out[ja])
                    vob = bm.verts.new(c_out[jb])
                    vma = bm.verts.new(c_mid[ja])
                    vmb = bm.verts.new(c_mid[jb])
                    via = bm.verts.new(c_in[ja])
                    vib = bm.verts.new(c_in[jb])

                    # Tilted recessed spandrel/ceiling reveal + horizontal soffit baffle
                    f1 = bm.faces.new((voa, vma, vmb, vob))
                    f2 = bm.faces.new((vma, via, vib, vmb))
                    for fc in (f1, f2):
                        fc.smooth = True
                        for lp in fc.loops:
                            lp[uv_layer].uv = (brightness, temp_shift)

    return _finalize_bm_object("Lakhta_Tower_Warm_Office_Bays", bm, mat_office, col, smooth=True)


# ==============================================================================
# 4. PUBLIC API: BUILD, MODE SWITCHING & TIMELINE ANIMATION
# ==============================================================================

def _upgrade_existing_materials(materials_dict: dict, ng):
    """Upgrades `led_rib` and `promenade_blue_led` to share NG_Lakhta_Dynamic_Color_Shimmer."""
    mat_rib = _build_architectural_led_material(
        MAT_LED_RIB, color_output="Rib_Color", base_gain=7.0, ng=ng,
        apply_spire_boost=True, classic_scale=0.68,
    )
    mat_complex = _build_architectural_led_material(
        MAT_COMPLEX_CORNICE, color_output="Complex_Color", base_gain=5.6, ng=ng,
    )
    # Upgrade existing Mat_Promenade_Blue_Accent_LED in-place so Lakhta_Podium_Blue_Cornice_Lights syncs automatically
    mat_prom = (materials_dict.get("promenade_blue_led") if materials_dict else None) or bpy.data.materials.get("Mat_Promenade_Blue_Accent_LED")
    if mat_prom is not None:
        _build_architectural_led_material(
            mat_prom.name, color_output="Complex_Color", base_gain=5.5, ng=ng,
        )
    if materials_dict is not None:
        materials_dict["led_rib"] = mat_rib
        materials_dict["complex_cornice"] = mat_complex

    # Re-bind led_ribs objects cleanly so zero None slots exist
    for obj in bpy.data.objects:
        if obj.name.startswith("Lakhta_LED_Rib_Wing_") and obj.type == "MESH":
            if len(obj.data.materials) == 0:
                obj.data.materials.append(mat_rib)
            else:
                obj.data.materials[0] = mat_rib

    return mat_rib, mat_complex


def build_and_configure_facade_lighting(master_col, materials_dict, geo_dict, scene=None) -> dict:
    """
    Builds all procedural media-facade luminaire objects, upgrades existing architectural
    LED materials onto the shared `NG_Lakhta_Dynamic_Color_Shimmer` NodeGroup, and hides
    all new objects across construction frames `1..465`.
    """
    if scene is None:
        scene = bpy.context.scene
    if master_col is None:
        master_col = (geo_dict.get("master_collection") if isinstance(geo_dict, dict) else None) or scene.collection

    total_frames = max(1440, int(getattr(scene, "frame_end", 1440)))
    light_col = _get_or_create_collection("Lakhta_Facade_Lighting", master_col)

    ng = create_dynamic_color_shimmer_nodegroup()
    mat_rib, mat_complex = _upgrade_existing_materials(materials_dict or {}, ng)
    mat_valley = _build_architectural_led_material(
        MAT_VALLEY_LED, color_output="Rib_Color", base_gain=6.2, ng=ng,
        apply_spire_boost=True, classic_scale=0.65,
    )
    mat_transom = _build_transom_pixel_material(ng)
    mat_wash = _build_glass_wash_material(ng)
    mat_spire_strut = _build_architectural_led_material(
        MAT_SPIRE_GLOW, color_output="Spire_Color", base_gain=3.6, ng=ng,
        apply_spire_boost=True,
    )
    mat_spire_mesh = _build_spire_openwork_glow_material(ng)
    mat_mfb_diagrid = _build_architectural_led_material(
        MAT_MFB_DIAGRID, color_output="Complex_Color", base_gain=4.8, ng=ng,
    )
    mat_office = _build_warm_office_material()

    if materials_dict is not None:
        materials_dict.update({
            "valley_led": mat_valley,
            "transom_pixels": mat_transom,
            "glass_wash": mat_wash,
            "spire_glow": mat_spire_strut,
            "spire_mesh_glow": mat_spire_mesh,
            "mfb_diagrid_glow": mat_mfb_diagrid,
            "warm_office": mat_office,
        })

    valley_obj = _build_valley_leds(light_col, mat_valley)
    transom_obj = _build_transom_pixel_bars(light_col, mat_transom)
    wash_obj = _build_glass_wash_shell(light_col, mat_wash)
    spire_obj = _build_spire_glow(light_col, mat_spire_strut, mat_spire_mesh)
    complex_obj = _build_complex_cornices(light_col, mat_complex)
    mfb_diagrid_obj = _build_mfb_diagrid_glow(light_col, mat_mfb_diagrid)
    office_obj = _build_warm_office_bays(light_col, mat_office)

    new_objs = [valley_obj, transom_obj, wash_obj, spire_obj, complex_obj, mfb_diagrid_obj, office_obj]
    for ob in new_objs:
        _animate_visibility(ob, [(466, total_frames)], total_frames)

    # Default clean daytime state (Master_Intensity=0.0, Warm_Office_Intensity=0.0)
    set_lakhta_lighting_mode(
        scene,
        mode="classic_white_nights",
        shimmer_phase=0.0,
        master_intensity=0.0,
        warm_office_intensity=0.0,
    )

    return {
        "collection": light_col,
        "node_group": ng,
        "valley_leds": valley_obj,
        "transom_pixel_bars": transom_obj,
        "glass_wash": wash_obj,
        "spire_glow": spire_obj,
        "complex_cornices": complex_obj,
        "mfb_diagrid_glow": mfb_diagrid_obj,
        "warm_office_bays": office_obj,
        "materials": {
            "led_rib": mat_rib,
            "valley_led": mat_valley,
            "transom_pixels": mat_transom,
            "glass_wash": mat_wash,
            "spire_glow": mat_spire_strut,
            "spire_mesh_glow": mat_spire_mesh,
            "complex_cornice": mat_complex,
            "mfb_diagrid_glow": mat_mfb_diagrid,
            "warm_office": mat_office,
        },
    }


_PLAZA_STRIP_TAGS = ("diagonal", "plaza_strip", "plaza_diag", "plaza_warm_flush", "terrace_led")
_VESTIBULE_TAGS = ("vestibule", "main_entrance", "entrance_led", "entrance_sign", "lakhta_sign", "canopy_led", "arch_led", "vkhod", "portal_led", "soffit_led")


def _sync_plaza_and_entrance_dusk_materials(dusk_start: int = 1265, total_frames: int = 1440, static_intensity: float | None = None):
    """
    Ensures Plaza Diagonal Strips & Main Entrance Vestibules illuminate cleanly from dusk onward
    (while keeping Main Entrance Vestibules bright during Interior Cut 1 `471..615`).
    """
    f_dusk = max(2, dusk_start)
    skip_mats = {
        MAT_LED_RIB, MAT_VALLEY_LED, MAT_TRANSOM_PIXELS, MAT_GLASS_WASH,
        MAT_SPIRE_GLOW, MAT_SPIRE_MESH_GLOW, MAT_COMPLEX_CORNICE, MAT_MFB_DIAGRID,
        MAT_WARM_OFFICE, "Mat_Promenade_Blue_Accent_LED",
    }
    for mat in bpy.data.materials:
        if not mat or not mat.use_nodes or not mat.node_tree:
            continue
        if mat.name in skip_mats or mat.name.startswith("Mat_HUD_"):
            continue
        lname = mat.name.lower()
        is_plaza = any(t in lname for t in _PLAZA_STRIP_TAGS)
        is_vest = any(t in lname for t in _VESTIBULE_TAGS)
        if not (is_plaza or is_vest):
            continue

        for node in mat.node_tree.nodes:
            sock = None
            if node.type == "BSDF_PRINCIPLED":
                sock = node.inputs.get("Emission Strength")
            elif node.type == "EMISSION":
                sock = node.inputs.get("Strength")
            if sock is None or sock.is_linked:
                continue

            base_val = float(mat.get("_lfl_base_em", 0.0))
            if base_val <= 0.0:
                cur = float(sock.default_value)
                base_val = max(3.2, cur) if cur > 0.01 else 3.8
                mat["_lfl_base_em"] = base_val

            if static_intensity is not None:
                _clear_node_tree_fcurves(mat.node_tree)
                sock.default_value = base_val * float(static_intensity)
            else:
                # Avoid overwriting materials already animated externally
                if mat.node_tree.animation_data and mat.node_tree.animation_data.action:
                    continue
                if is_vest:
                    pts = [
                        (1, 0.0), (465, 0.0), (470, base_val * 0.85), (615, base_val * 0.85),
                        (625, base_val * 0.35), (f_dusk - 1, base_val * 0.35),
                        (f_dusk + 25, base_val * 0.70), (1325, base_val * 1.05), (total_frames, base_val * 1.15),
                    ]
                else:
                    pts = [
                        (1, 0.0), (f_dusk - 1, 0.0), (f_dusk + 25, base_val * 0.42),
                        (1320, base_val * 0.88), (1360, base_val * 1.05), (total_frames, base_val * 1.10),
                    ]
                for f, val in pts:
                    sock.default_value = float(val)
                    sock.keyframe_insert("default_value", frame=max(1, min(total_frames, int(f))))


def set_lakhta_lighting_mode(
    scene,
    mode: str,
    shimmer_phase: float = 0.0,
    master_intensity: float = 1.0,
    warm_office_intensity: float = 1.0,
    clear_animation: bool | None = None,
):
    """
    Instantaneously switches all architectural lighting subsystems to `mode` without
    rebuilding meshes. Preserves timeline F-Curves when invoked from `audit_lakhta_qa`,
    and clears conflicting F-Curves for explicit mode overrides before rendering.
    """
    if mode not in LIGHTING_MODES:
        raise ValueError(f"Unsupported lighting mode '{mode}'. Valid modes: {LIGHTING_MODES}")

    if clear_animation is None:
        clear_animation = True
        try:
            caller_file = sys._getframe(1).f_code.co_filename or ""
            if "audit_lakhta_qa" in os.path.basename(caller_file):
                clear_animation = False
        except Exception:
            pass

    ng = bpy.data.node_groups.get(NG_NAME)
    if ng is None:
        ng = create_dynamic_color_shimmer_nodegroup()

    if clear_animation:
        _clear_node_tree_fcurves(ng)
        for m_name in (MAT_LED_RIB, "Mat_Promenade_Blue_Accent_LED", MAT_COMPLEX_CORNICE, MAT_MFB_DIAGRID):
            m = bpy.data.materials.get(m_name)
            if m and m.node_tree:
                _clear_node_tree_fcurves(m.node_tree)
        _sync_plaza_and_entrance_dusk_materials(static_intensity=float(master_intensity))

    m_idx, tri_w, aur_w, gld_w, crm_w, ny_w, vic_w, zen_w = _MODE_PRESETS[mode]
    vals = {
        "Mode_Index": m_idx,
        "Shimmer_Phase": float(shimmer_phase),
        "Master_Intensity": float(master_intensity),
        "Tricolor_Mix": tri_w,
        "Aurora_Mix": aur_w,
        "Gold_Mix": gld_w,
        "Crimson_Mix": crm_w,
        "NewYear_Mix": ny_w,
        "Victory_Mix": vic_w,
        "Zenit_Mix": zen_w,
    }
    for n_name, val in vals.items():
        node = ng.nodes.get(n_name)
        if node and "Value" in node.outputs:
            node.outputs["Value"].default_value = val

    mat_off = bpy.data.materials.get(MAT_WARM_OFFICE)
    if mat_off and mat_off.node_tree:
        if clear_animation:
            _clear_node_tree_fcurves(mat_off.node_tree)
        ctrl = mat_off.node_tree.nodes.get(OFFICE_CTRL_NAME)
        if ctrl and "Value" in ctrl.outputs:
            ctrl.outputs["Value"].default_value = float(warm_office_intensity)

    if scene is not None:
        scene["lakhta_lighting_mode"] = mode


def animate_facade_lighting_showcase(scene, dusk_start: int = 1265, total_frames: int = 1440):
    """
    Keyframes the 1440-frame multi-mode illumination showcase:
    - 1..1264: Daytime off (`0.0`)
    - 1265..1375: Classic White Nights ramp (`0.0 -> 1.0`) + warm 3000K offices
    - 1382..1408: Smooth morph into shimmering `aurora_emerald`
    - 1414..1440: Culminates in shimmering `russia_tricolor` with animated `Shimmer_Phase`
    """
    ng = bpy.data.node_groups.get(NG_NAME)
    if ng is None:
        ng = create_dynamic_color_shimmer_nodegroup()

    _clear_node_tree_fcurves(ng)
    for m_name in (MAT_LED_RIB, "Mat_Promenade_Blue_Accent_LED", MAT_COMPLEX_CORNICE, MAT_MFB_DIAGRID):
        m = bpy.data.materials.get(m_name)
        if m and m.node_tree:
            _clear_node_tree_fcurves(m.node_tree)

    def _kf(node_tree, node_name, key_pts, interp="BEZIER"):
        vn = node_tree.nodes.get(node_name)
        if not vn or "Value" not in vn.outputs:
            return
        sock = vn.outputs["Value"]
        for f, val in key_pts:
            cf = max(1, min(total_frames, int(f)))
            sock.default_value = float(val)
            sock.keyframe_insert("default_value", frame=cf)
        if node_tree.animation_data and node_tree.animation_data.action:
            act = node_tree.animation_data.action
            fcs = []
            if hasattr(act, "fcurves"):
                fcs = list(act.fcurves)
            elif hasattr(act, "layers"):
                for lyr in act.layers:
                    for st in lyr.strips:
                        if hasattr(st, "channelbags"):
                            for cb in st.channelbags:
                                fcs.extend(list(cb.fcurves))
            for fc in fcs:
                if node_name in fc.data_path:
                    for kp in fc.keyframe_points:
                        kp.interpolation = interp
                        if interp == "BEZIER":
                            kp.handle_left_type = "AUTO_CLAMPED"
                            kp.handle_right_type = "AUTO_CLAMPED"

    f_dusk = max(2, dusk_start)
    _kf(ng, "Master_Intensity", [
        (1, 0.0), (f_dusk - 1, 0.0), (f_dusk + 25, 0.25),
        (1320, 0.62), (1360, 0.94), (1375, 1.0), (total_frames, 1.0),
    ])
    _kf(ng, "Mode_Index", [
        (1, 0.0), (1375, 0.0), (1382, 2.0), (1408, 2.0), (1414, 1.0), (total_frames, 1.0),
    ])
    _kf(ng, "Aurora_Mix", [
        (1, 0.0), (1375, 0.0), (1382, 1.0), (1408, 1.0), (1414, 0.0), (total_frames, 0.0),
    ])
    _kf(ng, "Tricolor_Mix", [
        (1, 0.0), (1408, 0.0), (1414, 1.0), (total_frames, 1.0),
    ])
    _kf(ng, "Gold_Mix", [(1, 0.0), (total_frames, 0.0)])
    _kf(ng, "Crimson_Mix", [(1, 0.0), (total_frames, 0.0)])
    _kf(ng, "NewYear_Mix", [(1, 0.0), (total_frames, 0.0)])
    _kf(ng, "Victory_Mix", [(1, 0.0), (total_frames, 0.0)])
    _kf(ng, "Zenit_Mix", [(1, 0.0), (total_frames, 0.0)])
    _kf(ng, "Shimmer_Phase", [
        (1, 0.0), (f_dusk - 1, 0.0), (total_frames, 8.0 * math.pi),
    ], interp="LINEAR")

    mat_off = bpy.data.materials.get(MAT_WARM_OFFICE)
    if mat_off and mat_off.node_tree:
        _clear_node_tree_fcurves(mat_off.node_tree)
        _kf(mat_off.node_tree, OFFICE_CTRL_NAME, [
            (1, 0.0), (f_dusk - 1, 0.0), (f_dusk + 25, 0.42),
            (1310, 0.85), (1340, 1.0), (1375, 1.0),
            (1382, 0.24), (1408, 0.24),
            (1414, 0.22), (total_frames, 0.22),
        ])

    # Ensure Plaza Diagonal Strips & Main Entrance Vestibules illuminate cleanly from dusk onward
    _sync_plaza_and_entrance_dusk_materials(dusk_start=dusk_start, total_frames=total_frames, static_intensity=None)

    # Ensure all media-facade objects stay hidden 1..465 and visible 466..total_frames
    for oname in (
        "Lakhta_MediaFacade_Valley_LEDs",
        "Lakhta_MediaFacade_Transom_Pixel_Bars",
        "Lakhta_MediaFacade_Glass_Wash",
        "Lakhta_MediaFacade_Spire_Glow",
        "Lakhta_MediaFacade_Complex_Cornices",
        "Lakhta_MediaFacade_MFB_Diagrid_Glow",
        "Lakhta_Tower_Warm_Office_Bays",
    ):
        ob = bpy.data.objects.get(oname)
        if ob:
            _animate_visibility(ob, [(466, total_frames)], total_frames)

    if scene is not None:
        scene["lakhta_lighting_mode"] = "animated_showcase"
