"""
Lakhta Center - Procedural PBR Materials Library for Blender 5.3+
================================================================
Engineering-grade procedural Cycles/EEVEE shaders based on official
RAASN and Gorproject construction documentation:
- Ultra-clear cold-bent architectural low-E curtain wall glass (Josef Gartner)
- Cast-in-place high-strength concrete B80 (core) & B60 (3.6m foundation slab)
- Structural steel HISTAR 460 for composite column cores and outriggers
- Polished stainless steel for the 19m Planetarium sphere
- Translucent ETFE membrane cushions for the Grand Atrium roof
- Dark anodized aluminum for facade mullions and BMU rails
- Industrial safety coating for Liebherr 710 HC-L and 357 HC-L climbing cranes
- Flashing white LED aviation obstruction beacons (spaced every 45m per ICAO)
- Emissive LED facade illumination ribbons (3500K / 4000K / icy cyan)
- Gulf of Finland Baltic Sea water with distance-attenuated wave bump
- Compacted sandy gravel construction soil & St. Petersburg granite embankment
"""

import math
import os
import bpy

GAZPROM_ARENA_CENTER_XY = (2371.5, -1565.4)
GAZPROM_ARENA_YAW_RAD = math.radians(-5.5)


def _keyframe_emission_strength(mat: bpy.types.Material, bsdf, keyframes: list):
    """Inserts keyframes onto Principled BSDF Emission Strength (kept unlinked for timeline animation)."""
    es = get_principled_socket(bsdf, "Emission Strength")
    if es is None or es.is_linked:
        return
    if mat and mat.node_tree and mat.node_tree.animation_data:
        mat.node_tree.animation_data_clear()
    for fnum, val in keyframes:
        es.default_value = float(val)
        es.keyframe_insert(data_path="default_value", frame=int(fnum))
    if keyframes:
        es.default_value = float(keyframes[0][1])


def _arena_polar_coords(nodes, links, geom_pos, loc_x=-1120, loc_y=120):
    """Returns (dx, dy, dz, radius, ang_01) in local polar coordinates around Gazprom Arena center."""
    sub_c = nodes.new("ShaderNodeVectorMath")
    sub_c.operation = "SUBTRACT"
    sub_c.location = (loc_x, loc_y)
    links.new(geom_pos, sub_c.inputs[0])
    sub_c.inputs[1].default_value = (GAZPROM_ARENA_CENTER_XY[0], GAZPROM_ARENA_CENTER_XY[1], 0.0)

    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (loc_x + 180, loc_y)
    links.new(sub_c.outputs["Vector"], sep.inputs["Vector"])

    comb_xy = nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (loc_x + 360, loc_y + 100)
    links.new(sep.outputs["X"], comb_xy.inputs["X"])
    links.new(sep.outputs["Y"], comb_xy.inputs["Y"])

    vlen = nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    vlen.location = (loc_x + 540, loc_y + 100)
    links.new(comb_xy.outputs["Vector"], vlen.inputs[0])

    atan2 = nodes.new("ShaderNodeMath")
    atan2.operation = "ARCTAN2"
    atan2.location = (loc_x + 360, loc_y - 100)
    links.new(sep.outputs["Y"], atan2.inputs[0])
    links.new(sep.outputs["X"], atan2.inputs[1])

    ang_shift = _math_op(nodes, links, "ADD", atan2.outputs["Value"], math.pi, loc=(loc_x + 540, loc_y - 100))
    ang_01 = _math_op(nodes, links, "DIVIDE", ang_shift, 2.0 * math.pi, loc=(loc_x + 700, loc_y - 100))
    return sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"], vlen.outputs["Value"], ang_01

def make_clean_material(name: str) -> bpy.types.Material:
    """Creates a new material or resets existing one with an empty node tree."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    return mat

def get_principled_socket(principled_node, socket_name: str):
    """Safely finds a socket on Principled BSDF across Blender versions."""
    if socket_name in principled_node.inputs:
        return principled_node.inputs[socket_name]
    fallbacks = {
        "Transmission Weight": "Transmission",
        "Transmission": "Transmission Weight",
        "Emission Color": "Emission",
        "Emission": "Emission Color",
    }
    alt = fallbacks.get(socket_name)
    if alt and alt in principled_node.inputs:
        return principled_node.inputs[alt]
    return None


def _mix_rgba(nodes, links, fac, col_a, col_b, loc=(0, 0)):
    """Blender 5.3+ safe RGBA Mix node helper."""
    mx = nodes.new(type="ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.clamp_factor = True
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


def _mix_float(nodes, links, fac, val_a, val_b, loc=(0, 0)):
    """Blender 5.3+ safe FLOAT Mix node helper."""
    mx = nodes.new(type="ShaderNodeMix")
    mx.data_type = "FLOAT"
    mx.clamp_factor = True
    mx.location = loc
    if hasattr(fac, "node"):
        links.new(fac, mx.inputs[0])
    else:
        mx.inputs[0].default_value = float(fac)
    if hasattr(val_a, "node"):
        links.new(val_a, mx.inputs[2])
    else:
        mx.inputs[2].default_value = float(val_a)
    if hasattr(val_b, "node"):
        links.new(val_b, mx.inputs[3])
    else:
        mx.inputs[3].default_value = float(val_b)
    return mx.outputs[0]


def _math_op(nodes, links, operation, a, b=None, use_clamp=False, loc=(0, 0)):
    """Compact ShaderNodeMath helper."""
    m = nodes.new(type="ShaderNodeMath")
    m.operation = operation
    m.use_clamp = use_clamp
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


def _build_cold_bent_tower_glass(
    name: str,
    tint_near: tuple,
    tint_fresnel: tuple,
    transmission_pane: float = 0.78,
) -> bpy.types.Material:
    """
    Shared Josef Gartner cold-bent double-skin curtain wall glass builder:
    seamless 140-bay azimuthal & 4.2m floor mullion grid, Fresnel grazing sky reflectivity,
    Coat Weight 1.0, IOR 1.54, Thin Wall True, and subtle cold-bent glass pillow ripple.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (820, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (480, 0)

    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-980, 0)
    sep = nodes.new(type="ShaderNodeSeparateXYZ")
    sep.location = (-780, 80)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Seamless azimuthal bay grid around the 5-petal star (140 unitized modules = 28/petal)
    ang = _math_op(nodes, links, "ARCTAN2", sep.outputs["Y"], sep.outputs["X"], loc=(-580, 180))
    ang_norm = _math_op(nodes, links, "DIVIDE", ang, 6.2831853, loc=(-420, 180))
    ang_shift = _math_op(nodes, links, "ADD", ang_norm, 0.5, loc=(-260, 180))
    ang_scaled = _math_op(nodes, links, "MULTIPLY", ang_shift, 140.0, loc=(-100, 180))
    ang_fract = _math_op(nodes, links, "FRACT", ang_scaled, loc=(40, 180))
    ang_center = _math_op(nodes, links, "SUBTRACT", ang_fract, 0.5, loc=(180, 180))
    ang_abs = _math_op(nodes, links, "ABSOLUTE", ang_center, loc=(320, 180))
    ang_edge = _math_op(nodes, links, "MULTIPLY", ang_abs, 2.0, loc=(460, 180))

    ramp_vert = nodes.new(type="ShaderNodeValToRGB")
    ramp_vert.location = (620, 180)
    ramp_vert.color_ramp.elements[0].position = 0.955
    ramp_vert.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_vert.color_ramp.elements[1].position = 0.990
    ramp_vert.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(ang_edge, ramp_vert.inputs["Fac"])

    # Horizontal 4.2m floor-to-floor secondary transom shadow cue
    z_scaled = _math_op(nodes, links, "DIVIDE", sep.outputs["Z"], 4.2, loc=(-420, -20))
    z_fract = _math_op(nodes, links, "FRACT", z_scaled, loc=(-260, -20))
    z_center = _math_op(nodes, links, "SUBTRACT", z_fract, 0.5, loc=(-100, -20))
    z_abs = _math_op(nodes, links, "ABSOLUTE", z_center, loc=(40, -20))
    z_edge = _math_op(nodes, links, "MULTIPLY", z_abs, 2.0, loc=(180, -20))

    ramp_horiz = nodes.new(type="ShaderNodeValToRGB")
    ramp_horiz.location = (340, -20)
    ramp_horiz.color_ramp.elements[0].position = 0.955
    ramp_horiz.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_horiz.color_ramp.elements[1].position = 0.990
    ramp_horiz.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(z_edge, ramp_horiz.inputs["Fac"])

    mullion_mask = _math_op(
        nodes, links, "MAXIMUM", ramp_vert.outputs["Color"], ramp_horiz.outputs["Color"], use_clamp=True, loc=(40, 320)
    )

    # Fresnel grazing Baltic steel-sapphire sky reflectivity
    lw = nodes.new(type="ShaderNodeLayerWeight")
    lw.location = (-380, -240)
    lw.inputs["Blend"].default_value = 0.26

    glass_tint = _mix_rgba(
        nodes, links, lw.outputs["Fresnel"],
        tint_near,
        tint_fresnel,
        loc=(-120, -240),
    )
    final_col = _mix_rgba(
        nodes, links, mullion_mask,
        glass_tint,
        (0.11, 0.15, 0.20, 1.0),
        loc=(140, -220),
    )

    base_color = get_principled_socket(principled, "Base Color")
    if base_color:
        links.new(final_col, base_color)

    metallic_val = _mix_float(nodes, links, lw.outputs["Fresnel"], 0.16, 0.52, loc=(140, -360))
    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        links.new(metallic_val, metallic)

    rough_val = _mix_float(nodes, links, mullion_mask, 0.012, 0.14, loc=(140, -480))
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        links.new(rough_val, roughness)

    ior = get_principled_socket(principled, "IOR")
    if ior:
        ior.default_value = 1.54

    thin_wall = get_principled_socket(principled, "Thin Wall")
    if thin_wall:
        thin_wall.default_value = True

    spec_sock = get_principled_socket(principled, "Specular IOR Level")
    if spec_sock:
        spec_val = _mix_float(nodes, links, lw.outputs["Fresnel"], 0.78, 1.0, loc=(140, -600))
        links.new(spec_val, spec_sock)

    trans_val = _mix_float(nodes, links, mullion_mask, transmission_pane, 0.24, loc=(140, -720))
    transmission = get_principled_socket(principled, "Transmission Weight")
    if transmission:
        links.new(trans_val, transmission)

    coat_weight = get_principled_socket(principled, "Coat Weight")
    if coat_weight:
        coat_weight.default_value = 1.0
    coat_rough = get_principled_socket(principled, "Coat Roughness")
    if coat_rough:
        coat_rough.default_value = 0.01

    # Subtle cold-bent glass pillow ripple + mullion seam recess
    ripple = nodes.new(type="ShaderNodeTexNoise")
    ripple.location = (-380, -480)
    ripple.inputs["Scale"].default_value = 0.38
    ripple.inputs["Detail"].default_value = 2.0
    ripple.inputs["Roughness"].default_value = 0.45
    links.new(tc.outputs["Object"], ripple.inputs["Vector"])

    bump_height = _mix_float(nodes, links, mullion_mask, ripple.outputs["Fac"], 0.0, loc=(-80, -480))
    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (220, -480)
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.02
    links.new(bump_height, bump.inputs["Height"])
    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    # Sprint 34b Backfacing split:
    # - Backfacing == 0 (Exterior looking IN): 100% unchanged reflective silver-blue tower skin.
    # - Backfacing == 1 (Interior looking OUT from L83-L86): anti-glare museum observation glass
    #   (~90-94% crisp Transparent BSDF + ~6-10% subtle Fresnel Glossy glint, preserving solid mullions).
    geom_bf = nodes.new(type="ShaderNodeNewGeometry")
    geom_bf.location = (480, 320)

    lw_in = nodes.new(type="ShaderNodeLayerWeight")
    lw_in.location = (240, -760)
    lw_in.inputs["Blend"].default_value = 0.16

    glint_fac = _mix_float(nodes, links, lw_in.outputs["Fresnel"], 0.04, 0.11, loc=(480, -760))

    transp_in = nodes.new(type="ShaderNodeBsdfTransparent")
    transp_in.location = (480, -520)
    transp_in.inputs["Color"].default_value = (0.94, 0.97, 1.0, 1.0)

    glossy_in = nodes.new(type="ShaderNodeBsdfGlossy")
    glossy_in.location = (480, -640)
    glossy_in.inputs["Color"].default_value = (0.86, 0.92, 0.98, 1.0)
    glossy_in.inputs["Roughness"].default_value = 0.025

    pane_in_sh = nodes.new(type="ShaderNodeMixShader")
    pane_in_sh.location = (740, -580)
    links.new(glint_fac, pane_in_sh.inputs["Fac"])
    links.new(transp_in.outputs["BSDF"], pane_in_sh.inputs[1])
    links.new(glossy_in.outputs["BSDF"], pane_in_sh.inputs[2])

    # Keep solid mullion shadow lines crisp from inside while panes stay crystal-clear
    back_sh = nodes.new(type="ShaderNodeMixShader")
    back_sh.location = (940, -340)
    links.new(mullion_mask, back_sh.inputs["Fac"])
    links.new(pane_in_sh.outputs["Shader"], back_sh.inputs[1])
    links.new(principled.outputs["BSDF"], back_sh.inputs[2])

    side_mix = nodes.new(type="ShaderNodeMixShader")
    side_mix.location = (1140, 0)
    links.new(geom_bf.outputs["Backfacing"], side_mix.inputs["Fac"])
    links.new(principled.outputs["BSDF"], side_mix.inputs[1])
    links.new(back_sh.outputs["Shader"], side_mix.inputs[2])

    output.location = (1360, 0)
    links.new(side_mix.outputs["Shader"], output.inputs["Surface"])
    return mat


def create_glass_material(name="Mat_Lakhta_Curved_Glass") -> bpy.types.Material:
    """Architectural low-E cold-bent curtain wall glass (Josef Gartner double-skin units)."""
    return _build_cold_bent_tower_glass(
        name=name,
        tint_near=(0.48, 0.68, 0.84, 1.0),
        tint_fresnel=(0.24, 0.50, 0.78, 1.0),
        transmission_pane=0.78,
    )


def create_outrigger_glass_material(name="Mat_Lakhta_Outrigger_Glass") -> bpy.types.Material:
    """
    Flush cold-bent sapphire-slate double-skin technical glass for the 4 outrigger belts:
    identical outer Fresnel sky reflection & 140-bay mullion grid with deeper steel-sapphire
    tint and transmission=0.42 so recessed intake louvers read subtly behind continuous glass.
    """
    return _build_cold_bent_tower_glass(
        name=name,
        tint_near=(0.26, 0.44, 0.64, 1.0),
        tint_fresnel=(0.14, 0.34, 0.58, 1.0),
        transmission_pane=0.42,
    )

def create_concrete_material(name="Mat_Lakhta_Concrete", base_val=0.52, roughness_val=0.75) -> bpy.types.Material:
    """Reinforced concrete (B80/B60) with procedural formwork mottle, AO crevice darkening, damp Baltic roughness variation, and casting grain."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (860, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (520, 0)

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-860, 40)

    geom = nodes.new(type="ShaderNodeNewGeometry")
    geom.location = (-860, -220)

    mapping = nodes.new(type="ShaderNodeMapping")
    mapping.location = (-640, 40)
    mapping.inputs["Scale"].default_value = (1.5, 1.5, 1.5)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    # Fine casting grain noise
    noise_grain = nodes.new(type="ShaderNodeTexNoise")
    noise_grain.location = (-400, 140)
    noise_grain.inputs["Scale"].default_value = 35.0
    noise_grain.inputs["Detail"].default_value = 8.0
    noise_grain.inputs["Roughness"].default_value = 0.7
    links.new(mapping.outputs["Vector"], noise_grain.inputs["Vector"])

    # Mottled formwork variation
    noise_mottle = nodes.new(type="ShaderNodeTexNoise")
    noise_mottle.location = (-400, -80)
    noise_mottle.inputs["Scale"].default_value = 4.0
    noise_mottle.inputs["Detail"].default_value = 5.0
    noise_mottle.inputs["Roughness"].default_value = 0.58
    links.new(mapping.outputs["Vector"], noise_mottle.inputs["Vector"])

    # Macro Baltic damp/weathering variation (world space)
    damp_macro = nodes.new(type="ShaderNodeTexNoise")
    damp_macro.location = (-400, -280)
    damp_macro.inputs["Scale"].default_value = 0.09
    damp_macro.inputs["Detail"].default_value = 5.0
    damp_macro.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], damp_macro.inputs["Vector"])

    damp_ramp = nodes.new(type="ShaderNodeValToRGB")
    damp_ramp.location = (-160, -280)
    damp_ramp.color_ramp.elements[0].position = 0.34
    damp_ramp.color_ramp.elements[1].position = 0.66
    links.new(damp_macro.outputs["Fac"], damp_ramp.inputs["Fac"])

    tone_fac = _mix_float(nodes, links, 0.36, noise_grain.outputs["Fac"], noise_mottle.outputs["Fac"], loc=(-160, 120))

    color_ramp = nodes.new(type="ShaderNodeValToRGB")
    color_ramp.location = (40, 160)
    color_ramp.color_ramp.elements[0].position = 0.28
    color_ramp.color_ramp.elements[0].color = (base_val * 0.82, base_val * 0.83, base_val * 0.84, 1.0)
    color_ramp.color_ramp.elements[1].position = 0.72
    color_ramp.color_ramp.elements[1].color = (base_val * 1.14, base_val * 1.13, base_val * 1.11, 1.0)
    links.new(tone_fac, color_ramp.inputs["Fac"])

    # Crevice AO darkening (Distance=1.4m)
    ao = nodes.new(type="ShaderNodeAmbientOcclusion")
    ao.location = (40, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_tint = _mix_rgba(nodes, links, ao.outputs["AO"], (0.74, 0.74, 0.75, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(220, 320))
    ao_mult = nodes.new(type="ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 180)
    ao_mult.inputs[0].default_value = 1.0
    links.new(color_ramp.outputs["Color"], ao_mult.inputs[6])
    links.new(ao_tint, ao_mult.inputs[7])

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        links.new(ao_mult.outputs[2], base_col)

    # Organic damp Baltic macro roughness variation (roughness_val +/- 0.14)
    r_low = max(0.32, roughness_val - 0.14)
    r_high = min(0.95, roughness_val + 0.14)
    rough_mix = _mix_float(nodes, links, damp_ramp.outputs["Color"], r_low, r_high, loc=(240, -60))
    rough = get_principled_socket(principled, "Roughness")
    if rough:
        links.new(rough_mix, rough)

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (240, -220)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.04
    links.new(tone_fac, bump.inputs["Height"])

    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_crane_yellow_material(name="Mat_Lakhta_Crane_Yellow") -> bpy.types.Material:
    """Industrial Liebherr safety yellow-orange for tower cranes."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.94, 0.55, 0.03, 1.0)

    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.2
        
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.35

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_structural_steel_material(name="Mat_Lakhta_Structural_Steel", metallic_val=0.88, roughness_val=0.28) -> bpy.types.Material:
    """Heavy structural steel HISTAR 460 for columns, outriggers, and framing."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.28, 0.30, 0.33, 1.0)

    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = metallic_val
        
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = roughness_val

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_acs_blue_material(name="Mat_Lakhta_ACS_Blue") -> bpy.types.Material:
    """Industrial royal blue safety wind-shield coating for the Doka/Peri ACS self-climbing formwork."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.04, 0.22, 0.65, 1.0)  # Signature Gazprom construction blue

    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.1
        
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.45

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_mullion_material(name="Mat_Lakhta_Mullion") -> bpy.types.Material:
    """Dark anodized structural aluminum for facade transoms, mullions, and BMU rails."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.12, 0.13, 0.15, 1.0)

    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.85

    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.30

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_spire_steel_material(name="Mat_Lakhta_Spire_Steel") -> bpy.types.Material:
    """Stainless tubular steel (Ø1020mm / Ø1420mm) and faceted lattice for the 118m spire."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.75, 0.78, 0.82, 1.0)

    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.92
        
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.22

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_planetarium_material(name="Mat_Lakhta_Planetarium_Mirror") -> bpy.types.Material:
    """
    19-meter Planetarium sphere: 1,223 polished triangular stainless steel plates.
    Near-perfect mirror reflection with subtle triangular panel-seam micro-bump
    matching real MFB Central Atrium photography.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (550, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (220, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.94, 0.95, 0.96, 1.0)

    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.98

    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.032

    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-460, -80)
    vor = nodes.new(type="ShaderNodeTexVoronoi")
    vor.location = (-250, -80)
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 1.65
    vor.inputs["Randomness"].default_value = 0.12
    links.new(tc.outputs["Object"], vor.inputs["Vector"])

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (-20, -80)
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.015
    links.new(vor.outputs["Distance"], bump.inputs["Height"])
    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_etfe_membrane_material(name="Mat_Lakhta_ETFE_Atrium") -> bpy.types.Material:
    """
    Translucent multi-layer pneumatic ETFE skylight cushions filtering Baltic sky light.
    Features canyon-aligned welded clamping seams, smooth pillow inflation relief,
    subtle solar-frit diffusion, and warm cushion-center twilight glow.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (750, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (400, 0)

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-1050, 0)

    # Align cushion grid with MFB Grand Atrium canyon axis (atan2(46, 52) = 0.7242 rad)
    mapping = nodes.new(type="ShaderNodeMapping")
    mapping.location = (-850, 0)
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, -0.7242)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    # Sharp aluminum clamping seam grid (0 = clamped seam, 1 = ETFE pillow)
    seam_grid = nodes.new(type="ShaderNodeTexBrick")
    seam_grid.location = (-600, 140)
    seam_grid.offset = 0.0
    seam_grid.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    seam_grid.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    seam_grid.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    seam_grid.inputs["Scale"].default_value = 1.0
    seam_grid.inputs["Brick Width"].default_value = 4.6
    seam_grid.inputs["Row Height"].default_value = 3.0
    seam_grid.inputs["Mortar Size"].default_value = 0.09
    seam_grid.inputs["Mortar Smooth"].default_value = 0.08
    links.new(mapping.outputs["Vector"], seam_grid.inputs["Vector"])

    # Smooth pneumatic pillow dome profile for surface normal curvature
    pillow_dome = nodes.new(type="ShaderNodeTexBrick")
    pillow_dome.location = (-600, -140)
    pillow_dome.offset = 0.0
    pillow_dome.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    pillow_dome.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    pillow_dome.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    pillow_dome.inputs["Scale"].default_value = 1.0
    pillow_dome.inputs["Brick Width"].default_value = 4.6
    pillow_dome.inputs["Row Height"].default_value = 3.0
    pillow_dome.inputs["Mortar Size"].default_value = 0.14
    pillow_dome.inputs["Mortar Smooth"].default_value = 0.85
    links.new(mapping.outputs["Vector"], pillow_dome.inputs["Vector"])

    # Subtle micro-frit dot pattern on ETFE foil for soft daylight diffusion
    frit_vor = nodes.new(type="ShaderNodeTexVoronoi")
    frit_vor.location = (-600, -400)
    frit_vor.feature = "F1"
    frit_vor.inputs["Scale"].default_value = 16.0
    frit_vor.inputs["Randomness"].default_value = 0.08
    links.new(mapping.outputs["Vector"], frit_vor.inputs["Vector"])

    frit_ramp = nodes.new(type="ShaderNodeValToRGB")
    frit_ramp.location = (-360, -400)
    frit_ramp.color_ramp.elements[0].position = 0.22
    frit_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    frit_ramp.color_ramp.elements[1].position = 0.30
    frit_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(frit_vor.outputs["Distance"], frit_ramp.inputs["Fac"])

    foil_col = _mix_rgba(
        nodes, links, frit_ramp.outputs["Color"],
        (0.88, 0.93, 0.97, 1.0),
        (0.76, 0.87, 0.95, 1.0),
        loc=(-120, 200),
    )
    final_col = _mix_rgba(
        nodes, links, seam_grid.outputs["Color"],
        (0.14, 0.17, 0.21, 1.0),
        foil_col,
        loc=(120, 200),
    )
    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        links.new(final_col, base_col)

    metallic_val = _mix_float(nodes, links, seam_grid.outputs["Color"], 0.72, 0.0, loc=(120, 60))
    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        links.new(metallic_val, metallic)

    trans_foil = _mix_float(nodes, links, frit_ramp.outputs["Color"], 0.62, 0.88, loc=(-120, -40))
    trans_val = _mix_float(nodes, links, seam_grid.outputs["Color"], 0.0, trans_foil, loc=(120, -40))
    transmission = get_principled_socket(principled, "Transmission Weight")
    if transmission:
        links.new(trans_val, transmission)

    rough_foil = _mix_float(nodes, links, frit_ramp.outputs["Color"], 0.22, 0.11, loc=(-120, -180))
    rough_val = _mix_float(nodes, links, seam_grid.outputs["Color"], 0.36, rough_foil, loc=(120, -180))
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        links.new(rough_val, roughness)

    ior = get_principled_socket(principled, "IOR")
    if ior:
        ior.default_value = 1.38

    thin_wall = get_principled_socket(principled, "Thin Wall")
    if thin_wall:
        thin_wall.default_value = True

    coat_weight = get_principled_socket(principled, "Coat Weight")
    if coat_weight:
        coat_weight.default_value = 0.35
    coat_rough = get_principled_socket(principled, "Coat Roughness")
    if coat_rough:
        coat_rough.default_value = 0.08

    # Pneumatic pillow dome normal bump
    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (160, -320)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.12
    links.new(pillow_dome.outputs["Color"], bump.inputs["Height"])
    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    # Twilight / Night cushion center illumination (Emission Strength animated by lakhta_animation.py)
    lw = nodes.new(type="ShaderNodeLayerWeight")
    lw.location = (-360, -580)
    lw.inputs["Blend"].default_value = 0.55

    glow_fac = _math_op(nodes, links, "MULTIPLY", pillow_dome.outputs["Color"], lw.outputs["Facing"], loc=(-120, -560))
    glow_masked = _math_op(nodes, links, "MULTIPLY", glow_fac, seam_grid.outputs["Color"], loc=(40, -560))

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.location = (180, -560)
    ramp.color_ramp.elements[0].position = 0.10
    ramp.color_ramp.elements[0].color = (0.01, 0.02, 0.04, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (1.0, 0.84, 0.58, 1.0)
    links.new(glow_masked, ramp.inputs["Fac"])

    emission_col = get_principled_socket(principled, "Emission Color")
    if emission_col:
        links.new(ramp.outputs["Color"], emission_col)
    emission_str = get_principled_socket(principled, "Emission Strength")
    if emission_str:
        emission_str.default_value = 0.0

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_aviation_beacon_material(name="Mat_Lakhta_Aviation_Beacon") -> bpy.types.Material:
    """Subtle ruby-amber aviation obstruction LED pinpoint (upper tower & spire tip)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)

    emission = nodes.new(type="ShaderNodeEmission")
    emission.name = "Beacon_Emission"
    emission.location = (100, 0)
    emission.inputs["Color"].default_value = (1.0, 0.22, 0.06, 1.0)
    emission.inputs["Strength"].default_value = 8.5

    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return mat

def create_led_rib_material(name="Mat_Lakhta_LED_Rib", initial_strength=0.0) -> bpy.types.Material:
    """
    Architectural warm champagne-gold LED hairline ribbons along the 5 helical fin edges.
    Matches real-world Lakhta Center 3200K evening edge illumination.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (450, 0)

    emission = nodes.new(type="ShaderNodeEmission")
    emission.name = "Lakhta_LED_Emission"
    emission.location = (150, 0)
    emission.inputs["Color"].default_value = (1.0, 0.78, 0.48, 1.0)  # 3500K warm white-champagne LED
    emission.inputs["Strength"].default_value = initial_strength

    val_node = nodes.new(type="ShaderNodeValue")
    val_node.name = "Emission_Controller"
    val_node.location = (-100, -50)
    val_node.outputs["Value"].default_value = initial_strength
    links.new(val_node.outputs["Value"], emission.inputs["Strength"])

    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return mat

def _build_baltic_water_material(name: str, is_lagoon: bool = False) -> bpy.types.Material:
    """
    Sprint 52 Photorealistic Physical Gulf of Finland (`Невская губа`) Ocean Shader (0 TEX_IMAGE):
    - Reads geodetic per-vertex `WaterAttr` (R=shallow bathymetry, G=shore/island surf foam, B=harbor shelter):
        * Shallow Neva Bay sandy/peat coastal translucency (warm Baltic amber-teal near beaches -> deep steel-indigo in fairways)
        * Organic noise-broken white lacy surf foam collar hugging beaches, groynes & 3 flagpole islands
        * Calmer, more sheltered water inside Rowing Canal, Piterland Cove, Yacht Club harbor & rivers
    - 5-Layer Physical Anisotropic Baltic Wave Spectrum (WSW -22 deg prevailing wind + animated wave drift f=1..1440!):
        1) Macro wind-gust & current lanes (140m x 28m) breaking up flat cloud reflections from 2.2 km satellite view!
        2) Primary directional Baltic wind swell (16m distorted wave trains marching ENE)
        3) Secondary cross-swell interference chop (5.5m x 2.6m diamond ocean facets)
        4) Medium wind chop (1.8m x 0.85m choppy Baltic wavelets)
        5) Fine capillary sun-glint ripples (0.32m) + subtle open-water Langmuir wind-streak foam wisps
    - True Single-Interface Air-Water Fresnel (`IOR=1.333`, `Coat=0.0` -> ZERO milky plastic clearcoat sky smudges!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (1580, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (1220, 0)

    geom = nodes.new(type="ShaderNodeNewGeometry")
    geom.location = (-1680, 120)

    cam = nodes.new(type="ShaderNodeCameraData")
    cam.location = (-1680, -340)

    # Geodetic bathymetry, surf-zone & harbor-shelter vertex attribute (`WaterAttr`: R=shallow, G=foam, B=shelter)
    attr_w = nodes.new(type="ShaderNodeAttribute")
    attr_w.attribute_name = "WaterAttr"
    attr_w.location = (-1680, 560)
    sep_wa = nodes.new(type="ShaderNodeSeparateColor")
    sep_wa.location = (-1440, 560)
    links.new(attr_w.outputs["Color"], sep_wa.inputs["Color"])
    shallow_soc = sep_wa.outputs["Red"]
    foam_zone_soc = sep_wa.outputs["Green"]
    shelter_soc = sep_wa.outputs["Blue"]

    # Open-water wind exposure factor: 1.0 in windswept open Gulf, 0.35 in sheltered harbors/canals
    mr_exp = nodes.new(type="ShaderNodeMapRange")
    mr_exp.clamp = True
    mr_exp.location = (-1180, 520)
    mr_exp.inputs["From Min"].default_value = 0.0
    mr_exp.inputs["From Max"].default_value = 1.0
    mr_exp.inputs["To Min"].default_value = 0.45 if is_lagoon else 1.0
    mr_exp.inputs["To Max"].default_value = 0.28 if is_lagoon else 0.36
    links.new(shelter_soc, mr_exp.inputs["Value"])
    wind_exp = mr_exp.outputs["Result"]

    # Gentle distance attenuation for fine ripples ONLY (keeps wind swell & wind lanes crisp even at 2.2 km satellite altitude!)
    mr_close = nodes.new(type="ShaderNodeMapRange")
    mr_close.location = (-1380, -300)
    mr_close.clamp = True
    mr_close.inputs["From Min"].default_value = 70.0
    mr_close.inputs["From Max"].default_value = 1100.0
    mr_close.inputs["To Min"].default_value = 1.0
    mr_close.inputs["To Max"].default_value = 0.24
    links.new(cam.outputs["View Z Depth"], mr_close.inputs["Value"])

    mr_mid = nodes.new(type="ShaderNodeMapRange")
    mr_mid.location = (-1380, -500)
    mr_mid.clamp = True
    mr_mid.inputs["From Min"].default_value = 320.0
    mr_mid.inputs["From Max"].default_value = 4500.0
    mr_mid.inputs["To Min"].default_value = 1.0
    mr_mid.inputs["To Max"].default_value = 0.46
    links.new(cam.outputs["View Z Depth"], mr_mid.inputs["Value"])

    # --- LAYER 1: MACRO WIND-GUST & CURRENT LANES (140m x 28m, rotated -18 deg WSW Baltic wind!) ---
    gust_map = nodes.new(type="ShaderNodeMapping")
    gust_map.location = (-1380, 740)
    gust_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-18.0))
    gust_map.inputs["Scale"].default_value = (0.0072, 0.036, 0.010)
    links.new(geom.outputs["Position"], gust_map.inputs["Vector"])

    gust_noise = nodes.new(type="ShaderNodeTexNoise")
    gust_noise.location = (-1120, 740)
    gust_noise.inputs["Scale"].default_value = 1.0
    gust_noise.inputs["Detail"].default_value = 5.5
    gust_noise.inputs["Roughness"].default_value = 0.58
    gust_noise.inputs["Distortion"].default_value = 0.45
    links.new(gust_map.outputs["Vector"], gust_noise.inputs["Vector"])

    gust_ramp = nodes.new(type="ShaderNodeValToRGB")
    gust_ramp.location = (-860, 740)
    gust_ramp.color_ramp.elements[0].position = 0.30
    gust_ramp.color_ramp.elements[1].position = 0.72
    links.new(gust_noise.outputs["Fac"], gust_ramp.inputs["Fac"])

    # --- ORGANIC LACY SHORELINE SURF FOAM + SUBTLE OPEN-WATER LANGMUIR WIND STREAKS ---
    foam_n1 = nodes.new(type="ShaderNodeTexNoise")
    foam_n1.location = (-1120, 320)
    foam_n1.inputs["Scale"].default_value = 0.14
    foam_n1.inputs["Detail"].default_value = 7.0
    foam_n1.inputs["Roughness"].default_value = 0.68
    foam_n1.inputs["Distortion"].default_value = 0.55
    links.new(geom.outputs["Position"], foam_n1.inputs["Vector"])

    foam_raw = _math_op(nodes, links, "MULTIPLY", foam_zone_soc, foam_n1.outputs["Fac"], loc=(-860, 380))
    foam_mr = nodes.new(type="ShaderNodeMapRange")
    foam_mr.clamp = True
    foam_mr.location = (-640, 380)
    foam_mr.inputs["From Min"].default_value = 0.24
    foam_mr.inputs["From Max"].default_value = 0.54
    foam_mr.inputs["To Min"].default_value = 0.0
    foam_mr.inputs["To Max"].default_value = 0.0 if is_lagoon else 0.78
    links.new(foam_raw, foam_mr.inputs["Value"])

    # Delicate Langmuir wind-aligned foam wisps strictly in windiest open Gulf lanes (shelter==0)
    lang_map = nodes.new(type="ShaderNodeMapping")
    lang_map.location = (-1380, 140)
    lang_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-20.0))
    lang_map.inputs["Scale"].default_value = (0.025, 0.24, 0.04)
    links.new(geom.outputs["Position"], lang_map.inputs["Vector"])
    lang_noise = nodes.new(type="ShaderNodeTexNoise")
    lang_noise.location = (-1120, 140)
    lang_noise.inputs["Scale"].default_value = 1.0
    lang_noise.inputs["Detail"].default_value = 6.0
    lang_noise.inputs["Roughness"].default_value = 0.65
    links.new(lang_map.outputs["Vector"], lang_noise.inputs["Vector"])
    lang_mr = nodes.new(type="ShaderNodeMapRange")
    lang_mr.clamp = True
    lang_mr.location = (-860, 140)
    lang_mr.inputs["From Min"].default_value = 0.68
    lang_mr.inputs["From Max"].default_value = 0.84
    lang_mr.inputs["To Min"].default_value = 0.0
    lang_mr.inputs["To Max"].default_value = 0.0 if is_lagoon else 0.14
    links.new(lang_noise.outputs["Fac"], lang_mr.inputs["Value"])
    lang_open = _math_op(nodes, links, "MULTIPLY", lang_mr.outputs["Result"], wind_exp, loc=(-640, 180))
    foam_final = _math_op(nodes, links, "MAXIMUM", foam_mr.outputs["Result"], lang_open, loc=(-380, 320))

    # --- REAL NEVA BAY OPTICAL ALBEDO (Glassy Silvery-Blue Baltic Sky Mirror -> Warm Sandy Shallows -> Lacy Surf Foam) ---
    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        c_deep = (0.015, 0.032, 0.052, 1.0) if is_lagoon else (0.018, 0.038, 0.062, 1.0)
        c_lane = (0.024, 0.046, 0.070, 1.0) if is_lagoon else (0.028, 0.054, 0.082, 1.0)
        c_open = _mix_rgba(nodes, links, gust_ramp.outputs["Color"], c_deep, c_lane, loc=(-80, 560))

        # Shallow Neva Bay warm sunlit sandy-amber coastal translucency near Park 300-letiya & Krestovsky beaches (matches Photo #2!)
        c_shallow = (0.042, 0.058, 0.048, 1.0) if is_lagoon else (0.145, 0.118, 0.082, 1.0)
        shallow_w = _math_op(nodes, links, "MULTIPLY", shallow_soc, 0.92, loc=(-80, 420))
        c_bathy = _mix_rgba(nodes, links, shallow_w, c_open, c_shallow, loc=(240, 480))

        # Blend lacy off-white Baltic surf foam on top
        c_foam = (0.86, 0.88, 0.90, 1.0)
        c_final = _mix_rgba(nodes, links, foam_final, c_bathy, c_foam, loc=(580, 420))
        links.new(c_final, base_col)

    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.0

    # Smooth glassy summer Baltic water Roughness (0.015..0.052 -> mirrors bright sky & luminous horizon cleanly like Photo #2!)
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        r_min = 0.012 if is_lagoon else 0.016
        r_max = 0.038 if is_lagoon else 0.054
        r_wind = _mix_float(nodes, links, gust_ramp.outputs["Color"], r_min, r_max, loc=(320, 220))
        r_final = _mix_float(nodes, links, foam_final, r_wind, 0.72, loc=(640, 220))
        links.new(r_final, roughness)

    # True Single-Interface Air-Water Physical Fresnel (Coat=0.0 -> eliminates milky glass cloud blotches from satellite view!)
    ior = get_principled_socket(principled, "IOR")
    if ior:
        ior.default_value = 1.333

    spec = get_principled_socket(principled, "Specular IOR Level")
    if spec:
        spec.default_value = 0.50

    coat_w = get_principled_socket(principled, "Coat Weight")
    if coat_w:
        coat_w.default_value = 0.0

    trans = get_principled_socket(principled, "Transmission Weight")
    if trans:
        trans.default_value = 0.02

    # --- ANIMATED WAVE DRIFT HELPER (marches smoothly ENE across f=1..1440!) ---
    def _animate_map_drift(mp_node, dx_total, dy_total):
        loc_in = mp_node.inputs["Location"]
        loc_in.default_value = (0.0, 0.0, 0.0)
        loc_in.keyframe_insert("default_value", frame=1)
        loc_in.default_value = (dx_total, dy_total, 0.0)
        loc_in.keyframe_insert("default_value", frame=1440)
        loc_in.default_value = (dx_total * (1120.0 / 1440.0), dy_total * (1120.0 / 1440.0), 0.0)

    # Layer 2: Primary Anisotropic Baltic Wind Swell (16m elongated wave trains along WSW -22 deg!)
    swell_map = nodes.new(type="ShaderNodeMapping")
    swell_map.location = (-1380, -40)
    swell_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-22.0))
    swell_map.inputs["Scale"].default_value = (0.062, 0.175, 0.08)
    links.new(geom.outputs["Position"], swell_map.inputs["Vector"])
    _animate_map_drift(swell_map, -2.6, 0.4)

    broad_swell = nodes.new(type="ShaderNodeTexWave")
    broad_swell.wave_type = "BANDS"
    broad_swell.bands_direction = "X"
    broad_swell.wave_profile = "SIN"
    broad_swell.location = (-1080, -40)
    broad_swell.inputs["Scale"].default_value = 1.0
    broad_swell.inputs["Distortion"].default_value = 7.5
    broad_swell.inputs["Detail"].default_value = 4.5
    broad_swell.inputs["Detail Scale"].default_value = 1.8
    broad_swell.inputs["Detail Roughness"].default_value = 0.58
    links.new(swell_map.outputs["Vector"], broad_swell.inputs["Vector"])

    # Layer 3: Secondary Cross-Swell Interference Chop (5.5m x 2.6m, +24 deg diamond wave facets!)
    cross_map = nodes.new(type="ShaderNodeMapping")
    cross_map.location = (-1380, -240)
    cross_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(24.0))
    cross_map.inputs["Scale"].default_value = (0.18, 0.38, 0.22)
    links.new(geom.outputs["Position"], cross_map.inputs["Vector"])
    _animate_map_drift(cross_map, -5.2, -1.8)

    cross_noise = nodes.new(type="ShaderNodeTexNoise")
    cross_noise.location = (-1080, -240)
    cross_noise.inputs["Scale"].default_value = 1.0
    cross_noise.inputs["Detail"].default_value = 5.5
    cross_noise.inputs["Roughness"].default_value = 0.56
    cross_noise.inputs["Distortion"].default_value = 0.35
    links.new(cross_map.outputs["Vector"], cross_noise.inputs["Vector"])

    # Layer 4: Medium Baltic Wind Chop (1.8m x 0.85m choppy wavelets!)
    chop_map = nodes.new(type="ShaderNodeMapping")
    chop_map.location = (-1380, -440)
    chop_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-14.0))
    chop_map.inputs["Scale"].default_value = (0.55, 1.15, 0.65)
    links.new(geom.outputs["Position"], chop_map.inputs["Vector"])
    _animate_map_drift(chop_map, -14.0, 3.2)

    chop_noise = nodes.new(type="ShaderNodeTexNoise")
    chop_noise.location = (-1080, -440)
    chop_noise.inputs["Scale"].default_value = 1.0
    chop_noise.inputs["Detail"].default_value = 6.0
    chop_noise.inputs["Roughness"].default_value = 0.60
    links.new(chop_map.outputs["Vector"], chop_noise.inputs["Vector"])

    # Layer 5: Fine Capillary Sun-Glint Ripples (0.32m sparkle!)
    cap_map = nodes.new(type="ShaderNodeMapping")
    cap_map.location = (-1380, -640)
    cap_map.inputs["Scale"].default_value = (3.1, 3.8, 3.1)
    links.new(geom.outputs["Position"], cap_map.inputs["Vector"])
    _animate_map_drift(cap_map, -28.0, 6.0)

    cap_noise = nodes.new(type="ShaderNodeTexNoise")
    cap_noise.location = (-1080, -640)
    cap_noise.inputs["Scale"].default_value = 1.0
    cap_noise.inputs["Detail"].default_value = 6.5
    cap_noise.inputs["Roughness"].default_value = 0.62
    links.new(cap_map.outputs["Vector"], cap_noise.inputs["Vector"])

    # Chained 4-Stage Delicate Summer Baltic Wave Bump Hierarchy (preserves glassy horizon sky reflection!)
    sw_str = _math_op(nodes, links, "MULTIPLY", 0.045 if is_lagoon else 0.085, wind_exp, loc=(-420, -40))
    bump_swell = nodes.new(type="ShaderNodeBump")
    bump_swell.location = (-160, -40)
    bump_swell.inputs["Distance"].default_value = 0.10 if is_lagoon else 0.16
    links.new(sw_str, bump_swell.inputs["Strength"])
    links.new(broad_swell.outputs["Fac"], bump_swell.inputs["Height"])

    cr_str0 = _math_op(nodes, links, "MULTIPLY", 0.05 if is_lagoon else 0.09, mr_mid.outputs["Result"], loc=(-420, -240))
    cr_str = _math_op(nodes, links, "MULTIPLY", cr_str0, wind_exp, loc=(-240, -240))
    bump_cross = nodes.new(type="ShaderNodeBump")
    bump_cross.location = (120, -140)
    bump_cross.inputs["Distance"].default_value = 0.06 if is_lagoon else 0.10
    links.new(cr_str, bump_cross.inputs["Strength"])
    links.new(cross_noise.outputs["Fac"], bump_cross.inputs["Height"])
    links.new(bump_swell.outputs["Normal"], bump_cross.inputs["Normal"])

    ch_str = _math_op(nodes, links, "MULTIPLY", 0.045 if is_lagoon else 0.08, mr_mid.outputs["Result"], loc=(120, -380))
    bump_chop = nodes.new(type="ShaderNodeBump")
    bump_chop.location = (440, -240)
    bump_chop.inputs["Distance"].default_value = 0.04 if is_lagoon else 0.06
    links.new(ch_str, bump_chop.inputs["Strength"])
    links.new(chop_noise.outputs["Fac"], bump_chop.inputs["Height"])
    links.new(bump_cross.outputs["Normal"], bump_chop.inputs["Normal"])

    cap_str = _math_op(nodes, links, "MULTIPLY", 0.04 if is_lagoon else 0.075, mr_close.outputs["Result"], loc=(440, -480))
    bump_cap = nodes.new(type="ShaderNodeBump")
    bump_cap.location = (780, -240)
    bump_cap.inputs["Distance"].default_value = 0.015 if is_lagoon else 0.022
    links.new(cap_str, bump_cap.inputs["Strength"])
    links.new(cap_noise.outputs["Fac"], bump_cap.inputs["Height"])
    links.new(bump_chop.outputs["Normal"], bump_cap.inputs["Normal"])

    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump_cap.outputs["Normal"], norm_sock)

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat


def create_water_material(name="Mat_Lakhta_Water_Gulf") -> bpy.types.Material:
    """Procedural Gulf of Finland Baltic Sea water (legacy key 'water_gulf')."""
    return _build_baltic_water_material(name=name, is_lagoon=False)


def create_gulf_water_material(name="Mat_Gulf_Water") -> bpy.types.Material:
    """Deep Baltic Gulf of Finland water with distance-attenuated wind streaks & ripples."""
    return _build_baltic_water_material(name=name, is_lagoon=False)


def create_razliv_water_material(name="Mat_Razliv_Water") -> bpy.types.Material:
    """Sheltered Lakhtinsky Razliv lagoon & Protoka Bobylka channel water."""
    return _build_baltic_water_material(name=name, is_lagoon=True)

def create_site_ground_material(name="Mat_Lakhta_Site_Ground") -> bpy.types.Material:
    """Dark matte construction yard soil, compacted crushed stone, and gravel."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (650, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (300, 0)

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-650, 0)

    mapping = nodes.new(type="ShaderNodeMapping")
    mapping.location = (-450, 0)
    mapping.inputs["Scale"].default_value = (8.0, 8.0, 8.0)
    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    noise_gravel = nodes.new(type="ShaderNodeTexNoise")
    noise_gravel.location = (-220, 80)
    noise_gravel.inputs["Scale"].default_value = 25.0
    noise_gravel.inputs["Detail"].default_value = 6.0
    noise_gravel.inputs["Roughness"].default_value = 0.8
    links.new(mapping.outputs["Vector"], noise_gravel.inputs["Vector"])

    color_ramp = nodes.new(type="ShaderNodeValToRGB")
    color_ramp.location = (20, 100)
    color_ramp.color_ramp.elements[0].position = 0.2
    color_ramp.color_ramp.elements[0].color = (0.12, 0.11, 0.10, 1.0)
    color_ramp.color_ramp.elements[1].position = 0.8
    color_ramp.color_ramp.elements[1].color = (0.22, 0.20, 0.18, 1.0)
    links.new(noise_gravel.outputs["Fac"], color_ramp.inputs["Fac"])

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        links.new(color_ramp.outputs["Color"], base_col)

    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.92

    spec = get_principled_socket(principled, "Specular IOR Level")
    if spec:
        spec.default_value = 0.2

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (20, -120)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.1
    links.new(noise_gravel.outputs["Fac"], bump.inputs["Height"])

    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_podium_material(name="Mat_Lakhta_Podium") -> bpy.types.Material:
    """Bright satin titanium-aluminum architectural soffit & rib cladding with 2x2m cassette seams."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (620, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (300, 0)

    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-900, 120)

    # Box-like metric projection for 2.0m x 2.0m soffit cassette seams
    brick = nodes.new(type="ShaderNodeTexBrick")
    brick.location = (-560, 180)
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 2.0
    brick.inputs["Row Height"].default_value = 2.0
    brick.inputs["Mortar Size"].default_value = 0.022
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    brick.inputs["Color2"].default_value = (0.94, 0.94, 0.94, 1.0)
    brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(tc.outputs["Object"], brick.inputs["Vector"])

    # Subtle anisotropic panel tone variation
    panel_noise = nodes.new(type="ShaderNodeTexNoise")
    panel_noise.location = (-560, -40)
    panel_noise.inputs["Scale"].default_value = 0.45
    panel_noise.inputs["Detail"].default_value = 3.0
    panel_noise.inputs["Roughness"].default_value = 0.55
    links.new(tc.outputs["Object"], panel_noise.inputs["Vector"])

    panel_col = _mix_rgba(
        nodes,
        links,
        panel_noise.outputs["Fac"],
        (0.58, 0.60, 0.63, 1.0),
        (0.66, 0.68, 0.71, 1.0),
        loc=(-320, 40),
    )

    # TexBrick Fac is 1.0 in mortar seams and 0.0 on panels; invert to 1.0 on panels
    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, brick.outputs["Fac"], loc=(-320, 160))
    final_col = _mix_rgba(
        nodes,
        links,
        panel_mask,
        (0.18, 0.20, 0.23, 1.0),
        panel_col,
        loc=(-80, 120),
    )

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        links.new(final_col, base_col)

    metallic_val = _mix_float(nodes, links, panel_mask, 0.38, 0.72, loc=(-80, -30))
    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        links.new(metallic_val, metallic)

    rough_val = _mix_float(nodes, links, panel_mask, 0.44, 0.24, loc=(-80, -150))
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        links.new(rough_val, roughness)

    spec = get_principled_socket(principled, "Specular IOR Level")
    if spec:
        spec.default_value = 0.70

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (80, -180)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.015
    links.new(panel_mask, bump.inputs["Height"])
    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    lw = nodes.new(type="ShaderNodeLayerWeight")
    lw.location = (-350, -340)
    lw.inputs["Blend"].default_value = 0.45

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.location = (-100, -340)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.96, 0.80, 0.56, 1.0)
    links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    emission_col = get_principled_socket(principled, "Emission Color")
    if emission_col:
        links.new(ramp.outputs["Color"], emission_col)
    emission_str = get_principled_socket(principled, "Emission Strength")
    if emission_str:
        # Must remain unlinked so lakhta_animation.py can keyframe evening uplighting
        emission_str.default_value = 0.0

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_embankment_material(name="Mat_Lakhta_Embankment") -> bpy.types.Material:
    """St. Petersburg Rapakivi granite embankment."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)

    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.28, 0.27, 0.29, 1.0)

    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.55

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_slurry_wall_material(name="Mat_Lakhta_Slurry_Wall") -> bpy.types.Material:
    """Underground pentagonal diaphragm wall."""
    return create_concrete_material(name=name, base_val=0.35, roughness_val=0.9)

def create_rebar_material(name="Mat_Lakhta_Rebar") -> bpy.types.Material:
    """Hot-rolled corrugated rebar steel (A500C) for foundation mats."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)
    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.14, 0.14, 0.16, 1.0)
    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.82
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.62

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_construction_cabin_material(name="Mat_Lakhta_Construction_Cabin") -> bpy.types.Material:
    """Modular blue/white construction container trailers."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (400, 0)
    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (0, 0)

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        base_col.default_value = (0.06, 0.24, 0.58, 1.0)
    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        metallic.default_value = 0.20
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        roughness.default_value = 0.45

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_mfb_interior_material(name="Mat_Lakhta_MFB_Interior") -> bpy.types.Material:
    """
    Baltic sapphire crystalline MFB facade with metric wall-tangent 2.8x4.2m curtain grid
    and irregular 3D per-bay 3200K warm office illumination (35% lit / 65% dark).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (760, 0)
    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (440, 0)

    specular = get_principled_socket(principled, "Specular IOR Level")
    if specular:
        specular.default_value = 0.88
    coat = get_principled_socket(principled, "Coat Weight")
    if coat:
        coat.default_value = 0.80
    coat_rough = get_principled_socket(principled, "Coat Roughness")
    if coat_rough:
        coat_rough.default_value = 0.025
    ior = get_principled_socket(principled, "IOR")
    if ior:
        ior.default_value = 1.54

    # Metric world-space wall-tangent projection: u = dot(P, normalize(cross(N, Z))), v = P.Z
    geom = nodes.new(type="ShaderNodeNewGeometry")
    geom.location = (-1200, 0)

    cross_n = nodes.new(type="ShaderNodeVectorMath")
    cross_n.location = (-980, 160)
    cross_n.operation = 'CROSS_PRODUCT'
    links.new(geom.outputs["Normal"], cross_n.inputs[0])
    cross_n.inputs[1].default_value = (0.0, 0.0, 1.0)

    tangent_u = nodes.new(type="ShaderNodeVectorMath")
    tangent_u.location = (-800, 160)
    tangent_u.operation = 'NORMALIZE'
    links.new(cross_n.outputs["Vector"], tangent_u.inputs[0])

    dot_u = nodes.new(type="ShaderNodeVectorMath")
    dot_u.location = (-620, 160)
    dot_u.operation = 'DOT_PRODUCT'
    links.new(geom.outputs["Position"], dot_u.inputs[0])
    links.new(tangent_u.outputs["Vector"], dot_u.inputs[1])

    sep_pos = nodes.new(type="ShaderNodeSeparateXYZ")
    sep_pos.location = (-800, 0)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    comb_uv = nodes.new(type="ShaderNodeCombineXYZ")
    comb_uv.location = (-440, 100)
    links.new(dot_u.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_pos.outputs["Z"], comb_uv.inputs["Y"])

    # Crisp 2.8m (bay width) x 4.2m (floor height) curtain-wall frame
    grid = nodes.new(type="ShaderNodeTexBrick")
    grid.location = (-240, 120)
    grid.offset = 0.0
    grid.inputs["Scale"].default_value = 1.0
    grid.inputs["Brick Width"].default_value = 2.8
    grid.inputs["Row Height"].default_value = 4.2
    grid.inputs["Mortar Size"].default_value = 0.16
    grid.inputs["Mortar Smooth"].default_value = 0.08
    grid.inputs["Bias"].default_value = 0.0
    grid.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    grid.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    grid.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(comb_uv.outputs["Vector"], grid.inputs["Vector"])

    # Wall mask so roof/soffit faces (|N.Z| >= 0.65) never glow as office windows
    sep_norm = nodes.new(type="ShaderNodeSeparateXYZ")
    sep_norm.location = (-800, -160)
    links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])
    abs_nz = _math_op(nodes, links, 'ABSOLUTE', sep_norm.outputs["Z"], loc=(-620, -160))
    is_wall = _math_op(nodes, links, 'LESS_THAN', abs_nz, 0.65, loc=(-440, -160))

    # TexBrick Fac is 1.0 on mortar mullions and 0.0 inside glass panes; invert to 1.0 on panes
    pane_mask = _math_op(nodes, links, "SUBTRACT", 1.0, grid.outputs["Fac"], loc=(-120, 120))
    glass_mask = _math_op(nodes, links, 'MULTIPLY', pane_mask, is_wall, loc=(-10, 80))

    # Sleek continuous horizontal 3100K office ceiling-glow bands (4.2m floor module, zero checkerboard blocks)
    z_bay = _math_op(nodes, links, 'DIVIDE', sep_pos.outputs["Z"], 4.2, loc=(-800, -420))
    z_frac = _math_op(nodes, links, 'FRACT', z_bay, loc=(-620, -420))
    z_flr_id = _math_op(nodes, links, 'FLOOR', z_bay, loc=(-620, -540))

    # Smooth ceiling-glow band peaking in upper ceiling zone (0.58..0.88) of each 4.2m floor
    vert_ramp = nodes.new(type="ShaderNodeValToRGB")
    vert_ramp.location = (-360, -420)
    vert_ramp.color_ramp.elements[0].position = 0.16
    vert_ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)
    vert_ramp.color_ramp.elements[1].position = 0.88
    vert_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    e_mid = vert_ramp.color_ramp.elements.new(0.52)
    e_mid.color = (0.48, 0.48, 0.48, 1.0)
    e_top = vert_ramp.color_ramp.elements.new(0.97)
    e_top.color = (0.55, 0.55, 0.55, 1.0)
    links.new(z_frac, vert_ramp.inputs["Fac"])

    # Subtle floor-to-floor brightness variation (0.45..1.0) + broad long-span office modulation (0.35..1.0)
    flr_wn = nodes.new(type="ShaderNodeTexWhiteNoise")
    flr_wn.location = (-440, -560)
    flr_wn.noise_dimensions = '1D'
    links.new(z_flr_id, flr_wn.inputs["W"])
    flr_mod = _mix_float(nodes, links, flr_wn.outputs["Value"], 0.45, 1.0, loc=(-240, -560))

    span_noise = nodes.new(type="ShaderNodeTexNoise")
    span_noise.location = (-440, -700)
    span_noise.inputs["Scale"].default_value = 0.032
    span_noise.inputs["Detail"].default_value = 2.0
    span_noise.inputs["Roughness"].default_value = 0.5
    links.new(geom.outputs["Position"], span_noise.inputs["Vector"])
    span_mod = _mix_float(nodes, links, span_noise.outputs["Fac"], 0.35, 1.0, loc=(-240, -700))

    band_mod = _math_op(nodes, links, 'MULTIPLY', flr_mod, span_mod, loc=(-40, -600))
    lit_vertical = _math_op(nodes, links, 'MULTIPLY', vert_ramp.outputs["Color"], band_mod, loc=(120, -460))
    lit_mask = _math_op(nodes, links, 'MULTIPLY', glass_mask, lit_vertical, loc=(260, -280))

    final_emit = _mix_rgba(
        nodes,
        links,
        lit_mask,
        (0.0, 0.0, 0.0, 1.0),
        (1.0, 0.72, 0.38, 1.0),  # Warm 3100K corporate office ceiling light
        loc=(320, -360),
    )

    # Steel-blue low-E glass bays vs non-emissive dark titanium mullions/spandrels
    base_mix = _mix_rgba(
        nodes,
        links,
        glass_mask,
        (0.070, 0.088, 0.118, 1.0),
        (0.042, 0.110, 0.210, 1.0),
        loc=(180, 120),
    )
    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        links.new(base_mix, base_col)

    metallic_mix = _mix_float(nodes, links, glass_mask, 0.78, 0.35, loc=(180, 20))
    metallic = get_principled_socket(principled, "Metallic")
    if metallic:
        links.new(metallic_mix, metallic)

    rough_mix = _mix_float(nodes, links, glass_mask, 0.28, 0.028, loc=(180, -60))
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        links.new(rough_mix, roughness)

    trans_mix = _mix_float(nodes, links, glass_mask, 0.0, 0.12, loc=(180, -110))
    transmission = get_principled_socket(principled, "Transmission Weight")
    if transmission:
        links.new(trans_mix, transmission)

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (220, 240)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.02
    links.new(glass_mask, bump.inputs["Height"])
    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    emission_col = get_principled_socket(principled, "Emission Color")
    if emission_col:
        links.new(final_emit, emission_col)
    emission_str = get_principled_socket(principled, "Emission Strength")
    if emission_str:
        # Must remain unlinked so lakhta_animation.py can keyframe evening office glow
        emission_str.default_value = 0.0

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_mainland_coast_material(name="Mat_Lakhta_Mainland_Coast") -> bpy.types.Material:
    """Muted dark Baltic pine-forest canopy, coastal moss & heath macro-variation for >2km horizon."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (740, 0)
    principled = nodes.new(type="ShaderNodeBsdfPrincipled")
    principled.location = (380, 0)

    geom = nodes.new(type="ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    # 200m+ boreal woodland stand vs coastal clearing patches (contrast-expanded)
    macro_noise = nodes.new(type="ShaderNodeTexNoise")
    macro_noise.location = (-600, 160)
    macro_noise.inputs["Scale"].default_value = 0.0045
    macro_noise.inputs["Detail"].default_value = 5.0
    macro_noise.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], macro_noise.inputs["Vector"])

    r_macro = nodes.new("ShaderNodeValToRGB")
    r_macro.location = (-360, 160)
    r_macro.color_ramp.elements[0].position = 0.36
    r_macro.color_ramp.elements[1].position = 0.64
    links.new(macro_noise.outputs["Fac"], r_macro.inputs["Fac"])

    mid_noise = nodes.new(type="ShaderNodeTexNoise")
    mid_noise.location = (-600, -40)
    mid_noise.inputs["Scale"].default_value = 0.032
    mid_noise.inputs["Detail"].default_value = 8.0
    mid_noise.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], mid_noise.inputs["Vector"])

    r_mid = nodes.new("ShaderNodeValToRGB")
    r_mid.location = (-360, -40)
    r_mid.color_ramp.elements[0].position = 0.36
    r_mid.color_ramp.elements[1].position = 0.64
    links.new(mid_noise.outputs["Fac"], r_mid.inputs["Fac"])

    fine_noise = nodes.new(type="ShaderNodeTexNoise")
    fine_noise.location = (-600, -240)
    fine_noise.inputs["Scale"].default_value = 0.45
    fine_noise.inputs["Detail"].default_value = 10.0
    fine_noise.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], fine_noise.inputs["Vector"])

    blend_fac = _mix_float(
        nodes, links, 0.48, r_macro.outputs["Color"], r_mid.outputs["Color"], loc=(-140, 80)
    )
    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (60, 120)
    pal.color_ramp.elements[0].position = 0.16
    pal.color_ramp.elements[0].color = (0.022, 0.042, 0.018, 1.0)  # Dark Baltic pine canopy stand
    pal.color_ramp.elements[1].position = 0.86
    pal.color_ramp.elements[1].color = (0.088, 0.095, 0.044, 1.0)  # Dry coastal sedge & sandy heath
    e_mid = pal.color_ramp.elements.new(0.48)
    e_mid.color = (0.044, 0.068, 0.026, 1.0)  # Muted coastal moss / woodland edge
    links.new(blend_fac, pal.inputs["Fac"])

    base_col = get_principled_socket(principled, "Base Color")
    if base_col:
        links.new(pal.outputs["Color"], base_col)

    rough_val = _mix_float(nodes, links, fine_noise.outputs["Fac"], 0.86, 0.96, loc=(80, -80))
    roughness = get_principled_socket(principled, "Roughness")
    if roughness:
        links.new(rough_val, roughness)

    spec = get_principled_socket(principled, "Specular IOR Level")
    if spec:
        spec.default_value = 0.16

    bump_h = _mix_float(nodes, links, 0.55, r_mid.outputs["Color"], fine_noise.outputs["Fac"], loc=(-100, -220))
    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (120, -220)
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.12
    links.new(bump_h, bump.inputs["Height"])
    norm_sock = get_principled_socket(principled, "Normal")
    if norm_sock:
        links.new(bump.outputs["Normal"], norm_sock)

    links.new(principled.outputs["BSDF"], output.inputs["Surface"])
    return mat

def create_spire_louver_glass_material(name="Mat_Lakhta_Spire_Louver_Glass") -> bpy.types.Material:
    """
    Translucent stainless-steel vertical louver & cold-bent glass crown enclosure (+361m..+449m).
    Matches real spire photographs: crisp closely-spaced vertical metallic louver slats alternating
    with clear sky-transmitting glass bays so internal 5-tube spaceframe and evening uplights shine through.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (700, 0)

    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-780, 0)
    sep = nodes.new(type="ShaderNodeSeparateXYZ")
    sep.location = (-580, 0)
    links.new(tc.outputs["Object"], sep.inputs["Vector"])

    # Radial azimuthal stripe wave combining X+Y so vertical louver slats wrap around all 5 petals cleanly
    add_xy = nodes.new(type="ShaderNodeMath")
    add_xy.location = (-380, 40)
    add_xy.operation = 'ADD'
    links.new(sep.outputs["X"], add_xy.inputs[0])
    links.new(sep.outputs["Y"], add_xy.inputs[1])

    wave_slat = nodes.new(type="ShaderNodeTexWave")
    wave_slat.location = (-180, 80)
    wave_slat.wave_type = 'BANDS'
    wave_slat.bands_direction = 'X'
    wave_slat.inputs["Scale"].default_value = 11.0
    wave_slat.inputs["Distortion"].default_value = 0.0
    links.new(tc.outputs["UV"], wave_slat.inputs["Vector"])

    ramp_slat = nodes.new(type="ShaderNodeValToRGB")
    ramp_slat.location = (20, 80)
    ramp_slat.color_ramp.elements[0].position = 0.44
    ramp_slat.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)  # Open glass gap
    ramp_slat.color_ramp.elements[1].position = 0.54
    ramp_slat.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)  # Brushed stainless louver blade
    links.new(wave_slat.outputs["Fac"], ramp_slat.inputs["Fac"])

    mix_sh = nodes.new(type="ShaderNodeMixShader")
    mix_sh.location = (480, 0)
    links.new(ramp_slat.outputs["Color"], mix_sh.inputs["Fac"])

    # Clear architectural spire glazing / open-slot permeable shader (>25mm blade gaps)
    glass_bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    glass_bsdf.location = (180, -140)
    glass_bsdf.inputs["Base Color"].default_value = (0.76, 0.88, 0.96, 1.0)
    glass_bsdf.inputs["Roughness"].default_value = 0.025
    glass_bsdf.inputs["IOR"].default_value = 1.52
    tr = get_principled_socket(glass_bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.94
    al = get_principled_socket(glass_bsdf, "Alpha")
    if al:
        al.default_value = 0.28
    tw = get_principled_socket(glass_bsdf, "Thin Wall")
    if tw:
        tw.default_value = True
    cw = get_principled_socket(glass_bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.9

    # Stainless metallic louver bar shader (warm silver-champagne evening uplight sheen, zero cyan neon)
    louver_bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    louver_bsdf.location = (180, 180)
    louver_bsdf.inputs["Base Color"].default_value = (0.76, 0.79, 0.83, 1.0)
    louver_bsdf.inputs["Metallic"].default_value = 0.92
    louver_bsdf.inputs["Roughness"].default_value = 0.18
    ec = get_principled_socket(louver_bsdf, "Emission Color")
    if ec:
        ec.default_value = (1.0, 0.78, 0.45, 1.0)
    es = get_principled_socket(louver_bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(glass_bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(louver_bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], output.inputs["Surface"])
    return mat

def create_simple_principled(name, color, metallic=0.0, roughness=0.5, transmission=0.0, ior=1.45, emission_color=None, emission_strength=0.0):
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if transmission > 0.0:
        tr = get_principled_socket(bsdf, "Transmission Weight")
        if tr:
            tr.default_value = transmission
        bsdf.inputs["IOR"].default_value = ior
    if emission_color and emission_strength > 0.0:
        ec = get_principled_socket(bsdf, "Emission Color")
        if ec:
            ec.default_value = emission_color
        es = get_principled_socket(bsdf, "Emission Strength")
        if es:
            es.default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def create_visitor_voronoi_wall_material(name="Mat_Visitor_Voronoi_Wall") -> bpy.types.Material:
    """Sprint 34 1-to-1 upgrade (ref_li_07): gleaming laser-cut mirror-stainless lace screen over warm dark bronze."""
    return create_lakhta_int_lace_chrome_material(name=name)

def create_visitor_wood_slat_material(name="Mat_Visitor_Wood_Slat") -> bpy.types.Material:
    """Warm oak vertical acoustic timber slats for security lobby & Planetarium dome walls."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (650, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (320, 0)
    bsdf.inputs["Roughness"].default_value = 0.52
    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-520, 0)
    wave = nodes.new("ShaderNodeTexWave"); wave.location = (-300, 0)
    wave.wave_type = 'BANDS'; wave.bands_direction = 'X'; wave.inputs["Scale"].default_value = 8.0
    links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB"); ramp.location = (-60, 120)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.06, 0.04, 0.03, 1.0)
    ramp.color_ramp.elements[1].position = 0.50
    ramp.color_ramp.elements[1].color = (0.48, 0.33, 0.19, 1.0)
    links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump"); bump.location = (80, -100)
    bump.inputs["Strength"].default_value = 0.28; bump.inputs["Distance"].default_value = 0.03
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def create_visitor_dark_marble_material(name="Mat_Visitor_Dark_Marble") -> bpy.types.Material:
    """Sprint 34 1-to-1 upgrade (ref_li_06/07): mirror-polished dark-brown Emperador marble."""
    return create_lakhta_int_emperador_marble_material(name=name)

def create_visitor_wc_tile_material(name="Mat_Visitor_WC_Beige_Tile") -> bpy.types.Material:
    """Warm beige matte architectural porcelain wall tiles with crisp fine joints."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (550, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (240, 0)
    bsdf.inputs["Roughness"].default_value = 0.42
    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-480, 0)
    brick = nodes.new("ShaderNodeTexBrick"); brick.location = (-180, 0)
    brick.inputs["Color1"].default_value = (0.56, 0.50, 0.43, 1.0)
    brick.inputs["Color2"].default_value = (0.53, 0.47, 0.40, 1.0)
    brick.inputs["Mortar"].default_value = (0.34, 0.30, 0.26, 1.0)
    brick.inputs["Scale"].default_value = 1.6
    brick.inputs["Mortar Size"].default_value = 0.008
    brick.inputs["Brick Width"].default_value = 0.90
    brick.inputs["Row Height"].default_value = 0.45
    links.new(tc.outputs["Object"], brick.inputs["Vector"])
    links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def create_osm_city_building_material(name="Mat_OSM_City_Building") -> bpy.types.Material:
    """
    Photorealistic procedural St. Petersburg facade shader for ~2,550 OSM context buildings:
    - Desaturated Petersburg palette (cool concrete, pale limestone, muted clinker brick,
      warm stone stucco, graphite slate) with Ambient Occlusion cornice/recess weathering
      and OIDN-resilient plaster/masonry micro-bump.
    - Physically-based mirror-reflective architectural glazing (IOR=1.52, Roughness=0.035..0.06,
      Coat=1.0, Specular=0.85) over deep anthracite interiors with subtle roller-blind/curtain
      variation, anodized mullions, and coherent 3-bay apartment night glow.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (920, 0)
    bsdf.inputs["IOR"].default_value = 1.52

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1350, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-1120, 140)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    sep_norm = nodes.new("ShaderNodeSeparateXYZ")
    sep_norm.location = (-1120, -140)
    links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])

    abs_nz = _math_op(nodes, links, "ABSOLUTE", sep_norm.outputs["Z"], loc=(-920, -140))
    is_wall = _math_op(nodes, links, "LESS_THAN", abs_nz, 0.55, loc=(-760, -140))

    # Undistorted horizontal coordinate u along arbitrary wall orientation: dot(P, normalize(cross(N, Z)))
    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-920, -320)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-740, -320)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-560, -320)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])
    u_wall = vm_dot.outputs["Value"]
    v_wall = sep_pos.outputs["Z"]

    # Macro per-building architectural block ID from XY footprint (coherent block scale)
    comb_xy = nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (-920, 260)
    links.new(sep_pos.outputs["X"], comb_xy.inputs["X"])
    links.new(sep_pos.outputs["Y"], comb_xy.inputs["Y"])

    vor_block = nodes.new("ShaderNodeTexVoronoi")
    vor_block.location = (-720, 260)
    vor_block.feature = "F1"
    vor_block.inputs["Scale"].default_value = 0.014
    vor_block.inputs["Randomness"].default_value = 0.85
    links.new(comb_xy.outputs["Vector"], vor_block.inputs["Vector"])

    sep_bcol = nodes.new("ShaderNodeSeparateColor")
    sep_bcol.location = (-520, 260)
    links.new(vor_block.outputs["Color"], sep_bcol.inputs["Color"])

    # Desaturated authentic St. Petersburg historic + contemporary facade palette (zero cartoon saturation)
    ramp_bldg = nodes.new("ShaderNodeValToRGB")
    ramp_bldg.location = (-320, 280)
    el0 = ramp_bldg.color_ramp.elements[0]
    el0.position = 0.06
    el0.color = (0.70, 0.66, 0.58, 1.0)  # Petersburg sunlit warm cream-white plaster
    el1 = ramp_bldg.color_ramp.elements[1]
    el1.position = 0.94
    el1.color = (0.56, 0.30, 0.22, 1.0)  # Sunlit terracotta / clinker red-brown brick
    e_sage = ramp_bldg.color_ramp.elements.new(0.28)
    e_sage.color = (0.64, 0.66, 0.65, 1.0)  # Bright sunlit St. Petersburg white-grey residential facade
    e_cream = ramp_bldg.color_ramp.elements.new(0.54)
    e_cream.color = (0.54, 0.51, 0.46, 1.0)  # Warm pale limestone / travertine
    e_slate = ramp_bldg.color_ramp.elements.new(0.76)
    e_slate.color = (0.32, 0.34, 0.37, 1.0)  # Cool Nordic putty-grey concrete
    links.new(sep_bcol.outputs["Red"], ramp_bldg.inputs["Fac"])

    # Multi-scale masonry/panel grain + OIDN-resilient plaster relief + AO cornice weathering
    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-520, 40)
    links.new(u_wall, comb_uv.inputs["X"])
    links.new(v_wall, comb_uv.inputs["Y"])

    panel_brick = nodes.new("ShaderNodeTexBrick")
    panel_brick.location = (-320, 40)
    panel_brick.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    panel_brick.inputs["Color2"].default_value = (0.91, 0.91, 0.91, 1.0)
    panel_brick.inputs["Mortar"].default_value = (0.68, 0.68, 0.68, 1.0)
    panel_brick.inputs["Scale"].default_value = 1.0
    panel_brick.inputs["Brick Width"].default_value = 2.6
    panel_brick.inputs["Row Height"].default_value = 3.3
    panel_brick.inputs["Mortar Size"].default_value = 0.025
    links.new(comb_uv.outputs["Vector"], panel_brick.inputs["Vector"])

    stucco_noise = nodes.new("ShaderNodeTexNoise")
    stucco_noise.location = (-320, -140)
    stucco_noise.inputs["Scale"].default_value = 1.4
    stucco_noise.inputs["Detail"].default_value = 10.0
    stucco_noise.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], stucco_noise.inputs["Vector"])

    r_stucco = nodes.new("ShaderNodeValToRGB")
    r_stucco.location = (-140, -140)
    r_stucco.color_ramp.elements[0].position = 0.36
    r_stucco.color_ramp.elements[1].position = 0.64
    links.new(stucco_noise.outputs["Fac"], r_stucco.inputs["Fac"])

    wall_var = _mix_rgba(nodes, links, r_stucco.outputs["Color"], (0.86, 0.85, 0.84, 1.0), (1.05, 1.05, 1.04, 1.0), loc=(40, 140))
    wall_panel_mod = _mix_rgba(nodes, links, 0.28, wall_var, panel_brick.outputs["Color"], loc=(180, 180))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.6
    ao_tint = _mix_rgba(nodes, links, ao.outputs["AO"], (0.62, 0.61, 0.60, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(280, 340))

    wall_col = nodes.new("ShaderNodeMix")
    wall_col.data_type = "RGBA"
    wall_col.blend_type = "MULTIPLY"
    wall_col.location = (380, 220)
    wall_col.inputs[0].default_value = 0.90
    links.new(ramp_bldg.outputs["Color"], wall_col.inputs[6])
    links.new(wall_panel_mod, wall_col.inputs[7])

    wall_ao = nodes.new("ShaderNodeMix")
    wall_ao.data_type = "RGBA"
    wall_ao.blend_type = "MULTIPLY"
    wall_ao.location = (520, 240)
    wall_ao.inputs[0].default_value = 0.85
    links.new(wall_col.outputs[2], wall_ao.inputs[6])
    links.new(ao_tint, wall_ao.inputs[7])

    # Metric window bay: 2.6m width x 3.3m floor, anodized frame + recessed glazing + interior blind variation
    u_bay = _math_op(nodes, links, "DIVIDE", u_wall, 2.6, loc=(-380, -380))
    v_flr = _math_op(nodes, links, "DIVIDE", v_wall, 3.3, loc=(-380, -540))
    u_frac = _math_op(nodes, links, "FRACT", u_bay, loc=(-220, -380))
    v_frac = _math_op(nodes, links, "FRACT", v_flr, loc=(-220, -540))

    u_lo = _math_op(nodes, links, "GREATER_THAN", u_frac, 0.18, loc=(-60, -340))
    u_hi = _math_op(nodes, links, "LESS_THAN", u_frac, 0.82, loc=(-60, -440))
    u_mull = _math_op(nodes, links, "GREATER_THAN", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", u_frac, 0.5, loc=(-220, -680)), loc=(-60, -680)), 0.036, loc=(100, -680))
    u_open = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", u_lo, u_hi, loc=(100, -380)), u_mull, loc=(240, -440))

    v_lo = _math_op(nodes, links, "GREATER_THAN", v_frac, 0.25, loc=(-60, -540))
    v_hi = _math_op(nodes, links, "LESS_THAN", v_frac, 0.84, loc=(-60, -620))
    v_open = _math_op(nodes, links, "MULTIPLY", v_lo, v_hi, loc=(100, -560))

    above_plinth = _math_op(nodes, links, "GREATER_THAN", v_wall, 1.8, loc=(100, -240))
    win_raw = _math_op(nodes, links, "MULTIPLY", u_open, v_open, loc=(400, -480))
    win_wall = _math_op(nodes, links, "MULTIPLY", win_raw, is_wall, loc=(540, -480))
    win_mask = _math_op(nodes, links, "MULTIPLY", win_wall, above_plinth, loc=(680, -480))

    # Per-window interior depth & subtle blind variation (so windows never look like painted stickers)
    apt_u = _math_op(nodes, links, "FLOOR", _math_op(nodes, links, "DIVIDE", u_bay, 3.0, loc=(-400, -820)), loc=(-220, -820))
    v_cell = _math_op(nodes, links, "FLOOR", v_flr, loc=(-220, -940))
    b_seed = _math_op(nodes, links, "MULTIPLY", sep_bcol.outputs["Blue"], 120.0, loc=(-220, -1060))
    comb_cell = nodes.new("ShaderNodeCombineXYZ")
    comb_cell.location = (-40, -920)
    links.new(apt_u, comb_cell.inputs["X"])
    links.new(v_cell, comb_cell.inputs["Y"])
    links.new(b_seed, comb_cell.inputs["Z"])

    wn = nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    wn.location = (140, -920)
    links.new(comb_cell.outputs["Vector"], wn.inputs["Vector"])

    u_cell_single = _math_op(nodes, links, "FLOOR", u_bay, loc=(-400, -1180))
    comb_win = nodes.new("ShaderNodeCombineXYZ")
    comb_win.location = (-40, -1180)
    links.new(u_cell_single, comb_win.inputs["X"])
    links.new(v_cell, comb_win.inputs["Y"])
    links.new(b_seed, comb_win.inputs["Z"])

    wn_win = nodes.new("ShaderNodeTexWhiteNoise")
    wn_win.noise_dimensions = "3D"
    wn_win.location = (140, -1180)
    links.new(comb_win.outputs["Vector"], wn_win.inputs["Vector"])

    blind_thresh = _mix_float(nodes, links, wn_win.outputs["Value"], 0.42, 0.88, loc=(320, -1380))
    has_blind = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", v_frac, blind_thresh, loc=(460, -1380)), _math_op(nodes, links, "GREATER_THAN", wn_win.outputs["Value"], 0.56, loc=(460, -1260)), loc=(600, -1320))
    glass_cavity = _mix_rgba(nodes, links, has_blind, (0.14, 0.22, 0.34, 1.0), (0.48, 0.49, 0.48, 1.0), loc=(640, -1180))

    # Roof tones (authentic St. Petersburg standing-seam zinc, muted moss-green, dark slate & iron-oxide)
    roof_ramp = nodes.new("ShaderNodeValToRGB")
    roof_ramp.location = (120, 420)
    roof_ramp.color_ramp.elements[0].position = 0.12
    roof_ramp.color_ramp.elements[0].color = (0.14, 0.19, 0.17, 1.0)  # Classic SPb painted slate-green metal
    roof_ramp.color_ramp.elements[1].position = 0.88
    roof_ramp.color_ramp.elements[1].color = (0.25, 0.18, 0.16, 1.0)  # Muted iron-oxide roof metal
    r_zinc = roof_ramp.color_ramp.elements.new(0.45)
    r_zinc.color = (0.20, 0.22, 0.24, 1.0)                             # Weathered Baltic zinc-grey
    r_slate = roof_ramp.color_ramp.elements.new(0.70)
    r_slate.color = (0.15, 0.16, 0.18, 1.0)                            # Dark bituminous / slate roof
    links.new(sep_bcol.outputs["Green"], roof_ramp.inputs["Fac"])

    # Horizontal floor-slab cornice shadow band (breaks flat vertical extrusion look)
    is_cornice = _math_op(nodes, links, "LESS_THAN", v_frac, 0.085, loc=(460, 120))
    wall_cornice = _mix_rgba(nodes, links, _math_op(nodes, links, "MULTIPLY", is_cornice, 0.35, loc=(520, 120)), wall_ao.outputs[2], (0.14, 0.14, 0.15, 1.0), loc=(560, 220))

    facade_vs_roof = _mix_rgba(nodes, links, is_wall, roof_ramp.outputs["Color"], wall_cornice, loc=(620, 260))
    base_col_final = _mix_rgba(nodes, links, win_mask, facade_vs_roof, glass_cavity, loc=(760, 220))
    links.new(base_col_final, bsdf.inputs["Base Color"])

    wall_rough = _mix_float(nodes, links, r_stucco.outputs["Color"], 0.68, 0.86, loc=(520, 40))
    glass_rough = _mix_float(nodes, links, wn_win.outputs["Value"], 0.03, 0.06, loc=(520, -40))
    rough_final = _mix_float(nodes, links, win_mask, wall_rough, glass_rough, loc=(720, 40))
    links.new(rough_final, bsdf.inputs["Roughness"])
    links.new(_mix_float(nodes, links, win_mask, 0.0, 0.14, loc=(720, -20)), bsdf.inputs["Metallic"])

    spec_sock = get_principled_socket(bsdf, "Specular IOR Level")
    if spec_sock:
        links.new(_mix_float(nodes, links, win_mask, 0.36, 0.85, loc=(720, -100)), spec_sock)
    coat_sock = get_principled_socket(bsdf, "Coat Weight")
    if coat_sock:
        links.new(win_mask, coat_sock)
    coat_r = get_principled_socket(bsdf, "Coat Roughness")
    if coat_r:
        coat_r.default_value = 0.025

    pane_tilt = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", wn_win.outputs["Value"], 0.5, loc=(320, -220)), 0.06, loc=(460, -220))
    wall_h = _mix_float(nodes, links, 0.35, panel_brick.outputs["Fac"], r_stucco.outputs["Color"], loc=(340, -120))
    bump_h = _mix_float(nodes, links, win_mask, wall_h, _math_op(nodes, links, "SUBTRACT", pane_tilt, 0.45, loc=(560, -220)), loc=(660, -180))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (780, -220)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.04
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (140, -1320)
    lw.inputs["Blend"].default_value = 0.42

    # Natural St. Petersburg night occupancy (~16% lit apartments with organic 0.18..1.0 brightness spread + warm retail plinth)
    apt_on = _math_op(nodes, links, "GREATER_THAN", wn.outputs["Value"], 0.77, loc=(340, -920))
    win_on = _math_op(nodes, links, "GREATER_THAN", wn_win.outputs["Value"], 0.28, loc=(340, -1160))
    room_dim = _mix_float(nodes, links, wn_win.outputs["Value"], 0.18, 1.0, loc=(420, -1080))
    lit_upper = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", apt_on, win_on, loc=(500, -1000)), room_dim, loc=(580, -1020))
    is_ground_retail = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "LESS_THAN", v_wall, 4.4, loc=(340, -1420)), _math_op(nodes, links, "GREATER_THAN", wn.outputs["Value"], 0.58, loc=(340, -1500)), loc=(500, -1440))
    lit_thresh = _math_op(nodes, links, "MAXIMUM", lit_upper, _math_op(nodes, links, "MULTIPLY", is_ground_retail, 0.55, loc=(580, -1440)), loc=(620, -1120))
    lit_bright = _math_op(nodes, links, "MULTIPLY", lit_thresh, _mix_float(nodes, links, lw.outputs["Facing"], 0.42, 1.0, loc=(340, -1300)), loc=(680, -980))
    lit_mask = _math_op(nodes, links, "MULTIPLY", win_mask, lit_bright, loc=(740, -760))

    ramp_temp = nodes.new("ShaderNodeValToRGB")
    ramp_temp.location = (440, -820)
    ramp_temp.color_ramp.elements[0].position = 0.15
    ramp_temp.color_ramp.elements[0].color = (1.0, 0.65, 0.28, 1.0)   # 2700K warm amber living room
    ramp_temp.color_ramp.elements[1].position = 0.94
    ramp_temp.color_ramp.elements[1].color = (0.76, 0.87, 1.0, 1.0)   # 5500K occasional cool TV / study
    e_mid = ramp_temp.color_ramp.elements.new(0.55)
    e_mid.color = (1.0, 0.83, 0.54, 1.0)                              # 3200K cozy warm white
    e_hi = ramp_temp.color_ramp.elements.new(0.82)
    e_hi.color = (0.95, 0.93, 0.86, 1.0)                              # 4000K neutral kitchen
    links.new(wn.outputs["Value"], ramp_temp.inputs["Fac"])

    em_col_final = _mix_rgba(nodes, links, lit_mask, (0.0, 0.0, 0.0, 1.0), ramp_temp.outputs["Color"], loc=(740, -600))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col_final, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_visitor_light_terrazzo_material(name="Mat_Visitor_Light_Terrazzo") -> bpy.types.Material:
    """
    Honed pearl-cream Venetian terrazzo floor seen inside MFB Atrium & Public Pavilion:
    multi-scale marble/quartz aggregate chips, 2.4m slab joint grid, and honed specular polish.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-920, 0)

    # Subtle cementitious binder clouding
    binder_noise = nodes.new("ShaderNodeTexNoise")
    binder_noise.location = (-680, 240)
    binder_noise.inputs["Scale"].default_value = 2.2
    binder_noise.inputs["Detail"].default_value = 5.0
    links.new(tc.outputs["Object"], binder_noise.inputs["Vector"])

    binder_col = _mix_rgba(
        nodes, links, binder_noise.outputs["Fac"],
        (0.71, 0.71, 0.69, 1.0),
        (0.80, 0.79, 0.77, 1.0),
        loc=(-420, 240),
    )

    # Coarse marble/granite aggregate chips (Voronoi F1)
    vor_coarse = nodes.new("ShaderNodeTexVoronoi")
    vor_coarse.location = (-680, 0)
    vor_coarse.feature = "F1"
    vor_coarse.inputs["Scale"].default_value = 28.0
    vor_coarse.inputs["Randomness"].default_value = 0.96
    links.new(tc.outputs["Object"], vor_coarse.inputs["Vector"])

    ramp_coarse_mask = nodes.new("ShaderNodeValToRGB")
    ramp_coarse_mask.location = (-440, 40)
    ramp_coarse_mask.color_ramp.elements[0].position = 0.24
    ramp_coarse_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ramp_coarse_mask.color_ramp.elements[1].position = 0.30
    ramp_coarse_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_coarse.outputs["Distance"], ramp_coarse_mask.inputs["Fac"])

    sep_c = nodes.new("ShaderNodeSeparateColor")
    sep_c.location = (-440, -140)
    links.new(vor_coarse.outputs["Color"], sep_c.inputs["Color"])

    ramp_chip_col = nodes.new("ShaderNodeValToRGB")
    ramp_chip_col.location = (-220, -140)
    ramp_chip_col.color_ramp.elements[0].position = 0.15
    ramp_chip_col.color_ramp.elements[0].color = (0.28, 0.29, 0.31, 1.0)  # Dark basalt fleck
    ramp_chip_col.color_ramp.elements[1].position = 0.85
    ramp_chip_col.color_ramp.elements[1].color = (0.88, 0.86, 0.82, 1.0)  # Ivory marble chip
    e_dove = ramp_chip_col.color_ramp.elements.new(0.50)
    e_dove.color = (0.56, 0.56, 0.55, 1.0)  # Dove-grey stone chip
    links.new(sep_c.outputs["Red"], ramp_chip_col.inputs["Fac"])

    # Fine micro-speckle quartz grit
    vor_fine = nodes.new("ShaderNodeTexVoronoi")
    vor_fine.location = (-680, -340)
    vor_fine.feature = "F1"
    vor_fine.inputs["Scale"].default_value = 92.0
    vor_fine.inputs["Randomness"].default_value = 1.0
    links.new(tc.outputs["Object"], vor_fine.inputs["Vector"])

    ramp_fine_mask = nodes.new("ShaderNodeValToRGB")
    ramp_fine_mask.location = (-440, -340)
    ramp_fine_mask.color_ramp.elements[0].position = 0.22
    ramp_fine_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    ramp_fine_mask.color_ramp.elements[1].position = 0.28
    ramp_fine_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_fine.outputs["Distance"], ramp_fine_mask.inputs["Fac"])

    # 2.4m x 2.4m expansion slab joint grid
    slab_grid = nodes.new("ShaderNodeTexBrick")
    slab_grid.location = (-680, -560)
    slab_grid.offset = 0.0
    slab_grid.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    slab_grid.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    slab_grid.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    slab_grid.inputs["Scale"].default_value = 1.0
    slab_grid.inputs["Brick Width"].default_value = 2.4
    slab_grid.inputs["Row Height"].default_value = 2.4
    slab_grid.inputs["Mortar Size"].default_value = 0.008
    slab_grid.inputs["Mortar Smooth"].default_value = 0.05
    links.new(tc.outputs["Object"], slab_grid.inputs["Vector"])

    col_with_coarse = _mix_rgba(nodes, links, ramp_coarse_mask.outputs["Color"], binder_col, ramp_chip_col.outputs["Color"], loc=(20, 140))
    col_with_fine = _mix_rgba(nodes, links, ramp_fine_mask.outputs["Color"], col_with_coarse, (0.42, 0.41, 0.40, 1.0), loc=(200, 140))
    col_final = _mix_rgba(nodes, links, slab_grid.outputs["Color"], (0.46, 0.45, 0.43, 1.0), col_with_fine, loc=(340, 140))
    links.new(col_final, bsdf.inputs["Base Color"])

    chip_any = _math_op(nodes, links, "MAXIMUM", ramp_coarse_mask.outputs["Color"], ramp_fine_mask.outputs["Color"], use_clamp=True, loc=(20, -100))
    stone_rough = _mix_float(nodes, links, chip_any, 0.19, 0.09, loc=(180, -100))
    final_rough = _mix_float(nodes, links, slab_grid.outputs["Color"], 0.52, stone_rough, loc=(340, -100))
    links.new(final_rough, bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.36
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08

    bump_h = _mix_float(nodes, links, slab_grid.outputs["Color"], 0.0, _mix_float(nodes, links, chip_any, 0.45, 0.55, loc=(40, -280)), loc=(200, -280))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -280)
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.008
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_visitor_oak_treads_material(name="Mat_Visitor_Oak_Treads") -> bpy.types.Material:
    """
    Warm honed European oak planks for spiral amphitheater stairs and floor channels:
    directional plank layout with staggered joints, per-plank tone shift, organic wood grain
    fibers, and satin-oiled specular/roughness variation.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)

    # Plank layout with staggered end joints & per-plank tone variation
    planks = nodes.new("ShaderNodeTexBrick")
    planks.location = (-680, 220)
    planks.offset = 0.5
    planks.inputs["Color1"].default_value = (0.85, 0.85, 0.85, 1.0)
    planks.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    planks.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    planks.inputs["Scale"].default_value = 1.0
    planks.inputs["Brick Width"].default_value = 1.65
    planks.inputs["Row Height"].default_value = 0.20
    planks.inputs["Mortar Size"].default_value = 0.006
    planks.inputs["Mortar Smooth"].default_value = 0.10
    links.new(tc.outputs["Object"], planks.inputs["Vector"])

    # Stretched mapping for directional oak wood grain fibers along plank length
    map_grain = nodes.new("ShaderNodeMapping")
    map_grain.location = (-720, -120)
    map_grain.inputs["Scale"].default_value = (1.0, 14.0, 14.0)
    links.new(tc.outputs["Object"], map_grain.inputs["Vector"])

    # Offset each plank's grain coordinates slightly via brick Fac so grain breaks cleanly at plank seams
    vec_add = nodes.new("ShaderNodeVectorMath")
    vec_add.operation = "ADD"
    vec_add.location = (-500, -120)
    links.new(map_grain.outputs["Vector"], vec_add.inputs[0])
    comb_off = nodes.new("ShaderNodeCombineXYZ")
    comb_off.location = (-720, -340)
    links.new(_math_op(nodes, links, "MULTIPLY", planks.outputs["Color"], 7.3, loc=(-900, -340)), comb_off.inputs["X"])
    links.new(comb_off.outputs["Vector"], vec_add.inputs[1])

    grain_wave = nodes.new("ShaderNodeTexWave")
    grain_wave.location = (-280, -60)
    grain_wave.wave_type = "BANDS"
    grain_wave.bands_direction = "Y"
    grain_wave.inputs["Scale"].default_value = 9.0
    grain_wave.inputs["Distortion"].default_value = 3.2
    grain_wave.inputs["Detail"].default_value = 6.0
    links.new(vec_add.outputs["Vector"], grain_wave.inputs["Vector"])

    pore_noise = nodes.new("ShaderNodeTexNoise")
    pore_noise.location = (-280, -300)
    pore_noise.inputs["Scale"].default_value = 26.0
    pore_noise.inputs["Detail"].default_value = 10.0
    pore_noise.inputs["Roughness"].default_value = 0.72
    links.new(vec_add.outputs["Vector"], pore_noise.inputs["Vector"])

    grain_mix = _math_op(nodes, links, "MULTIPLY", grain_wave.outputs["Fac"], pore_noise.outputs["Fac"], loc=(-60, -160))

    ramp_oak = nodes.new("ShaderNodeValToRGB")
    ramp_oak.location = (80, 120)
    ramp_oak.color_ramp.elements[0].position = 0.14
    ramp_oak.color_ramp.elements[0].color = (0.21, 0.135, 0.075, 1.0)  # Deep warm oak ring
    ramp_oak.color_ramp.elements[1].position = 0.78
    ramp_oak.color_ramp.elements[1].color = (0.43, 0.30, 0.175, 1.0)   # Honey European oak
    links.new(grain_mix, ramp_oak.inputs["Fac"])

    # Modulate by plank tone & darken V-groove seams
    plank_mod = nodes.new("ShaderNodeMix")
    plank_mod.data_type = "RGBA"
    plank_mod.blend_type = "MULTIPLY"
    plank_mod.location = (240, 180)
    plank_mod.inputs[0].default_value = 0.55
    links.new(ramp_oak.outputs["Color"], plank_mod.inputs[6])
    links.new(planks.outputs["Color"], plank_mod.inputs[7])

    seam_mask = _math_op(nodes, links, "SUBTRACT", 1.0, planks.outputs["Fac"], loc=(-380, 220))
    col_final = _mix_rgba(nodes, links, seam_mask, (0.09, 0.055, 0.03, 1.0), plank_mod.outputs[2], loc=(360, 180))
    links.new(col_final, bsdf.inputs["Base Color"])

    oak_rough = _mix_float(nodes, links, grain_mix, 0.42, 0.25, loc=(180, -80))
    final_rough = _mix_float(nodes, links, seam_mask, 0.65, oak_rough, loc=(340, -80))
    links.new(final_rough, bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.24
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.16

    bump_h = _mix_float(nodes, links, seam_mask, 0.0, grain_mix, loc=(180, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -240)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.012
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def create_visitor_silver_origami_material(name="Mat_Visitor_Silver_Origami") -> bpy.types.Material:
    """Satin brushed perforated silver aluminum triangles matching MFB overhang & feature wall."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (280, 0)
    bsdf.inputs["Base Color"].default_value = (0.72, 0.74, 0.77, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.78
    bsdf.inputs["Roughness"].default_value = 0.26
    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-520, -60)
    vor = nodes.new("ShaderNodeTexVoronoi"); vor.location = (-280, -60)
    vor.feature = 'F1'; vor.inputs["Scale"].default_value = 1.4; vor.inputs["Randomness"].default_value = 0.35
    links.new(tc.outputs["Object"], vor.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump"); bump.location = (0, -60)
    bump.inputs["Strength"].default_value = 0.10; bump.inputs["Distance"].default_value = 0.02
    links.new(vor.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def create_atrium_clear_glass_material(name="Mat_Lakhta_Atrium_Clear_Glass") -> bpy.types.Material:
    """High-clarity spider curtain-wall & skylight glazing allowing crisp direct sky/sun rays."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (500, 0)
    transp = nodes.new("ShaderNodeBsdfTransparent"); transp.location = (0, 80)
    transp.inputs["Color"].default_value = (0.86, 0.94, 0.97, 1.0)
    glossy = nodes.new("ShaderNodeBsdfGlossy"); glossy.location = (0, -80)
    glossy.inputs["Color"].default_value = (0.90, 0.96, 1.0, 1.0)
    glossy.inputs["Roughness"].default_value = 0.035
    lw = nodes.new("ShaderNodeLayerWeight"); lw.location = (-200, 180)
    lw.inputs["Blend"].default_value = 0.18
    mix_sh = nodes.new("ShaderNodeMixShader"); mix_sh.location = (260, 0)
    links.new(lw.outputs["Fresnel"], mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(glossy.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat

def create_road_asphalt_material(name="Mat_Lakhta_Road_Asphalt") -> bpy.types.Material:
    """
    Photorealistic St. Petersburg SMA (ShMA-15/20) weathered stone-mastic asphalt:
    - Zero Voronoi-cell polygon tiling: organic meso/macro 0.5..8m bitumen wear, longitudinal
      wheel-track polish, and curb Ambient Occlusion shading.
    - OIDN-resilient multi-scale mineral aggregate (Noise Scale=4.5 & 14.0 Detail=12 +
      Voronoi F1 Scale=22.0 & 68.0 w/ per-chip granite/basalt color variation).
    - Physical chip-polish roughness (0.38..0.92), Specular=0.55, and strong composite Bump (0.65).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (820, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)

    # 1. Organic meso & macro weathering (18m bitumen patches + longitudinal wheel tracks)
    patch_macro = nodes.new("ShaderNodeTexNoise")
    patch_macro.location = (-1040, 480)
    patch_macro.inputs["Scale"].default_value = 0.055  # ~18m bitumen patch & paving run variation
    patch_macro.inputs["Detail"].default_value = 5.0
    patch_macro.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], patch_macro.inputs["Vector"])

    r_patch = nodes.new("ShaderNodeValToRGB")
    r_patch.location = (-820, 480)
    r_patch.color_ramp.elements[0].position = 0.36
    r_patch.color_ramp.elements[1].position = 0.64
    links.new(patch_macro.outputs["Fac"], r_patch.inputs["Fac"])

    track_map = nodes.new("ShaderNodeMapping")
    track_map.location = (-1040, 300)
    track_map.inputs["Scale"].default_value = (0.12, 0.55, 0.12)
    links.new(geom.outputs["Position"], track_map.inputs["Vector"])

    track_noise = nodes.new("ShaderNodeTexNoise")
    track_noise.location = (-820, 300)
    track_noise.inputs["Scale"].default_value = 0.85
    track_noise.inputs["Detail"].default_value = 5.0
    track_noise.inputs["Roughness"].default_value = 0.65
    links.new(track_map.outputs["Vector"], track_noise.inputs["Vector"])

    meso_noise = nodes.new("ShaderNodeTexNoise")
    meso_noise.location = (-820, 120)
    meso_noise.inputs["Scale"].default_value = 0.95
    meso_noise.inputs["Detail"].default_value = 8.0
    meso_noise.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], meso_noise.inputs["Vector"])

    track_meso = _mix_float(nodes, links, 0.50, track_noise.outputs["Fac"], meso_noise.outputs["Fac"], loc=(-580, 200))
    wear_blend = _mix_float(nodes, links, 0.38, track_meso, r_patch.outputs["Color"], loc=(-460, 320))
    binder_col = _mix_rgba(
        nodes, links, wear_blend,
        (0.056, 0.055, 0.054, 1.0),
        (0.142, 0.138, 0.133, 1.0),
        loc=(-300, 260),
    )

    # 2. OIDN-resilient multi-scale mineral cluster & aggregate texture
    clump_noise = nodes.new("ShaderNodeTexNoise")
    clump_noise.location = (-1040, -20)
    clump_noise.inputs["Scale"].default_value = 5.2
    clump_noise.inputs["Detail"].default_value = 12.0
    clump_noise.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], clump_noise.inputs["Vector"])

    vor_coarse = nodes.new("ShaderNodeTexVoronoi")
    vor_coarse.location = (-1040, -220)
    vor_coarse.feature = "F1"
    vor_coarse.inputs["Scale"].default_value = 22.0
    vor_coarse.inputs["Randomness"].default_value = 0.98
    links.new(geom.outputs["Position"], vor_coarse.inputs["Vector"])

    sep_chip = nodes.new("ShaderNodeSeparateColor")
    sep_chip.location = (-820, -160)
    links.new(vor_coarse.outputs["Color"], sep_chip.inputs["Color"])

    chip_pal = nodes.new("ShaderNodeValToRGB")
    chip_pal.location = (-600, -160)
    chip_pal.color_ramp.elements[0].position = 0.14
    chip_pal.color_ramp.elements[0].color = (0.042, 0.042, 0.044, 1.0)  # Dark basalt chip
    chip_pal.color_ramp.elements[1].position = 0.84
    chip_pal.color_ramp.elements[1].color = (0.245, 0.238, 0.226, 1.0)  # Pale granite quartz chip
    e_mid = chip_pal.color_ramp.elements.new(0.54)
    e_mid.color = (0.125, 0.122, 0.118, 1.0)  # Neutral gabbro grey
    links.new(sep_chip.outputs["Red"], chip_pal.inputs["Fac"])

    chip_mask_ramp = nodes.new("ShaderNodeValToRGB")
    chip_mask_ramp.location = (-600, -340)
    chip_mask_ramp.color_ramp.elements[0].position = 0.24
    chip_mask_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    chip_mask_ramp.color_ramp.elements[1].position = 0.44
    chip_mask_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_coarse.outputs["Distance"], chip_mask_ramp.inputs["Fac"])

    # Fine granular asphalt matrix
    fine_noise = nodes.new("ShaderNodeTexNoise")
    fine_noise.location = (-1040, -460)
    fine_noise.inputs["Scale"].default_value = 16.0
    fine_noise.inputs["Detail"].default_value = 12.0
    fine_noise.inputs["Roughness"].default_value = 0.88
    links.new(geom.outputs["Position"], fine_noise.inputs["Vector"])

    vor_fine = nodes.new("ShaderNodeTexVoronoi")
    vor_fine.location = (-1040, -640)
    vor_fine.feature = "F1"
    vor_fine.inputs["Scale"].default_value = 68.0
    vor_fine.inputs["Randomness"].default_value = 0.95
    links.new(geom.outputs["Position"], vor_fine.inputs["Vector"])

    grain_blend = _mix_float(
        nodes, links, 0.45, clump_noise.outputs["Fac"],
        _mix_float(nodes, links, 0.45, fine_noise.outputs["Fac"], vor_fine.outputs["Distance"], loc=(-600, -560)),
        loc=(-360, -480),
    )
    matrix_col = _mix_rgba(
        nodes, links, grain_blend,
        (0.052, 0.051, 0.050, 1.0),
        (0.165, 0.160, 0.153, 1.0),
        loc=(-140, -420),
    )

    asphalt_body = _mix_rgba(nodes, links, 0.52, binder_col, matrix_col, loc=(-120, 100))
    asphalt_chips = _mix_rgba(nodes, links, chip_mask_ramp.outputs["Color"], asphalt_body, chip_pal.outputs["Color"], loc=(120, 140))

    # 3. Dusty/damp curb-edge Ambient Occlusion shading (Distance=1.4m)
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4

    ao_tint = _mix_rgba(nodes, links, ao.outputs["AO"], (0.62, 0.61, 0.59, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(320, 320))
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (540, 220)
    ao_mult.inputs[0].default_value = 1.0
    links.new(asphalt_chips, ao_mult.inputs[6])
    links.new(ao_tint, ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # 4. Physical grazing specular & damp Baltic macro roughness variation (+/-0.14: 0.40..0.88)
    damp_macro = nodes.new("ShaderNodeTexNoise")
    damp_macro.location = (-360, -100)
    damp_macro.inputs["Scale"].default_value = 0.042
    damp_macro.inputs["Detail"].default_value = 5.0
    damp_macro.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], damp_macro.inputs["Vector"])

    damp_r = nodes.new("ShaderNodeValToRGB")
    damp_r.location = (-140, -100)
    damp_r.color_ramp.elements[0].position = 0.34
    damp_r.color_ramp.elements[1].position = 0.66
    links.new(damp_macro.outputs["Fac"], damp_r.inputs["Fac"])

    track_rough = _mix_float(nodes, links, wear_blend, 0.54, 0.80, loc=(80, -40))
    matrix_rough = _mix_float(nodes, links, clump_noise.outputs["Fac"], track_rough, 0.84, loc=(260, -40))
    chip_rough = _mix_float(nodes, links, chip_mask_ramp.outputs["Color"], matrix_rough, 0.52, loc=(440, -40))
    damp_shift = _mix_float(nodes, links, damp_r.outputs["Color"], -0.14, 0.10, loc=(440, -160))
    final_rough = _math_op(nodes, links, "ADD", chip_rough, damp_shift, use_clamp=True, loc=(620, -40))
    links.new(final_rough, bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.52

    # 5. Crisp dual-scale chained Bump (macro wheel-rut/patch relief -> fine SMA stone aggregate)
    bump_macro = nodes.new("ShaderNodeBump")
    bump_macro.location = (240, -260)
    bump_macro.inputs["Strength"].default_value = 0.22
    bump_macro.inputs["Distance"].default_value = 0.045
    links.new(wear_blend, bump_macro.inputs["Height"])

    chip_dome = _math_op(nodes, links, "SUBTRACT", 1.0, vor_coarse.outputs["Distance"], use_clamp=True, loc=(-360, -680))
    h_stones = _mix_float(nodes, links, 0.45, clump_noise.outputs["Fac"], chip_dome, loc=(-120, -640))
    h_final = _mix_float(nodes, links, 0.42, h_stones, fine_noise.outputs["Fac"], loc=(140, -620))

    bump = nodes.new("ShaderNodeBump")
    bump.location = (480, -260)
    bump.inputs["Strength"].default_value = 0.62
    bump.inputs["Distance"].default_value = 0.022
    links.new(h_final, bump.inputs["Height"])
    links.new(bump_macro.outputs["Normal"], bump.inputs["Normal"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_waterfront_granite_material(name="Mat_Lakhta_Waterfront_Granite") -> bpy.types.Material:
    """Flamed grey-rose St. Petersburg Rapakivi granite quay & coping stone with fine crystalline grain."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (460, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-840, 0)

    blocks = nodes.new("ShaderNodeTexBrick")
    blocks.location = (-560, 220)
    blocks.offset = 0.5
    blocks.inputs["Color1"].default_value = (0.88, 0.87, 0.86, 1.0)
    blocks.inputs["Color2"].default_value = (1.0, 0.99, 0.98, 1.0)
    blocks.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    blocks.inputs["Scale"].default_value = 1.0
    blocks.inputs["Brick Width"].default_value = 1.80
    blocks.inputs["Row Height"].default_value = 0.65
    blocks.inputs["Mortar Size"].default_value = 0.014
    blocks.inputs["Mortar Smooth"].default_value = 0.08
    links.new(tc.outputs["Object"], blocks.inputs["Vector"])

    geom_w = nodes.new("ShaderNodeNewGeometry")
    geom_w.location = (-840, -340)

    # Fine crystalline Rapakivi mineral grain (~7mm crystals, zero loud camo Voronoi spots)
    vor_min = nodes.new("ShaderNodeTexVoronoi")
    vor_min.location = (-560, -40)
    vor_min.feature = "F1"
    vor_min.inputs["Scale"].default_value = 135.0
    vor_min.inputs["Randomness"].default_value = 0.95
    links.new(tc.outputs["Object"], vor_min.inputs["Vector"])

    sep_m = nodes.new("ShaderNodeSeparateColor")
    sep_m.location = (-340, -40)
    links.new(vor_min.outputs["Color"], sep_m.inputs["Color"])

    ramp_min = nodes.new("ShaderNodeValToRGB")
    ramp_min.location = (-120, -40)
    ramp_min.color_ramp.elements[0].position = 0.14
    ramp_min.color_ramp.elements[0].color = (0.24, 0.24, 0.25, 1.0)  # Dark mica mineral grain
    ramp_min.color_ramp.elements[1].position = 0.86
    ramp_min.color_ramp.elements[1].color = (0.41, 0.37, 0.36, 1.0)  # Subtle St. Petersburg rose feldspar
    e_grey = ramp_min.color_ramp.elements.new(0.48)
    e_grey.color = (0.34, 0.35, 0.36, 1.0)  # Cool grey quartz matrix
    links.new(sep_m.outputs["Red"], ramp_min.inputs["Fac"])

    flame_noise = nodes.new("ShaderNodeTexNoise")
    flame_noise.location = (-560, -280)
    flame_noise.inputs["Scale"].default_value = 38.0
    flame_noise.inputs["Detail"].default_value = 10.0
    flame_noise.inputs["Roughness"].default_value = 0.80
    links.new(tc.outputs["Object"], flame_noise.inputs["Vector"])

    # Baltic waterfront damp macro variation (spray/moisture sheen variation +/-0.14)
    damp_macro = nodes.new("ShaderNodeTexNoise")
    damp_macro.location = (-560, -460)
    damp_macro.inputs["Scale"].default_value = 0.08
    damp_macro.inputs["Detail"].default_value = 5.0
    damp_macro.inputs["Roughness"].default_value = 0.62
    links.new(geom_w.outputs["Position"], damp_macro.inputs["Vector"])

    damp_r = nodes.new("ShaderNodeValToRGB")
    damp_r.location = (-340, -460)
    damp_r.color_ramp.elements[0].position = 0.34
    damp_r.color_ramp.elements[1].position = 0.66
    links.new(damp_macro.outputs["Fac"], damp_r.inputs["Fac"])

    grain_soft = _mix_rgba(nodes, links, 0.45, ramp_min.outputs["Color"], _mix_rgba(nodes, links, flame_noise.outputs["Fac"], (0.28, 0.28, 0.29, 1.0), (0.38, 0.37, 0.36, 1.0), loc=(-120, -240)), loc=(20, 60))

    stone_mod = nodes.new("ShaderNodeMix")
    stone_mod.data_type = "RGBA"
    stone_mod.blend_type = "MULTIPLY"
    stone_mod.location = (140, 140)
    stone_mod.inputs[0].default_value = 0.55
    links.new(grain_soft, stone_mod.inputs[6])
    links.new(blocks.outputs["Color"], stone_mod.inputs[7])

    seam_mask = _math_op(nodes, links, "SUBTRACT", 1.0, blocks.outputs["Fac"], loc=(-320, 220))
    col_raw = _mix_rgba(nodes, links, seam_mask, (0.18, 0.18, 0.18, 1.0), stone_mod.outputs[2], loc=(220, 140))

    # Crevice Ambient Occlusion (Distance=1.4m)
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (80, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 180)
    ao_mult.inputs[0].default_value = 1.0
    links.new(col_raw, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.76, 0.76, 0.77, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(220, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    r_blend = _mix_float(nodes, links, 0.55, flame_noise.outputs["Fac"], damp_r.outputs["Color"], loc=(-60, -380))
    stone_rough = _mix_float(nodes, links, r_blend, 0.34, 0.76, loc=(120, -80))
    final_rough = _mix_float(nodes, links, seam_mask, 0.88, stone_rough, loc=(280, -80))
    links.new(final_rough, bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, seam_mask, 0.0, flame_noise.outputs["Fac"], loc=(80, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -240)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.015
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_exposed_aggregate_concrete_material(name="Mat_Exposed_Aggregate_Concrete") -> bpy.types.Material:
    """Fine-grain matte architectural exposed-aggregate concrete for street urns, bollards & benches."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    sand_noise = nodes.new("ShaderNodeTexNoise")
    sand_noise.location = (-580, 140)
    sand_noise.inputs["Scale"].default_value = 36.0
    sand_noise.inputs["Detail"].default_value = 12.0
    sand_noise.inputs["Roughness"].default_value = 0.84
    links.new(geom.outputs["Position"], sand_noise.inputs["Vector"])

    vor_agg = nodes.new("ShaderNodeTexVoronoi")
    vor_agg.location = (-580, -100)
    vor_agg.feature = "F1"
    vor_agg.inputs["Scale"].default_value = 145.0
    vor_agg.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor_agg.inputs["Vector"])

    damp_macro = nodes.new("ShaderNodeTexNoise")
    damp_macro.location = (-580, -320)
    damp_macro.inputs["Scale"].default_value = 0.12
    damp_macro.inputs["Detail"].default_value = 5.0
    damp_macro.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], damp_macro.inputs["Vector"])

    sep_agg = nodes.new("ShaderNodeSeparateColor")
    sep_agg.location = (-360, -100)
    links.new(vor_agg.outputs["Color"], sep_agg.inputs["Color"])

    pebble_pal = nodes.new("ShaderNodeValToRGB")
    pebble_pal.location = (-160, -100)
    pebble_pal.color_ramp.elements[0].position = 0.15
    pebble_pal.color_ramp.elements[0].color = (0.27, 0.27, 0.28, 1.0)
    pebble_pal.color_ramp.elements[1].position = 0.85
    pebble_pal.color_ramp.elements[1].color = (0.43, 0.42, 0.40, 1.0)
    e_mid = pebble_pal.color_ramp.elements.new(0.50)
    e_mid.color = (0.35, 0.35, 0.36, 1.0)
    links.new(sep_agg.outputs["Red"], pebble_pal.inputs["Fac"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-160, 220)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4

    base_blend = _mix_rgba(
        nodes, links, 0.50,
        _mix_rgba(nodes, links, sand_noise.outputs["Fac"], (0.30, 0.30, 0.31, 1.0), (0.40, 0.40, 0.39, 1.0), loc=(-240, 100)),
        pebble_pal.outputs["Color"],
        loc=(60, 80),
    )
    ao_col = nodes.new("ShaderNodeMix")
    ao_col.data_type = "RGBA"
    ao_col.blend_type = "MULTIPLY"
    ao_col.location = (240, 120)
    ao_col.inputs[0].default_value = 0.72
    links.new(base_blend, ao_col.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.64, 0.64, 0.65, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(40, 220)), ao_col.inputs[7])
    links.new(ao_col.outputs[2], bsdf.inputs["Base Color"])

    r_fac = _mix_float(nodes, links, 0.50, sand_noise.outputs["Fac"], damp_macro.outputs["Fac"], loc=(-60, -280))
    links.new(_mix_float(nodes, links, r_fac, 0.64, 0.92, loc=(160, -40)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.35

    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -200)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.012
    links.new(_mix_float(nodes, links, 0.55, sand_noise.outputs["Fac"], vor_agg.outputs["Distance"], loc=(-40, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_street_lamp_warm_material(name="Mat_Lakhta_Street_Lamp_Warm") -> bpy.types.Material:
    """3000K architectural bollard & streetlamp frosted luminaire emission."""
    return create_simple_principled(
        name=name,
        color=(1.0, 0.86, 0.66, 1.0),
        metallic=0.0,
        roughness=0.22,
        transmission=0.25,
        ior=1.49,
        emission_color=(1.0, 0.76, 0.44, 1.0),
        emission_strength=12.0,
    )


def create_brushed_stainless_material(name="Mat_Lakhta_Brushed_Stainless") -> bpy.types.Material:
    """Anisotropic brushed AISI 316L architectural stainless steel for handrails & column cladding."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 0)

    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-560, 0)
    mapping.inputs["Scale"].default_value = (1.0, 36.0, 36.0)
    links.new(tc.outputs["Object"], mapping.inputs["Vector"])

    brush = nodes.new("ShaderNodeTexNoise")
    brush.location = (-340, 0)
    brush.inputs["Scale"].default_value = 55.0
    brush.inputs["Detail"].default_value = 8.0
    brush.inputs["Roughness"].default_value = 0.68
    links.new(mapping.outputs["Vector"], brush.inputs["Vector"])

    col = _mix_rgba(nodes, links, brush.outputs["Fac"], (0.71, 0.74, 0.77, 1.0), (0.81, 0.83, 0.86, 1.0), loc=(-40, 120))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.96

    rough = _mix_float(nodes, links, brush.outputs["Fac"], 0.16, 0.28, loc=(-40, -20))
    links.new(rough, bsdf.inputs["Roughness"])

    aniso = get_principled_socket(bsdf, "Anisotropic")
    if aniso:
        aniso.default_value = 0.76
    aniso_rot = get_principled_socket(bsdf, "Anisotropic Rotation")
    if aniso_rot:
        aniso_rot.default_value = 0.0

    bump = nodes.new("ShaderNodeBump")
    bump.location = (160, -140)
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.005
    links.new(brush.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_visitor_moss_emerald_material(name="Mat_Visitor_Moss_Emerald") -> bpy.types.Material:
    """Rich multi-tone emerald moss mound with velvety bump relief inside teardrop planters."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (320, 0)
    bsdf.inputs["Roughness"].default_value = 0.90
    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-600, 0)
    noise = nodes.new("ShaderNodeTexNoise"); noise.location = (-360, 120)
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.72
    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB"); ramp.location = (-100, 120)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.018, 0.085, 0.016, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.11, 0.27, 0.042, 1.0)
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump"); bump.location = (80, -100)
    bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.04
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_visitor_living_wall_material(name="Mat_Visitor_Living_Wall_Foliage") -> bpy.types.Material:
    """Sprint 34 1-to-1 upgrade (ref_li_02): lush swirling botanical phytowall w/ backlit leaf translucency."""
    return create_lakhta_int_phytowall_leaf_material(name=name)


def create_hall_acoustic_panel_material(name="Mat_Lakhta_Hall_Acoustic_Panel") -> bpy.types.Material:
    """Fluted dark smoked-walnut & graphite acoustic relief wall cladding for the Transformer Hall."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (420, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-820, 0)
    wave_rib = nodes.new("ShaderNodeTexWave"); wave_rib.location = (-560, 140)
    wave_rib.wave_type = "BANDS"; wave_rib.bands_direction = "X"
    wave_rib.inputs["Scale"].default_value = 11.5
    wave_rib.inputs["Distortion"].default_value = 0.0
    links.new(tc.outputs["Object"], wave_rib.inputs["Vector"])

    map_grain = nodes.new("ShaderNodeMapping"); map_grain.location = (-580, -120)
    map_grain.inputs["Scale"].default_value = (1.5, 1.5, 18.0)
    links.new(tc.outputs["Object"], map_grain.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise"); grain.location = (-340, -120)
    grain.inputs["Scale"].default_value = 18.0; grain.inputs["Detail"].default_value = 8.0
    links.new(map_grain.outputs["Vector"], grain.inputs["Vector"])

    panel_col = _mix_rgba(nodes, links, grain.outputs["Fac"], (0.045, 0.042, 0.045, 1.0), (0.125, 0.082, 0.056, 1.0), loc=(-60, 140))
    rib_col = _mix_rgba(nodes, links, wave_rib.outputs["Fac"], (0.025, 0.025, 0.028, 1.0), panel_col, loc=(160, 140))
    links.new(rib_col, bsdf.inputs["Base Color"])

    rough = _mix_float(nodes, links, wave_rib.outputs["Fac"], 0.68, 0.46, loc=(160, -20))
    links.new(rough, bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump"); bump.location = (160, -180)
    bump.inputs["Strength"].default_value = 0.28; bump.inputs["Distance"].default_value = 0.025
    links.new(wave_rib.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_hall_velvet_seat_material(name="Mat_Lakhta_Hall_Velvet_Seat") -> bpy.types.Material:
    """Deep burgundy auditorium velvet upholstery with soft Fresnel sheen for Transformer Hall seating."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (400, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-680, -80)
    lw = nodes.new("ShaderNodeLayerWeight"); lw.location = (-440, 120)
    lw.inputs["Blend"].default_value = 0.42

    weave = nodes.new("ShaderNodeTexNoise"); weave.location = (-440, -100)
    weave.inputs["Scale"].default_value = 160.0; weave.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], weave.inputs["Vector"])

    velvet_col = _mix_rgba(nodes, links, lw.outputs["Facing"], (0.46, 0.085, 0.115, 1.0), (0.24, 0.022, 0.036, 1.0), loc=(-80, 120))
    links.new(velvet_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.86

    sw = get_principled_socket(bsdf, "Sheen Weight")
    if sw:
        sw.default_value = 0.85
    sr = get_principled_socket(bsdf, "Sheen Roughness")
    if sr:
        sr.default_value = 0.45
    st = get_principled_socket(bsdf, "Sheen Tint")
    if st:
        st.default_value = (0.85, 0.42, 0.46, 1.0)

    bump = nodes.new("ShaderNodeBump"); bump.location = (140, -100)
    bump.inputs["Strength"].default_value = 0.08; bump.inputs["Distance"].default_value = 0.005
    links.new(weave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_hall_stage_podium_material(name="Mat_Lakhta_Hall_Stage_Podium") -> bpy.types.Material:
    """Matte dark smoked-oak stage & Spiralift platform deck for the Transformer Hall."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (700, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (360, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-640, 0)
    planks = nodes.new("ShaderNodeTexBrick"); planks.location = (-360, 100)
    planks.offset = 0.5
    planks.inputs["Color1"].default_value = (0.042, 0.042, 0.046, 1.0)
    planks.inputs["Color2"].default_value = (0.058, 0.056, 0.060, 1.0)
    planks.inputs["Mortar"].default_value = (0.018, 0.018, 0.020, 1.0)
    planks.inputs["Scale"].default_value = 1.0
    planks.inputs["Brick Width"].default_value = 1.80
    planks.inputs["Row Height"].default_value = 0.18
    planks.inputs["Mortar Size"].default_value = 0.005
    links.new(tc.outputs["Object"], planks.inputs["Vector"])

    links.new(planks.outputs["Color"], bsdf.inputs["Base Color"])
    rough = _mix_float(nodes, links, planks.outputs["Fac"], 0.68, 0.50, loc=(80, -40))
    links.new(rough, bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.34

    bump = nodes.new("ShaderNodeBump"); bump.location = (80, -180)
    bump.inputs["Strength"].default_value = 0.10; bump.inputs["Distance"].default_value = 0.008
    links.new(planks.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_hall_rigging_steel_material(name="Mat_Lakhta_Hall_Rigging_Steel") -> bpy.types.Material:
    """Technical matte-black & dark gunmetal steel for flytower trusses, catwalks & Spiralift jacks."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (340, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-600, 0)
    noise = nodes.new("ShaderNodeTexNoise"); noise.location = (-360, 0)
    noise.inputs["Scale"].default_value = 24.0; noise.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], noise.inputs["Vector"])

    col = _mix_rgba(nodes, links, noise.outputs["Fac"], (0.075, 0.080, 0.088, 1.0), (0.125, 0.130, 0.140, 1.0), loc=(-60, 100))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.84
    rough = _mix_float(nodes, links, noise.outputs["Fac"], 0.36, 0.50, loc=(-60, -40))
    links.new(rough, bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump"); bump.location = (120, -140)
    bump.inputs["Strength"].default_value = 0.08; bump.inputs["Distance"].default_value = 0.01
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_planetarium_dome_screen_material(name="Mat_Lakhta_Planetarium_Dome_Screen") -> bpy.types.Material:
    """Sprint 34 1-to-1 upgrade (ref_li_15): cosmic indigo starfield & Milky Way planetarium projection dome."""
    return create_lakhta_int_planetarium_cosmos_material(name=name)


def create_fireproof_steel_material(name="Mat_Lakhta_Fireproof_Steel") -> bpy.types.Material:
    """Sprayed mineral intumescent fireproofing coating on outrigger trusses & Maltese cross cores."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (700, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (360, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-680, 0)
    spray = nodes.new("ShaderNodeTexNoise"); spray.location = (-440, 80)
    spray.inputs["Scale"].default_value = 42.0; spray.inputs["Detail"].default_value = 10.0; spray.inputs["Roughness"].default_value = 0.82
    links.new(tc.outputs["Object"], spray.inputs["Vector"])

    mottle = nodes.new("ShaderNodeTexNoise"); mottle.location = (-440, -140)
    mottle.inputs["Scale"].default_value = 3.5; mottle.inputs["Detail"].default_value = 4.0
    links.new(tc.outputs["Object"], mottle.inputs["Vector"])

    col = _mix_rgba(nodes, links, mottle.outputs["Fac"], (0.31, 0.32, 0.34, 1.0), (0.45, 0.46, 0.48, 1.0), loc=(-80, 80))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.06
    bsdf.inputs["Roughness"].default_value = 0.88

    bump = nodes.new("ShaderNodeBump"); bump.location = (100, -120)
    bump.inputs["Strength"].default_value = 0.36; bump.inputs["Distance"].default_value = 0.025
    links.new(spray.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_tunnel_concrete_material(name="Mat_Lakhta_Tunnel_Concrete") -> bpy.types.Material:
    """Smooth power-troweled logistics tunnel floor slab & utility gallery concrete."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (400, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-720, 0)
    joints = nodes.new("ShaderNodeTexBrick"); joints.location = (-460, 140)
    joints.offset = 0.0
    joints.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    joints.inputs["Color2"].default_value = (0.94, 0.94, 0.94, 1.0)
    joints.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    joints.inputs["Scale"].default_value = 1.0
    joints.inputs["Brick Width"].default_value = 4.0
    joints.inputs["Row Height"].default_value = 4.0
    joints.inputs["Mortar Size"].default_value = 0.015
    links.new(tc.outputs["Object"], joints.inputs["Vector"])

    trowel = nodes.new("ShaderNodeTexNoise"); trowel.location = (-460, -120)
    trowel.inputs["Scale"].default_value = 3.2; trowel.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], trowel.inputs["Vector"])

    slab_col = _mix_rgba(nodes, links, trowel.outputs["Fac"], (0.34, 0.35, 0.36, 1.0), (0.43, 0.44, 0.45, 1.0), loc=(-120, 40))
    final_col = _mix_rgba(nodes, links, joints.outputs["Fac"], (0.18, 0.19, 0.20, 1.0), slab_col, loc=(120, 100))
    links.new(final_col, bsdf.inputs["Base Color"])

    rough = _mix_float(nodes, links, trowel.outputs["Fac"], 0.34, 0.52, loc=(120, -40))
    links.new(rough, bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump"); bump.location = (140, -180)
    bump.inputs["Strength"].default_value = 0.08; bump.inputs["Distance"].default_value = 0.012
    links.new(joints.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_watermist_pipe_red_material(name="Mat_Lakhta_Watermist_Pipe_Red") -> bpy.types.Material:
    """Signal-red powder-coated high-pressure fire watermist pump skids & piping."""
    mat = create_simple_principled(
        name=name,
        color=(0.76, 0.04, 0.03, 1.0),
        metallic=0.25,
        roughness=0.24,
    )
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            cw = get_principled_socket(n, "Coat Weight")
            if cw:
                cw.default_value = 0.40
            cr = get_principled_socket(n, "Coat Roughness")
            if cr:
                cr.default_value = 0.10
    return mat


def create_schindler_port_panel_material(name="Mat_Lakhta_Schindler_PORT") -> bpy.types.Material:
    """Schindler PORT elevator destination-dispatch glass terminal with cyan-blue UI glow."""
    return create_simple_principled(
        name=name,
        color=(0.02, 0.04, 0.08, 1.0),
        metallic=0.15,
        roughness=0.08,
        emission_color=(0.06, 0.54, 1.0, 1.0),
        emission_strength=3.2,
    )


def create_structural_glass_fin_material(name="Mat_Lakhta_Structural_Glass_Fin") -> bpy.types.Material:
    """Multi-laminated structural glass fin columns with characteristic emerald-green laminated edge tint."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (420, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-720, 0)
    lw = nodes.new("ShaderNodeLayerWeight"); lw.location = (-440, 120)
    lw.inputs["Blend"].default_value = 0.28

    # Subtle vertical lamination interlayer stripe cue along structural fin depth
    wave_lam = nodes.new("ShaderNodeTexWave"); wave_lam.location = (-440, -120)
    wave_lam.wave_type = "BANDS"; wave_lam.bands_direction = "X"
    wave_lam.inputs["Scale"].default_value = 18.0
    links.new(tc.outputs["Object"], wave_lam.inputs["Vector"])

    fin_col = _mix_rgba(nodes, links, lw.outputs["Fresnel"], (0.76, 0.90, 0.88, 1.0), (0.12, 0.36, 0.30, 1.0), loc=(-80, 120))
    links.new(fin_col, bsdf.inputs["Base Color"])

    rough = _mix_float(nodes, links, wave_lam.outputs["Fac"], 0.015, 0.04, loc=(-80, -40))
    links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.88
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.01

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_catwalk_grating_steel_material(name="Mat_Lakhta_Catwalk_Grating_Steel") -> bpy.types.Material:
    """Galvanized industrial bar-grate steel decking for L83-L88, spire catwalks & flytower galleries."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (400, 0)

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-720, 0)
    grate = nodes.new("ShaderNodeTexBrick"); grate.location = (-440, 80)
    grate.offset = 0.5
    grate.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1.0)
    grate.inputs["Color2"].default_value = (0.0, 0.0, 0.0, 1.0)
    grate.inputs["Mortar"].default_value = (1.0, 1.0, 1.0, 1.0)
    grate.inputs["Scale"].default_value = 1.0
    grate.inputs["Brick Width"].default_value = 0.12
    grate.inputs["Row Height"].default_value = 0.036
    grate.inputs["Mortar Size"].default_value = 0.014
    grate.inputs["Mortar Smooth"].default_value = 0.05
    links.new(tc.outputs["Object"], grate.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise"); grain.location = (-440, -160)
    grain.inputs["Scale"].default_value = 45.0; grain.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], grain.inputs["Vector"])

    steel_col = _mix_rgba(nodes, links, grain.outputs["Fac"], (0.38, 0.40, 0.43, 1.0), (0.56, 0.58, 0.62, 1.0), loc=(-120, 120))
    links.new(steel_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.88

    rough = _mix_float(nodes, links, grain.outputs["Fac"], 0.26, 0.42, loc=(-120, -20))
    links.new(rough, bsdf.inputs["Roughness"])

    # Fac = 1.0 on steel bars (solid), 0.0 in open grate cells (perforated)
    alpha_val = _mix_float(nodes, links, grate.outputs["Fac"], 0.14, 1.0, loc=(120, -40))
    alpha_sock = get_principled_socket(bsdf, "Alpha")
    if alpha_sock:
        links.new(alpha_val, alpha_sock)

    bump = nodes.new("ShaderNodeBump"); bump.location = (120, -180)
    bump.inputs["Strength"].default_value = 0.22; bump.inputs["Distance"].default_value = 0.015
    links.new(grate.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_exit_sign_green_material(name="Mat_Lakhta_Exit_Sign_Green") -> bpy.types.Material:
    """ISO 7010 evacuation green luminous exit/airlock sign diffuser."""
    return create_simple_principled(
        name=name,
        color=(0.04, 0.72, 0.24, 1.0),
        metallic=0.0,
        roughness=0.22,
        emission_color=(0.06, 0.94, 0.32, 1.0),
        emission_strength=10.0,
    )


def create_promenade_granite_material(name="Mat_Promenade_Granite_Light") -> bpy.types.Material:
    """Pale Baltic granite 1.8x1.2m ashlar plaza slabs w/ crisp salt-and-pepper mineral speckle & joint relief."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (540, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    brick = nodes.new("ShaderNodeTexBrick")
    brick.location = (-700, 200)
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 1.8
    brick.inputs["Row Height"].default_value = 1.2
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Mortar Smooth"].default_value = 0.14
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Color1"].default_value = (0.44, 0.43, 0.42, 1.0)
    brick.inputs["Color2"].default_value = (0.62, 0.60, 0.58, 1.0)
    brick.inputs["Mortar"].default_value = (0.20, 0.20, 0.21, 1.0)
    links.new(geom.outputs["Position"], brick.inputs["Vector"])

    # Fine salt-and-pepper Baltic granite mineral speckle (dark biotite + grey quartz + pale feldspar)
    vor_sp = nodes.new("ShaderNodeTexVoronoi")
    vor_sp.location = (-700, -80)
    vor_sp.feature = "F1"
    vor_sp.inputs["Scale"].default_value = 135.0
    vor_sp.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor_sp.inputs["Vector"])

    sep_sp = nodes.new("ShaderNodeSeparateColor")
    sep_sp.location = (-480, -80)
    links.new(vor_sp.outputs["Color"], sep_sp.inputs["Color"])

    ramp_sp = nodes.new("ShaderNodeValToRGB")
    ramp_sp.location = (-280, -80)
    ramp_sp.color_ramp.elements[0].position = 0.14
    ramp_sp.color_ramp.elements[0].color = (0.30, 0.30, 0.31, 1.0)
    ramp_sp.color_ramp.elements[1].position = 0.86
    ramp_sp.color_ramp.elements[1].color = (0.64, 0.62, 0.60, 1.0)
    e_m = ramp_sp.color_ramp.elements.new(0.50)
    e_m.color = (0.50, 0.49, 0.48, 1.0)
    links.new(sep_sp.outputs["Red"], ramp_sp.inputs["Fac"])

    weather = nodes.new("ShaderNodeTexNoise")
    weather.location = (-700, -300)
    weather.inputs["Scale"].default_value = 0.085
    weather.inputs["Detail"].default_value = 7.0
    weather.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], weather.inputs["Vector"])

    weather_r = nodes.new("ShaderNodeValToRGB")
    weather_r.location = (-480, -440)
    weather_r.color_ramp.elements[0].position = 0.34
    weather_r.color_ramp.elements[1].position = 0.66
    links.new(weather.outputs["Fac"], weather_r.inputs["Fac"])

    fine_n = nodes.new("ShaderNodeTexNoise")
    fine_n.location = (-480, -300)
    fine_n.inputs["Scale"].default_value = 44.0
    fine_n.inputs["Detail"].default_value = 10.0
    fine_n.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], fine_n.inputs["Vector"])

    stone_mix = _mix_rgba(nodes, links, 0.34, brick.outputs["Color"], ramp_sp.outputs["Color"], loc=(-40, 120))
    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, brick.outputs["Fac"], loc=(-380, 220))
    col_raw = _mix_rgba(nodes, links, slab_mask, (0.20, 0.20, 0.21, 1.0), stone_mix, loc=(140, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 320)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 160)
    ao_mult.inputs[0].default_value = 0.72
    links.new(col_raw, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.68, 0.68, 0.69, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(280, 320)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Damp Baltic macro roughness variation (+/-0.14: 0.34..0.78 on honed/flamed slabs, 0.88 in joints)
    r_fac = _mix_float(nodes, links, 0.62, fine_n.outputs["Fac"], weather_r.outputs["Color"], loc=(-120, -220))
    rough_stone = _mix_float(nodes, links, r_fac, 0.34, 0.78, loc=(120, -80))
    links.new(_mix_float(nodes, links, slab_mask, 0.88, rough_stone, loc=(320, -60)), bsdf.inputs["Roughness"])

    coat = get_principled_socket(bsdf, "Coat Weight")
    if coat:
        links.new(_mix_float(nodes, links, weather_r.outputs["Color"], 0.16, 0.02, loc=(320, -140)), coat)

    bump_h = _mix_float(nodes, links, 0.28, slab_mask, fine_n.outputs["Fac"], loc=(120, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -220)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.015
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_rich_park_turf_material(
    name: str,
    macro_scale: float = 0.045,
    mid_scale: float = 0.35,
    blade_scale: float = 65.0,
    mow_scale: float = 0.14,
) -> bpy.types.Material:
    """
    Manicured northern Baltic park & stadium turf (Kirov Hill, Victory Park, Lakhta lawns,
    Vysotnaya median): subtle 10m directional mowing bands, multi-scale grass/clover/moss/soil
    variation, Roughness 0.80..0.94, and crisp 2-layer chained Bump (3.5m relief + 0.3m turf grain).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (600, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1140, 0)

    # Subtle 10m directional mowing stripe modulation (soft cosine wave)
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-900, 440)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    mow_phase = _math_op(nodes, links, "MULTIPLY", sep_p.outputs["X"], 2.0 * math.pi / 10.0, loc=(-720, 440))
    mow_cos = _math_op(nodes, links, "COSINE", mow_phase, loc=(-540, 440))
    mow_01 = _math_op(nodes, links, "ADD", _math_op(nodes, links, "MULTIPLY", mow_cos, 0.5, loc=(-360, 440)), 0.5, loc=(-180, 440))

    # 3.5m lawn patch relief (Scale ~0.28)
    n_macro = nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-860, 240)
    n_macro.inputs["Scale"].default_value = 0.28
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.64
    links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    r_macro = nodes.new("ShaderNodeValToRGB")
    r_macro.location = (-620, 240)
    r_macro.color_ramp.elements[0].position = 0.36
    r_macro.color_ramp.elements[1].position = 0.64
    links.new(n_macro.outputs["Fac"], r_macro.inputs["Fac"])

    # 0.3m turf clump & clover grain (Scale ~3.2)
    n_mid = nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-860, 20)
    n_mid.inputs["Scale"].default_value = 3.2
    n_mid.inputs["Detail"].default_value = 10.0
    n_mid.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    r_mid = nodes.new("ShaderNodeValToRGB")
    r_mid.location = (-620, 20)
    r_mid.color_ramp.elements[0].position = 0.36
    r_mid.color_ramp.elements[1].position = 0.64
    links.new(n_mid.outputs["Fac"], r_mid.inputs["Fac"])

    n_blade = nodes.new("ShaderNodeTexNoise")
    n_blade.location = (-860, -180)
    n_blade.inputs["Scale"].default_value = 34.0
    n_blade.inputs["Detail"].default_value = 14.0
    n_blade.inputs["Roughness"].default_value = 0.90
    links.new(geom.outputs["Position"], n_blade.inputs["Vector"])

    r_blade = nodes.new("ShaderNodeValToRGB")
    r_blade.location = (-620, -180)
    r_blade.color_ramp.elements[0].position = 0.36
    r_blade.color_ramp.elements[1].position = 0.64
    links.new(n_blade.outputs["Fac"], r_blade.inputs["Fac"])

    vor_tuft = nodes.new("ShaderNodeTexVoronoi")
    vor_tuft.location = (-860, -400)
    vor_tuft.inputs["Scale"].default_value = 20.0
    vor_tuft.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor_tuft.inputs["Vector"])

    sep_tuft = nodes.new("ShaderNodeSeparateColor")
    sep_tuft.location = (-620, -420)
    links.new(vor_tuft.outputs["Color"], sep_tuft.inputs["Color"])
    tuft_crown = _math_op(nodes, links, "SUBTRACT", 1.0, vor_tuft.outputs["Distance"], use_clamp=True, loc=(-620, -300))

    mix_a = _mix_float(nodes, links, 0.55, r_macro.outputs["Color"], r_mid.outputs["Color"], loc=(-360, 140))
    mix_blades = _mix_float(nodes, links, 0.55, r_blade.outputs["Color"], sep_tuft.outputs["Red"], loc=(-360, -220))
    mix_all = _mix_float(nodes, links, 0.50, mix_a, mix_blades, loc=(-160, 40))

    # Muted natural northern Baltic turf palette (shaded moss -> manicured olive-green -> sun-warmed clover/rye)
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (60, 180)
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = (0.024, 0.048, 0.014, 1.0)
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.128, 0.168, 0.044, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.48)
    e_mid.color = (0.060, 0.102, 0.026, 1.0)
    links.new(mix_all, ramp.inputs["Fac"])

    # Soft organic straw/soil wisps & subtle 10m mowing-stripe tonal contrast (±8%)
    crevice_dark = _mix_rgba(nodes, links, tuft_crown, (0.022, 0.036, 0.011, 1.0), ramp.outputs["Color"], loc=(220, 180))
    straw_blend_in = _mix_float(nodes, links, 0.65, r_mid.outputs["Color"], r_blade.outputs["Color"], loc=(-160, -100))
    straw_ramp = nodes.new("ShaderNodeValToRGB")
    straw_ramp.location = (40, -80)
    straw_ramp.color_ramp.elements[0].position = 0.66
    straw_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    straw_ramp.color_ramp.elements[1].position = 0.92
    straw_ramp.color_ramp.elements[1].color = (0.50, 0.50, 0.50, 1.0)
    links.new(straw_blend_in, straw_ramp.inputs["Fac"])
    turf_col = _mix_rgba(nodes, links, straw_ramp.outputs["Color"], crevice_dark, (0.155, 0.128, 0.056, 1.0), loc=(320, 160))

    mow_tint = _mix_rgba(nodes, links, mow_01, (0.91, 0.93, 0.91, 1.0), (1.09, 1.08, 1.05, 1.0), loc=(180, 380))
    mow_mult = nodes.new("ShaderNodeMix")
    mow_mult.data_type = "RGBA"
    mow_mult.blend_type = "MULTIPLY"
    mow_mult.location = (440, 200)
    mow_mult.inputs[0].default_value = 0.85
    links.new(turf_col, mow_mult.inputs[6])
    links.new(mow_tint, mow_mult.inputs[7])
    links.new(mow_mult.outputs[2], bsdf.inputs["Base Color"])

    r_turf = _mix_float(nodes, links, _mix_float(nodes, links, 0.25, r_blade.outputs["Color"], mow_01, loc=(200, -40)), 0.80, 0.94, loc=(380, -40))
    links.new(r_turf, bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.18

    # Crisp 2-layer chained Bump: Layer 1 (3.5m lawn patch relief) -> Layer 2 (0.3m turf grain + blades)
    bump_macro = nodes.new("ShaderNodeBump")
    bump_macro.location = (180, -260)
    bump_macro.inputs["Strength"].default_value = 0.48
    bump_macro.inputs["Distance"].default_value = 0.055
    links.new(_mix_float(nodes, links, 0.45, r_macro.outputs["Color"], r_mid.outputs["Color"], loc=(-20, -280)), bump_macro.inputs["Height"])

    bump_micro_h = _mix_float(nodes, links, 0.45, _mix_float(nodes, links, 0.50, r_mid.outputs["Color"], tuft_crown, loc=(-160, -380)), r_blade.outputs["Color"], loc=(60, -380))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (380, -260)
    bump.inputs["Strength"].default_value = 0.72
    bump.inputs["Distance"].default_value = 0.028
    links.new(bump_micro_h, bump.inputs["Height"])
    links.new(bump_macro.outputs["Normal"], bump.inputs["Normal"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_promenade_lawn_material(name="Mat_Promenade_Lawn") -> bpy.types.Material:
    """Multi-tone Baltic landscaped turf with dense blade micro-detail, straw flecks & crisp bump."""
    return _build_rich_park_turf_material(
        name=name,
        macro_scale=0.05,
        mid_scale=0.38,
        blade_scale=65.0,
        mow_scale=0.16,
    )


def create_mfb_perforated_roof_material(name="Mat_Lakhta_MFB_Perforated_Roof") -> bpy.types.Material:
    """Silver-titanium diamond perforated aluminum roof deck with 4.5m panel cassette frames."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (360, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-980, 0)

    # 45-degree rotated metric grid for diamond perforation texture
    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (-740, 140)
    rot_map.inputs["Rotation"].default_value = (0.0, 0.0, 0.785398)
    links.new(tc.outputs["Object"], rot_map.inputs["Vector"])

    diamond = nodes.new("ShaderNodeTexVoronoi")
    diamond.location = (-500, 160)
    diamond.feature = 'F1'
    diamond.distance = 'MANHATTAN'
    diamond.inputs["Scale"].default_value = 8.5
    diamond.inputs["Randomness"].default_value = 0.0
    links.new(rot_map.outputs["Vector"], diamond.inputs["Vector"])

    # Dark acoustic backing seen inside perforation apertures vs metallic bridge ribs
    perf_ramp = nodes.new("ShaderNodeValToRGB")
    perf_ramp.location = (-260, 160)
    perf_ramp.color_ramp.elements[0].position = 0.26
    perf_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    perf_ramp.color_ramp.elements[1].position = 0.34
    perf_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(diamond.outputs["Distance"], perf_ramp.inputs["Fac"])

    # 4.5m x 4.5m standing panel borders matching aerial MFB roof geometry
    panel_grid = nodes.new("ShaderNodeTexBrick")
    panel_grid.location = (-500, -120)
    panel_grid.offset = 0.0
    panel_grid.inputs["Scale"].default_value = 1.0
    panel_grid.inputs["Brick Width"].default_value = 4.5
    panel_grid.inputs["Row Height"].default_value = 4.5
    panel_grid.inputs["Mortar Size"].default_value = 0.06
    panel_grid.inputs["Mortar Smooth"].default_value = 0.1
    panel_grid.inputs["Bias"].default_value = 0.0
    panel_grid.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    panel_grid.inputs["Color2"].default_value = (0.95, 0.95, 0.95, 1.0)
    panel_grid.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(tc.outputs["Object"], panel_grid.inputs["Vector"])

    # TexBrick Fac is 1.0 on standing border frames and 0.0 inside panel; invert to 1.0 inside panel
    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, panel_grid.outputs["Fac"], loc=(-260, -120))
    metal_surface = _mix_float(
        nodes, links, panel_mask, 1.0, perf_ramp.outputs["Color"], loc=(-20, 40)
    )
    base_col = _mix_rgba(
        nodes,
        links,
        metal_surface,
        (0.08, 0.09, 0.11, 1.0),
        (0.58, 0.61, 0.64, 1.0),
        loc=(160, 120),
    )
    links.new(base_col, bsdf.inputs["Base Color"])

    metallic_val = _mix_float(nodes, links, metal_surface, 0.18, 0.76, loc=(160, 0))
    links.new(metallic_val, bsdf.inputs["Metallic"])

    rough_val = _mix_float(nodes, links, metal_surface, 0.68, 0.28, loc=(160, -100))
    links.new(rough_val, bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -230)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.025
    links.new(metal_surface, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_fluted_corner_alu_material(name="Mat_Lakhta_Fluted_Corner_Alu") -> bpy.types.Material:
    """High-frequency vertical fluted silver/shadow-slot aluminum for tower corner pockets."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    cross_n = nodes.new("ShaderNodeVectorMath")
    cross_n.location = (-740, 100)
    cross_n.operation = 'CROSS_PRODUCT'
    links.new(geom.outputs["Normal"], cross_n.inputs[0])
    cross_n.inputs[1].default_value = (0.0, 0.0, 1.0)

    tangent = nodes.new("ShaderNodeVectorMath")
    tangent.location = (-560, 100)
    tangent.operation = 'NORMALIZE'
    links.new(cross_n.outputs["Vector"], tangent.inputs[0])

    dot_u = nodes.new("ShaderNodeVectorMath")
    dot_u.location = (-380, 100)
    dot_u.operation = 'DOT_PRODUCT'
    links.new(geom.outputs["Position"], dot_u.inputs[0])
    links.new(tangent.outputs["Vector"], dot_u.inputs[1])

    comb = nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-200, 100)
    links.new(dot_u.outputs["Value"], comb.inputs["X"])

    flute = nodes.new("ShaderNodeTexWave")
    flute.location = (-20, 100)
    flute.wave_type = 'BANDS'
    flute.bands_direction = 'X'
    flute.wave_profile = 'SAW'
    flute.inputs["Scale"].default_value = 3.2
    flute.inputs["Distortion"].default_value = 0.0
    links.new(comb.outputs["Vector"], flute.inputs["Vector"])

    col = _mix_rgba(
        nodes,
        links,
        flute.outputs["Fac"],
        (0.14, 0.16, 0.18, 1.0),
        (0.62, 0.65, 0.68, 1.0),
        loc=(150, 120),
    )
    links.new(col, bsdf.inputs["Base Color"])

    metallic = _mix_float(nodes, links, flute.outputs["Fac"], 0.62, 0.86, loc=(150, 0))
    links.new(metallic, bsdf.inputs["Metallic"])

    roughness = _mix_float(nodes, links, flute.outputs["Fac"], 0.52, 0.22, loc=(150, -90))
    links.new(roughness, bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (160, -210)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.03
    links.new(flute.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_plaza_prism_skylight_material(name="Mat_Lakhta_Plaza_Prism_Skylight") -> bpy.types.Material:
    """
    Tinted icy-blue Central Plaza triangular skylight glazing by day;
    soft 3000K amber atrium glow at night via unlinked Emission Strength.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-360, 120)
    lw.inputs["Blend"].default_value = 0.42

    glass_col = _mix_rgba(
        nodes,
        links,
        lw.outputs["Fresnel"],
        (0.18, 0.40, 0.58, 1.0),
        (0.34, 0.56, 0.72, 1.0),
        loc=(-60, 120),
    )
    links.new(glass_col, bsdf.inputs["Base Color"])

    metallic = get_principled_socket(bsdf, "Metallic")
    if metallic:
        metallic.default_value = 0.14
    roughness = get_principled_socket(bsdf, "Roughness")
    if roughness:
        roughness.default_value = 0.035
    ior = get_principled_socket(bsdf, "IOR")
    if ior:
        ior.default_value = 1.52
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.90
    coat_w = get_principled_socket(bsdf, "Coat Weight")
    if coat_w:
        coat_w.default_value = 1.0
    coat_r = get_principled_socket(bsdf, "Coat Roughness")
    if coat_r:
        coat_r.default_value = 0.015
    trans = get_principled_socket(bsdf, "Transmission Weight")
    if trans:
        trans.default_value = 0.42

    # Soft center-weighted 3000K underground atrium glow for evening renders
    ec_ramp = nodes.new("ShaderNodeValToRGB")
    ec_ramp.location = (-60, -140)
    ec_ramp.color_ramp.elements[0].position = 0.15
    ec_ramp.color_ramp.elements[0].color = (1.0, 0.74, 0.38, 1.0)
    ec_ramp.color_ramp.elements[1].position = 0.85
    ec_ramp.color_ramp.elements[1].color = (0.72, 0.50, 0.24, 1.0)
    links.new(lw.outputs["Fresnel"], ec_ramp.inputs["Fac"])

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(ec_ramp.outputs["Color"], ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        # Must remain unlinked so lakhta_animation.py can keyframe evening atrium skylight glow
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_east_pavilion_stone_material(name="Mat_Lakhta_East_Pavilion_Stone") -> bpy.types.Material:
    """Vertically fluted pale-grey architectural stone cladding for the East Pavilion facades."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    cross_n = nodes.new("ShaderNodeVectorMath")
    cross_n.location = (-740, 120)
    cross_n.operation = 'CROSS_PRODUCT'
    links.new(geom.outputs["Normal"], cross_n.inputs[0])
    cross_n.inputs[1].default_value = (0.0, 0.0, 1.0)

    tangent = nodes.new("ShaderNodeVectorMath")
    tangent.location = (-560, 120)
    tangent.operation = 'NORMALIZE'
    links.new(cross_n.outputs["Vector"], tangent.inputs[0])

    dot_u = nodes.new("ShaderNodeVectorMath")
    dot_u.location = (-380, 120)
    dot_u.operation = 'DOT_PRODUCT'
    links.new(geom.outputs["Position"], dot_u.inputs[0])
    links.new(tangent.outputs["Vector"], dot_u.inputs[1])

    comb = nodes.new("ShaderNodeCombineXYZ")
    comb.location = (-200, 120)
    links.new(dot_u.outputs["Value"], comb.inputs["X"])

    flute = nodes.new("ShaderNodeTexWave")
    flute.location = (-20, 120)
    flute.wave_type = 'BANDS'
    flute.bands_direction = 'X'
    flute.inputs["Scale"].default_value = 2.6
    flute.inputs["Distortion"].default_value = 0.0
    links.new(comb.outputs["Vector"], flute.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-380, -120)
    grain.inputs["Scale"].default_value = 28.0
    grain.inputs["Detail"].default_value = 6.0
    grain.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    stone_tone = _mix_rgba(
        nodes,
        links,
        grain.outputs["Fac"],
        (0.45, 0.45, 0.44, 1.0),
        (0.55, 0.54, 0.53, 1.0),
        loc=(10, -40),
    )
    col = _mix_rgba(
        nodes,
        links,
        flute.outputs["Fac"],
        (0.32, 0.32, 0.32, 1.0),
        stone_tone,
        loc=(160, 100),
    )
    links.new(col, bsdf.inputs["Base Color"])

    rough = _mix_float(nodes, links, grain.outputs["Fac"], 0.58, 0.72, loc=(160, -40))
    links.new(rough, bsdf.inputs["Roughness"])

    height = _mix_float(nodes, links, 0.25, flute.outputs["Fac"], grain.outputs["Fac"], loc=(10, -190))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (170, -190)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.025
    links.new(height, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _create_primorsky_residential_material(
    name: str,
    col_a: tuple,
    col_b: tuple,
    roof_col: tuple,
    use_brick: bool = False,
) -> bpy.types.Material:
    """
    Photorealistic Primorsky District (Savushkina / Turistskaya / Begovaya) residential tower facade:
    - Muted contemporary clinker brick or ventilated porcelain cladding with OIDN-resilient
      masonry/concrete micro-grain and Ambient Occlusion cornice/recess weathering.
    - Physically-based mirror-reflective glazing (IOR=1.52, Coat=1.0, Roughness=0.03..0.06,
      Specular=0.85) over deep dark interiors with subtle roller-blind/curtain variation,
      anodized aluminum frames, and coherent 3-bay apartment night glow.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1220, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (860, 0)
    bsdf.inputs["IOR"].default_value = 1.52

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1350, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-1120, 140)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    sep_norm = nodes.new("ShaderNodeSeparateXYZ")
    sep_norm.location = (-1120, -140)
    links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])

    abs_nz = _math_op(nodes, links, "ABSOLUTE", sep_norm.outputs["Z"], loc=(-920, -140))
    is_wall = _math_op(nodes, links, "LESS_THAN", abs_nz, 0.55, loc=(-760, -140))

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-920, -320)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-740, -320)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-560, -320)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])
    u_wall = vm_dot.outputs["Value"]
    v_wall = sep_pos.outputs["Z"]

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-520, 80)
    links.new(u_wall, comb_uv.inputs["X"])
    links.new(v_wall, comb_uv.inputs["Y"])

    # Cladding panel or brick masonry coursing + OIDN-resilient tactile grain
    cladding = nodes.new("ShaderNodeTexBrick")
    cladding.location = (-320, 140)
    cladding.offset = 0.5 if use_brick else 0.0
    cladding.inputs["Scale"].default_value = 1.0
    cladding.inputs["Brick Width"].default_value = 0.42 if use_brick else 2.2
    cladding.inputs["Row Height"].default_value = 0.16 if use_brick else 1.5
    cladding.inputs["Mortar Size"].default_value = 0.015 if use_brick else 0.022
    cladding.inputs["Mortar Smooth"].default_value = 0.12
    cladding.inputs["Color1"].default_value = col_a
    cladding.inputs["Color2"].default_value = col_b
    cladding.inputs["Mortar"].default_value = (0.28, 0.26, 0.25, 1.0) if use_brick else (0.17, 0.18, 0.20, 1.0)
    links.new(comb_uv.outputs["Vector"], cladding.inputs["Vector"])

    weather = nodes.new("ShaderNodeTexNoise")
    weather.location = (-320, -60)
    weather.inputs["Scale"].default_value = 1.6 if use_brick else 0.85
    weather.inputs["Detail"].default_value = 10.0
    weather.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], weather.inputs["Vector"])

    r_weather = nodes.new("ShaderNodeValToRGB")
    r_weather.location = (-140, -60)
    r_weather.color_ramp.elements[0].position = 0.36
    r_weather.color_ramp.elements[1].position = 0.64
    links.new(weather.outputs["Fac"], r_weather.inputs["Fac"])

    wall_tone_raw = _mix_rgba(
        nodes, links, 0.38, cladding.outputs["Color"],
        _mix_rgba(nodes, links, r_weather.outputs["Color"], col_a, col_b, loc=(40, 40)),
        loc=(180, 160),
    )

    # Per-building XY block architectural tone variation so adjacent towers never look identical
    comb_blk = nodes.new("ShaderNodeCombineXYZ")
    comb_blk.location = (-360, 320)
    links.new(sep_pos.outputs["X"], comb_blk.inputs["X"])
    links.new(sep_pos.outputs["Y"], comb_blk.inputs["Y"])
    vor_blk = nodes.new("ShaderNodeTexVoronoi")
    vor_blk.location = (-180, 320)
    vor_blk.feature = "F1"
    vor_blk.inputs["Scale"].default_value = 0.014
    vor_blk.inputs["Randomness"].default_value = 0.85
    links.new(comb_blk.outputs["Vector"], vor_blk.inputs["Vector"])
    sep_blk = nodes.new("ShaderNodeSeparateColor")
    sep_blk.location = (-20, 320)
    links.new(vor_blk.outputs["Color"], sep_blk.inputs["Color"])
    blk_tint_ramp = nodes.new("ShaderNodeValToRGB")
    blk_tint_ramp.location = (120, 420)
    blk_tint_ramp.color_ramp.elements[0].position = 0.06
    blk_tint_ramp.color_ramp.elements[0].color = (1.16, 1.15, 1.12, 1.0)  # Bright sunlit Petersburg white concrete
    blk_tint_ramp.color_ramp.elements[1].position = 0.94
    blk_tint_ramp.color_ramp.elements[1].color = (1.08, 0.72, 0.56, 1.0)  # Warm Russian terracotta / salmon-brick
    e_bt1 = blk_tint_ramp.color_ramp.elements.new(0.34)
    e_bt1.color = (1.12, 1.04, 0.90, 1.0)                                 # Warm sunlit sandy-cream stucco
    e_bt2 = blk_tint_ramp.color_ramp.elements.new(0.66)
    e_bt2.color = (0.94, 0.94, 0.95, 1.0)                                 # Pale Nordic limestone grey
    links.new(sep_blk.outputs["Red"], blk_tint_ramp.inputs["Fac"])

    wall_tone_var = nodes.new("ShaderNodeMix")
    wall_tone_var.data_type = "RGBA"
    wall_tone_var.blend_type = "MULTIPLY"
    wall_tone_var.location = (240, 220)
    wall_tone_var.inputs[0].default_value = 0.90
    links.new(wall_tone_raw, wall_tone_var.inputs[6])
    links.new(blk_tint_ramp.outputs["Color"], wall_tone_var.inputs[7])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (180, 320)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.5
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 200)
    ao_mult.inputs[0].default_value = 0.82
    links.new(wall_tone_var.outputs[2], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.62, 0.61, 0.60, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(320, 320)), ao_mult.inputs[7])

    # Metric 2.2m x 3.0m window & glazed loggia openings above 2.4m ground podium
    # Sprint 36: break up repetitive checkerboard regularity w/ solid shear piers, loggias & varied blinds
    u_bay = _math_op(nodes, links, "DIVIDE", u_wall, 2.2, loc=(-380, -360))
    v_flr = _math_op(nodes, links, "DIVIDE", v_wall, 3.0, loc=(-380, -520))
    u_frac = _math_op(nodes, links, "FRACT", u_bay, loc=(-220, -360))
    v_frac = _math_op(nodes, links, "FRACT", v_flr, loc=(-220, -520))

    # Coherent apartment-unit clustering + per-bay & per-column architectural rhythm
    apt_u = _math_op(nodes, links, "FLOOR", _math_op(nodes, links, "DIVIDE", u_bay, 3.2, loc=(-400, -760)), loc=(-220, -760))
    v_cell = _math_op(nodes, links, "FLOOR", v_flr, loc=(-220, -880))
    bldg_z = _math_op(nodes, links, "FLOOR", _math_op(nodes, links, "DIVIDE", _math_op(nodes, links, "ADD", sep_pos.outputs["X"], sep_pos.outputs["Y"], loc=(-580, -1000)), 14.0, loc=(-400, -1000)), loc=(-220, -1000))

    comb_apt = nodes.new("ShaderNodeCombineXYZ")
    comb_apt.location = (-40, -880)
    links.new(apt_u, comb_apt.inputs["X"])
    links.new(v_cell, comb_apt.inputs["Y"])
    links.new(bldg_z, comb_apt.inputs["Z"])

    wn_apt = nodes.new("ShaderNodeTexWhiteNoise")
    wn_apt.noise_dimensions = "3D"
    wn_apt.location = (140, -880)
    links.new(comb_apt.outputs["Vector"], wn_apt.inputs["Vector"])

    u_cell = _math_op(nodes, links, "FLOOR", u_bay, loc=(-220, -1120))
    comb_win = nodes.new("ShaderNodeCombineXYZ")
    comb_win.location = (-40, -1120)
    links.new(u_cell, comb_win.inputs["X"])
    links.new(v_cell, comb_win.inputs["Y"])
    links.new(bldg_z, comb_win.inputs["Z"])

    wn_win = nodes.new("ShaderNodeTexWhiteNoise")
    wn_win.noise_dimensions = "3D"
    wn_win.location = (140, -1120)
    links.new(comb_win.outputs["Vector"], wn_win.inputs["Vector"])

    # Per-column structural pier / glazed loggia variation (kills uniform rigid checkerboard!)
    comb_col = nodes.new("ShaderNodeCombineXYZ")
    comb_col.location = (-40, -1340)
    links.new(u_cell, comb_col.inputs["X"])
    comb_col.inputs["Y"].default_value = 3.7
    links.new(bldg_z, comb_col.inputs["Z"])
    wn_col = nodes.new("ShaderNodeTexWhiteNoise")
    wn_col.noise_dimensions = "3D"
    wn_col.location = (140, -1340)
    links.new(comb_col.outputs["Vector"], wn_col.inputs["Vector"])

    # ~18% solid vertical shear-wall piers, ~32% taller glazed loggia bays, ~50% standard windows
    not_solid_pier = _math_op(nodes, links, "GREATER_THAN", wn_col.outputs["Value"], 0.18, loc=(320, -1420))
    is_loggia = _math_op(nodes, links, "GREATER_THAN", wn_col.outputs["Value"], 0.68, loc=(320, -1520))

    u_min_e = _mix_float(nodes, links, is_loggia, 0.18, 0.08, loc=(-120, -280))
    u_max_e = _mix_float(nodes, links, is_loggia, 0.82, 0.92, loc=(-120, -400))
    v_min_e = _mix_float(nodes, links, is_loggia, 0.28, 0.14, loc=(-120, -500))

    u_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", u_frac, u_min_e, loc=(40, -320)),
        _math_op(nodes, links, "LESS_THAN", u_frac, u_max_e, loc=(40, -420)),
        loc=(180, -370),
    )
    v_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", v_frac, v_min_e, loc=(40, -520)),
        _math_op(nodes, links, "LESS_THAN", v_frac, 0.88, loc=(40, -600)),
        loc=(180, -560),
    )
    above_plinth = _math_op(nodes, links, "GREATER_THAN", v_wall, 2.4, loc=(120, -240))
    win_raw = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "MULTIPLY", u_open, v_open, loc=(280, -460)),
        _math_op(nodes, links, "MULTIPLY", is_wall, above_plinth, loc=(280, -280)),
        loc=(420, -360),
    )
    win_mask = _math_op(nodes, links, "MULTIPLY", win_raw, not_solid_pier, loc=(540, -360))

    # Rich 4-state per-apartment interior/curtain/blind/loggia daylight variation (zero identical black squares)
    blind_thresh = _mix_float(nodes, links, wn_win.outputs["Value"], 0.36, 0.84, loc=(320, -1240))
    has_blind = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", v_frac, blind_thresh, loc=(460, -1240)), _math_op(nodes, links, "GREATER_THAN", wn_win.outputs["Value"], 0.42, loc=(460, -1140)), loc=(580, -1200))

    curtain_pal = nodes.new("ShaderNodeValToRGB")
    curtain_pal.location = (440, -1040)
    curtain_pal.color_ramp.elements[0].position = 0.20
    curtain_pal.color_ramp.elements[0].color = (0.20, 0.29, 0.40, 1.0)       # Sky-reflective balcony glazing
    curtain_pal.color_ramp.elements[1].position = 0.85
    curtain_pal.color_ramp.elements[1].color = (0.58, 0.56, 0.52, 1.0)       # Bright sheer sunlit ivory curtains
    e_bl = curtain_pal.color_ramp.elements.new(0.55)
    e_bl.color = (0.38, 0.40, 0.43, 1.0)                                     # Sunlit pale roller blinds
    links.new(wn_apt.outputs["Value"], curtain_pal.inputs["Fac"])

    deep_room = _mix_rgba(nodes, links, is_loggia, (0.14, 0.22, 0.34, 1.0), (0.24, 0.34, 0.46, 1.0), loc=(460, -900))
    glass_cavity = _mix_rgba(nodes, links, has_blind, deep_room, curtain_pal.outputs["Color"], loc=(660, -1120))

    # Horizontal slab/balcony cornice rhythm + glazed loggia balustrade tint
    is_slab_band = _math_op(nodes, links, "LESS_THAN", v_frac, 0.08, loc=(380, 80))
    wall_with_slab = _mix_rgba(nodes, links, _math_op(nodes, links, "MULTIPLY", is_slab_band, 0.24, loc=(440, 80)), ao_mult.outputs[2], (0.28, 0.28, 0.29, 1.0), loc=(460, 180))

    facade_vs_roof = _mix_rgba(nodes, links, is_wall, roof_col, wall_with_slab, loc=(520, 200))
    base_final = _mix_rgba(nodes, links, win_mask, facade_vs_roof, glass_cavity, loc=(660, 180))
    links.new(base_final, bsdf.inputs["Base Color"])

    wall_rough = 0.78 if use_brick else 0.46
    glass_rough = _mix_float(nodes, links, wn_win.outputs["Value"], 0.02, 0.05, loc=(480, 20))
    links.new(_mix_float(nodes, links, win_mask, wall_rough, glass_rough, loc=(660, 20)), bsdf.inputs["Roughness"])
    links.new(_mix_float(nodes, links, win_mask, 0.0, 0.44, loc=(660, -80)), bsdf.inputs["Metallic"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        links.new(_mix_float(nodes, links, win_mask, 0.38, 0.96, loc=(660, -160)), spec)
    coat_w = get_principled_socket(bsdf, "Coat Weight")
    if coat_w:
        links.new(win_mask, coat_w)
    coat_r = get_principled_socket(bsdf, "Coat Roughness")
    if coat_r:
        coat_r.default_value = 0.025

    panel_invert = _math_op(nodes, links, "SUBTRACT", 1.0, cladding.outputs["Fac"], loc=(-80, -180))
    wall_h = _mix_float(nodes, links, 0.45, panel_invert, r_weather.outputs["Color"], loc=(120, -180))
    pane_tilt = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", wn_win.outputs["Value"], 0.5, loc=(320, -240)), 0.06, loc=(460, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (660, -280)
    bump.inputs["Strength"].default_value = 0.28 if use_brick else 0.18
    bump.inputs["Distance"].default_value = 0.03
    links.new(_mix_float(nodes, links, win_mask, wall_h, _math_op(nodes, links, "SUBTRACT", pane_tilt, 0.40, loc=(540, -240)), loc=(580, -200)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Natural St. Petersburg residential night occupancy (~16.5% lit apartments, organic 0.18..1.0 room brightness + warm ground lobby)
    apt_lit = _math_op(nodes, links, "GREATER_THAN", wn_apt.outputs["Value"], 0.77, loc=(320, -860))
    win_lit = _math_op(nodes, links, "GREATER_THAN", wn_win.outputs["Value"], 0.28, loc=(320, -1100))
    room_dim = _mix_float(nodes, links, wn_win.outputs["Value"], 0.18, 1.0, loc=(420, -1040))

    ceil_ramp = nodes.new("ShaderNodeValToRGB")
    ceil_ramp.location = (140, -680)
    ceil_ramp.color_ramp.elements[0].position = 0.20
    ceil_ramp.color_ramp.elements[0].color = (0.35, 0.35, 0.35, 1.0)
    ceil_ramp.color_ramp.elements[1].position = 0.78
    ceil_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(v_frac, ceil_ramp.inputs["Fac"])

    lit_upper = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "MULTIPLY", apt_lit, win_lit, loc=(460, -960)),
        room_dim,
        loc=(520, -900),
    )
    is_lobby_glow = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "LESS_THAN", v_wall, 4.5, loc=(340, -1380)),
        _math_op(nodes, links, "GREATER_THAN", wn_apt.outputs["Value"], 0.56, loc=(340, -1460)),
        loc=(480, -1400),
    )
    lit_comb = _math_op(nodes, links, "MAXIMUM", lit_upper, _math_op(nodes, links, "MULTIPLY", is_lobby_glow, 0.55, loc=(560, -1400)), loc=(580, -840))
    lit_mask = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "MULTIPLY", win_mask, lit_comb, loc=(620, -760)),
        ceil_ramp.outputs["Color"],
        loc=(680, -680),
    )

    temp_ramp = nodes.new("ShaderNodeValToRGB")
    temp_ramp.location = (380, -700)
    temp_ramp.color_ramp.elements[0].position = 0.16
    temp_ramp.color_ramp.elements[0].color = (1.0, 0.65, 0.28, 1.0)
    temp_ramp.color_ramp.elements[1].position = 0.94
    temp_ramp.color_ramp.elements[1].color = (0.76, 0.87, 1.0, 1.0)
    e_mid = temp_ramp.color_ramp.elements.new(0.56)
    e_mid.color = (1.0, 0.83, 0.54, 1.0)
    e_hi = temp_ramp.color_ramp.elements.new(0.82)
    e_hi.color = (0.95, 0.93, 0.86, 1.0)
    links.new(wn_apt.outputs["Value"], temp_ramp.inputs["Fac"])

    em_col = _mix_rgba(nodes, links, lit_mask, (0.0, 0.0, 0.0, 1.0), temp_ramp.outputs["Color"], loc=(700, -500))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_primorsky_brick_warm_material(name="Mat_Primorsky_Brick_Warm") -> bpy.types.Material:
    """Sunlit St. Petersburg warm terracotta clinker-brick Primorsky towers (matches real Park 300 skyline photos!)."""
    return _create_primorsky_residential_material(
        name=name,
        col_a=(0.50, 0.24, 0.16, 1.0),
        col_b=(0.62, 0.34, 0.24, 1.0),
        roof_col=(0.24, 0.25, 0.26, 1.0),
        use_brick=True,
    )


def create_primorsky_porcelain_cream_material(name="Mat_Primorsky_Porcelain_Cream") -> bpy.types.Material:
    """Crisp sunlit warm white & limestone ventilated porcelain Primorsky towers (matches real Park 300 photos!)."""
    return _create_primorsky_residential_material(
        name=name,
        col_a=(0.68, 0.66, 0.61, 1.0),
        col_b=(0.78, 0.76, 0.72, 1.0),
        roof_col=(0.26, 0.26, 0.28, 1.0),
        use_brick=False,
    )


def create_primorsky_porcelain_grey_material(name="Mat_Primorsky_Porcelain_Grey") -> bpy.types.Material:
    """Bright architectural Nordic light-grey concrete/porcelain Primorsky towers & Lakhta Plaza facades."""
    return _create_primorsky_residential_material(
        name=name,
        col_a=(0.48, 0.50, 0.53, 1.0),
        col_b=(0.60, 0.62, 0.65, 1.0),
        roof_col=(0.22, 0.23, 0.25, 1.0),
        use_brick=False,
    )


def _create_spb_standing_seam_roof_material(name: str, col_a: tuple, col_b: tuple, metallic: float = 0.28) -> bpy.types.Material:
    """Authentic St. Petersburg historic standing-seam pitched/mansard metal roof shader (zero TEX_IMAGE)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)
    bsdf.inputs["Metallic"].default_value = metallic

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, 0)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-320, 120)
    noise.inputs["Scale"].default_value = 0.16
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], noise.inputs["Vector"])

    wave = nodes.new("ShaderNodeTexWave")
    wave.location = (-320, -120)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 1.4
    wave.inputs["Distortion"].default_value = 0.0
    links.new(geom.outputs["Position"], wave.inputs["Vector"])

    base_col = _mix_rgba(nodes, links, noise.outputs["Fac"], col_a, col_b, loc=(40, 140))
    links.new(base_col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, noise.outputs["Fac"], 0.40, 0.62, loc=(40, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (100, -180)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.03
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_spb_roof_zinc_green_material(name="Mat_SPB_Roof_Zinc_Green") -> bpy.types.Material:
    """Classic St. Petersburg painted Baltic slate-green / weathered zinc standing-seam pitched roof."""
    return _create_spb_standing_seam_roof_material(
        name=name,
        col_a=(0.13, 0.19, 0.17, 1.0),
        col_b=(0.21, 0.24, 0.24, 1.0),
        metallic=0.30,
    )


def create_spb_roof_terracotta_slate_material(name="Mat_SPB_Roof_Terracotta_Slate") -> bpy.types.Material:
    """Classic St. Petersburg muted iron-oxide / dark charcoal-slate mansard standing-seam roof."""
    return _create_spb_standing_seam_roof_material(
        name=name,
        col_a=(0.24, 0.16, 0.14, 1.0),
        col_b=(0.17, 0.17, 0.19, 1.0),
        metallic=0.22,
    )


def create_cottage_wall_wood_material(name="Mat_Olgino_Cottage_Wall") -> bpy.types.Material:
    """Olgino & Lakhta village 1-2 story cottage timber/stucco walls with cozy porch/window glow."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-740, 120)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    # Per-cottage color palette via XY Voronoi cell
    comb_xy = nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (-560, 220)
    links.new(sep_pos.outputs["X"], comb_xy.inputs["X"])
    links.new(sep_pos.outputs["Y"], comb_xy.inputs["Y"])

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-380, 220)
    vor.inputs["Scale"].default_value = 0.045
    links.new(comb_xy.outputs["Vector"], vor.inputs["Vector"])

    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (-180, 220)
    pal.color_ramp.elements[0].position = 0.15
    pal.color_ramp.elements[0].color = (0.54, 0.39, 0.23, 1.0)  # Honey pine timber
    pal.color_ramp.elements[1].position = 0.85
    pal.color_ramp.elements[1].color = (0.36, 0.41, 0.34, 1.0)  # Sage Nordic clapboard
    e_cream = pal.color_ramp.elements.new(0.50)
    e_cream.color = (0.66, 0.61, 0.52, 1.0)  # Warm cream plaster dacha
    links.new(vor.outputs["Distance"], pal.inputs["Fac"])

    siding = nodes.new("ShaderNodeTexWave")
    siding.location = (-560, -20)
    siding.wave_type = "BANDS"
    siding.bands_direction = "Z"
    siding.inputs["Scale"].default_value = 3.2
    links.new(geom.outputs["Position"], siding.inputs["Vector"])

    wall_col = _mix_rgba(nodes, links, 0.18, pal.outputs["Color"], (0.32, 0.24, 0.16, 1.0), loc=(80, 180))
    links.new(wall_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72

    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -60)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.02
    links.new(siding.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Sparse cozy cottage window glow (vertical walls, ~25% windows)
    sep_norm = nodes.new("ShaderNodeSeparateXYZ")
    sep_norm.location = (-740, -200)
    links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])
    is_wall = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", sep_norm.outputs["Z"], loc=(-560, -200)), 0.55, loc=(-400, -200))

    win_grid = nodes.new("ShaderNodeTexBrick")
    win_grid.location = (-400, -360)
    win_grid.offset = 0.0
    win_grid.inputs["Scale"].default_value = 1.0
    win_grid.inputs["Brick Width"].default_value = 3.2
    win_grid.inputs["Row Height"].default_value = 3.0
    win_grid.inputs["Mortar Size"].default_value = 1.6
    win_grid.inputs["Mortar Smooth"].default_value = 0.05
    win_grid.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    win_grid.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    win_grid.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(geom.outputs["Position"], win_grid.inputs["Vector"])

    pane = _math_op(nodes, links, "SUBTRACT", 1.0, win_grid.outputs["Fac"], loc=(-180, -340))
    lit_win = _math_op(nodes, links, "MULTIPLY", pane, is_wall, loc=(40, -320))
    em_col = _mix_rgba(nodes, links, lit_win, (0.0, 0.0, 0.0, 1.0), (1.0, 0.72, 0.34, 1.0), loc=(220, -320))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_cottage_roof_slate_material(name="Mat_Olgino_Cottage_Roof") -> bpy.types.Material:
    """Pitched metal-tile & dark slate roofing for Olgino & historic Lakhta cottages."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, 0)

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-480, 120)
    vor.inputs["Scale"].default_value = 0.045
    links.new(geom.outputs["Position"], vor.inputs["Vector"])

    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (-220, 120)
    pal.color_ramp.elements[0].position = 0.2
    pal.color_ramp.elements[0].color = (0.17, 0.09, 0.07, 1.0)  # Dark chocolate brown
    pal.color_ramp.elements[1].position = 0.85
    pal.color_ramp.elements[1].color = (0.14, 0.15, 0.17, 1.0)  # Charcoal zinc slate
    e_terr = pal.color_ramp.elements.new(0.55)
    e_terr.color = (0.28, 0.13, 0.09, 1.0)  # Terracotta tile
    links.new(vor.outputs["Distance"], pal.inputs["Fac"])
    links.new(pal.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Roughness"].default_value = 0.42

    seam = nodes.new("ShaderNodeTexWave")
    seam.location = (-480, -120)
    seam.wave_type = "BANDS"
    seam.bands_direction = "X"
    seam.inputs["Scale"].default_value = 2.4
    links.new(geom.outputs["Position"], seam.inputs["Vector"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (80, -140)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.025
    links.new(seam.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_kz2_curtain_wall_material(name="Mat_KZ2_Curtain_Wall") -> bpy.types.Material:
    """
    KZ-2 Complex sleek dark sapphire low-E curtain wall with crisp floor-by-floor horizontal
    aluminum ribbons and subtle office ceiling light strips at night (zero checkerboard artifacts).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 0)
    bsdf.inputs["IOR"].default_value = 1.52

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1100, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-860, 120)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    sep_norm = nodes.new("ShaderNodeSeparateXYZ")
    sep_norm.location = (-860, -100)
    links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])

    is_wall = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", sep_norm.outputs["Z"], loc=(-660, -100)), 0.65, loc=(-480, -100))

    # Wall tangent u for vertical glass joints and horizontal office strips
    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-860, -280)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-680, -280)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-500, -280)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    z_flr = _math_op(nodes, links, "DIVIDE", sep_pos.outputs["Z"], 4.0, loc=(-660, 140))
    z_frac = _math_op(nodes, links, "FRACT", z_flr, loc=(-480, 140))
    u_bay = _math_op(nodes, links, "DIVIDE", vm_dot.outputs["Value"], 2.4, loc=(-320, -280))
    u_frac = _math_op(nodes, links, "FRACT", u_bay, loc=(-160, -280))

    # Horizontal aluminum spandrel band on bottom 16% of each 4.0m floor + crisp 2.4m vertical mullion hairline
    glass_z = _math_op(nodes, links, "GREATER_THAN", z_frac, 0.16, loc=(-280, 140))
    glass_u = _math_op(nodes, links, "GREATER_THAN", u_frac, 0.04, loc=(10, -280))
    glass_pane = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", glass_z, glass_u, loc=(-40, 80)), is_wall, loc=(140, 80))

    # Per-pane subtle architectural glass variation (deep steel-blue cavity vs light interior shading)
    wn_pane = nodes.new("ShaderNodeTexWhiteNoise")
    wn_pane.noise_dimensions = "3D"
    wn_pane.location = (-220, 320)
    comb_pane = nodes.new("ShaderNodeCombineXYZ")
    comb_pane.location = (-400, 320)
    links.new(_math_op(nodes, links, "FLOOR", u_bay, loc=(-560, 320)), comb_pane.inputs["X"])
    links.new(_math_op(nodes, links, "FLOOR", z_flr, loc=(-560, 240)), comb_pane.inputs["Y"])
    comb_pane.inputs["Z"].default_value = 3.0
    links.new(comb_pane.outputs["Vector"], wn_pane.inputs["Vector"])

    glass_col = _mix_rgba(nodes, links, wn_pane.outputs["Value"], (0.018, 0.042, 0.082, 1.0), (0.042, 0.072, 0.118, 1.0), loc=(100, 260))

    base_col = _mix_rgba(
        nodes, links, glass_pane,
        (0.22, 0.24, 0.27, 1.0),      # Satin titanium horizontal ribbon spandrels
        glass_col,
        loc=(280, 160),
    )
    links.new(base_col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, glass_pane, 0.78, 0.20, loc=(280, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, glass_pane, 0.24, 0.03, loc=(280, -60)), bsdf.inputs["Roughness"])

    coat = get_principled_socket(bsdf, "Coat Weight")
    if coat:
        links.new(glass_pane, coat)
    coat_r = get_principled_socket(bsdf, "Coat Roughness")
    if coat_r:
        coat_r.default_value = 0.02
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        links.new(_mix_float(nodes, links, glass_pane, 0.50, 0.88, loc=(280, -100)), spec)
    trans = get_principled_socket(bsdf, "Transmission Weight")
    if trans:
        links.new(_mix_float(nodes, links, glass_pane, 0.0, 0.16, loc=(280, -140)), trans)

    # Sleek continuous horizontal 3100K office ceiling-glow bands (4.0m floor module, zero checkerboard blocks)
    z_flr_id = _math_op(nodes, links, "FLOOR", z_flr, loc=(-420, -440))
    flr_wn = nodes.new("ShaderNodeTexWhiteNoise")
    flr_wn.noise_dimensions = "1D"
    flr_wn.location = (-240, -440)
    links.new(z_flr_id, flr_wn.inputs["W"])
    flr_mod = _mix_float(nodes, links, flr_wn.outputs["Value"], 0.45, 1.0, loc=(-60, -440))

    span_noise = nodes.new("ShaderNodeTexNoise")
    span_noise.location = (-420, -580)
    span_noise.inputs["Scale"].default_value = 0.032
    span_noise.inputs["Detail"].default_value = 2.0
    span_noise.inputs["Roughness"].default_value = 0.5
    links.new(geom.outputs["Position"], span_noise.inputs["Vector"])
    span_mod = _mix_float(nodes, links, span_noise.outputs["Fac"], 0.35, 1.0, loc=(-200, -580))

    ceil_ramp = nodes.new("ShaderNodeValToRGB")
    ceil_ramp.location = (-180, -720)
    ceil_ramp.color_ramp.elements[0].position = 0.18
    ceil_ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)
    ceil_ramp.color_ramp.elements[1].position = 0.86
    ceil_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    e_mid = ceil_ramp.color_ramp.elements.new(0.52)
    e_mid.color = (0.48, 0.48, 0.48, 1.0)
    e_top = ceil_ramp.color_ramp.elements.new(0.97)
    e_top.color = (0.55, 0.55, 0.55, 1.0)
    links.new(z_frac, ceil_ramp.inputs["Fac"])

    band_mod = _math_op(nodes, links, "MULTIPLY", flr_mod, span_mod, loc=(120, -500))
    lit_vertical = _math_op(nodes, links, "MULTIPLY", ceil_ramp.outputs["Color"], band_mod, loc=(240, -580))
    lit_mask = _math_op(nodes, links, "MULTIPLY", glass_pane, lit_vertical, loc=(340, -380))

    em_col = _mix_rgba(nodes, links, lit_mask, (0.0, 0.0, 0.0, 1.0), (1.0, 0.72, 0.38, 1.0), loc=(380, -240))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_kz2_diagrid_skylight_material(name="Mat_KZ2_Diagrid_Skylight") -> bpy.types.Material:
    """KZ-2 signature +/-45 deg X-braced silver-titanium roof diagrid skylight trusses."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    map_pos = nodes.new("ShaderNodeMapping")
    map_pos.location = (-620, 120)
    map_pos.inputs["Rotation"].default_value = (0.0, 0.0, 0.785398)
    links.new(tc.outputs["Object"], map_pos.inputs["Vector"])

    diag = nodes.new("ShaderNodeTexBrick")
    diag.location = (-380, 120)
    diag.offset = 0.0
    diag.inputs["Scale"].default_value = 1.0
    diag.inputs["Brick Width"].default_value = 3.2
    diag.inputs["Row Height"].default_value = 3.2
    diag.inputs["Mortar Size"].default_value = 0.24
    diag.inputs["Mortar Smooth"].default_value = 0.05
    diag.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    diag.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    diag.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(map_pos.outputs["Vector"], diag.inputs["Vector"])

    # TexBrick Fac is 1.0 on X-truss mortar frame, 0.0 on glass bay; invert for glass bay
    glass_bay = _math_op(nodes, links, "SUBTRACT", 1.0, diag.outputs["Fac"], loc=(-140, 120))
    base_col = _mix_rgba(nodes, links, glass_bay, (0.24, 0.26, 0.29, 1.0), (0.035, 0.085, 0.165, 1.0), loc=(140, 140))
    links.new(base_col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, glass_bay, 0.82, 0.30, loc=(140, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, glass_bay, 0.24, 0.03, loc=(140, -60)), bsdf.inputs["Roughness"])

    coat = get_principled_socket(bsdf, "Coat Weight")
    if coat:
        coat.default_value = 0.85

    bump = nodes.new("ShaderNodeBump")
    bump.location = (160, -180)
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.04
    links.new(diag.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Keep diagrid skylight night glow subtle (<= 0.25) so dark X-braces read cleanly over warm atrium
    em_col = _mix_rgba(nodes, links, glass_bay, (0.0, 0.0, 0.0, 1.0), (0.24, 0.17, 0.09, 1.0), loc=(160, -320))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_highway_acoustic_screen_material(name="Mat_Highway_Acoustic_Screen") -> bpy.types.Material:
    """Signature teal-green translucent Primorskoye Highway polycarbonate acoustic barriers."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, 0)

    posts = nodes.new("ShaderNodeTexBrick")
    posts.location = (-440, 100)
    posts.offset = 0.0
    posts.inputs["Scale"].default_value = 1.0
    posts.inputs["Brick Width"].default_value = 2.5
    posts.inputs["Row Height"].default_value = 4.0
    posts.inputs["Mortar Size"].default_value = 0.14
    posts.inputs["Mortar Smooth"].default_value = 0.04
    posts.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    posts.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    posts.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(geom.outputs["Position"], posts.inputs["Vector"])

    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, posts.outputs["Fac"], loc=(-180, 100))
    col = _mix_rgba(nodes, links, panel_mask, (0.16, 0.19, 0.20, 1.0), (0.05, 0.44, 0.38, 1.0), loc=(80, 140))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, panel_mask, 0.78, 0.0, loc=(80, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, panel_mask, 0.34, 0.16, loc=(80, -60)), bsdf.inputs["Roughness"])

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        links.new(_mix_float(nodes, links, panel_mask, 0.0, 0.34, loc=(80, -140)), tr)
    al = get_principled_socket(bsdf, "Alpha")
    if al:
        links.new(_mix_float(nodes, links, panel_mask, 1.0, 0.82, loc=(80, -220)), al)
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_plaza_granite_radial_material(name="Mat_Lakhta_Plaza_Granite_Radial") -> bpy.types.Material:
    """Crisp Baltic granite plaza paving w/ salt-and-pepper mineral speckle, per-slab roughness & joint relief."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (540, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    brick = nodes.new("ShaderNodeTexBrick")
    brick.location = (-700, 200)
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 1.6
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.016
    brick.inputs["Mortar Smooth"].default_value = 0.12
    brick.inputs["Color1"].default_value = (0.44, 0.43, 0.42, 1.0)
    brick.inputs["Color2"].default_value = (0.63, 0.61, 0.59, 1.0)
    brick.inputs["Mortar"].default_value = (0.20, 0.20, 0.21, 1.0)
    links.new(geom.outputs["Position"], brick.inputs["Vector"])

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-700, -80)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 140.0
    vor.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor.inputs["Vector"])

    sep_sp = nodes.new("ShaderNodeSeparateColor")
    sep_sp.location = (-480, -80)
    links.new(vor.outputs["Color"], sep_sp.inputs["Color"])

    ramp_sp = nodes.new("ShaderNodeValToRGB")
    ramp_sp.location = (-280, -80)
    ramp_sp.color_ramp.elements[0].position = 0.14
    ramp_sp.color_ramp.elements[0].color = (0.31, 0.31, 0.32, 1.0)
    ramp_sp.color_ramp.elements[1].position = 0.86
    ramp_sp.color_ramp.elements[1].color = (0.65, 0.63, 0.61, 1.0)
    e_m = ramp_sp.color_ramp.elements.new(0.50)
    e_m.color = (0.52, 0.51, 0.50, 1.0)
    links.new(sep_sp.outputs["Red"], ramp_sp.inputs["Fac"])

    weather = nodes.new("ShaderNodeTexNoise")
    weather.location = (-700, -300)
    weather.inputs["Scale"].default_value = 0.08
    weather.inputs["Detail"].default_value = 7.0
    weather.inputs["Roughness"].default_value = 0.66
    links.new(geom.outputs["Position"], weather.inputs["Vector"])

    weather_r = nodes.new("ShaderNodeValToRGB")
    weather_r.location = (-480, -440)
    weather_r.color_ramp.elements[0].position = 0.34
    weather_r.color_ramp.elements[1].position = 0.66
    links.new(weather.outputs["Fac"], weather_r.inputs["Fac"])

    fine_n = nodes.new("ShaderNodeTexNoise")
    fine_n.location = (-480, -300)
    fine_n.inputs["Scale"].default_value = 46.0
    fine_n.inputs["Detail"].default_value = 10.0
    fine_n.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], fine_n.inputs["Vector"])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, brick.outputs["Fac"], loc=(-380, 220))
    stone_col = _mix_rgba(nodes, links, 0.34, brick.outputs["Color"], ramp_sp.outputs["Color"], loc=(-40, 120))
    col_raw = _mix_rgba(nodes, links, slab_mask, (0.20, 0.20, 0.21, 1.0), stone_col, loc=(140, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 320)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 160)
    ao_mult.inputs[0].default_value = 0.72
    links.new(col_raw, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.68, 0.68, 0.69, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(280, 320)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    r_fac = _mix_float(nodes, links, 0.62, fine_n.outputs["Fac"], weather_r.outputs["Color"], loc=(-120, -220))
    stone_r = _mix_float(nodes, links, r_fac, 0.34, 0.78, loc=(120, -80))
    links.new(_mix_float(nodes, links, slab_mask, 0.88, stone_r, loc=(320, -60)), bsdf.inputs["Roughness"])

    coat = get_principled_socket(bsdf, "Coat Weight")
    if coat:
        links.new(_mix_float(nodes, links, weather_r.outputs["Color"], 0.18, 0.04, loc=(320, -140)), coat)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -220)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.015
    links.new(_mix_float(nodes, links, 0.28, slab_mask, fine_n.outputs["Fac"], loc=(120, -240)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_baltic_shore_sand_material(name: str) -> bpy.types.Material:
    """
    Shared Baltic shoreline quartz sand shader:
    - World-Z wet-shoreline glistening dark sand (Z < 0.35m, Roughness=0.16..0.28, wet Coat=0.65)
      modulated by organic wave-swash shoreline noise.
    - Dry warm Baltic quartz sand (Roughness=0.78..0.88) w/ fine wave-ripple & pebble bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-920, 220)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    # Organic swash-line Z perturbation so wet edge undulates naturally without geometric banding
    swash_n = nodes.new("ShaderNodeTexNoise")
    swash_n.location = (-920, 40)
    swash_n.inputs["Scale"].default_value = 0.16
    swash_n.inputs["Detail"].default_value = 5.0
    swash_n.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], swash_n.inputs["Vector"])

    z_swash = _math_op(nodes, links, "ADD", sep_pos.outputs["Z"], _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", swash_n.outputs["Fac"], 0.5, loc=(-700, 40)), 0.20, loc=(-540, 40)), loc=(-400, 180))

    mr_dry = nodes.new("ShaderNodeMapRange")
    mr_dry.location = (-220, 180)
    mr_dry.interpolation_type = "SMOOTHSTEP"
    mr_dry.clamp = True
    mr_dry.inputs["From Min"].default_value = -0.62
    mr_dry.inputs["From Max"].default_value = -0.26
    mr_dry.inputs["To Min"].default_value = 0.0
    mr_dry.inputs["To Max"].default_value = 1.0
    links.new(z_swash, mr_dry.inputs["Value"])

    # Fine wave-ripple dunes + quartz sand grain + scattered shore pebbles
    ripple = nodes.new("ShaderNodeTexWave")
    ripple.location = (-920, -180)
    ripple.wave_type = "BANDS"
    ripple.bands_direction = "Y"
    ripple.inputs["Scale"].default_value = 1.6
    ripple.inputs["Distortion"].default_value = 3.8
    ripple.inputs["Detail"].default_value = 4.0
    links.new(geom.outputs["Position"], ripple.inputs["Vector"])

    sand_grain = nodes.new("ShaderNodeTexNoise")
    sand_grain.location = (-920, -380)
    sand_grain.inputs["Scale"].default_value = 32.0
    sand_grain.inputs["Detail"].default_value = 12.0
    sand_grain.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], sand_grain.inputs["Vector"])

    pebbles = nodes.new("ShaderNodeTexVoronoi")
    pebbles.location = (-920, -580)
    pebbles.inputs["Scale"].default_value = 88.0
    pebbles.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], pebbles.inputs["Vector"])

    dry_col = _mix_rgba(nodes, links, _mix_float(nodes, links, 0.35, ripple.outputs["Fac"], sand_grain.outputs["Fac"], loc=(-560, -240)), (0.46, 0.39, 0.29, 1.0), (0.60, 0.52, 0.40, 1.0), loc=(-220, -80))
    wet_col = _mix_rgba(nodes, links, sand_grain.outputs["Fac"], (0.14, 0.115, 0.085, 1.0), (0.21, 0.175, 0.130, 1.0), loc=(-220, -240))
    final_col = _mix_rgba(nodes, links, mr_dry.outputs["Result"], wet_col, dry_col, loc=(240, 140))
    links.new(final_col, bsdf.inputs["Base Color"])

    wet_r = _mix_float(nodes, links, sand_grain.outputs["Fac"], 0.15, 0.26, loc=(20, -60))
    dry_r = _mix_float(nodes, links, sand_grain.outputs["Fac"], 0.80, 0.88, loc=(20, -180))
    links.new(_mix_float(nodes, links, mr_dry.outputs["Result"], wet_r, dry_r, loc=(320, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, mr_dry.outputs["Result"], 0.18, 0.0, loc=(320, -140)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.18

    peb_dome = _math_op(nodes, links, "SUBTRACT", 1.0, pebbles.outputs["Distance"], use_clamp=True, loc=(-560, -560))
    bump_h = _mix_float(nodes, links, 0.42, ripple.outputs["Fac"], _mix_float(nodes, links, 0.50, sand_grain.outputs["Fac"], peb_dome, loc=(-240, -480)), loc=(120, -340))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (380, -280)
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.024
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_sandy_beach_material(name="Mat_Park300_Sandy_Beach") -> bpy.types.Material:
    """Wet-to-dry Baltic shoreline golden quartz sand (glistening Z<0.35m -> dry ripple/pebble sand)."""
    return _build_baltic_shore_sand_material(name=name)


def create_breakwater_boulder_material(name="Mat_Breakwater_Granite_Boulder") -> bpy.types.Material:
    """Armored Baltic granite breakwater boulders with waterline wetness & angular Voronoi facets."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-640, 160)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    mr_dry = nodes.new("ShaderNodeMapRange")
    mr_dry.location = (-400, 160)
    mr_dry.clamp = True
    mr_dry.inputs["From Min"].default_value = -0.35
    mr_dry.inputs["From Max"].default_value = 0.35
    mr_dry.inputs["To Min"].default_value = 0.0
    mr_dry.inputs["To Max"].default_value = 1.0
    links.new(sep_pos.outputs["Z"], mr_dry.inputs["Value"])

    rock_vor = nodes.new("ShaderNodeTexVoronoi")
    rock_vor.location = (-640, -100)
    rock_vor.feature = "DISTANCE_TO_EDGE"
    rock_vor.inputs["Scale"].default_value = 0.95
    links.new(geom.outputs["Position"], rock_vor.inputs["Vector"])

    dry_col = _mix_rgba(nodes, links, rock_vor.outputs["Distance"], (0.24, 0.23, 0.23, 1.0), (0.44, 0.40, 0.38, 1.0), loc=(-360, -80))
    final_col = _mix_rgba(nodes, links, mr_dry.outputs["Result"], (0.12, 0.12, 0.13, 1.0), dry_col, loc=(40, 120))
    links.new(final_col, bsdf.inputs["Base Color"])

    rough = _mix_float(nodes, links, mr_dry.outputs["Result"], 0.22, 0.78, loc=(40, -40))
    links.new(rough, bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (100, -180)
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.08
    links.new(rock_vor.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_foliage_canopy_material(
    name: str,
    col_shadow: tuple,
    col_mid: tuple,
    col_tip: tuple,
    coarse_scale: float,
    fine_scale: float,
    bump_strength: float,
    ss_weight: float,
    leaf_alpha_cutout: bool = True,
    translucency_fac: float = 0.26,
) -> bpy.types.Material:
    """
    Sprint 33 Photorealistic Backlit Leaf-Cutout Baltic Foliage shader (0 TEX_IMAGE):
    - Multi-tone Baltic leaf green-to-olive-to-sunlit-yellow-green variation driven by world
      Position macro crown depth + fine leaf-blade Noise/Voronoi (12..25/m) + AO crevice shadows.
    - Real backlit ShaderNodeBsdfTranslucent (Mix Shader Fac ~0.26) with sunlit chlorophyll glow
      so afternoon sunlight shines warmly through tree canopies.
    - Crisp leaf-vein micro-bump (0.45..0.56), Roughness 0.48..0.64, Specular IOR Level 0.25.
    - Organic procedural Voronoi+Noise leaf-cluster Alpha cutout via MixShader(Transparent, Leaf)
      with silhouette edge feathering (LayerWeight Facing) so canopies break into feathery leaf
      clusters and cast dappled lacy sunlight instead of looking like solid opaque clay blobs!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 120)

    # Sprint 54 (v2.4.0): Real 2K CC0 Botanical Leaf PBR + Per-Tree Species Diversity + Sun-Dappled Cuticle!
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)

    # 1. Per-tree world-space botanical diversity (~12m grove variation so neighboring trees vary naturally!)
    grove_n = nodes.new("ShaderNodeTexNoise")
    grove_n.location = (-1040, 440)
    grove_n.inputs["Scale"].default_value = 0.085
    grove_n.inputs["Detail"].default_value = 3.0
    grove_n.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], grove_n.inputs["Vector"])

    # 2. Tree-to-tree & crown-depth macro variation
    macro = nodes.new("ShaderNodeTexNoise")
    macro.location = (-1040, 240)
    macro.inputs["Scale"].default_value = coarse_scale * 0.48
    macro.inputs["Detail"].default_value = 6.0
    macro.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], macro.inputs["Vector"])

    r_macro = nodes.new("ShaderNodeValToRGB")
    r_macro.location = (-780, 240)
    r_macro.color_ramp.elements[0].position = 0.32
    r_macro.color_ramp.elements[1].position = 0.68
    links.new(macro.outputs["Fac"], r_macro.inputs["Fac"])

    # 3. High-frequency botanical leaf/needle spray detail (2.2x crisper than v2.3!)
    micro = nodes.new("ShaderNodeTexNoise")
    micro.location = (-1040, 0)
    micro.inputs["Scale"].default_value = fine_scale * 1.45
    micro.inputs["Detail"].default_value = 12.0
    micro.inputs["Roughness"].default_value = 0.84
    links.new(geom.outputs["Position"], micro.inputs["Vector"])

    r_micro = nodes.new("ShaderNodeValToRGB")
    r_micro.location = (-780, 0)
    r_micro.color_ramp.elements[0].position = 0.32
    r_micro.color_ramp.elements[1].position = 0.68
    links.new(micro.outputs["Fac"], r_micro.inputs["Fac"])

    # 4. Crisp high-frequency Voronoi leaf-rosette clusters (breaks canopy silhouette into feathery individual leaves!)
    vor_clump = nodes.new("ShaderNodeTexVoronoi")
    vor_clump.location = (-1040, -240)
    vor_clump.feature = "F1"
    vor_clump.inputs["Scale"].default_value = max(24.0, fine_scale * 1.35)
    vor_clump.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor_clump.inputs["Vector"])

    clump_crown = _math_op(nodes, links, "SUBTRACT", 1.0, vor_clump.outputs["Distance"], use_clamp=True, loc=(-780, -240))

    # 5. Real 2K CC0 Scanned Botanical Leaf Micro-Texture (`textures_pbr/foliage_leaves/`) via World-Space Triplanar BOX
    img_leaf_col = _load_pbr_img("foliage_leaves", "color", "sRGB")
    img_leaf_nor = _load_pbr_img("foliage_leaves", "normal", "Non-Color")
    img_leaf_rgh = _load_pbr_img("foliage_leaves", "roughness", "Non-Color")
    leaf_tex_bw = None
    leaf_tex_nor_r = None
    leaf_tex_rgh = None
    if img_leaf_col is not None:
        v_leaf = nodes.new("ShaderNodeVectorMath")
        v_leaf.operation = "SCALE"
        v_leaf.location = (-1120, -480)
        v_leaf.inputs["Scale"].default_value = 1.0 / (0.85 if fine_scale >= 20.0 else 1.25)
        links.new(geom.outputs["Position"], v_leaf.inputs[0])

        t_lc = nodes.new("ShaderNodeTexImage")
        t_lc.image = img_leaf_col
        t_lc.projection = "BOX"
        t_lc.projection_blend = 0.28
        t_lc.location = (-900, -480)
        links.new(v_leaf.outputs["Vector"], t_lc.inputs["Vector"])

        bw_lc = nodes.new("ShaderNodeRGBToBW")
        bw_lc.location = (-640, -480)
        links.new(t_lc.outputs["Color"], bw_lc.inputs["Color"])
        leaf_tex_bw = bw_lc.outputs["Val"]

        if img_leaf_nor is not None:
            t_ln = nodes.new("ShaderNodeTexImage")
            t_ln.image = img_leaf_nor
            t_ln.projection = "BOX"
            t_ln.projection_blend = 0.28
            t_ln.location = (-900, -720)
            links.new(v_leaf.outputs["Vector"], t_ln.inputs["Vector"])
            sep_ln = nodes.new("ShaderNodeSeparateColor")
            sep_ln.location = (-640, -720)
            links.new(t_ln.outputs["Color"], sep_ln.inputs["Color"])
            leaf_tex_nor_r = sep_ln.outputs["Red"]

        if img_leaf_rgh is not None:
            t_lr = nodes.new("ShaderNodeTexImage")
            t_lr.image = img_leaf_rgh
            t_lr.projection = "BOX"
            t_lr.projection_blend = 0.28
            t_lr.location = (-900, -960)
            links.new(v_leaf.outputs["Vector"], t_lr.inputs["Vector"])
            leaf_tex_rgh = t_lr.outputs["Color"]

    # 6. Vertical Crown Sun-Dapple (upward-facing leaves catch warm sunlight; shaded undersides cool down!)
    sep_nrm = nodes.new("ShaderNodeSeparateXYZ")
    sep_nrm.location = (-780, 440)
    links.new(geom.outputs["Normal"], sep_nrm.inputs["Vector"])
    mr_up = nodes.new("ShaderNodeMapRange")
    mr_up.clamp = True
    mr_up.location = (-560, 440)
    mr_up.inputs["From Min"].default_value = -0.35
    mr_up.inputs["From Max"].default_value = 0.85
    mr_up.inputs["To Min"].default_value = 0.0
    mr_up.inputs["To Max"].default_value = 1.0
    links.new(sep_nrm.outputs["Z"], mr_up.inputs["Value"])

    blend = _mix_float(nodes, links, 0.44, r_macro.outputs["Color"], r_micro.outputs["Color"], loc=(-380, 140))
    leaf_base_mix = _mix_float(nodes, links, 0.34, blend, clump_crown, loc=(-200, 140))
    if leaf_tex_bw is not None:
        leaf_base_mix = _mix_float(nodes, links, 0.30, leaf_base_mix, leaf_tex_bw, loc=(-100, 140))
    leaf_mix = _mix_float(nodes, links, 0.28, leaf_base_mix, mr_up.outputs["Result"], loc=(0, 140))

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (120, 180)
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = col_shadow
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = col_tip
    e_mid = ramp.color_ramp.elements.new(0.48)
    e_mid.color = col_mid
    links.new(leaf_mix, ramp.inputs["Fac"])

    # Per-tree botanical hue/saturation/value modulation (wide natural variety: sunlit yellow-birch, emerald linden, deep spruce!)
    mr_hue = nodes.new("ShaderNodeMapRange")
    mr_hue.clamp = True
    mr_hue.location = (-100, 380)
    mr_hue.inputs["From Min"].default_value = 0.20
    mr_hue.inputs["From Max"].default_value = 0.80
    mr_hue.inputs["To Min"].default_value = 0.455
    mr_hue.inputs["To Max"].default_value = 0.545
    links.new(grove_n.outputs["Fac"], mr_hue.inputs["Value"])

    mr_val = nodes.new("ShaderNodeMapRange")
    mr_val.clamp = True
    mr_val.location = (-100, 540)
    mr_val.inputs["From Min"].default_value = 0.20
    mr_val.inputs["From Max"].default_value = 0.80
    mr_val.inputs["To Min"].default_value = 0.72
    mr_val.inputs["To Max"].default_value = 1.32
    links.new(grove_n.outputs["Fac"], mr_val.inputs["Value"])

    hsv_tree = nodes.new("ShaderNodeHueSaturation")
    hsv_tree.location = (260, 260)
    hsv_tree.inputs["Saturation"].default_value = 1.06
    links.new(mr_hue.outputs["Result"], hsv_tree.inputs["Hue"])
    links.new(mr_val.outputs["Result"], hsv_tree.inputs["Value"])
    links.new(ramp.outputs["Color"], hsv_tree.inputs["Color"])

    # Deep interior canopy Ambient Occlusion
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 440)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.25
    ao_col = nodes.new("ShaderNodeMix")
    ao_col.data_type = "RGBA"
    ao_col.blend_type = "MULTIPLY"
    ao_col.location = (380, 240)
    ao_col.inputs[0].default_value = 0.76
    links.new(hsv_tree.outputs["Color"], ao_col.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.32, 0.38, 0.30, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(320, 440)), ao_col.inputs[7])
    links.new(ao_col.outputs[2], bsdf.inputs["Base Color"])

    # Natural matte-satin botanical leaf roughness (zero plastic ball glare!)
    if leaf_tex_rgh is not None:
        mr_lr = nodes.new("ShaderNodeMapRange")
        mr_lr.clamp = True
        mr_lr.location = (220, 0)
        mr_lr.inputs["From Min"].default_value = 0.0
        mr_lr.inputs["From Max"].default_value = 1.0
        mr_lr.inputs["To Min"].default_value = 0.48
        mr_lr.inputs["To Max"].default_value = 0.76
        links.new(leaf_tex_rgh, mr_lr.inputs["Value"])
        links.new(mr_lr.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        links.new(_mix_float(nodes, links, r_micro.outputs["Color"], 0.50, 0.76, loc=(220, 0)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.24
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.06
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.42
    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = max(0.24, ss_weight)

    bump_h = _mix_float(nodes, links, 0.50, r_micro.outputs["Color"], clump_crown, loc=(-120, -160))
    if leaf_tex_nor_r is not None:
        bump_h = _mix_float(nodes, links, 0.45, bump_h, leaf_tex_nor_r, loc=(40, -160))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, -140)
    bump.inputs["Strength"].default_value = max(0.52, bump_strength)
    bump.inputs["Distance"].default_value = 0.022
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Real backlit Translucent BSDF (warm sunlit yellow-green chlorophyll transmission)
    trans_col_ramp = nodes.new("ShaderNodeValToRGB")
    trans_col_ramp.location = (220, -340)
    trans_col_ramp.color_ramp.elements[0].position = 0.18
    trans_col_ramp.color_ramp.elements[0].color = (
        min(1.0, col_mid[0] * 1.55),
        min(1.0, col_mid[1] * 1.65),
        min(1.0, col_mid[2] * 0.85),
        1.0,
    )
    trans_col_ramp.color_ramp.elements[1].position = 0.82
    trans_col_ramp.color_ramp.elements[1].color = (
        min(1.0, col_tip[0] * 1.78),
        min(1.0, col_tip[1] * 1.85),
        min(1.0, col_tip[2] * 0.90),
        1.0,
    )
    links.new(leaf_mix, trans_col_ramp.inputs["Fac"])

    trans_bsdf = nodes.new("ShaderNodeBsdfTranslucent")
    trans_bsdf.location = (480, -240)
    links.new(trans_col_ramp.outputs["Color"], trans_bsdf.inputs["Color"])
    links.new(bump.outputs["Normal"], trans_bsdf.inputs["Normal"])

    leaf_mix_sh = nodes.new("ShaderNodeMixShader")
    leaf_mix_sh.location = (780, 40)
    leaf_mix_sh.inputs["Fac"].default_value = min(0.36, translucency_fac + 0.04)
    links.new(bsdf.outputs["BSDF"], leaf_mix_sh.inputs[1])
    links.new(trans_bsdf.outputs["BSDF"], leaf_mix_sh.inputs[2])

    if leaf_alpha_cutout:
        # Organic ragged botanical leaf-cluster cutout using distorted FBM noise (eliminates close-up Voronoi polka-dot holes!)
        lw = nodes.new("ShaderNodeLayerWeight")
        lw.location = (-320, -440)
        lw.inputs["Blend"].default_value = 0.34

        n_edge = nodes.new("ShaderNodeTexNoise")
        n_edge.location = (-560, -340)
        n_edge.inputs["Scale"].default_value = max(8.5, fine_scale * 0.52)
        n_edge.inputs["Detail"].default_value = 10.0
        n_edge.inputs["Roughness"].default_value = 0.78
        n_edge.inputs["Distortion"].default_value = 0.72
        links.new(geom.outputs["Position"], n_edge.inputs["Vector"])

        leaf_density = _mix_float(nodes, links, 0.42, n_edge.outputs["Fac"], r_micro.outputs["Color"], loc=(-320, -300))
        edge_bias = _math_op(nodes, links, "MULTIPLY", lw.outputs["Facing"], 0.30, loc=(-120, -440))
        d_eff = _math_op(nodes, links, "SUBTRACT", leaf_density, edge_bias, use_clamp=True, loc=(60, -420))

        alpha_ramp = nodes.new("ShaderNodeValToRGB")
        alpha_ramp.location = (480, -440)
        alpha_ramp.color_ramp.elements[0].position = 0.34
        alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        alpha_ramp.color_ramp.elements[1].position = 0.44
        alpha_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        links.new(d_eff, alpha_ramp.inputs["Fac"])

        transp = nodes.new("ShaderNodeBsdfTransparent")
        transp.location = (780, -160)

        cutout_sh = nodes.new("ShaderNodeMixShader")
        cutout_sh.location = (1040, 0)
        links.new(alpha_ramp.outputs["Color"], cutout_sh.inputs["Fac"])
        links.new(transp.outputs["BSDF"], cutout_sh.inputs[1])
        links.new(leaf_mix_sh.outputs["Shader"], cutout_sh.inputs[2])
        links.new(cutout_sh.outputs["Shader"], out.inputs["Surface"])
    else:
        links.new(leaf_mix_sh.outputs["Shader"], out.inputs["Surface"])

    return mat


def create_baltic_pine_foliage_material(name="Mat_Baltic_Pine_Foliage") -> bpy.types.Material:
    """Sunlit boreal Scots pine evergreen bough foliage (rich emerald-pine tones matching real summer SPb parks)."""
    return _build_foliage_canopy_material(
        name=name,
        col_shadow=(0.024, 0.068, 0.020, 1.0),
        col_mid=(0.056, 0.135, 0.036, 1.0),
        col_tip=(0.112, 0.205, 0.058, 1.0),
        coarse_scale=1.6,
        fine_scale=22.0,
        bump_strength=0.54,
        ss_weight=0.24,
        leaf_alpha_cutout=True,
        translucency_fac=0.24,
    )


def create_baltic_birch_foliage_material(name="Mat_Baltic_Birch_Foliage") -> bpy.types.Material:
    """Vibrant sunlit Baltic birch, linden & maple summer foliage (matches real sunny Park 300-letiya drone & street photos!)."""
    return _build_foliage_canopy_material(
        name=name,
        col_shadow=(0.050, 0.120, 0.022, 1.0),
        col_mid=(0.125, 0.265, 0.045, 1.0),
        col_tip=(0.245, 0.395, 0.075, 1.0),
        coarse_scale=1.3,
        fine_scale=18.0,
        bump_strength=0.50,
        ss_weight=0.28,
        leaf_alpha_cutout=True,
        translucency_fac=0.30,
    )


def create_wetland_reed_foliage_material(name="Mat_Yuntolovo_Wetland_Reed") -> bpy.types.Material:
    """Yuntolovo & Baltic coastal marsh peat, sedge & backlit reed-bed macro/micro variation (zero flat olive)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 60)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 0)

    patch_macro = nodes.new("ShaderNodeTexNoise")
    patch_macro.location = (-680, 200)
    patch_macro.inputs["Scale"].default_value = 0.022
    patch_macro.inputs["Detail"].default_value = 5.0
    patch_macro.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], patch_macro.inputs["Vector"])

    r_macro = nodes.new("ShaderNodeValToRGB")
    r_macro.location = (-440, 200)
    r_macro.color_ramp.elements[0].position = 0.36
    r_macro.color_ramp.elements[1].position = 0.64
    links.new(patch_macro.outputs["Fac"], r_macro.inputs["Fac"])

    patch_mid = nodes.new("ShaderNodeTexNoise")
    patch_mid.location = (-680, -20)
    patch_mid.inputs["Scale"].default_value = 0.32
    patch_mid.inputs["Detail"].default_value = 9.0
    patch_mid.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], patch_mid.inputs["Vector"])

    r_mid = nodes.new("ShaderNodeValToRGB")
    r_mid.location = (-440, -20)
    r_mid.color_ramp.elements[0].position = 0.36
    r_mid.color_ramp.elements[1].position = 0.64
    links.new(patch_mid.outputs["Fac"], r_mid.inputs["Fac"])

    reeds = nodes.new("ShaderNodeTexWave")
    reeds.location = (-680, -240)
    reeds.wave_type = "BANDS"
    reeds.bands_direction = "X"
    reeds.inputs["Scale"].default_value = 6.5
    reeds.inputs["Distortion"].default_value = 4.5
    reeds.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], reeds.inputs["Vector"])

    mix_f = _mix_float(nodes, links, 0.48, r_macro.outputs["Color"], r_mid.outputs["Color"], loc=(-200, 120))
    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (40, 160)
    pal.color_ramp.elements[0].position = 0.16
    pal.color_ramp.elements[0].color = (0.045, 0.042, 0.026, 1.0)  # Dark damp coastal peat/humus
    pal.color_ramp.elements[1].position = 0.86
    pal.color_ramp.elements[1].color = (0.23, 0.195, 0.088, 1.0)   # Golden-tan dry Phragmites reeds
    e_sedge = pal.color_ramp.elements.new(0.50)
    e_sedge.color = (0.056, 0.092, 0.030, 1.0)                     # Deep marsh sedge green
    links.new(mix_f, pal.inputs["Fac"])
    links.new(pal.outputs["Color"], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, r_mid.outputs["Color"], 0.72, 0.90, loc=(180, -40)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.20

    bump_h = _mix_float(nodes, links, 0.45, r_mid.outputs["Color"], reeds.outputs["Fac"], loc=(-60, -220))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (200, -200)
    bump.inputs["Strength"].default_value = 0.46
    bump.inputs["Distance"].default_value = 0.05
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Warm sunlit reed translucency
    trans = nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (480, -200)
    links.new(pal.outputs["Color"], trans.inputs["Color"])
    links.new(bump.outputs["Normal"], trans.inputs["Normal"])

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (780, 0)
    mix_sh.inputs["Fac"].default_value = 0.18
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(trans.outputs["BSDF"], mix_sh.inputs[2])

    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_tree_trunk_bark_material(name="Mat_Baltic_Tree_Bark") -> bpy.types.Material:
    """Rough furrowed grey-brown linden/pine & pale silver-birch bark with vertical fissure bump."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    # Species variation per tree location (grey-brown bark vs pale birch pockets)
    species_n = nodes.new("ShaderNodeTexNoise")
    species_n.location = (-600, 200)
    species_n.inputs["Scale"].default_value = 0.22
    species_n.inputs["Detail"].default_value = 3.0
    links.new(geom.outputs["Position"], species_n.inputs["Vector"])

    # Vertically stretched bark ridges
    bark_map = nodes.new("ShaderNodeMapping")
    bark_map.location = (-600, -40)
    bark_map.inputs["Scale"].default_value = (1.6, 1.6, 0.35)
    links.new(geom.outputs["Position"], bark_map.inputs["Vector"])

    bark = nodes.new("ShaderNodeTexNoise")
    bark.location = (-380, -40)
    bark.inputs["Scale"].default_value = 10.0
    bark.inputs["Detail"].default_value = 10.0
    bark.inputs["Roughness"].default_value = 0.82
    links.new(bark_map.outputs["Vector"], bark.inputs["Vector"])

    r_bark = nodes.new("ShaderNodeValToRGB")
    r_bark.location = (-160, -40)
    r_bark.color_ramp.elements[0].position = 0.35
    r_bark.color_ramp.elements[1].position = 0.65
    links.new(bark.outputs["Fac"], r_bark.inputs["Fac"])

    brown_bark = _mix_rgba(nodes, links, r_bark.outputs["Color"], (0.09, 0.07, 0.055, 1.0), (0.24, 0.19, 0.15, 1.0), loc=(40, 60))
    birch_bark = _mix_rgba(nodes, links, r_bark.outputs["Color"], (0.14, 0.13, 0.12, 1.0), (0.52, 0.50, 0.46, 1.0), loc=(40, 200))
    birch_mask = _math_op(nodes, links, "GREATER_THAN", species_n.outputs["Fac"], 0.56, loc=(-160, 200))
    col = _mix_rgba(nodes, links, birch_mask, brown_bark, birch_bark, loc=(210, 120))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, r_bark.outputs["Color"], 0.82, 0.95, loc=(210, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.22

    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -180)
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.035
    links.new(r_bark.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_arena_glow_material(name="Mat_Gazprom_Arena_Cyan_Glow") -> bpy.types.Material:
    """
    Gazprom Arena concealed linear uplight coves under saucer overhang & mast collars (ref_04/ref_04b):
    - Clean brushed anodized silver-blue metallic trim by day (Emission=0.0 for f=1..1265).
    - Rich electric Zenit royal-blue/cyan (0.01, 0.22, 1.0) at twilight/night (2.5 -> 5.5) —
      strictly on slim linear coves, never blowing out into flat pale cyan-white.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-560, 120)
    grain.inputs["Scale"].default_value = 0.25
    grain.inputs["Detail"].default_value = 5.0
    grain.inputs["Roughness"].default_value = 0.60
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    day_col = _mix_rgba(
        nodes, links, grain.outputs["Fac"],
        (0.46, 0.52, 0.60, 1.0),
        (0.58, 0.64, 0.72, 1.0),
        loc=(-180, 140),
    )
    links.new(day_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.58
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.22, 0.32, loc=(-180, 0)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08

    wash = nodes.new("ShaderNodeTexNoise")
    wash.location = (-560, -140)
    wash.inputs["Scale"].default_value = 0.08
    wash.inputs["Detail"].default_value = 3.0
    links.new(geom.outputs["Position"], wash.inputs["Vector"])

    em_col = _mix_rgba(
        nodes, links, wash.outputs["Fac"],
        (0.008, 0.18, 0.96, 1.0),
        (0.015, 0.26, 1.0, 1.0),
        loc=(-120, -140),
    )
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, 2.5), (1355, 5.5), (1440, 5.5)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_gazprom_frosted_etfe_material(
    name: str,
    x_pitch: float = 6.4,
    y_pitch: float = 3.2,
    rib_x_w: float = 0.036,
    rib_y_w: float = 0.044,
    night_em_max: float = 0.08,
) -> bpy.types.Material:
    """
    Shared frosted milky-white / pearl translucent ribbed ETFE/polycarbonate skylight shader
    for BOTH Gazprom Arena sliding barrel wings AND semicircular East/West lunettes (ref_02/05/08/09, 0 TEX_IMAGE):
    - BaseColor ~(0.88, 0.91, 0.94), Roughness 0.32..0.42, ZERO heavy blue glass tint!
    - Balanced Transmission + Translucent BSDF + shadow-ray daylight passthrough so soft bright
      natural daylight floods into the closed stadium bowl just like ref_08.
    - Fine architectural structural purlin rib grid aligned to stadium yaw (-5.5 deg).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1380, 60)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (800, 0)
    bsdf.inputs["IOR"].default_value = 1.44

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    sub_c = nodes.new("ShaderNodeVectorMath")
    sub_c.operation = "SUBTRACT"
    sub_c.location = (-1160, 120)
    links.new(geom.outputs["Position"], sub_c.inputs[0])
    sub_c.inputs[1].default_value = (GAZPROM_ARENA_CENTER_XY[0], GAZPROM_ARENA_CENTER_XY[1], 0.0)

    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (-940, 120)
    rot_map.inputs["Rotation"].default_value = (0.0, 0.0, GAZPROM_ARENA_YAW_RAD)
    links.new(sub_c.outputs["Vector"], rot_map.inputs["Vector"])

    sep_loc = nodes.new("ShaderNodeSeparateXYZ")
    sep_loc.location = (-720, 120)
    links.new(rot_map.outputs["Vector"], sep_loc.inputs["Vector"])

    x_frac = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "DIVIDE", sep_loc.outputs["X"], x_pitch, loc=(-480, 240)), loc=(-300, 240))
    y_frac = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "DIVIDE", sep_loc.outputs["Y"], y_pitch, loc=(-480, 60)), loc=(-300, 60))

    x_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", x_frac, rib_x_w, loc=(-120, 280)),
        _math_op(nodes, links, "LESS_THAN", x_frac, 1.0 - rib_x_w, loc=(-120, 180)),
        loc=(80, 230),
    )
    y_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", y_frac, rib_y_w, loc=(-120, 100)),
        _math_op(nodes, links, "LESS_THAN", y_frac, 1.0 - rib_y_w, loc=(-120, 0)),
        loc=(80, 50),
    )
    foil_mask = _math_op(nodes, links, "MULTIPLY", x_open, y_open, loc=(280, 140))

    # Fine translucent ribbed polycarbonate micro-fluting along barrel axis
    flute_n = nodes.new("ShaderNodeTexWave")
    flute_n.location = (-480, -340)
    flute_n.wave_type = "BANDS"
    flute_n.bands_direction = "Y"
    flute_n.inputs["Scale"].default_value = 3.2
    links.new(rot_map.outputs["Vector"], flute_n.inputs["Vector"])

    foil_noise = nodes.new("ShaderNodeTexNoise")
    foil_noise.location = (-480, -160)
    foil_noise.inputs["Scale"].default_value = 0.05
    foil_noise.inputs["Detail"].default_value = 4.0
    foil_noise.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], foil_noise.inputs["Vector"])

    foil_col = _mix_rgba(
        nodes, links, foil_noise.outputs["Fac"],
        (0.86, 0.89, 0.92, 1.0),
        (0.91, 0.93, 0.96, 1.0),
        loc=(100, -140),
    )
    # Pearl-white structural purlin ribs + frosted milky-white translucent ETFE panels
    base_col = _mix_rgba(nodes, links, foil_mask, (0.64, 0.67, 0.71, 1.0), foil_col, loc=(480, 180))
    links.new(base_col, bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, foil_mask, 0.45, 0.02, loc=(480, 40)), bsdf.inputs["Metallic"])
    foil_r = _mix_float(nodes, links, foil_noise.outputs["Fac"], 0.32, 0.42, loc=(260, -60))
    links.new(_mix_float(nodes, links, foil_mask, 0.38, foil_r, loc=(480, -40)), bsdf.inputs["Roughness"])

    trans = get_principled_socket(bsdf, "Transmission Weight")
    if trans:
        links.new(_mix_float(nodes, links, foil_mask, 0.0, 0.26, loc=(480, -120)), trans)
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True
    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        links.new(_mix_float(nodes, links, foil_mask, 0.0, 0.22, loc=(480, -200)), ss)
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, foil_mask, 0.15, 0.38, loc=(480, -280)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.16
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.50

    rib_h = _mix_float(nodes, links, foil_mask, 1.0, _mix_float(nodes, links, flute_n.outputs["Fac"], 0.15, 0.32, loc=(200, -360)), loc=(420, -360))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (620, -360)
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.03
    links.new(rib_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Restrained dark cool-slate night ambient so upper dome stays dark like ref_04
    em_col = _mix_rgba(nodes, links, foil_mask, (0.01, 0.02, 0.05, 1.0), (0.03, 0.10, 0.28, 1.0), loc=(540, -500))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, night_em_max * 0.5), (1355, night_em_max), (1440, night_em_max)],
    )

    # Strong soft translucent daylight scattering so closed stadium bowl glows bright white inside (ref_08)
    transl = nodes.new("ShaderNodeBsdfTranslucent")
    transl.location = (800, -260)
    links.new(foil_col, transl.inputs["Color"])

    mix_transl = nodes.new("ShaderNodeMixShader")
    mix_transl.location = (1020, 0)
    links.new(_math_op(nodes, links, "MULTIPLY", foil_mask, 0.38, loc=(800, -140)), mix_transl.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_transl.inputs[1])
    links.new(transl.outputs["BSDF"], mix_transl.inputs[2])

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (800, 260)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (1020, 200)
    links.new(_mix_rgba(nodes, links, foil_mask, (0.12, 0.13, 0.15, 1.0), (0.78, 0.81, 0.84, 1.0), loc=(800, 140)), transp.inputs["Color"])

    mix_shadow = nodes.new("ShaderNodeMixShader")
    mix_shadow.location = (1200, 60)
    links.new(lp.outputs["Is Shadow Ray"], mix_shadow.inputs["Fac"])
    links.new(mix_transl.outputs["Shader"], mix_shadow.inputs[1])
    links.new(transp.outputs["BSDF"], mix_shadow.inputs[2])
    links.new(mix_shadow.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_gazprom_etfe_membrane_material(name="Mat_Gazprom_ETFE_Membrane") -> bpy.types.Material:
    """Gazprom Arena frosted milky-white translucent ribbed ETFE retractable barrel wings (ref_02/08/09)."""
    return _build_gazprom_frosted_etfe_material(name=name, x_pitch=6.4, y_pitch=3.2, rib_x_w=0.035, rib_y_w=0.042, night_em_max=0.08)


def create_gazprom_hull_belly_material(name="Mat_Gazprom_Hull_Belly") -> bpy.types.Material:
    """
    Gazprom Arena brushed titanium/galvanized-steel cassette saucer hull & soffit (ref_02/04b/06/09, 0 TEX_IMAGE):
    - Medium-cool brushed metallic cassettes (BaseColor ~(0.42, 0.45, 0.49), Metallic 0.72, Roughness 0.36..0.46)
      with crisp horizontal + vertical rectangular cassette panel relief & AO depth.
    - KILLED uniform blinding baby-blue night self-emission! At night (f>=1310), uses ONLY a very subtle
      bottom-up royal-blue gradient grazing sheen ((0.006, 0.095, 0.95), max strength 0.30, crisp dark seams)
      so real architectural grazing spotlights paint deep royal-blue pools across the real metallic panels (ref_04b).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1260, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (880, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1420, 0)

    _dx, _dy, dz, _rad, ang_01 = _arena_polar_coords(nodes, links, geom.outputs["Position"], loc_x=-1180, loc_y=120)

    # Crisp rectangular cladding cassette grid wrapping smoothly around the curved 96-seg spaceship hull
    u_pan_f = _math_op(nodes, links, "MULTIPLY", ang_01, 240.0, loc=(-420, 280))
    v_pan_f = _math_op(nodes, links, "DIVIDE", dz, 2.2, loc=(-420, 80))
    u_frac = _math_op(nodes, links, "FRACT", u_pan_f, loc=(-240, 280))
    v_frac = _math_op(nodes, links, "FRACT", v_pan_f, loc=(-240, 80))

    u_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", u_frac, 0.032, loc=(-60, 320)),
        _math_op(nodes, links, "LESS_THAN", u_frac, 0.968, loc=(-60, 220)),
        loc=(120, 270),
    )
    v_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", v_frac, 0.036, loc=(-60, 120)),
        _math_op(nodes, links, "LESS_THAN", v_frac, 0.964, loc=(-60, 20)),
        loc=(120, 70),
    )
    panel_mask = _math_op(nodes, links, "MULTIPLY", u_open, v_open, loc=(300, 170))

    # Fine corrugated soffit micro-rib wave (visible on overhanging underside in ref_04b!)
    corrug_w = nodes.new("ShaderNodeTexWave")
    corrug_w.location = (-400, -560)
    corrug_w.wave_type = "BANDS"
    corrug_w.bands_direction = "X"
    corrug_w.inputs["Scale"].default_value = 3.6
    links.new(geom.outputs["Position"], corrug_w.inputs["Vector"])

    # Per-panel metallic tone micro-variation
    comb_id = nodes.new("ShaderNodeCombineXYZ")
    comb_id.location = (-240, -140)
    links.new(_math_op(nodes, links, "FLOOR", u_pan_f, loc=(-400, -160)), comb_id.inputs["X"])
    links.new(_math_op(nodes, links, "FLOOR", v_pan_f, loc=(-400, -260)), comb_id.inputs["Y"])
    comb_id.inputs["Z"].default_value = 9.0

    wn_pan = nodes.new("ShaderNodeTexWhiteNoise")
    wn_pan.noise_dimensions = "3D"
    wn_pan.location = (-40, -140)
    links.new(comb_id.outputs["Vector"], wn_pan.inputs["Vector"])

    brush = nodes.new("ShaderNodeTexNoise")
    brush.location = (-400, -400)
    brush.inputs["Scale"].default_value = 3.2
    brush.inputs["Detail"].default_value = 10.0
    brush.inputs["Roughness"].default_value = 0.74
    links.new(geom.outputs["Position"], brush.inputs["Vector"])

    pan_tone = _mix_rgba(
        nodes, links, _mix_float(nodes, links, 0.35, wn_pan.outputs["Value"], brush.outputs["Fac"], loc=(120, -120)),
        (0.38, 0.41, 0.45, 1.0),
        (0.46, 0.49, 0.53, 1.0),
        loc=(300, -40),
    )
    col_raw = _mix_rgba(nodes, links, panel_mask, (0.11, 0.13, 0.16, 1.0), pan_tone, loc=(480, 160))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (300, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (660, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(col_raw, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.50, 0.52, 0.56, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(500, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, panel_mask, 0.48, 0.72, loc=(560, 0)), bsdf.inputs["Metallic"])
    pan_r = _mix_float(nodes, links, wn_pan.outputs["Value"], 0.36, 0.46, loc=(380, -140))
    links.new(_mix_float(nodes, links, panel_mask, 0.58, pan_r, loc=(560, -100)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, panel_mask, 0.04, 0.18, loc=(560, -200)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.18

    # Crisp cassette seam + subtle corrugated rib relief
    rib_mix = _mix_float(nodes, links, 0.18, panel_mask, corrug_w.outputs["Fac"], loc=(380, -320))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (620, -300)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.025
    links.new(_mix_float(nodes, links, 0.15, rib_mix, brush.outputs["Fac"], loc=(480, -300)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Subtle directional bottom-up royal-blue grazing sheen (<= 0.30 max, crisp dark cassette seams, ZERO baby-blue blowout!)
    mr_z = nodes.new("ShaderNodeMapRange")
    mr_z.location = (120, -520)
    mr_z.clamp = True
    mr_z.inputs["From Min"].default_value = 18.0
    mr_z.inputs["From Max"].default_value = 46.0
    mr_z.inputs["To Min"].default_value = 1.0
    mr_z.inputs["To Max"].default_value = 0.18
    links.new(dz, mr_z.inputs["Value"])

    graz_fac = _math_op(nodes, links, "MULTIPLY", mr_z.outputs["Result"], panel_mask, loc=(360, -520))
    seam_mod = _mix_rgba(nodes, links, graz_fac, (0.001, 0.014, 0.12, 1.0), (0.008, 0.11, 0.95, 1.0), loc=(580, -520))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(seam_mod, ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, 0.15), (1355, 0.30), (1440, 0.30)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_mast_steel_material(name="Mat_Gazprom_Mast_Steel") -> bpy.types.Material:
    """
    Gazprom Arena 8 inward-leaning single-tube white needle masts (ref_02/ref_04/ref_05):
    - Clean painted satin-white tubular steel ((0.86, 0.88, 0.90), Metallic=0.18, Roughness=0.28) by day.
    - Rich electric royal-blue/cyan night floodlight wash (Z=56..92m, fading cleanly to dark needle tips
      above Z=95..112m, keyframed 0.0 -> 1.2 -> 2.4).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-620, -140)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.90, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.28
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.22
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.12

    mr_lo = nodes.new("ShaderNodeMapRange")
    mr_lo.location = (-360, -80)
    mr_lo.clamp = True
    mr_lo.inputs["From Min"].default_value = 53.0
    mr_lo.inputs["From Max"].default_value = 57.5
    mr_lo.inputs["To Min"].default_value = 0.35
    mr_lo.inputs["To Max"].default_value = 1.0
    links.new(sep_pos.outputs["Z"], mr_lo.inputs["Value"])

    mr_hi = nodes.new("ShaderNodeMapRange")
    mr_hi.location = (-360, -280)
    mr_hi.clamp = True
    mr_hi.inputs["From Min"].default_value = 91.5
    mr_hi.inputs["From Max"].default_value = 97.0
    mr_hi.inputs["To Min"].default_value = 1.0
    mr_hi.inputs["To Max"].default_value = 0.0
    links.new(sep_pos.outputs["Z"], mr_hi.inputs["Value"])

    z_mask = _math_op(nodes, links, "MULTIPLY", mr_lo.outputs["Result"], mr_hi.outputs["Result"], loc=(-120, -180))
    em_col = _mix_rgba(nodes, links, z_mask, (0.0, 0.0, 0.0, 1.0), (0.008, 0.26, 1.0, 1.0), loc=(160, -180))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, 1.2), (1355, 2.4), (1440, 2.4)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_lunette_glass_material(name="Mat_Gazprom_Lunette_Glass") -> bpy.types.Material:
    """
    Gazprom Arena East & West semicircular frosted milky-white translucent ribbed ETFE/polycarbonate
    skylight lunettes (ref_02/ref_05/ref_08/ref_09 — ZERO heavy blue mirror glass tint!).
    """
    return _build_gazprom_frosted_etfe_material(name=name, x_pitch=4.8, y_pitch=2.8, rib_x_w=0.042, rib_y_w=0.048, night_em_max=0.08)


def create_gazprom_nikolsky_stone_material(name="Mat_Gazprom_Nikolsky_Stone") -> bpy.types.Material:
    """
    Warm St. Petersburg cream-limestone neoclassical plaster for the preserved Kirov Ticket
    Pavilions of A.S. Nikolsky (ref_03, 0 TEX_IMAGE):
    - BaseColor ~(0.68, 0.65, 0.56), matte Roughness 0.84 (0.80..0.88), fine stucco micro-grain,
      AO cornice weathering, strictly ZERO self-emission!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (460, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    plaster = nodes.new("ShaderNodeTexNoise")
    plaster.location = (-580, 120)
    plaster.inputs["Scale"].default_value = 2.6
    plaster.inputs["Detail"].default_value = 10.0
    plaster.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], plaster.inputs["Vector"])

    fine = nodes.new("ShaderNodeTexNoise")
    fine.location = (-580, -100)
    fine.inputs["Scale"].default_value = 18.0
    fine.inputs["Detail"].default_value = 12.0
    fine.inputs["Roughness"].default_value = 0.86
    links.new(geom.outputs["Position"], fine.inputs["Vector"])

    r_plaster = nodes.new("ShaderNodeValToRGB")
    r_plaster.location = (-340, 120)
    r_plaster.color_ramp.elements[0].position = 0.36
    r_plaster.color_ramp.elements[1].position = 0.64
    links.new(plaster.outputs["Fac"], r_plaster.inputs["Fac"])

    stucco_col = _mix_rgba(
        nodes, links, r_plaster.outputs["Color"],
        (0.64, 0.61, 0.52, 1.0),
        (0.72, 0.69, 0.60, 1.0),
        loc=(-80, 120),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-80, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90

    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.72
    links.new(stucco_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.58, 0.56, 0.51, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(100, 300)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, fine.outputs["Fac"], 0.80, 0.88, loc=(180, -40)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.28
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, -200)
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.018
    links.new(_mix_float(nodes, links, 0.55, r_plaster.outputs["Color"], fine.outputs["Fac"], loc=(-60, -200)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_sign_blue_material(name="Mat_Gazprom_Sign_Blue") -> bpy.types.Material:
    """Authentic corporate Gazprom blue roof-rim signage (ref_06/ref_09): (0.01, 0.32, 0.78), subtle night backlight 1.8."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)

    bsdf.inputs["Base Color"].default_value = (0.01, 0.32, 0.78, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.22
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.65
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.06
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.04, 0.44, 0.96, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, 0.9), (1355, 1.8), (1440, 1.8)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_sign_white_glow_material(name="Mat_Gazprom_Sign_White_Glow") -> bpy.types.Material:
    """Blazing pure crisp white backlit channel letters '[G-flame] ГАЗПРОМ АРЕНА' (ref_04b: day 0.8 -> night 8.0)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)

    bsdf.inputs["Base Color"].default_value = (0.94, 0.96, 0.98, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.10
    bsdf.inputs["Roughness"].default_value = 0.16
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.50
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.05
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.96, 0.98, 1.0, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.8), (1265, 0.8), (1310, 4.2), (1355, 8.0), (1440, 8.0)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_led_ribbon_material(name="Mat_Gazprom_LED_Ribbon") -> bpy.types.Material:
    """
    Gazprom Arena 360-deg curved LED fascia & pitch-side perimeter broadcast ad-board shader (ref_10, 0 TEX_IMAGE):
    - Vivid full-saturation Zenit cobalt-blue (0.02, 0.28, 0.95) dominant ribbon w/ crisp alternating
      white, sky-blue, and energetic crimson/amber sponsor accent segments + LED scanline pixel grid.
    - Keyframed Emission Strength: day f=1..1265: 2.8 -> twilight/night f=1310..1440: 3.8 (zero pastel washout!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (820, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    _dx, _dy, dz, _rad, ang_01 = _arena_polar_coords(nodes, links, geom.outputs["Position"], loc_x=-1160, loc_y=120)

    # 56 crisp broadcast sponsor segments around the 360 deg bowl + vertical graphic framing
    seg_f = _math_op(nodes, links, "MULTIPLY", ang_01, 56.0, loc=(-400, 260))
    seg_id = _math_op(nodes, links, "FLOOR", seg_f, loc=(-220, 260))
    seg_u = _math_op(nodes, links, "FRACT", seg_f, loc=(-220, 140))
    v_frac = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "DIVIDE", dz, 1.05, loc=(-400, -40)), loc=(-220, -40))

    wn_seg = nodes.new("ShaderNodeTexWhiteNoise")
    wn_seg.noise_dimensions = "1D"
    wn_seg.location = (-40, 260)
    links.new(seg_id, wn_seg.inputs["W"])

    # Dominant full-saturation Zenit cobalt-blue (AgX high-emission calibrated so B*3.2 stays rich deep cobalt!)
    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (160, 260)
    pal.color_ramp.interpolation = "CONSTANT"
    pal.color_ramp.elements[0].position = 0.0
    pal.color_ramp.elements[0].color = (0.002, 0.045, 0.42, 1.0)  # Dominant deep Zenit cobalt blue (54%)
    pal.color_ramp.elements[1].position = 0.91
    pal.color_ramp.elements[1].color = (0.68, 0.15, 0.004, 1.0)   # Energetic amber sponsor accent (9%)
    e_sky = pal.color_ramp.elements.new(0.54)
    e_sky.color = (0.004, 0.16, 0.56, 1.0)                        # Electric sky-blue (16%)
    e_w = pal.color_ramp.elements.new(0.70)
    e_w.color = (0.86, 0.90, 0.96, 1.0)                           # Crisp white sponsor badge (11%)
    e_red = pal.color_ramp.elements.new(0.81)
    e_red.color = (0.62, 0.012, 0.008, 1.0)                       # Vivid crimson sponsor badge (10%)
    links.new(wn_seg.outputs["Value"], pal.inputs["Fac"])

    # Crisp high-contrast horizontal headline typography strokes inside each sponsor segment
    text_bar_v = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", v_frac, 0.30, loc=(-40, 20)),
        _math_op(nodes, links, "LESS_THAN", v_frac, 0.70, loc=(-40, -80)),
        loc=(140, -30),
    )
    text_bar_u = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", seg_u, 0.12, loc=(-40, 140)),
        _math_op(nodes, links, "LESS_THAN", seg_u, 0.88, loc=(140, 100)),
        loc=(280, 100),
    )
    stroke = _math_op(nodes, links, "GREATER_THAN", _math_op(nodes, links, "FRACT", _math_op(nodes, links, "MULTIPLY", seg_u, 14.0, loc=(-40, -180)), loc=(120, -180)), 0.32, loc=(280, -140))
    text_mask = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", text_bar_v, text_bar_u, loc=(420, 40)), stroke, loc=(540, 0))

    # Crisp LED pitch scanline grid
    px_z = _math_op(nodes, links, "GREATER_THAN", _math_op(nodes, links, "FRACT", _math_op(nodes, links, "MULTIPLY", dz, 24.0, loc=(120, -300)), loc=(280, -300)), 0.16, loc=(440, -300))
    px_mod = _mix_float(nodes, links, px_z, 0.78, 1.0, loc=(580, -280))

    # Contrast lettering: white text on colored panels, cobalt text on white sponsor blocks
    is_white_bg = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", wn_seg.outputs["Value"], 0.70, loc=(220, 380)),
        _math_op(nodes, links, "LESS_THAN", wn_seg.outputs["Value"], 0.81, loc=(220, 480)),
        loc=(420, 420),
    )
    txt_col = _mix_rgba(nodes, links, is_white_bg, (0.96, 0.98, 1.0, 1.0), (0.015, 0.18, 0.76, 1.0), loc=(560, 340))
    board_col = _mix_rgba(nodes, links, text_mask, pal.outputs["Color"], txt_col, loc=(660, 160))

    led_final = nodes.new("ShaderNodeMix")
    led_final.data_type = "RGBA"
    led_final.blend_type = "MULTIPLY"
    led_final.location = (720, -40)
    led_final.inputs[0].default_value = 1.0
    links.new(board_col, led_final.inputs[6])
    comb_px = nodes.new("ShaderNodeCombineColor")
    comb_px.location = (580, -160)
    links.new(px_mod, comb_px.inputs["Red"])
    links.new(px_mod, comb_px.inputs["Green"])
    links.new(px_mod, comb_px.inputs["Blue"])
    links.new(comb_px.outputs["Color"], led_final.inputs[7])

    links.new(led_final.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.22
    bsdf.inputs["Metallic"].default_value = 0.06
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(led_final.outputs[2], ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 2.8), (1265, 2.8), (1310, 3.3), (1355, 3.8), (1440, 3.8)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_jumbotron_screen_material(name="Mat_Gazprom_Jumbotron_Screen") -> bpy.types.Material:
    """
    Procedural HD stadium Jumbotron scoreboard screen (ref_07/ref_08/ref_10, 0 TEX_IMAGE):
    - Deep Zenit royal-blue & dark-navy split broadcast graphic: crisp white/sky-blue left crest panel,
      dark-navy center score & clock digits, right broadcast telemetry/graphic panel, electric cyan
      bottom ticker strip, and fine LED pixel pitch scanlines.
    - Keyframed Emission Strength: day f=1..1265: 2.2 -> night f=1355..1440: 3.2 (zero blocky pale stripes!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1220, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (840, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1240, 0)

    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-1020, 0)
    links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Generated [0..1] maps cleanly across each rectangular 16:9 jumbotron screen regardless of yaw
    u_raw = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "ADD", sep.outputs["X"], sep.outputs["Y"], loc=(-800, 160)), loc=(-620, 160))
    v_raw = sep.outputs["Z"]

    # Split broadcast scoreboard layout matching ref_07 & ref_10
    is_left_crest = _math_op(nodes, links, "LESS_THAN", u_raw, 0.21, loc=(-380, 260))
    is_score_col = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", u_raw, 0.22, loc=(-380, 140)),
        _math_op(nodes, links, "LESS_THAN", u_raw, 0.40, loc=(-380, 40)),
        loc=(-180, 90),
    )
    is_ticker = _math_op(nodes, links, "LESS_THAN", v_raw, 0.15, loc=(-380, -120))

    # Crisp split home/away white score blocks (top half + lower-mid half inside score column)
    sc_u_in = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", u_raw, 0.26, loc=(-180, -180)),
        _math_op(nodes, links, "LESS_THAN", u_raw, 0.36, loc=(-180, -280)),
        loc=(20, -220),
    )
    sc_v1 = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", v_raw, 0.56, loc=(-180, -380)),
        _math_op(nodes, links, "LESS_THAN", v_raw, 0.80, loc=(-180, -480)),
        loc=(20, -420),
    )
    sc_v2 = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", v_raw, 0.24, loc=(-180, -580)),
        _math_op(nodes, links, "LESS_THAN", v_raw, 0.48, loc=(-180, -680)),
        loc=(20, -620),
    )
    score_digit = _math_op(nodes, links, "MULTIPLY", sc_u_in, _math_op(nodes, links, "MAXIMUM", sc_v1, sc_v2, loc=(200, -500)), loc=(360, -240))

    # Fine right-panel broadcast graphic headline + sub-line bars inside deep royal-blue panel
    r_u = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", u_raw, 0.46, loc=(0, 40)),
        _math_op(nodes, links, "LESS_THAN", u_raw, 0.92, loc=(0, -60)),
        loc=(180, -10),
    )
    r_v = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", v_raw, 0.46, loc=(0, -760)),
        _math_op(nodes, links, "LESS_THAN", v_raw, 0.62, loc=(0, -860)),
        loc=(180, -800),
    )
    r_strokes = _math_op(nodes, links, "GREATER_THAN", _math_op(nodes, links, "FRACT", _math_op(nodes, links, "MULTIPLY", u_raw, 22.0, loc=(180, -940)), loc=(340, -940)), 0.30, loc=(500, -940))
    right_headline = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", r_u, r_v, loc=(340, -720)), r_strokes, loc=(520, -720))

    # Fine HD LED pixel-pitch scanlines (64 rows across screen height)
    px_line = _math_op(nodes, links, "GREATER_THAN", _math_op(nodes, links, "FRACT", _math_op(nodes, links, "MULTIPLY", v_raw, 64.0, loc=(340, -380)), loc=(500, -380)), 0.18, loc=(640, -380))
    px_scale = _mix_float(nodes, links, px_line, 0.80, 1.0, loc=(660, -520))

    c0 = _mix_rgba(nodes, links, is_left_crest, (0.012, 0.075, 0.44, 1.0), (0.86, 0.91, 0.97, 1.0), loc=(80, 260))
    c1 = _mix_rgba(nodes, links, is_score_col, c0, (0.008, 0.032, 0.18, 1.0), loc=(280, 220))
    c2 = _mix_rgba(nodes, links, score_digit, c1, (0.95, 0.98, 1.0, 1.0), loc=(460, 160))
    c3 = _mix_rgba(nodes, links, right_headline, c2, (0.92, 0.96, 1.0, 1.0), loc=(580, 100))
    c_raw = _mix_rgba(nodes, links, is_ticker, c3, (0.02, 0.48, 0.96, 1.0), loc=(680, 40))

    comb_px = nodes.new("ShaderNodeCombineColor")
    comb_px.location = (660, -240)
    links.new(px_scale, comb_px.inputs["Red"])
    links.new(px_scale, comb_px.inputs["Green"])
    links.new(px_scale, comb_px.inputs["Blue"])

    c_mult = nodes.new("ShaderNodeMix")
    c_mult.data_type = "RGBA"
    c_mult.blend_type = "MULTIPLY"
    c_mult.location = (740, -100)
    c_mult.inputs[0].default_value = 1.0
    links.new(c_raw, c_mult.inputs[6])
    links.new(comb_px.outputs["Color"], c_mult.inputs[7])

    links.new(c_mult.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Metallic"].default_value = 0.04
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(c_mult.outputs[2], ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 2.2), (1265, 2.2), (1310, 2.8), (1355, 3.2), (1440, 3.2)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_vip_lounge_glass_material(name="Mat_Gazprom_VIP_Lounge_Glass") -> bpy.types.Material:
    """
    Gazprom Arena 2-level VIP skybox curtain glazing (ref_07/ref_10, 0 TEX_IMAGE):
    - Deep dark-tinted reflective architectural glazing (BaseColor (0.03, 0.04, 0.06), Roughness 0.08,
      Coat Weight 1.0) separated by crisp dark vertical mullions.
    - Subtle warm interior lounge ceiling pools (1.0, 0.82, 0.56) concentrated near the upper ceiling
      zone of each separated suite bay (Emission 0.35 day -> 0.80 night — ZERO flat beige cardboard!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (800, 0)
    bsdf.inputs["IOR"].default_value = 1.52

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    _dx, _dy, dz, _rad, ang_01 = _arena_polar_coords(nodes, links, geom.outputs["Position"], loc_x=-1160, loc_y=120)

    # 180 vertical VIP skybox window bays around perimeter + 2 horizontal suite levels
    bay_f = _math_op(nodes, links, "MULTIPLY", ang_01, 180.0, loc=(-380, 260))
    bay_frac = _math_op(nodes, links, "FRACT", bay_f, loc=(-200, 260))
    flr_frac = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "DIVIDE", dz, 3.0, loc=(-380, 60)), loc=(-200, 60))

    mull_u = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", bay_frac, 0.065, loc=(-20, 300)),
        _math_op(nodes, links, "LESS_THAN", bay_frac, 0.935, loc=(-20, 200)),
        loc=(160, 250),
    )
    mull_v = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", flr_frac, 0.14, loc=(-20, 100)),
        _math_op(nodes, links, "LESS_THAN", flr_frac, 0.90, loc=(-20, 0)),
        loc=(160, 50),
    )
    glass_mask = _math_op(nodes, links, "MULTIPLY", mull_u, mull_v, loc=(340, 150))

    # Warm interior ceiling downlight pools localized to upper suite ceiling zone (flr_frac 0.58..0.88)
    ceil_pool = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", flr_frac, 0.58, loc=(-20, -280)),
        _math_op(nodes, links, "LESS_THAN", flr_frac, 0.88, loc=(-20, -380)),
        loc=(160, -320),
    )
    # Suite-by-suite warm hospitality occupancy modulation (every 4 bays = 1 luxury skybox suite)
    suite_id = _math_op(nodes, links, "FLOOR", _math_op(nodes, links, "DIVIDE", bay_f, 4.0, loc=(-380, -140)), loc=(-200, -140))
    wn_suite = nodes.new("ShaderNodeTexWhiteNoise")
    wn_suite.noise_dimensions = "1D"
    wn_suite.location = (-20, -140)
    links.new(suite_id, wn_suite.inputs["W"])
    suite_dim = _mix_float(nodes, links, wn_suite.outputs["Value"], 0.18, 1.0, loc=(180, -140))
    bay_pool_v = _mix_float(nodes, links, ceil_pool, 0.15, 1.0, loc=(340, -300))

    base_col = _mix_rgba(nodes, links, glass_mask, (0.025, 0.028, 0.035, 1.0), (0.030, 0.040, 0.060, 1.0), loc=(540, 180))
    links.new(base_col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, glass_mask, 0.72, 0.08, loc=(540, 40)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, glass_mask, 0.34, 0.08, loc=(540, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(glass_mask, cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        links.new(_mix_float(nodes, links, glass_mask, 0.42, 0.85, loc=(540, -120)), spec)

    glow_fac = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", glass_mask, suite_dim, loc=(440, -180)), bay_pool_v, loc=(540, -260))
    em_col = _mix_rgba(nodes, links, glow_fac, (0.0, 0.0, 0.0, 1.0), (1.0, 0.82, 0.56, 1.0), loc=(640, -260))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.35), (1265, 0.35), (1310, 0.60), (1355, 0.80), (1440, 0.80)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_goal_net_material(name="Mat_Gazprom_Goal_Net") -> bpy.types.Material:
    """
    Crisp procedural see-through white FIFA football goal mesh net (0 TEX_IMAGE):
    - Orientation-invariant 14cm square twine grid on vertical & top goal faces driving Alpha.
    - Base Color=(0.92, 0.93, 0.94), Roughness=0.72.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1120, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (760, 0)
    bsdf.inputs["Base Color"].default_value = (0.92, 0.93, 0.94, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1080, 160)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1080, -80)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    is_horiz = _math_op(nodes, links, "GREATER_THAN", _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["Z"], loc=(-880, -80)), 0.70, loc=(-700, -80))

    # Undistorted horizontal wall tangent u = dot(P, normalize(cross(N, Z)))
    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-880, -260)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-700, -260)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-520, -260)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    def _cord_1d(src_sock, lx, ly):
        fr = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "DIVIDE", src_sock, 0.14, loc=(lx, ly)), loc=(lx + 150, ly))
        dist_edge = _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", fr, 0.5, loc=(lx + 300, ly)), loc=(lx + 450, ly))
        return _math_op(nodes, links, "GREATER_THAN", dist_edge, 0.38, loc=(lx + 600, ly))

    cx = _cord_1d(sep_p.outputs["X"], -520, 320)
    cy = _cord_1d(sep_p.outputs["Y"], -520, 180)
    cz = _cord_1d(sep_p.outputs["Z"], -520, 40)
    cu = _cord_1d(vm_d.outputs["Value"], -320, -260)

    net_horiz = _math_op(nodes, links, "MAXIMUM", cx, cy, loc=(280, 240))
    net_vert = _math_op(nodes, links, "MAXIMUM", cz, cu, loc=(280, -80))
    net_cord = _mix_float(nodes, links, is_horiz, net_vert, net_horiz, loc=(460, 60))
    net_alpha = _mix_float(nodes, links, net_cord, 0.06, 0.88, loc=(600, 60))

    al = get_principled_socket(bsdf, "Alpha")
    if al:
        links.new(net_alpha, al)

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_interior_truss_white_material(name="Mat_Gazprom_Interior_Truss_White") -> bpy.types.Material:
    """
    Structural painted white tubular steel for Gazprom Arena interior Warren roof trusses
    & retractable wing arch ribs (ref_07/ref_08/ref_10):
    - Base Color=(0.84, 0.86, 0.88), Metallic=0.22, Roughness=0.36, AO joint depth.
    - Subtle Gazprom royal-blue architectural uplight tint at night (day=0.0 -> night=0.28).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (460, 0)

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-160, 180)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90

    col = _mix_rgba(nodes, links, ao.outputs["AO"], (0.58, 0.62, 0.68, 1.0), (0.84, 0.86, 0.88, 1.0), loc=(140, 160))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.36
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.18
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.08, 0.36, 1.0, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, 0.14), (1355, 0.28), (1440, 0.28)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_piterland_dome_material(name="Mat_Piterland_Dome_White") -> bpy.types.Material:
    """Piterland waterpark segmented white geodesic dome with soft warm interior evening glow."""
    return create_simple_principled(
        name=name,
        color=(0.78, 0.80, 0.82, 1.0),
        metallic=0.12,
        roughness=0.28,
        transmission=0.18,
        emission_color=(1.0, 0.84, 0.58, 1.0),
        emission_strength=0.0,
    )


def create_waterfront_step_cove_led_material(name="Mat_Waterfront_Step_Cove_LED") -> bpy.types.Material:
    """Warm 3000K golden-amber linear cove lighting tucked beneath waterfront step risers."""
    return create_simple_principled(
        name=name,
        color=(1.0, 0.82, 0.52, 1.0),
        metallic=0.0,
        roughness=0.22,
        emission_color=(1.0, 0.74, 0.36, 1.0),
        emission_strength=0.0,
    )


def create_railway_ballast_material(name="Mat_Sestroretsk_Railway_Ballast") -> bpy.types.Material:
    """Crushed dark grey-brown granite railway ballast & sleeper bed."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (580, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-620, 0)

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-360, 40)
    vor.inputs["Scale"].default_value = 18.0
    links.new(geom.outputs["Position"], vor.inputs["Vector"])

    col = _mix_rgba(nodes, links, vor.outputs["Distance"], (0.14, 0.13, 0.12, 1.0), (0.28, 0.25, 0.22, 1.0), loc=(-40, 80))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88

    bump = nodes.new("ShaderNodeBump")
    bump.location = (20, -140)
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.04
    links.new(vor.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_urban_ground_distant_material(name="Mat_SPB_Urban_Ground_Distant") -> bpy.types.Material:
    """Multi-scale St. Petersburg urban paving, asphalt drives, courtyards & muted park earth (zero flat plastic)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (840, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 0)

    macro = nodes.new("ShaderNodeTexNoise")
    macro.location = (-680, 200)
    macro.inputs["Scale"].default_value = 0.0085
    macro.inputs["Detail"].default_value = 5.0
    macro.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], macro.inputs["Vector"])

    r_macro = nodes.new("ShaderNodeValToRGB")
    r_macro.location = (-440, 200)
    r_macro.color_ramp.elements[0].position = 0.36
    r_macro.color_ramp.elements[1].position = 0.64
    links.new(macro.outputs["Fac"], r_macro.inputs["Fac"])

    mid = nodes.new("ShaderNodeTexNoise")
    mid.location = (-680, -20)
    mid.inputs["Scale"].default_value = 0.065
    mid.inputs["Detail"].default_value = 8.0
    mid.inputs["Roughness"].default_value = 0.74
    links.new(geom.outputs["Position"], mid.inputs["Vector"])

    r_mid = nodes.new("ShaderNodeValToRGB")
    r_mid.location = (-440, -20)
    r_mid.color_ramp.elements[0].position = 0.36
    r_mid.color_ramp.elements[1].position = 0.64
    links.new(mid.outputs["Fac"], r_mid.inputs["Fac"])

    detail = nodes.new("ShaderNodeTexNoise")
    detail.location = (-680, -240)
    detail.inputs["Scale"].default_value = 0.65
    detail.inputs["Detail"].default_value = 10.0
    detail.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], detail.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-20, 160)
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.11, 0.11, 0.115, 1.0)  # Urban asphalt drives
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.09, 0.11, 0.068, 1.0)  # Muted Baltic courtyard turf/earth
    e_mid = ramp.color_ramp.elements.new(0.54)
    e_mid.color = (0.22, 0.215, 0.205, 1.0)  # Weathered concrete & paving slabs
    links.new(_mix_float(nodes, links, 0.45, r_macro.outputs["Color"], r_mid.outputs["Color"], loc=(-220, 120)), ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, detail.outputs["Fac"], 0.76, 0.92, loc=(180, -40)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.28

    bump = nodes.new("ShaderNodeBump")
    bump.location = (200, -200)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.06
    links.new(_mix_float(nodes, links, 0.50, r_mid.outputs["Color"], detail.outputs["Fac"], loc=(-60, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_harbor_reclamation_gravel_material(name="Mat_Harbor_Reclamation_Gravel") -> bpy.types.Material:
    """Graded coastal sand-gravel & crushed granite reclamation surface for the NW harbor neck."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, 0)

    macro = nodes.new("ShaderNodeTexNoise")
    macro.location = (-500, 120)
    macro.inputs["Scale"].default_value = 0.04
    macro.inputs["Detail"].default_value = 5.0
    macro.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], macro.inputs["Vector"])

    gravel = nodes.new("ShaderNodeTexVoronoi")
    gravel.location = (-500, -120)
    gravel.inputs["Scale"].default_value = 16.0
    links.new(geom.outputs["Position"], gravel.inputs["Vector"])

    blend_col = _mix_rgba(
        nodes, links, 0.42,
        _mix_rgba(nodes, links, macro.outputs["Fac"], (0.28, 0.26, 0.24, 1.0), (0.44, 0.41, 0.37, 1.0), loc=(-220, 120)),
        _mix_rgba(nodes, links, gravel.outputs["Distance"], (0.24, 0.23, 0.22, 1.0), (0.48, 0.45, 0.41, 1.0), loc=(-220, -60)),
        loc=(40, 80),
    )
    links.new(blend_col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, macro.outputs["Fac"], 0.72, 0.90, loc=(40, -60)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (100, -180)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.03
    links.new(gravel.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_terrain_biome_grass_material(name="Mat_Terrain_Biome_Grass") -> bpy.types.Material:
    """
    Muted Baltic pine-forest edge, coastal meadow & moorland macro-variation for >2km
    terrain planes (replaces flat bright-green turf on distant aerial horizon).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    n_macro = nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-600, 160)
    n_macro.inputs["Scale"].default_value = 0.0042
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    r_macro = nodes.new("ShaderNodeValToRGB")
    r_macro.location = (-360, 160)
    r_macro.color_ramp.elements[0].position = 0.36
    r_macro.color_ramp.elements[1].position = 0.64
    links.new(n_macro.outputs["Fac"], r_macro.inputs["Fac"])

    n_mid = nodes.new("ShaderNodeTexNoise")
    n_mid.location = (-600, -40)
    n_mid.inputs["Scale"].default_value = 0.028
    n_mid.inputs["Detail"].default_value = 8.0
    n_mid.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], n_mid.inputs["Vector"])

    r_mid = nodes.new("ShaderNodeValToRGB")
    r_mid.location = (-360, -40)
    r_mid.color_ramp.elements[0].position = 0.36
    r_mid.color_ramp.elements[1].position = 0.64
    links.new(n_mid.outputs["Fac"], r_mid.inputs["Fac"])

    n_fine = nodes.new("ShaderNodeTexNoise")
    n_fine.location = (-600, -240)
    n_fine.inputs["Scale"].default_value = 0.42
    n_fine.inputs["Detail"].default_value = 10.0
    n_fine.inputs["Roughness"].default_value = 0.84
    links.new(geom.outputs["Position"], n_fine.inputs["Vector"])

    mix_macro = _mix_float(nodes, links, 0.46, r_macro.outputs["Color"], r_mid.outputs["Color"], loc=(-140, 80))
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (60, 120)
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = (0.020, 0.038, 0.016, 1.0)  # Deep Baltic spruce/pine canopy
    ramp.color_ramp.elements[1].position = 0.86
    ramp.color_ramp.elements[1].color = (0.082, 0.090, 0.042, 1.0)  # Coastal moss & dry meadow
    e_mid = ramp.color_ramp.elements.new(0.48)
    e_mid.color = (0.040, 0.062, 0.024, 1.0)  # Muted northern woodland floor
    links.new(mix_macro, ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, n_fine.outputs["Fac"], 0.86, 0.96, loc=(120, -60)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.16

    bump = nodes.new("ShaderNodeBump")
    bump.location = (140, -200)
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.12
    links.new(_mix_float(nodes, links, 0.55, r_mid.outputs["Color"], n_fine.outputs["Fac"], loc=(-80, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_terrain_biome_forest_floor_material(name="Mat_Terrain_Biome_Forest_Floor") -> bpy.types.Material:
    """Boreal forest moss, fallen pine needles & woodland humus at 0.5m + 5m + 40m scales."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    n_40m = nodes.new("ShaderNodeTexNoise")
    n_40m.location = (-680, 180)
    n_40m.inputs["Scale"].default_value = 0.025
    n_40m.inputs["Detail"].default_value = 3.0
    links.new(geom.outputs["Position"], n_40m.inputs["Vector"])

    n_5m = nodes.new("ShaderNodeTexNoise")
    n_5m.location = (-680, 0)
    n_5m.inputs["Scale"].default_value = 0.20
    n_5m.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], n_5m.inputs["Vector"])

    n_05m = nodes.new("ShaderNodeTexNoise")
    n_05m.location = (-680, -180)
    n_05m.inputs["Scale"].default_value = 2.0
    n_05m.inputs["Detail"].default_value = 8.0
    n_05m.inputs["Roughness"].default_value = 0.76
    links.new(geom.outputs["Position"], n_05m.inputs["Vector"])

    mix_macro = _mix_float(nodes, links, 0.45, n_40m.outputs["Fac"], n_5m.outputs["Fac"], loc=(-400, 90))
    mix_all = _mix_float(nodes, links, 0.40, mix_macro, n_05m.outputs["Fac"], loc=(-200, 40))

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (20, 120)
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = (0.038, 0.078, 0.028, 1.0)  # Deep boreal moss
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.115, 0.082, 0.044, 1.0)  # Fallen pine needles
    e_mid = ramp.color_ramp.elements.new(0.55)
    e_mid.color = (0.058, 0.056, 0.034, 1.0)  # Woodland soil & humus
    links.new(mix_all, ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, n_05m.outputs["Fac"], 0.84, 0.94, loc=(120, -40)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.65, n_5m.outputs["Fac"], n_05m.outputs["Fac"], loc=(-80, -180))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (160, -180)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.05
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_brick_industrial_tpk_material(name="Mat_Brick_Industrial_TPK") -> bpy.types.Material:
    """Warm beige/ochre industrial running-bond masonry for 70MW TPK Energy Center & 110kV Substation."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-760, 120)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-760, -100)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-580, -100)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-400, -100)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-220, 80)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_pos.outputs["Z"], comb_uv.inputs["Y"])

    brick = nodes.new("ShaderNodeTexBrick")
    brick.location = (-20, 120)
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.36
    brick.inputs["Row Height"].default_value = 0.12
    brick.inputs["Mortar Size"].default_value = 0.015
    brick.inputs["Mortar Smooth"].default_value = 0.12
    brick.inputs["Color1"].default_value = (0.54, 0.44, 0.32, 1.0)
    brick.inputs["Color2"].default_value = (0.45, 0.35, 0.24, 1.0)
    brick.inputs["Mortar"].default_value = (0.26, 0.23, 0.20, 1.0)
    links.new(comb_uv.outputs["Vector"], brick.inputs["Vector"])

    weather = nodes.new("ShaderNodeTexNoise")
    weather.location = (-220, -160)
    weather.inputs["Scale"].default_value = 0.25
    weather.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], weather.inputs["Vector"])

    col = _mix_rgba(nodes, links, 0.20, brick.outputs["Color"], _mix_rgba(nodes, links, weather.outputs["Fac"], (0.36, 0.29, 0.22, 1.0), (0.58, 0.48, 0.36, 1.0), loc=(0, -140)), loc=(220, 100))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, weather.outputs["Fac"], 0.72, 0.86, loc=(220, -40)), bsdf.inputs["Roughness"])

    brick_mask = _math_op(nodes, links, "SUBTRACT", 1.0, brick.outputs["Fac"], loc=(120, -220))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -220)
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.018
    links.new(brick_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_travertine_warm_material(name="Mat_Travertine_Warm") -> bpy.types.Material:
    """Warm honed limestone/travertine ashlar cladding & pilasters for Lakhta Plaza residences."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-740, 120)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-740, -80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-560, -80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-380, -80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-200, 80)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_pos.outputs["Z"], comb_uv.inputs["Y"])

    ashlar = nodes.new("ShaderNodeTexBrick")
    ashlar.location = (0, 140)
    ashlar.offset = 0.5
    ashlar.inputs["Scale"].default_value = 1.0
    ashlar.inputs["Brick Width"].default_value = 1.4
    ashlar.inputs["Row Height"].default_value = 0.7
    ashlar.inputs["Mortar Size"].default_value = 0.014
    ashlar.inputs["Mortar Smooth"].default_value = 0.1
    ashlar.inputs["Color1"].default_value = (0.56, 0.52, 0.45, 1.0)
    ashlar.inputs["Color2"].default_value = (0.48, 0.44, 0.38, 1.0)
    ashlar.inputs["Mortar"].default_value = (0.24, 0.22, 0.19, 1.0)
    links.new(comb_uv.outputs["Vector"], ashlar.inputs["Vector"])

    vein_map = nodes.new("ShaderNodeMapping")
    vein_map.location = (-400, -240)
    vein_map.inputs["Scale"].default_value = (0.55, 0.55, 2.4)
    links.new(geom.outputs["Position"], vein_map.inputs["Vector"])

    vein = nodes.new("ShaderNodeTexNoise")
    vein.location = (-200, -240)
    vein.inputs["Scale"].default_value = 3.2
    vein.inputs["Detail"].default_value = 10.0
    vein.inputs["Roughness"].default_value = 0.80
    links.new(vein_map.outputs["Vector"], vein.inputs["Vector"])

    stone_grain = nodes.new("ShaderNodeTexNoise")
    stone_grain.location = (-200, -400)
    stone_grain.inputs["Scale"].default_value = 18.0
    stone_grain.inputs["Detail"].default_value = 12.0
    stone_grain.inputs["Roughness"].default_value = 0.86
    links.new(geom.outputs["Position"], stone_grain.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (20, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.85

    stone_base = _mix_rgba(nodes, links, 0.34, ashlar.outputs["Color"], _mix_rgba(nodes, links, vein.outputs["Fac"], (0.44, 0.40, 0.34, 1.0), (0.60, 0.56, 0.48, 1.0), loc=(20, -140)), loc=(180, 120))
    ao_col = nodes.new("ShaderNodeMix")
    ao_col.data_type = "RGBA"
    ao_col.blend_type = "MULTIPLY"
    ao_col.location = (300, 140)
    ao_col.inputs[0].default_value = 0.72
    links.new(stone_base, ao_col.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.56, 0.54, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(180, 300)), ao_col.inputs[7])
    links.new(ao_col.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, stone_grain.outputs["Fac"], 0.56, 0.78, loc=(220, -40)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.34

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, ashlar.outputs["Fac"], loc=(20, -280))
    grain_mix = _mix_float(nodes, links, 0.55, vein.outputs["Fac"], stone_grain.outputs["Fac"], loc=(20, -380))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -220)
    bump.inputs["Strength"].default_value = 0.26
    bump.inputs["Distance"].default_value = 0.02
    links.new(_mix_float(nodes, links, 0.38, slab_mask, grain_mix, loc=(120, -260)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_aluminum_louver_material(name="Mat_Aluminum_Louver") -> bpy.types.Material:
    """Anodized silver-slate horizontal acoustic & HVAC louver blades for energy/mechanical plants."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, 0)

    louvers = nodes.new("ShaderNodeTexWave")
    louvers.location = (-440, 100)
    louvers.wave_type = "BANDS"
    louvers.bands_direction = "Z"
    louvers.wave_profile = "SAW"
    louvers.inputs["Scale"].default_value = 6.5
    louvers.inputs["Distortion"].default_value = 0.0
    links.new(geom.outputs["Position"], louvers.inputs["Vector"])

    blade_ramp = nodes.new("ShaderNodeValToRGB")
    blade_ramp.location = (-180, 100)
    blade_ramp.color_ramp.elements[0].position = 0.36
    blade_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    blade_ramp.color_ramp.elements[1].position = 0.56
    blade_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(louvers.outputs["Fac"], blade_ramp.inputs["Fac"])

    col = _mix_rgba(nodes, links, blade_ramp.outputs["Color"], (0.045, 0.052, 0.060, 1.0), (0.38, 0.41, 0.44, 1.0), loc=(90, 120))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, blade_ramp.outputs["Color"], 0.35, 0.86, loc=(90, 0)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, blade_ramp.outputs["Color"], 0.62, 0.24, loc=(90, -90)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -210)
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.03
    links.new(louvers.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_woven_ripstop_flag_material(name: str, band_colors: list, add_ussr_emblem: bool = False) -> bpy.types.Material:
    """
    Cinema-grade UV-mapped ([0,1]^2) ripstop nylon flag material:
    - Exact 1:1:1 horizontal bands (or solid crimson for USSR) with stitched seam grooves at v=1/3, 2/3.
    - High-frequency warp/weft & ripstop grid micro-bump, satin cloth sheen, and backlit translucency.
    - Optional exact mathematical UV-space Golden Hammer, Sickle & outlined 5-Pointed Star in canton.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1380, 0)
    sep_uv = nodes.new("ShaderNodeSeparateXYZ")
    sep_uv.location = (-1180, 120)
    links.new(tc.outputs["UV"], sep_uv.inputs["Vector"])
    u = sep_uv.outputs["X"]
    v = sep_uv.outputs["Y"]

    # Base stripe color + stitched seam mask
    if len(band_colors) == 3:
        # v in [0..1/3]=bottom, [1/3..2/3]=middle, [2/3..1]=top
        c_bot, c_mid, c_top = band_colors
        is_mid_or_top = _math_op(nodes, links, "GREATER_THAN", v, 0.33333, loc=(-920, 260))
        is_top = _math_op(nodes, links, "GREATER_THAN", v, 0.66667, loc=(-920, 160))
        col_bm = _mix_rgba(nodes, links, is_mid_or_top, c_bot, c_mid, loc=(-680, 260))
        stripe_col = _mix_rgba(nodes, links, is_top, col_bm, c_top, loc=(-460, 220))

        # Stitched seam lines at v=1/3 and v=2/3 (width ~0.004)
        s1 = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", v, 0.33333, loc=(-920, 20)), loc=(-760, 20)), 0.0038, loc=(-600, 20))
        s2 = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", v, 0.66667, loc=(-920, -80)), loc=(-760, -80)), 0.0038, loc=(-600, -80))
        seam_mask = _math_op(nodes, links, "MAXIMUM", s1, s2, loc=(-420, -20))
    else:
        stripe_col = band_colors[0]
        seam_mask = None

    emblem_mask = None
    if add_ussr_emblem:
        # Isotropic 3:2 physical coords centered on Hammer & Sickle at (u=0.18, v=0.705)
        px = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", u, 0.18, loc=(-980, -220)), 1.5, loc=(-820, -220))
        py = _math_op(nodes, links, "SUBTRACT", v, 0.705, loc=(-820, -320))

        # 1. Exact 5-Pointed Gold-Outlined Red Star centered at (px=0, py=0.145) -> v=0.850
        py_s = _math_op(nodes, links, "SUBTRACT", py, 0.145, loc=(-660, -320))
        r_s = _math_op(
            nodes, links, "SQRT",
            _math_op(
                nodes, links, "ADD",
                _math_op(nodes, links, "POWER", px, 2.0, loc=(-520, -220)),
                _math_op(nodes, links, "POWER", py_s, 2.0, loc=(-520, -320)),
                loc=(-360, -260),
            ),
            loc=(-220, -260),
        )
        ang = _math_op(nodes, links, "ARCTAN2", px, py_s, loc=(-520, -440))
        twopi5 = 1.25663706
        pi5 = 0.62831853
        ang_shift = _math_op(nodes, links, "ADD", ang, pi5 + 6.2831853, loc=(-360, -440))
        sector = _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", _math_op(nodes, links, "MODULO", ang_shift, twopi5, loc=(-200, -440)), pi5, loc=(-40, -440)), loc=(120, -440))
        star_edge = _math_op(
            nodes, links, "MULTIPLY", r_s,
            _math_op(
                nodes, links, "ADD",
                _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SINE", sector, loc=(260, -380)), 0.9510565, loc=(400, -380)),
                _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "COSINE", sector, loc=(260, -480)), 0.3090170, loc=(400, -480)),
                loc=(540, -420),
            ),
            loc=(680, -360),
        )
        star_outer = _math_op(nodes, links, "LESS_THAN", star_edge, 0.01298, loc=(820, -320))
        star_inner = _math_op(nodes, links, "GREATER_THAN", star_edge, 0.00880, loc=(820, -420))
        star_gold = _math_op(nodes, links, "MULTIPLY", star_outer, star_inner, loc=(960, -360))

        # 2. Hammer (handle along py=-px, head at top-left perpendicular)
        h_along = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", py, px, loc=(-660, -600)), 0.7071068, loc=(-500, -600))
        h_perp = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "ADD", px, py, loc=(-660, -700)), 0.7071068, loc=(-500, -700))

        ham_handle = _math_op(
            nodes, links, "MULTIPLY",
            _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", h_perp, loc=(-320, -700)), 0.0062, loc=(-160, -700)),
            _math_op(
                nodes, links, "MULTIPLY",
                _math_op(nodes, links, "GREATER_THAN", h_along, -0.092, loc=(-320, -560)),
                _math_op(nodes, links, "LESS_THAN", h_along, 0.044, loc=(-320, -630)),
                loc=(-160, -590),
            ),
            loc=(0, -640),
        )
        # Tapered hammer head: upper edge slopes cleanly on left peen (h_perp < -0.014)
        peen_taper = _math_op(
            nodes, links, "ADD", 0.047,
            _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MINIMUM", _math_op(nodes, links, "ADD", h_perp, 0.014, loc=(-320, -820)), 0.0, loc=(-160, -820)), 0.72, loc=(0, -820)),
            loc=(160, -820),
        )
        ham_head = _math_op(
            nodes, links, "MULTIPLY",
            _math_op(
                nodes, links, "MULTIPLY",
                _math_op(nodes, links, "GREATER_THAN", h_perp, -0.036, loc=(-160, -900)),
                _math_op(nodes, links, "LESS_THAN", h_perp, 0.025, loc=(-160, -980)),
                loc=(0, -940),
            ),
            _math_op(
                nodes, links, "MULTIPLY",
                _math_op(nodes, links, "GREATER_THAN", h_along, 0.018, loc=(0, -740)),
                _math_op(nodes, links, "LESS_THAN", h_along, peen_taper, loc=(300, -780)),
                loc=(440, -760),
            ),
            loc=(580, -820),
        )
        hammer_mask = _math_op(nodes, links, "MAXIMUM", ham_handle, ham_head, loc=(720, -720))

        # 3. Sickle (crescent blade via offset circles + diagonal handle along px=py bottom-left)
        c_out = _math_op(
            nodes, links, "SQRT",
            _math_op(
                nodes, links, "ADD",
                _math_op(nodes, links, "POWER", _math_op(nodes, links, "ADD", px, 0.006, loc=(-660, -1080)), 2.0, loc=(-500, -1080)),
                _math_op(nodes, links, "POWER", _math_op(nodes, links, "SUBTRACT", py, 0.006, loc=(-660, -1160)), 2.0, loc=(-500, -1160)),
                loc=(-340, -1120),
            ),
            loc=(-180, -1120),
        )
        c_in = _math_op(
            nodes, links, "SQRT",
            _math_op(
                nodes, links, "ADD",
                _math_op(nodes, links, "POWER", _math_op(nodes, links, "ADD", px, 0.025, loc=(-660, -1260)), 2.0, loc=(-500, -1260)),
                _math_op(nodes, links, "POWER", _math_op(nodes, links, "SUBTRACT", py, 0.015, loc=(-660, -1340)), 2.0, loc=(-500, -1340)),
                loc=(-340, -1300),
            ),
            loc=(-180, -1300),
        )
        crescent_raw = _math_op(
            nodes, links, "MULTIPLY",
            _math_op(nodes, links, "LESS_THAN", c_out, 0.072, loc=(0, -1120)),
            _math_op(nodes, links, "GREATER_THAN", c_in, 0.064, loc=(0, -1300)),
            loc=(160, -1200),
        )
        # Clip crescent tail so bottom-left ends smoothly at the handle collar
        crescent_clip = _math_op(
            nodes, links, "MAXIMUM",
            _math_op(nodes, links, "GREATER_THAN", px, -0.036, loc=(0, -1420)),
            _math_op(nodes, links, "GREATER_THAN", py, 0.025, loc=(0, -1500)),
            loc=(160, -1460),
        )
        crescent_heel = _math_op(nodes, links, "GREATER_THAN", h_perp, -0.056, loc=(160, -1560))
        sickle_blade = _math_op(
            nodes, links, "MULTIPLY", crescent_raw,
            _math_op(nodes, links, "MULTIPLY", crescent_clip, crescent_heel, loc=(320, -1480)),
            loc=(460, -1320),
        )
        # Sickle handle along h_perp (bottom-left to center-left)
        sickle_handle = _math_op(
            nodes, links, "MULTIPLY",
            _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", h_along, loc=(-160, -1620)), 0.0085, loc=(0, -1620)),
            _math_op(
                nodes, links, "MULTIPLY",
                _math_op(nodes, links, "GREATER_THAN", h_perp, -0.096, loc=(0, -1700)),
                _math_op(nodes, links, "LESS_THAN", h_perp, -0.038, loc=(0, -1780)),
                loc=(160, -1740),
            ),
            loc=(460, -1660),
        )
        sickle_mask = _math_op(nodes, links, "MAXIMUM", sickle_blade, sickle_handle, loc=(640, -1460))

        hs_mask = _math_op(nodes, links, "MAXIMUM", hammer_mask, sickle_mask, loc=(820, -1040))
        emblem_mask = _math_op(nodes, links, "MAXIMUM", star_gold, hs_mask, loc=(980, -680))

    # Combine stripe colors, seam stitching shade, and optional USSR golden emblem
    col_final = stripe_col
    if seam_mask is not None:
        if isinstance(stripe_col, tuple):
            col_final = _mix_rgba(nodes, links, seam_mask, stripe_col, (0.28, 0.28, 0.30, 1.0), loc=(-220, 120))
        else:
            seam_dark = nodes.new("ShaderNodeMix")
            seam_dark.data_type = "RGBA"
            seam_dark.blend_type = "MULTIPLY"
            seam_dark.location = (-220, 120)
            links.new(seam_mask, seam_dark.inputs[0])
            links.new(stripe_col, seam_dark.inputs[6])
            seam_dark.inputs[7].default_value = (0.72, 0.72, 0.74, 1.0)
            col_final = seam_dark.outputs[2]

    if emblem_mask is not None:
        col_final = _mix_rgba(nodes, links, emblem_mask, col_final, (0.94, 0.72, 0.12, 1.0), loc=(980, 160))

    # High-frequency woven ripstop crosshatch bump
    rip_u = nodes.new("ShaderNodeTexWave")
    rip_u.location = (-680, 440)
    rip_u.wave_type = "BANDS"
    rip_u.bands_direction = "X"
    rip_u.inputs["Scale"].default_value = 180.0
    links.new(tc.outputs["UV"], rip_u.inputs["Vector"])

    rip_v = nodes.new("ShaderNodeTexWave")
    rip_v.location = (-680, 320)
    rip_v.wave_type = "BANDS"
    rip_v.bands_direction = "Y"
    rip_v.inputs["Scale"].default_value = 180.0
    links.new(tc.outputs["UV"], rip_v.inputs["Vector"])

    rip_grid = nodes.new("ShaderNodeTexBrick")
    rip_grid.location = (-440, 400)
    rip_grid.offset = 0.0
    rip_grid.inputs["Scale"].default_value = 48.0
    rip_grid.inputs["Brick Width"].default_value = 1.0
    rip_grid.inputs["Row Height"].default_value = 1.0
    rip_grid.inputs["Mortar Size"].default_value = 0.08
    rip_grid.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1.0)
    rip_grid.inputs["Color2"].default_value = (0.0, 0.0, 0.0, 1.0)
    rip_grid.inputs["Mortar"].default_value = (1.0, 1.0, 1.0, 1.0)
    links.new(tc.outputs["UV"], rip_grid.inputs["Vector"])

    weave_mix = _mix_float(nodes, links, 0.5, rip_u.outputs["Fac"], rip_v.outputs["Fac"], loc=(-220, 400))
    cloth_h = _mix_float(nodes, links, 0.45, weave_mix, rip_grid.outputs["Fac"], loc=(20, 400))
    if seam_mask is not None:
        cloth_h = _mix_float(nodes, links, seam_mask, cloth_h, -0.5, loc=(220, 360))

    bump = nodes.new("ShaderNodeBump")
    bump.location = (440, 300)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.008
    links.new(cloth_h, bump.inputs["Height"])

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 100)
    if isinstance(col_final, tuple):
        bsdf.inputs["Base Color"].default_value = col_final
    else:
        links.new(col_final, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.56
    sheen = get_principled_socket(bsdf, "Sheen Weight")
    if sheen:
        sheen.default_value = 0.65
    sheen_r = get_principled_socket(bsdf, "Sheen Roughness")
    if sheen_r:
        sheen_r.default_value = 0.35
    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.22
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Backlit cloth translucency for evening floodlights & low sun
    translucent = nodes.new("ShaderNodeBsdfTranslucent")
    translucent.location = (700, -200)
    if isinstance(col_final, tuple):
        translucent.inputs["Color"].default_value = col_final
    else:
        links.new(col_final, translucent.inputs["Color"])
    links.new(bump.outputs["Normal"], translucent.inputs["Normal"])

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (960, 0)
    mix_sh.inputs["Fac"].default_value = 0.14
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(translucent.outputs["BSDF"], mix_sh.inputs[2])

    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_flag_russia_tricolor_material(name="Mat_Flag_Russia_Tricolor") -> bpy.types.Material:
    """Woven ripstop Russian Federation tricolor (White top / Royal Blue mid / Crimson-Red bottom)."""
    return _build_woven_ripstop_flag_material(
        name=name,
        band_colors=[
            (0.68, 0.04, 0.05, 1.0),   # Bottom: Crimson Red
            (0.02, 0.11, 0.46, 1.0),   # Middle: Royal Blue
            (0.86, 0.87, 0.89, 1.0),   # Top: Crisp White
        ],
        add_ussr_emblem=False,
    )


def create_flag_empire_tricolor_material(name="Mat_Flag_Empire_Tricolor") -> bpy.types.Material:
    """Woven ripstop Russian Empire tricolor (White bottom / Imperial Gold mid / Deep Black top)."""
    return _build_woven_ripstop_flag_material(
        name=name,
        band_colors=[
            (0.86, 0.87, 0.89, 1.0),   # Bottom: Crisp White
            (0.82, 0.60, 0.06, 1.0),   # Middle: Rich Imperial Gold-Yellow
            (0.025, 0.025, 0.030, 1.0),# Top: Deep Black
        ],
        add_ussr_emblem=False,
    )


def create_flag_ussr_emblem_material(name="Mat_Flag_USSR_Emblem") -> bpy.types.Material:
    """Woven ripstop USSR State Banner with exact procedural Golden Hammer, Sickle & 5-Pointed Star."""
    return _build_woven_ripstop_flag_material(
        name=name,
        band_colors=[(0.64, 0.028, 0.028, 1.0)],
        add_ussr_emblem=True,
    )


def create_phytowall_living_green_material(name="Mat_Phytowall_Living_Green") -> bpy.types.Material:
    """Sprint 34 1-to-1 upgrade (ref_li_02): lush swirling botanical phytowall w/ backlit leaf translucency."""
    return create_lakhta_int_phytowall_leaf_material(name=name)


def create_perforated_champagne_triangle_material(name="Mat_Perforated_Champagne_Triangle") -> bpy.types.Material:
    """Triangular champagne-anodized aluminum acoustic lobby panels with micro-perforation clusters."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-920, 0)

    # Panel tone clustering (triangular acoustic zones)
    zone_vor = nodes.new("ShaderNodeTexVoronoi")
    zone_vor.location = (-640, 140)
    zone_vor.inputs["Scale"].default_value = 0.9
    zone_vor.inputs["Randomness"].default_value = 0.25
    links.new(geom.outputs["Position"], zone_vor.inputs["Vector"])

    perf_vor = nodes.new("ShaderNodeTexVoronoi")
    perf_vor.location = (-640, -120)
    perf_vor.distance = "MANHATTAN"
    perf_vor.inputs["Scale"].default_value = 26.0
    perf_vor.inputs["Randomness"].default_value = 0.0
    links.new(geom.outputs["Position"], perf_vor.inputs["Vector"])

    # Only ~35% of panels carry dark micro-perforations matching MFB lobby photo
    is_perf_zone = _math_op(nodes, links, "GREATER_THAN", zone_vor.outputs["Distance"], 0.38, loc=(-360, 140))
    is_hole = _math_op(nodes, links, "LESS_THAN", perf_vor.outputs["Distance"], 0.24, loc=(-360, -120))
    hole_mask = _math_op(nodes, links, "MULTIPLY", is_perf_zone, is_hole, loc=(-120, 0))

    panel_col = _mix_rgba(nodes, links, zone_vor.outputs["Distance"], (0.45, 0.40, 0.33, 1.0), (0.60, 0.54, 0.45, 1.0), loc=(-120, 180))
    final_col = _mix_rgba(nodes, links, hole_mask, panel_col, (0.045, 0.042, 0.040, 1.0), loc=(140, 140))
    links.new(final_col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, hole_mask, 0.84, 0.15, loc=(140, 0)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, hole_mask, 0.26, 0.78, loc=(140, -90)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (160, -210)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.012
    links.new(_math_op(nodes, links, "SUBTRACT", 1.0, hole_mask, loc=(-10, -210)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_outrigger_dark_louver_material(name="Mat_Outrigger_Dark_Louver") -> bpy.types.Material:
    """Deep charcoal-titanium horizontal technical facade louvers for Tower L17/33/49/65 belts."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (660, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, 0)

    louvers = nodes.new("ShaderNodeTexWave")
    louvers.location = (-440, 100)
    louvers.wave_type = "BANDS"
    louvers.bands_direction = "Z"
    louvers.wave_profile = "SAW"
    louvers.inputs["Scale"].default_value = 5.5
    louvers.inputs["Distortion"].default_value = 0.0
    links.new(geom.outputs["Position"], louvers.inputs["Vector"])

    blade_ramp = nodes.new("ShaderNodeValToRGB")
    blade_ramp.location = (-180, 100)
    blade_ramp.color_ramp.elements[0].position = 0.36
    blade_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    blade_ramp.color_ramp.elements[1].position = 0.58
    blade_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(louvers.outputs["Fac"], blade_ramp.inputs["Fac"])

    col = _mix_rgba(nodes, links, blade_ramp.outputs["Color"], (0.025, 0.030, 0.038, 1.0), (0.18, 0.21, 0.25, 1.0), loc=(90, 120))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, blade_ramp.outputs["Color"], 0.35, 0.88, loc=(90, 0)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, blade_ramp.outputs["Color"], 0.62, 0.24, loc=(90, -90)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -210)
    bump.inputs["Strength"].default_value = 0.52
    bump.inputs["Distance"].default_value = 0.035
    links.new(louvers.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_liebherr_yellow_material(name="Mat_Liebherr_Yellow") -> bpy.types.Material:
    """Weathered industrial Liebherr golden-yellow crane enamel with grease/edge wear."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-460, 80)
    wear.inputs["Scale"].default_value = 0.85
    wear.inputs["Detail"].default_value = 6.0
    wear.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    col = _mix_rgba(nodes, links, wear.outputs["Fac"], (0.72, 0.45, 0.03, 1.0), (0.90, 0.62, 0.04, 1.0), loc=(-80, 120))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.16
    links.new(_mix_float(nodes, links, wear.outputs["Fac"], 0.48, 0.28, loc=(-80, -40)), bsdf.inputs["Roughness"])

    coat = get_principled_socket(bsdf, "Coat Weight")
    if coat:
        coat.default_value = 0.25

    bump = nodes.new("ShaderNodeBump")
    bump.location = (40, -180)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.015
    links.new(wear.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_liebherr_hazard_stripe_material(name="Mat_Liebherr_Hazard_Stripe") -> bpy.types.Material:
    """Diagonal 45-degree black & yellow hazard chevron stripes for 4-sheave crane hook blocks."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (-640, 100)
    rot_map.inputs["Rotation"].default_value = (0.785398, 0.0, 0.785398)
    links.new(tc.outputs["Object"], rot_map.inputs["Vector"])

    wave = nodes.new("ShaderNodeTexWave")
    wave.location = (-400, 100)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 3.5
    links.new(rot_map.outputs["Vector"], wave.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-140, 100)
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.025, 0.025, 0.028, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.88, 0.62, 0.03, 1.0)
    links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

    scuff = nodes.new("ShaderNodeTexNoise")
    scuff.location = (-400, -140)
    scuff.inputs["Scale"].default_value = 8.0
    scuff.inputs["Detail"].default_value = 5.0
    links.new(tc.outputs["Object"], scuff.inputs["Vector"])

    col = _mix_rgba(nodes, links, 0.14, ramp.outputs["Color"], _mix_rgba(nodes, links, scuff.outputs["Fac"], (0.08, 0.08, 0.08, 1.0), (0.55, 0.42, 0.10, 1.0), loc=(-140, -140)), loc=(120, 100))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.22
    links.new(_mix_float(nodes, links, scuff.outputs["Fac"], 0.30, 0.54, loc=(120, -40)), bsdf.inputs["Roughness"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_peri_acs_red_material(name="Mat_Peri_ACS_Red") -> bpy.types.Material:
    """PERI ACS self-climbing hydraulic crimson-red powder-coated steel frames & placing booms."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-460, 80)
    wear.inputs["Scale"].default_value = 1.1
    wear.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    col = _mix_rgba(nodes, links, wear.outputs["Fac"], (0.48, 0.032, 0.025, 1.0), (0.68, 0.055, 0.042, 1.0), loc=(-80, 120))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.20
    links.new(_mix_float(nodes, links, wear.outputs["Fac"], 0.46, 0.28, loc=(-80, -40)), bsdf.inputs["Roughness"])

    coat = get_principled_socket(bsdf, "Coat Weight")
    if coat:
        coat.default_value = 0.20

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_machined_guide_rail_steel_material(name="Mat_Machined_Guide_Rail_Steel") -> bpy.types.Material:
    """Precision-planed cold-drawn T-profile elevator guide rail steel with light oil-streak sheen."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    streak_map = nodes.new("ShaderNodeMapping")
    streak_map.location = (-620, 60)
    streak_map.inputs["Scale"].default_value = (12.0, 12.0, 0.35)
    links.new(geom.outputs["Position"], streak_map.inputs["Vector"])

    oil = nodes.new("ShaderNodeTexNoise")
    oil.location = (-380, 60)
    oil.inputs["Scale"].default_value = 2.5
    oil.inputs["Detail"].default_value = 5.0
    links.new(streak_map.outputs["Vector"], oil.inputs["Vector"])

    col = _mix_rgba(nodes, links, oil.outputs["Fac"], (0.48, 0.51, 0.54, 1.0), (0.64, 0.67, 0.70, 1.0), loc=(-40, 100))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.94
    links.new(_mix_float(nodes, links, oil.outputs["Fac"], 0.14, 0.28, loc=(-40, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (80, -160)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    links.new(oil.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_cast_aluminum_bracket_material(name="Mat_Cast_Aluminum_Bracket") -> bpy.types.Material:
    """Sand-cast & CNC-machined aluminum Josef Gartner / Halfen facade slab-edge anchor brackets."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    cast_grain = nodes.new("ShaderNodeTexVoronoi")
    cast_grain.location = (-460, 80)
    cast_grain.inputs["Scale"].default_value = 45.0
    links.new(geom.outputs["Position"], cast_grain.inputs["Vector"])

    col = _mix_rgba(nodes, links, cast_grain.outputs["Distance"], (0.46, 0.48, 0.51, 1.0), (0.58, 0.60, 0.63, 1.0), loc=(-80, 120))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.88
    links.new(_mix_float(nodes, links, cast_grain.outputs["Distance"], 0.34, 0.48, loc=(-80, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (40, -160)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.008
    links.new(cast_grain.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_histar_primer_steel_material(name="Mat_HISTAR_Primer_Steel") -> bpy.types.Material:
    """ArcelorMittal HISTAR 460 structural steel with deep matte blue-grey zinc-silicate shop primer."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    mill = nodes.new("ShaderNodeTexNoise")
    mill.location = (-460, 80)
    mill.inputs["Scale"].default_value = 1.8
    mill.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], mill.inputs["Vector"])

    col = _mix_rgba(nodes, links, mill.outputs["Fac"], (0.14, 0.18, 0.23, 1.0), (0.23, 0.28, 0.34, 1.0), loc=(-80, 120))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.68
    links.new(_mix_float(nodes, links, mill.outputs["Fac"], 0.46, 0.60, loc=(-80, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (40, -160)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.012
    links.new(mill.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_tmd_mass_gold_steel_material(name="Mat_TMD_Mass_Gold_Steel") -> bpy.types.Material:
    """Brushed industrial brass-gold coated steel plates for the L88 300-ton Pendulum TMD."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.location = (-620, 60)
    brush_map.inputs["Scale"].default_value = (1.0, 1.0, 28.0)
    links.new(tc.outputs["Object"], brush_map.inputs["Vector"])

    brush = nodes.new("ShaderNodeTexNoise")
    brush.location = (-380, 60)
    brush.inputs["Scale"].default_value = 18.0
    brush.inputs["Detail"].default_value = 6.0
    links.new(brush_map.outputs["Vector"], brush.inputs["Vector"])

    col = _mix_rgba(nodes, links, brush.outputs["Fac"], (0.64, 0.47, 0.16, 1.0), (0.80, 0.62, 0.25, 1.0), loc=(-40, 100))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.90
    links.new(_mix_float(nodes, links, brush.outputs["Fac"], 0.22, 0.34, loc=(-40, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (80, -160)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    links.new(brush.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_hvac_insulated_duct_material(name="Mat_HVAC_Insulated_Duct") -> bpy.types.Material:
    """Quilted aluminum-foil mineral-wool insulation & spiral ducting for MEP Outrigger floors."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (-620, 60)
    rot_map.inputs["Rotation"].default_value = (0.785398, 0.0, 0.785398)
    links.new(geom.outputs["Position"], rot_map.inputs["Vector"])

    quilt = nodes.new("ShaderNodeTexVoronoi")
    quilt.location = (-380, 60)
    quilt.distance = "MANHATTAN"
    quilt.inputs["Scale"].default_value = 6.5
    quilt.inputs["Randomness"].default_value = 0.05
    links.new(rot_map.outputs["Vector"], quilt.inputs["Vector"])

    col = _mix_rgba(nodes, links, quilt.outputs["Distance"], (0.56, 0.58, 0.60, 1.0), (0.72, 0.74, 0.76, 1.0), loc=(-40, 100))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.82
    links.new(_mix_float(nodes, links, quilt.outputs["Distance"], 0.24, 0.42, loc=(-40, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (80, -160)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.015
    links.new(quilt.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_spire_perforated_mesh_material(name="Mat_Lakhta_Spire_Perforated_Mesh") -> bpy.types.Material:
    """
    Sprint 40 upgraded dark brushed stainless-steel perforated wind/acoustic spire mesh for
    87-90F Spire (ref_d3_01, 0 TEX_IMAGE):
    - #3C4047 dark gunmetal-stainless web (Metallic 0.86, Roughness 0.34, fine vertical brushing + AO).
    - True triplanar crisp circular micro-perforations (~36% open area via MixShader(Transparent, Principled))
      so internal diagonal spire trusses visibly show through in macro telephotos!
    - Shadow-ray clean transparent passthrough + satisfies SPIRE_02 _material_has_translucency.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1420, 0)

    # Triplanar wall coords for uniform circular micro-perforations on all 5 tapered spire faces
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1160, 220)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1160, -140)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    abs_nx = _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["X"], loc=(-940, -100))
    abs_ny = _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["Y"], loc=(-940, -200))
    use_yz = _math_op(nodes, links, "GREATER_THAN", abs_nx, abs_ny, loc=(-740, -140))

    comb_xz = nodes.new("ShaderNodeCombineXYZ")
    comb_xz.location = (-920, 320)
    links.new(sep_p.outputs["X"], comb_xz.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_xz.inputs["Y"])

    comb_yz = nodes.new("ShaderNodeCombineXYZ")
    comb_yz.location = (-920, 140)
    links.new(sep_p.outputs["Y"], comb_yz.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_yz.inputs["Y"])

    # Fine circular perforation lattice (Scale=24 -> ~4.2cm pitch, crisp in macro telephotos)
    vor_xz = nodes.new("ShaderNodeTexVoronoi")
    vor_xz.location = (-680, 320)
    vor_xz.voronoi_dimensions = "2D"
    vor_xz.feature = "F1"
    vor_xz.inputs["Scale"].default_value = 24.0
    vor_xz.inputs["Randomness"].default_value = 0.0
    links.new(comb_xz.outputs["Vector"], vor_xz.inputs["Vector"])

    vor_yz = nodes.new("ShaderNodeTexVoronoi")
    vor_yz.location = (-680, 100)
    vor_yz.voronoi_dimensions = "2D"
    vor_yz.feature = "F1"
    vor_yz.inputs["Scale"].default_value = 24.0
    vor_yz.inputs["Randomness"].default_value = 0.0
    links.new(comb_yz.outputs["Vector"], vor_yz.inputs["Vector"])

    hole_dist = _mix_float(nodes, links, use_yz, vor_xz.outputs["Distance"], vor_yz.outputs["Distance"], loc=(-420, 200))

    # ~36% open circular aperture (pi * 0.34^2 = 0.363): 0 = open hole, 1 = dark stainless web
    hole_mask = nodes.new("ShaderNodeMapRange")
    hole_mask.location = (-180, 200)
    hole_mask.interpolation_type = "SMOOTHSTEP"
    hole_mask.inputs["From Min"].default_value = 0.32
    hole_mask.inputs["From Max"].default_value = 0.36
    hole_mask.inputs["To Min"].default_value = 0.0
    hole_mask.inputs["To Max"].default_value = 1.0
    links.new(hole_dist, hole_mask.inputs["Value"])

    # Fine vertical stainless brushing streaks
    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.location = (-920, -360)
    brush_map.inputs["Scale"].default_value = (18.0, 18.0, 1.8)
    links.new(geom.outputs["Position"], brush_map.inputs["Vector"])

    brush_n = nodes.new("ShaderNodeTexNoise")
    brush_n.location = (-660, -360)
    brush_n.inputs["Scale"].default_value = 4.5
    brush_n.inputs["Detail"].default_value = 8.0
    brush_n.inputs["Roughness"].default_value = 0.65
    links.new(brush_map.outputs["Vector"], brush_n.inputs["Vector"])

    # #3C4047 dark brushed stainless steel web
    web_base = _mix_rgba(
        nodes, links, brush_n.outputs["Fac"],
        (0.044, 0.050, 0.060, 1.0),
        (0.072, 0.080, 0.092, 1.0),
        loc=(-180, -140),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-160, 20)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.0
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (120, -60)
    ao_mult.inputs[0].default_value = 0.72
    links.new(web_base, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.50, 0.52, 0.56, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(-20, 20)), ao_mult.inputs[7])

    steel_bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    steel_bsdf.location = (400, -40)
    links.new(ao_mult.outputs[2], steel_bsdf.inputs["Base Color"])
    steel_bsdf.inputs["Metallic"].default_value = 0.86
    links.new(_mix_float(nodes, links, brush_n.outputs["Fac"], 0.30, 0.38, loc=(160, -240)), steel_bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (160, -400)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.006
    links.new(hole_mask.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], steel_bsdf.inputs["Normal"])

    # True transparent circular perforations (satisfies SPIRE_02 translucency + crystal-clear truss visibility)
    transp_hole = nodes.new("ShaderNodeBsdfTransparent")
    transp_hole.location = (400, 240)
    transp_hole.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)

    mesh_sh = nodes.new("ShaderNodeMixShader")
    mesh_sh.location = (740, 100)
    links.new(hole_mask.outputs["Result"], mesh_sh.inputs["Fac"])
    links.new(transp_hole.outputs["BSDF"], mesh_sh.inputs[1])
    links.new(steel_bsdf.outputs["BSDF"], mesh_sh.inputs[2])

    # Clean shadow-ray passthrough so internal trusses catch soft perforated sunlight with zero fireflies
    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (740, 320)
    transp_shad = nodes.new("ShaderNodeBsdfTransparent")
    transp_shad.location = (740, -140)
    transp_shad.inputs["Color"].default_value = (0.42, 0.44, 0.46, 1.0)

    final_sh = nodes.new("ShaderNodeMixShader")
    final_sh.location = (1040, 60)
    links.new(lp.outputs["Is Shadow Ray"], final_sh.inputs["Fac"])
    links.new(mesh_sh.outputs["Shader"], final_sh.inputs[1])
    links.new(transp_shad.outputs["BSDF"], final_sh.inputs[2])

    links.new(final_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_begovaya_metro_glass_material(name="Mat_Begovaya_Metro_Glass") -> bpy.types.Material:
    """Clear/slightly emerald architectural pavilion glass for Metro Begovaya revealing interior escalators & propeller lights."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (580, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)

    bsdf.inputs["Base Color"].default_value = (0.84, 0.94, 0.92, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.02
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.88
    al = get_principled_socket(bsdf, "Alpha")
    if al:
        al.default_value = 0.30
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.85
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_begovaya_metro_green_led_material(name="Mat_Begovaya_Metro_Green_LED") -> bpy.types.Material:
    """Authentic St. Petersburg Metro Line 3 Emerald (#009A49 linear) glowing fascia & totem accent."""
    return create_simple_principled(
        name=name,
        color=(0.0, 0.323, 0.067, 1.0),  # sRGB #009A49 -> linear
        metallic=0.05,
        roughness=0.18,
        emission_color=(0.0, 0.44, 0.095, 1.0),
        emission_strength=1.2,
    )


def create_park300_granite_warm_material(name="Mat_Park300_Granite_Warm") -> bpy.types.Material:
    """Fine Baltic pink-grey Rapakivi granite slabs w/ salt-and-pepper mineral speckle, per-slab roughness & joint relief."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    brick = nodes.new("ShaderNodeTexBrick")
    brick.location = (-700, 220)
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 1.4
    brick.inputs["Row Height"].default_value = 0.9
    brick.inputs["Mortar Size"].default_value = 0.014
    brick.inputs["Mortar Smooth"].default_value = 0.12
    brick.inputs["Color1"].default_value = (0.87, 0.85, 0.84, 1.0)
    brick.inputs["Color2"].default_value = (1.0, 0.99, 0.98, 1.0)
    brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(geom.outputs["Position"], brick.inputs["Vector"])

    # Fine salt-and-pepper Rapakivi pink feldspar, quartz & dark biotite speckle
    vor_sp = nodes.new("ShaderNodeTexVoronoi")
    vor_sp.location = (-700, -60)
    vor_sp.feature = "F1"
    vor_sp.inputs["Scale"].default_value = 128.0
    vor_sp.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor_sp.inputs["Vector"])

    sep_sp = nodes.new("ShaderNodeSeparateColor")
    sep_sp.location = (-480, -60)
    links.new(vor_sp.outputs["Color"], sep_sp.inputs["Color"])

    ramp_sp = nodes.new("ShaderNodeValToRGB")
    ramp_sp.location = (-280, -60)
    ramp_sp.color_ramp.elements[0].position = 0.14
    ramp_sp.color_ramp.elements[0].color = (0.24, 0.22, 0.23, 1.0)  # Fine dark biotite mica
    ramp_sp.color_ramp.elements[1].position = 0.86
    ramp_sp.color_ramp.elements[1].color = (0.60, 0.55, 0.52, 1.0)  # Pale quartz crystal
    e_pink = ramp_sp.color_ramp.elements.new(0.50)
    e_pink.color = (0.48, 0.37, 0.34, 1.0)  # Warm Baltic Rapakivi rose-grey feldspar
    links.new(sep_sp.outputs["Red"], ramp_sp.inputs["Fac"])

    fine_n = nodes.new("ShaderNodeTexNoise")
    fine_n.location = (-700, -280)
    fine_n.inputs["Scale"].default_value = 42.0
    fine_n.inputs["Detail"].default_value = 10.0
    fine_n.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], fine_n.inputs["Vector"])

    weather = nodes.new("ShaderNodeTexNoise")
    weather.location = (-480, -280)
    weather.inputs["Scale"].default_value = 0.08
    weather.inputs["Detail"].default_value = 6.0
    weather.inputs["Roughness"].default_value = 0.66
    links.new(geom.outputs["Position"], weather.inputs["Vector"])

    weather_r = nodes.new("ShaderNodeValToRGB")
    weather_r.location = (-260, -400)
    weather_r.color_ramp.elements[0].position = 0.34
    weather_r.color_ramp.elements[1].position = 0.66
    links.new(weather.outputs["Fac"], weather_r.inputs["Fac"])

    stone_mod = nodes.new("ShaderNodeMix")
    stone_mod.data_type = "RGBA"
    stone_mod.blend_type = "MULTIPLY"
    stone_mod.location = (-20, 140)
    stone_mod.inputs[0].default_value = 0.55
    links.new(ramp_sp.outputs["Color"], stone_mod.inputs[6])
    links.new(brick.outputs["Color"], stone_mod.inputs[7])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, brick.outputs["Fac"], loc=(-380, 220))
    col_raw = _mix_rgba(nodes, links, slab_mask, (0.20, 0.19, 0.19, 1.0), stone_mod.outputs[2], loc=(160, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (160, 320)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (360, 160)
    ao_mult.inputs[0].default_value = 0.72
    links.new(col_raw, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.68, 0.66, 0.66, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(320, 320)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    r_fac = _mix_float(nodes, links, 0.62, fine_n.outputs["Fac"], weather_r.outputs["Color"], loc=(-120, -220))
    stone_r = _mix_float(nodes, links, r_fac, 0.34, 0.78, loc=(140, -80))
    links.new(_mix_float(nodes, links, slab_mask, 0.88, stone_r, loc=(340, -60)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -220)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.015
    links.new(_mix_float(nodes, links, 0.28, slab_mask, fine_n.outputs["Fac"], loc=(140, -240)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_park300_fountain_water_material(name="Mat_Park300_Fountain_Water") -> bpy.types.Material:
    """Specular turquoise fountain pool water with aerated white spray foam highlights."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    ripple = nodes.new("ShaderNodeTexNoise")
    ripple.location = (-600, 120)
    ripple.inputs["Scale"].default_value = 4.2
    ripple.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], ripple.inputs["Vector"])

    foam_noise = nodes.new("ShaderNodeTexNoise")
    foam_noise.location = (-600, -120)
    foam_noise.inputs["Scale"].default_value = 2.6
    foam_noise.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], foam_noise.inputs["Vector"])

    foam_mask = _math_op(nodes, links, "GREATER_THAN", foam_noise.outputs["Fac"], 0.68, loc=(-300, -120))
    col = _mix_rgba(nodes, links, foam_mask, (0.02, 0.22, 0.26, 1.0), (0.76, 0.92, 0.96, 1.0), loc=(40, 120))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, foam_mask, 0.03, 0.22, loc=(40, 0)), bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.333

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        links.new(_mix_float(nodes, links, foam_mask, 0.68, 0.15, loc=(40, -100)), tr)
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.40

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -210)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.04
    links.new(ripple.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_park300_beach_sand_material(name="Mat_Park300_Beach_Sand") -> bpy.types.Material:
    """World-Z wet-shoreline glistening dark sand (Z<0.35m) -> dry Baltic quartz sand w/ wave-ripple & pebble bump."""
    return _build_baltic_shore_sand_material(name=name)


def create_gazprom_arena_saucer_material(name="Mat_Gazprom_Arena_Saucer") -> bpy.types.Material:
    """
    Gazprom Arena smooth matte light silver-grey standing-seam metal roof deck (ref_01/ref_05):
    - Base Color ~(0.68, 0.70, 0.73), Metallic=0.62, Roughness=0.34, fine radial standing seams
      converging on OSM center (2371.5, -1565.4) + subtle concentric lap joints & AO depth.
    - ZERO night emission so upper roof stays realistically dark slate/navy at night (ref_04).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (820, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    _dx, _dy, dz, rad, ang_01 = _arena_polar_coords(nodes, links, geom.outputs["Position"], loc_x=-1160, loc_y=120)

    # Fine radial standing-seam roof panels (~240 seams around Ø 286m) + concentric expansion laps (12m)
    r_cell_f = _math_op(nodes, links, "DIVIDE", rad, 12.0, loc=(-400, 280))
    a_cell_f = _math_op(nodes, links, "MULTIPLY", ang_01, 240.0, loc=(-400, 80))

    r_frac = _math_op(nodes, links, "FRACT", r_cell_f, loc=(-220, 280))
    a_frac = _math_op(nodes, links, "FRACT", a_cell_f, loc=(-220, 80))

    r_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", r_frac, 0.015, loc=(-40, 320)),
        _math_op(nodes, links, "LESS_THAN", r_frac, 0.985, loc=(-40, 220)),
        loc=(140, 270),
    )
    a_open = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", a_frac, 0.04, loc=(-40, 120)),
        _math_op(nodes, links, "LESS_THAN", a_frac, 0.96, loc=(-40, 20)),
        loc=(140, 70),
    )
    panel_mask = _math_op(nodes, links, "MULTIPLY", r_open, a_open, loc=(320, 170))

    # Subtle weathered standing-seam sheet variation
    sheet_noise = nodes.new("ShaderNodeTexNoise")
    sheet_noise.location = (-400, -180)
    sheet_noise.inputs["Scale"].default_value = 0.06
    sheet_noise.inputs["Detail"].default_value = 6.0
    sheet_noise.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], sheet_noise.inputs["Vector"])

    panel_tone = _mix_rgba(
        nodes, links, sheet_noise.outputs["Fac"],
        (0.65, 0.68, 0.71, 1.0),
        (0.71, 0.74, 0.77, 1.0),
        loc=(300, -40),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (320, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.6

    col_raw = _mix_rgba(nodes, links, panel_mask, (0.44, 0.46, 0.49, 1.0), panel_tone, loc=(480, 160))
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (640, 180)
    ao_mult.inputs[0].default_value = 0.65
    links.new(col_raw, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.62, 0.64, 0.68, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(500, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, panel_mask, 0.34, 0.42, loc=(560, 0)), bsdf.inputs["Metallic"])
    panel_r = _mix_float(nodes, links, sheet_noise.outputs["Fac"], 0.44, 0.54, loc=(380, -140))
    links.new(_mix_float(nodes, links, panel_mask, 0.58, panel_r, loc=(560, -100)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.08
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.48

    # Standing-seam ridges raised slightly above flat sheet
    seam_ridge = _math_op(nodes, links, "SUBTRACT", 1.0, panel_mask, loc=(420, -300))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (600, -300)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.025
    links.new(seam_ridge, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Strictly zero night emission (ref_04)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_zsd_concrete_pylon_material(name="Mat_ZSD_Concrete_Pylon") -> bpy.types.Material:
    """
    Crisp bright architectural white bridge concrete for ZSD 125m Petrovsky & Korabelny A-frame pylons
    (ref_cor_13, #E4E8EC -> linear ~(0.76, 0.79, 0.82), Roughness 0.52..0.60, zero emission).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (460, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    # Horizontal 3.0m lift formwork bands + subtle bright white architectural concrete grain
    lift_wave = nodes.new("ShaderNodeTexWave")
    lift_wave.location = (-440, 140)
    lift_wave.wave_type = "BANDS"
    lift_wave.bands_direction = "Z"
    lift_wave.inputs["Scale"].default_value = 0.33
    links.new(geom.outputs["Position"], lift_wave.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-440, -100)
    grain.inputs["Scale"].default_value = 2.2
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    blend_h = _mix_float(nodes, links, 0.68, lift_wave.outputs["Fac"], grain.outputs["Fac"], loc=(-180, 40))
    base_c = _mix_rgba(nodes, links, blend_h, (0.72, 0.75, 0.78, 1.0), (0.80, 0.83, 0.86, 1.0), loc=(40, 120))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (20, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (240, 140)
    ao_mult.inputs[0].default_value = 0.52
    links.new(base_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.64, 0.67, 0.72, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(140, 300)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.52, 0.60, loc=(180, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (200, -180)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.018
    links.new(blend_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_zsd_stay_cable_material(name="Mat_ZSD_Stay_Cable") -> bpy.types.Material:
    """Satin white/light-silver HDPE sheathing with subtle helical wind-strake ribs for ZSD & Arena stay cables."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.76, 0.78, 0.80, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.30
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.25

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_yakhtenny_gold_rail_material(name="Mat_Yakhtenny_Gold_Rail") -> bpy.types.Material:
    """Brushed stainless handrail housing with warm amber 3000K LED strip for Yakhtenny Bridge (unlinked Emission Strength=0.0)."""
    return create_simple_principled(
        name=name,
        color=(0.72, 0.74, 0.76, 1.0),
        metallic=0.75,
        roughness=0.22,
        emission_color=(1.0, 0.72, 0.34, 1.0),
        emission_strength=0.0,
    )


def create_begovaya_sign_bg_emerald_material(name="Mat_Begovaya_Sign_BG_Emerald") -> bpy.types.Material:
    """Deep rich Line-3 emerald backing panel so glowing white 'М БЕГОВАЯ' letters stay razor-sharp in twilight."""
    return create_simple_principled(
        name=name,
        color=(0.0, 0.22, 0.05, 1.0),
        metallic=0.10,
        roughness=0.26,
        emission_color=(0.0, 0.22, 0.05, 1.0),
        emission_strength=0.28,
    )


def create_crosswalk_white_paint_material(name="Mat_Crosswalk_White_Paint") -> bpy.types.Material:
    """Worn thermoplastic road marking paint revealing underlying coarse ShMA asphalt stone grain."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-920, 0)

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-640, 140)
    wear.inputs["Scale"].default_value = 1.4
    wear.inputs["Detail"].default_value = 6.0
    wear.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    chips = nodes.new("ShaderNodeTexVoronoi")
    chips.location = (-640, -60)
    chips.inputs["Scale"].default_value = 20.0
    chips.inputs["Randomness"].default_value = 0.95
    links.new(geom.outputs["Position"], chips.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-640, -260)
    grain.inputs["Scale"].default_value = 14.0
    grain.inputs["Detail"].default_value = 10.0
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    paint_tone = _mix_rgba(nodes, links, wear.outputs["Fac"], (0.50, 0.49, 0.47, 1.0), (0.80, 0.79, 0.76, 1.0), loc=(-320, 140))
    # Asphalt aggregate poking through worn tire patches
    asphalt_peek = _math_op(nodes, links, "GREATER_THAN", _mix_float(nodes, links, 0.5, wear.outputs["Fac"], chips.outputs["Distance"], loc=(-320, -40)), 0.58, loc=(-120, -40))
    col = _mix_rgba(nodes, links, asphalt_peek, paint_tone, (0.16, 0.155, 0.15, 1.0), loc=(100, 120))
    links.new(col, bsdf.inputs["Base Color"])

    rough = _mix_float(nodes, links, _mix_float(nodes, links, 0.4, wear.outputs["Fac"], grain.outputs["Fac"], loc=(-120, -180)), 0.50, 0.84, loc=(100, -40))
    links.new(rough, bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.45, _math_op(nodes, links, "SUBTRACT", 1.0, chips.outputs["Distance"], use_clamp=True, loc=(-320, -220)), grain.outputs["Fac"], loc=(-120, -300))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (160, -220)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.014
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_tram_rails_steel_material(name="Mat_Tram_Rails_Steel") -> bpy.types.Material:
    """Burnished grooved steel tramway rails along Savushkina Street."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    polish = nodes.new("ShaderNodeTexNoise")
    polish.location = (-440, 60)
    polish.inputs["Scale"].default_value = 3.5
    polish.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], polish.inputs["Vector"])

    col = _mix_rgba(nodes, links, polish.outputs["Fac"], (0.42, 0.44, 0.47, 1.0), (0.64, 0.67, 0.70, 1.0), loc=(-60, 100))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.92
    links.new(_mix_float(nodes, links, polish.outputs["Fac"], 0.18, 0.38, loc=(-60, -40)), bsdf.inputs["Roughness"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_pitch_turf_material(name="Mat_Gazprom_Pitch_Turf") -> bpy.types.Material:
    """
    Authentic FIFA stadium mowed alternating emerald grass stripes (18 bands across 105m pitch length,
    ref_07/ref_10, 0 TEX_IMAGE):
    - Crisp transverse mowed turf bands ((0.06, 0.22, 0.03) & (0.09, 0.29, 0.045)), subtle organic
      goal-mouth wear, fine grass-blade micro-bump, matte Roughness 0.80..0.90 (ZERO plastic sheen!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1180, 0)

    sub_c = nodes.new("ShaderNodeVectorMath")
    sub_c.operation = "SUBTRACT"
    sub_c.location = (-960, 140)
    links.new(geom.outputs["Position"], sub_c.inputs[0])
    sub_c.inputs[1].default_value = (GAZPROM_ARENA_CENTER_XY[0], GAZPROM_ARENA_CENTER_XY[1], 0.0)

    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (-740, 140)
    rot_map.inputs["Rotation"].default_value = (0.0, 0.0, GAZPROM_ARENA_YAW_RAD)
    links.new(sub_c.outputs["Vector"], rot_map.inputs["Vector"])

    sep_rot = nodes.new("ShaderNodeSeparateXYZ")
    sep_rot.location = (-520, 140)
    links.new(rot_map.outputs["Vector"], sep_rot.inputs["Vector"])

    # 18 alternating light/dark transverse bands across 105m pitch (5.833m/band -> 11.667m full period)
    mow_frac = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "DIVIDE", sep_rot.outputs["Y"], 11.667, loc=(-320, 180)), loc=(-140, 180))
    stripe_ramp = nodes.new("ShaderNodeValToRGB")
    stripe_ramp.location = (60, 200)
    stripe_ramp.color_ramp.elements[0].position = 0.485
    stripe_ramp.color_ramp.elements[0].color = (0.060, 0.220, 0.030, 1.0)
    stripe_ramp.color_ramp.elements[1].position = 0.515
    stripe_ramp.color_ramp.elements[1].color = (0.090, 0.290, 0.045, 1.0)
    links.new(mow_frac, stripe_ramp.inputs["Fac"])

    # Subtle organic wear near both goal mouths (|y_rot| > 43m & |x_rot| < 11m)
    abs_x = _math_op(nodes, links, "ABSOLUTE", sep_rot.outputs["X"], loc=(-320, -40))
    abs_y = _math_op(nodes, links, "ABSOLUTE", sep_rot.outputs["Y"], loc=(-320, -160))
    gm_x = _math_op(nodes, links, "LESS_THAN", abs_x, 11.0, loc=(-120, -40))
    gm_y = _math_op(nodes, links, "GREATER_THAN", abs_y, 43.0, loc=(-120, -160))
    gm_mask = _math_op(nodes, links, "MULTIPLY", gm_x, gm_y, loc=(60, -80))

    wear_n = nodes.new("ShaderNodeTexNoise")
    wear_n.location = (-520, -320)
    wear_n.inputs["Scale"].default_value = 0.65
    wear_n.inputs["Detail"].default_value = 6.0
    wear_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], wear_n.inputs["Vector"])

    grass_grain = nodes.new("ShaderNodeTexNoise")
    grass_grain.location = (-520, -520)
    grass_grain.inputs["Scale"].default_value = 28.0
    grass_grain.inputs["Detail"].default_value = 12.0
    grass_grain.inputs["Roughness"].default_value = 0.88
    links.new(geom.outputs["Position"], grass_grain.inputs["Vector"])

    r_grain = nodes.new("ShaderNodeValToRGB")
    r_grain.location = (-260, -520)
    r_grain.color_ramp.elements[0].position = 0.36
    r_grain.color_ramp.elements[1].position = 0.64
    links.new(grass_grain.outputs["Fac"], r_grain.inputs["Fac"])

    turf_detail = _mix_rgba(
        nodes, links, 0.24,
        stripe_ramp.outputs["Color"],
        _mix_rgba(nodes, links, r_grain.outputs["Color"], (0.042, 0.165, 0.022, 1.0), (0.115, 0.325, 0.056, 1.0), loc=(60, -380)),
        loc=(280, 140),
    )
    wear_fac = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", gm_mask, wear_n.outputs["Fac"], loc=(220, -140)), 0.38, loc=(360, -140))
    final_turf = _mix_rgba(nodes, links, wear_fac, turf_detail, (0.11, 0.16, 0.055, 1.0), loc=(480, 140))
    links.new(final_turf, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, r_grain.outputs["Color"], 0.80, 0.90, loc=(420, -40)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.14
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.0

    bump = nodes.new("ShaderNodeBump")
    bump.location = (440, -240)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.024
    links.new(r_grain.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_bowl_blue_material(name="Mat_Gazprom_Bowl_Blue") -> bpy.types.Material:
    """
    Authentic Gazprom Arena 68,000-seat Zenit stadium seating mosaic (ref_07/ref_10, 0 TEX_IMAGE):
    - ZERO concentric wavy SDF Moiré rings! Uses world-Z row elevation + orientation-invariant
      horizontal wall tangent (0.50m seat pitch) + Normal.Z tread-vs-riser split!
    - Alternating molded plastic seats in Zenit sky-blue (#2C72C4), azure (#3B8CE2), and deep
      royal/navy (#1B3B6B) w/ per-seat jitter, subtle plastic clearcoat (Roughness 0.34..0.48),
      and crisp horizontal dark-grey concrete step risers.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1380, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1000, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1580, 0)

    # Stadium-local rotated coordinates centered at OSM pitch (2371.5, -1565.4), yaw -5.5 deg
    sub_c = nodes.new("ShaderNodeVectorMath")
    sub_c.operation = "SUBTRACT"
    sub_c.location = (-1360, 260)
    links.new(geom.outputs["Position"], sub_c.inputs[0])
    sub_c.inputs[1].default_value = (GAZPROM_ARENA_CENTER_XY[0], GAZPROM_ARENA_CENTER_XY[1], 0.0)

    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (-1160, 260)
    rot_map.inputs["Rotation"].default_value = (0.0, 0.0, GAZPROM_ARENA_YAW_RAD)
    links.new(sub_c.outputs["Vector"], rot_map.inputs["Vector"])

    sep_rot = nodes.new("ShaderNodeSeparateXYZ")
    sep_rot.location = (-960, 260)
    links.new(rot_map.outputs["Vector"], sep_rot.inputs["Vector"])

    # Polar azimuth + radius for clean sector-aligned horizontal seat column index (zero Moiré beating!)
    _dx, _dy, dz, rad, ang_01 = _arena_polar_coords(nodes, links, geom.outputs["Position"], loc_x=-1360, loc_y=-140)

    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1360, -440)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Tread top vs vertical concrete riser face split via geometric Normal.Z
    is_tread = _math_op(nodes, links, "GREATER_THAN", sep_n.outputs["Z"], 0.55, loc=(-1100, -440))

    # Exact row index from elevation Z (0.48m/row aligns 1-to-1 w/ real 3D stepped tiers!)
    row_f = _math_op(nodes, links, "DIVIDE", dz, 0.48, loc=(-460, 220))
    # Pure radial spoke seat columns (580 seats/360 deg -> ~0.50m pitch at bowl radius, ZERO radial shear!)
    col_f = _math_op(nodes, links, "MULTIPLY", ang_01, 580.0, loc=(-280, -140))

    row_frac = _math_op(nodes, links, "FRACT", row_f, loc=(-100, 220))
    col_frac = _math_op(nodes, links, "FRACT", col_f, loc=(-100, -140))

    # Crisp individual 0.50m molded stadium seat cell vs dark gap/riser edge
    in_col = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", col_frac, 0.08, loc=(100, -80)),
        _math_op(nodes, links, "LESS_THAN", col_frac, 0.92, loc=(100, -180)),
        loc=(280, -130),
    )
    in_row = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", row_frac, 0.14, loc=(100, 280)),
        _math_op(nodes, links, "LESS_THAN", row_frac, 0.90, loc=(100, 180)),
        loc=(280, 230),
    )
    # Show molded seats cleanly on sloped/tread faces; show concrete risers on vertical riser lips
    seat_cell = _math_op(nodes, links, "MULTIPLY", in_col, _mix_float(nodes, links, is_tread, in_row, 1.0, loc=(440, 180)), loc=(580, 140))
    seat_mask = _math_op(nodes, links, "MULTIPLY", seat_cell, _mix_float(nodes, links, is_tread, 0.30, 1.0, loc=(440, -280)), loc=(700, 80))

    # Per-seat 3D integer WhiteNoise for realistic alternating sky-blue / azure / deep-navy mosaic jitter
    comb_s = nodes.new("ShaderNodeCombineXYZ")
    comb_s.location = (-100, -380)
    links.new(_math_op(nodes, links, "FLOOR", row_f, loc=(-280, -320)), comb_s.inputs["X"])
    links.new(_math_op(nodes, links, "FLOOR", col_f, loc=(-280, -420)), comb_s.inputs["Y"])
    comb_s.inputs["Z"].default_value = 7.0

    wn_seat = nodes.new("ShaderNodeTexWhiteNoise")
    wn_seat.noise_dimensions = "3D"
    wn_seat.location = (80, -380)
    links.new(comb_s.outputs["Vector"], wn_seat.inputs["Vector"])

    # VIP central flank sectors (|y_rot| < 26m on E/W flanks) favor deeper navy, wings favor sky-blue + azure mosaic (ref_07)
    abs_x = _math_op(nodes, links, "ABSOLUTE", sep_rot.outputs["X"], loc=(-740, 320))
    abs_y = _math_op(nodes, links, "ABSOLUTE", sep_rot.outputs["Y"], loc=(-740, 200))
    is_vip_navy = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "LESS_THAN", abs_y, 26.0, loc=(-540, 340)),
        _math_op(nodes, links, "GREATER_THAN", abs_x, 28.0, loc=(-540, 220)),
        loc=(-360, 340),
    )

    # 3-tone Zenit molded plastic seat palette: sky-blue (#2C72C4), azure (#3B8CE2), royal/deep-navy (#1B3B6B)
    wing_pal = nodes.new("ShaderNodeValToRGB")
    wing_pal.location = (280, -380)
    wing_pal.color_ramp.elements[0].position = 0.0
    wing_pal.color_ramp.elements[0].color = (0.011, 0.044, 0.148, 1.0)    # Deep navy #1B3B6B accent seats
    wing_pal.color_ramp.elements[1].position = 0.82
    wing_pal.color_ramp.elements[1].color = (0.044, 0.262, 0.760, 1.0)    # Bright Zenit azure #3B8CE2
    ew_mid = wing_pal.color_ramp.elements.new(0.28)
    ew_mid.color = (0.025, 0.168, 0.550, 1.0)                             # Classic Zenit sky-blue #2C72C4
    links.new(wn_seat.outputs["Value"], wing_pal.inputs["Fac"])

    navy_pal = _mix_rgba(nodes, links, wn_seat.outputs["Value"], (0.009, 0.036, 0.125, 1.0), (0.022, 0.110, 0.360, 1.0), loc=(320, -580))
    seat_col = _mix_rgba(nodes, links, is_vip_navy, wing_pal.outputs["Color"], navy_pal, loc=(580, -400))

    # Crisp horizontal dark-grey concrete step risers & recessed seat gaps
    riser_col = _mix_rgba(nodes, links, is_tread, (0.14, 0.15, 0.17, 1.0), (0.035, 0.050, 0.085, 1.0), loc=(580, -220))
    final_col = _mix_rgba(nodes, links, seat_mask, riser_col, seat_col, loc=(820, 140))

    links.new(final_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.02
    seat_r = _mix_float(nodes, links, wn_seat.outputs["Value"], 0.34, 0.48, loc=(640, -560))
    links.new(_mix_float(nodes, links, seat_mask, 0.82, seat_r, loc=(820, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, seat_mask, 0.0, 0.24, loc=(820, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.18
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        links.new(_mix_float(nodes, links, seat_mask, 0.28, 0.54, loc=(820, -180)), spec)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (820, -300)
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.045
    links.new(seat_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_aisle_concrete_material(name="Mat_Gazprom_Aisle_Concrete") -> bpy.types.Material:
    """
    Warm sandy-beige / light-grey stepped stadium radial aisle concrete (ref_07 #C8BCA8, 0 TEX_IMAGE):
    - BaseColor ~(0.56, 0.48, 0.37) linear (~#C8BCA8 sRGB), matte Roughness 0.78..0.86, concrete aggregate bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    agg = nodes.new("ShaderNodeTexNoise")
    agg.location = (-560, 120)
    agg.inputs["Scale"].default_value = 14.0
    agg.inputs["Detail"].default_value = 10.0
    agg.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], agg.inputs["Vector"])

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-560, -120)
    wear.inputs["Scale"].default_value = 1.6
    wear.inputs["Detail"].default_value = 5.0
    wear.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    base_c = _mix_rgba(nodes, links, wear.outputs["Fac"], (0.51, 0.43, 0.33, 1.0), (0.61, 0.53, 0.42, 1.0), loc=(-160, 120))
    grain_c = _mix_rgba(nodes, links, 0.24, base_c, _mix_rgba(nodes, links, agg.outputs["Fac"], (0.42, 0.36, 0.28, 1.0), (0.66, 0.58, 0.46, 1.0), loc=(-160, -100)), loc=(120, 120))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (60, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.65
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (300, 140)
    ao_mult.inputs[0].default_value = 0.65
    links.new(grain_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.52, 0.48, 0.44, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(180, 300)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, agg.outputs["Fac"], 0.78, 0.86, loc=(240, -40)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.28

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -200)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.015
    links.new(agg.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_pitch_apron_material(name="Mat_Gazprom_Pitch_Apron") -> bpy.types.Material:
    """Deeper emerald synthetic pitch surround turf (#133D18 -> linear ~(0.008, 0.048, 0.010), Roughness 0.85, 0 TEX_IMAGE)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    turf_n = nodes.new("ShaderNodeTexNoise")
    turf_n.location = (-440, 80)
    turf_n.inputs["Scale"].default_value = 34.0
    turf_n.inputs["Detail"].default_value = 10.0
    turf_n.inputs["Roughness"].default_value = 0.86
    links.new(geom.outputs["Position"], turf_n.inputs["Vector"])

    links.new(
        _mix_rgba(nodes, links, turf_n.outputs["Fac"], (0.006, 0.038, 0.008, 1.0), (0.012, 0.062, 0.014, 1.0), loc=(-80, 100)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.85
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.14

    bump = nodes.new("ShaderNodeBump")
    bump.location = (140, -140)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.015
    links.new(turf_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_dugout_glass_material(name="Mat_Gazprom_Dugout_Glass") -> bpy.types.Material:
    """
    Sleek tinted clear team dugout polycarbonate shell (ref_07/ref_10, 0 TEX_IMAGE):
    - BaseColor (0.36, 0.46, 0.52), Transmission 0.82, Roughness 0.06, IOR 1.52, Coat 0.85,
      Thin Wall True + Cycles shadow-ray transparent passthrough (NEVER solid glowing white!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 120)

    bsdf.inputs["Base Color"].default_value = (0.36, 0.46, 0.52, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.82
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.62
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.85
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.025
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (220, 340)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, -240)
    transp.inputs["Color"].default_value = (0.74, 0.80, 0.84, 1.0)

    mix_s = nodes.new("ShaderNodeMixShader")
    mix_s.location = (560, 40)
    links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_s.inputs[1])
    links.new(transp.outputs["BSDF"], mix_s.inputs[2])

    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_gazprom_kirov_bronze_material(name="Mat_Gazprom_Kirov_Bronze") -> bpy.types.Material:
    """
    Dark patinated Leningrad monument bronze for S.M. Kirov statue (0 TEX_IMAGE):
    - BaseColor ~(0.08, 0.07, 0.055), Metallic 0.88, Roughness 0.34 w/ subtle verdigris patina in crevices.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    pat_n = nodes.new("ShaderNodeTexNoise")
    pat_n.location = (-560, 120)
    pat_n.inputs["Scale"].default_value = 4.5
    pat_n.inputs["Detail"].default_value = 8.0
    pat_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], pat_n.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-560, -140)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.55

    crev = _math_op(nodes, links, "SUBTRACT", 1.0, ao.outputs["AO"], loc=(-320, -140))
    verd_fac = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", crev, pat_n.outputs["Fac"], loc=(-120, -80)), 0.55, loc=(80, -80))

    bronze_c = _mix_rgba(nodes, links, pat_n.outputs["Fac"], (0.068, 0.058, 0.044, 1.0), (0.098, 0.085, 0.066, 1.0), loc=(-120, 140))
    final_c = _mix_rgba(nodes, links, verd_fac, bronze_c, (0.055, 0.135, 0.105, 1.0), loc=(280, 140))
    links.new(final_c, bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, verd_fac, 0.88, 0.45, loc=(300, 0)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, verd_fac, 0.34, 0.64, loc=(300, -100)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -240)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.008
    links.new(pat_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_kirov_granite_material(name="Mat_Gazprom_Kirov_Granite") -> bpy.types.Material:
    """
    Polished dark-grey Baltic granite for S.M. Kirov classical monument pedestal (0 TEX_IMAGE):
    - BaseColor ~(0.14, 0.145, 0.155), Roughness 0.24, Coat Weight 0.55, speckled mineral granite grain.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-560, 160)
    vor.feature = "F1"
    vor.inputs["Scale"].default_value = 72.0
    vor.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor.inputs["Vector"])

    sep_v = nodes.new("ShaderNodeSeparateColor")
    sep_v.location = (-340, 160)
    links.new(vor.outputs["Color"], sep_v.inputs["Color"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-560, -100)
    grain.inputs["Scale"].default_value = 28.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    c0 = _mix_rgba(nodes, links, grain.outputs["Fac"], (0.115, 0.120, 0.130, 1.0), (0.165, 0.172, 0.184, 1.0), loc=(-80, -60))
    c1 = _mix_rgba(nodes, links, _math_op(nodes, links, "GREATER_THAN", sep_v.outputs["Red"], 0.72, loc=(-80, 160)), c0, (0.24, 0.248, 0.262, 1.0), loc=(160, 120))
    c2 = _mix_rgba(nodes, links, _math_op(nodes, links, "LESS_THAN", sep_v.outputs["Green"], 0.22, loc=(-80, 320)), c1, (0.045, 0.048, 0.054, 1.0), loc=(340, 140))
    links.new(c2, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.04
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.20, 0.28, loc=(300, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.55
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.06

    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.006
    links.new(grain.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_podium_asphalt_material(name="Mat_Gazprom_Podium_Asphalt") -> bpy.types.Material:
    """
    Dark charcoal stadium upper concourse asphalt (ref_02/ref_03b, 0 TEX_IMAGE):
    - BaseColor ~(0.07, 0.075, 0.082), matte Roughness 0.68..0.82, multi-scale SMA mineral aggregate bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-880, 0)

    patch = nodes.new("ShaderNodeTexNoise")
    patch.location = (-580, 160)
    patch.inputs["Scale"].default_value = 0.14
    patch.inputs["Detail"].default_value = 6.0
    patch.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], patch.inputs["Vector"])

    r_patch = nodes.new("ShaderNodeValToRGB")
    r_patch.location = (-340, 160)
    r_patch.color_ramp.elements[0].position = 0.36
    r_patch.color_ramp.elements[1].position = 0.64
    links.new(patch.outputs["Fac"], r_patch.inputs["Fac"])

    agg = nodes.new("ShaderNodeTexNoise")
    agg.location = (-580, -120)
    agg.inputs["Scale"].default_value = 26.0
    agg.inputs["Detail"].default_value = 12.0
    agg.inputs["Roughness"].default_value = 0.88
    links.new(geom.outputs["Position"], agg.inputs["Vector"])

    base_c = _mix_rgba(nodes, links, r_patch.outputs["Color"], (0.056, 0.060, 0.066, 1.0), (0.088, 0.094, 0.102, 1.0), loc=(-40, 140))
    col = _mix_rgba(nodes, links, 0.25, base_c, _mix_rgba(nodes, links, agg.outputs["Fac"], (0.042, 0.045, 0.050, 1.0), (0.125, 0.130, 0.140, 1.0), loc=(-160, -120)), loc=(220, 140))
    links.new(col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, r_patch.outputs["Color"], 0.68, 0.82, loc=(240, -20)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.34

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -200)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.015
    links.new(agg.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_gazprom_nikolsky_window_glass_material(name="Mat_Gazprom_Nikolsky_Window_Glass") -> bpy.types.Material:
    """
    Realistic dark reflective neoclassical window glass for Nikolsky Ticket Pavilions (ref_03, 0 TEX_IMAGE):
    - BaseColor (0.05, 0.08, 0.11), Roughness 0.08, Coat Weight 0.90, IOR 1.52.
    - STRICTLY ZERO daytime glow (Emission=0.0 for f=1..1265 -> subtle warm interior depth 0.85 ONLY at night!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, 0)

    room_n = nodes.new("ShaderNodeTexNoise")
    room_n.location = (-380, -140)
    room_n.inputs["Scale"].default_value = 0.45
    room_n.inputs["Detail"].default_value = 4.0
    room_n.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], room_n.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.05, 0.08, 0.11, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.52

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.80
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.90
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02

    em_col = _mix_rgba(nodes, links, room_n.outputs["Fac"], (0.35, 0.24, 0.12, 1.0), (1.0, 0.78, 0.48, 1.0), loc=(-40, -140))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, 0.45), (1355, 0.85), (1440, 0.85)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_park300_shore_boulder_material(name="Mat_Park300_Shore_Boulder") -> bpy.types.Material:
    """Mottled wet-base Baltic Rapakivi granite shoreline boulders & coastal groynes."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-880, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-660, 180)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    mr_dry = nodes.new("ShaderNodeMapRange")
    mr_dry.location = (-420, 180)
    mr_dry.clamp = True
    mr_dry.inputs["From Min"].default_value = -0.45
    mr_dry.inputs["From Max"].default_value = 0.35
    mr_dry.inputs["To Min"].default_value = 0.0
    mr_dry.inputs["To Max"].default_value = 1.0
    links.new(sep_pos.outputs["Z"], mr_dry.inputs["Value"])

    facets = nodes.new("ShaderNodeTexVoronoi")
    facets.location = (-660, -40)
    facets.feature = "DISTANCE_TO_EDGE"
    facets.inputs["Scale"].default_value = 1.6
    links.new(geom.outputs["Position"], facets.inputs["Vector"])

    mottle = nodes.new("ShaderNodeTexNoise")
    mottle.location = (-660, -240)
    mottle.inputs["Scale"].default_value = 9.0
    mottle.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], mottle.inputs["Vector"])

    dry_col = _mix_rgba(nodes, links, mottle.outputs["Fac"], (0.30, 0.28, 0.28, 1.0), (0.48, 0.42, 0.40, 1.0), loc=(-340, -120))
    col = _mix_rgba(nodes, links, mr_dry.outputs["Result"], (0.11, 0.11, 0.12, 1.0), dry_col, loc=(40, 120))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, mr_dry.outputs["Result"], 0.20, 0.78, loc=(40, -20)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.35, facets.outputs["Distance"], mottle.outputs["Fac"], loc=(-220, -220))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -180)
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.06
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_rzd_lastochka_silver_material(name="Mat_RZD_Lastochka_Silver") -> bpy.types.Material:
    """Brushed aluminum ES2G RZD Lastochka commuter train carbody with clearcoat sheen."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, 0)

    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.location = (-540, 60)
    brush_map.inputs["Scale"].default_value = (0.5, 16.0, 16.0)
    links.new(geom.outputs["Position"], brush_map.inputs["Vector"])

    brush = nodes.new("ShaderNodeTexNoise")
    brush.location = (-320, 60)
    brush.inputs["Scale"].default_value = 8.0
    brush.inputs["Detail"].default_value = 5.0
    links.new(brush_map.outputs["Vector"], brush.inputs["Vector"])

    col = _mix_rgba(nodes, links, brush.outputs["Fac"], (0.68, 0.71, 0.74, 1.0), (0.79, 0.81, 0.84, 1.0), loc=(-40, 100))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.84
    links.new(_mix_float(nodes, links, brush.outputs["Fac"], 0.18, 0.30, loc=(-40, -40)), bsdf.inputs["Roughness"])
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_rzd_lastochka_red_material(name="Mat_RZD_Lastochka_Red") -> bpy.types.Material:
    """Glossy RZD corporate crimson-red livery stripe & cab nose for ES2G Lastochka train."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (580, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)

    bsdf.inputs["Base Color"].default_value = (0.64, 0.028, 0.036, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.18
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.65

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_rzd_lastochka_cabin_glass_material(name="Mat_RZD_Lastochka_Cabin_Glass") -> bpy.types.Material:
    """Dark reflective ES2G Lastochka passenger coach glazing with warm illuminated cabin glow."""
    return create_simple_principled(
        name=name,
        color=(0.06, 0.12, 0.18, 1.0),
        metallic=0.25,
        roughness=0.04,
        emission_color=(1.0, 0.82, 0.52, 1.0),
        emission_strength=0.85,
    )


def create_piterland_etfe_glow_material(name="Mat_Piterland_ETFE_Glow") -> bpy.types.Material:
    """Translucent pillowed ETFE roof membrane grid for the 91m Piterland dome (warm dusk rampable)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-880, 0)

    cushions = nodes.new("ShaderNodeTexBrick")
    cushions.location = (-580, 140)
    cushions.offset = 0.0
    cushions.inputs["Scale"].default_value = 1.0
    cushions.inputs["Brick Width"].default_value = 3.5
    cushions.inputs["Row Height"].default_value = 2.8
    cushions.inputs["Mortar Size"].default_value = 0.14
    cushions.inputs["Mortar Smooth"].default_value = 0.45
    cushions.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    cushions.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    cushions.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(geom.outputs["Position"], cushions.inputs["Vector"])

    pillow_mask = _math_op(nodes, links, "SUBTRACT", 1.0, cushions.outputs["Fac"], loc=(-320, 140))
    col = _mix_rgba(nodes, links, pillow_mask, (0.28, 0.30, 0.33, 1.0), (0.82, 0.88, 0.92, 1.0), loc=(60, 140))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, pillow_mask, 0.72, 0.0, loc=(60, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, pillow_mask, 0.34, 0.14, loc=(60, -60)), bsdf.inputs["Roughness"])

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        links.new(_mix_float(nodes, links, pillow_mask, 0.0, 0.62, loc=(60, -140)), tr)
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    bump = nodes.new("ShaderNodeBump")
    bump.location = (140, -240)
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.08
    links.new(pillow_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    em_col = _mix_rgba(nodes, links, pillow_mask, (0.0, 0.0, 0.0, 1.0), (1.0, 0.80, 0.50, 1.0), loc=(140, -360))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.0

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_atlantic_curtain_blue_material(name="Mat_Atlantic_Curtain_Blue") -> bpy.types.Material:
    """
    Sprint 36 1-to-1 Atlantic City 105m elliptical tower glazing (ref_v_08/09/10, 0 TEX_IMAGE):
    - Reflective steel-blue curtain glass (#3A627A, Roughness 0.06, Coat 0.90) with unmistakable
      crisp silver-grey horizontal spandrel bands (lower 28% of every 3.6m floor) & fine vertical
      mullions (1.8m), plus subtle varied per-office interior depth.
    - Keyframed night horizontal lit office floors (f800=0.0 -> f1380=2.4) matching ref_v_10!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)
    bsdf.inputs["IOR"].default_value = 1.52

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-940, 160)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    sep_norm = nodes.new("ShaderNodeSeparateXYZ")
    sep_norm.location = (-940, -80)
    links.new(geom.outputs["Normal"], sep_norm.inputs["Vector"])
    is_wall = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", sep_norm.outputs["Z"], loc=(-740, -80)), 0.65, loc=(-560, -80))

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-940, -240)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-740, -240)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-560, -240)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    # Crisp horizontal silver spandrel bands (bottom 28% of each 3.6m floor) + fine 1.8m vertical mullions
    z_flr = _math_op(nodes, links, "DIVIDE", sep_pos.outputs["Z"], 3.6, loc=(-740, 360))
    z_frac = _math_op(nodes, links, "FRACT", z_flr, loc=(-560, 360))
    flr_id = _math_op(nodes, links, "FLOOR", z_flr, loc=(-560, 240))

    u_bay = _math_op(nodes, links, "DIVIDE", vm_dot.outputs["Value"], 1.8, loc=(-740, 180))
    u_frac = _math_op(nodes, links, "FRACT", u_bay, loc=(-560, 120))
    bay_id = _math_op(nodes, links, "FLOOR", u_bay, loc=(-560, 20))

    is_glass_v = _math_op(nodes, links, "GREATER_THAN", z_frac, 0.28, loc=(-320, 360))
    is_glass_u = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "GREATER_THAN", u_frac, 0.04, loc=(-340, 140)),
        _math_op(nodes, links, "LESS_THAN", u_frac, 0.96, loc=(-340, 40)),
        loc=(-160, 100),
    )
    pane_mask = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", is_glass_v, is_glass_u, loc=(-20, 220)), is_wall, loc=(140, 180))
    is_spandrel = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", 1.0, is_glass_v, loc=(-140, 380)), is_wall, loc=(140, 340))

    # Per-pane & per-floor office interior variation (ref_v_08 & ref_v_10)
    comb_pane = nodes.new("ShaderNodeCombineXYZ")
    comb_pane.location = (-360, -140)
    links.new(bay_id, comb_pane.inputs["X"])
    links.new(flr_id, comb_pane.inputs["Y"])
    comb_pane.inputs["Z"].default_value = 5.0
    wn_pane = nodes.new("ShaderNodeTexWhiteNoise")
    wn_pane.noise_dimensions = "3D"
    wn_pane.location = (-160, -140)
    links.new(comb_pane.outputs["Vector"], wn_pane.inputs["Vector"])

    comb_flr = nodes.new("ShaderNodeCombineXYZ")
    comb_flr.location = (-360, -320)
    comb_flr.inputs["X"].default_value = 11.0
    links.new(flr_id, comb_flr.inputs["Y"])
    comb_flr.inputs["Z"].default_value = 3.0
    wn_flr = nodes.new("ShaderNodeTexWhiteNoise")
    wn_flr.noise_dimensions = "3D"
    wn_flr.location = (-160, -320)
    links.new(comb_flr.outputs["Vector"], wn_flr.inputs["Vector"])

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-160, -480)
    lw.inputs["Blend"].default_value = 0.28

    # Steel-blue glass (#3A627A) w/ subtle varied office interior depth (dark room vs pale blinds)
    cavity_col = _mix_rgba(nodes, links, wn_pane.outputs["Value"], (0.022, 0.058, 0.105, 1.0), (0.075, 0.135, 0.195, 1.0), loc=(60, -120))
    sky_blue = _mix_rgba(nodes, links, lw.outputs["Fresnel"], cavity_col, (0.088, 0.215, 0.345, 1.0), loc=(220, -120))

    # Crisp silver-grey horizontal spandrel bands vs dark charcoal mullions
    frame_col = _mix_rgba(nodes, links, is_spandrel, (0.11, 0.13, 0.16, 1.0), (0.36, 0.40, 0.44, 1.0), loc=(260, 320))
    col = _mix_rgba(nodes, links, pane_mask, frame_col, sky_blue, loc=(440, 160))
    links.new(col, bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, pane_mask, 0.78, 0.20, loc=(420, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, pane_mask, 0.26, 0.058, loc=(420, -60)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, pane_mask, 0.18, 0.90, loc=(420, -140)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.025
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        links.new(_mix_float(nodes, links, pane_mask, 0.48, 0.88, loc=(420, -220)), spec)

    # Nighttime horizontal lit office floors (matching ref_v_10: crisp cool/warm office bands!)
    flr_lit = _math_op(nodes, links, "GREATER_THAN", wn_flr.outputs["Value"], 0.36, loc=(40, -340))
    bay_lit = _math_op(nodes, links, "GREATER_THAN", wn_pane.outputs["Value"], 0.22, loc=(40, -240))
    lit_cell = _math_op(nodes, links, "MULTIPLY", flr_lit, bay_lit, loc=(180, -300))
    lit_mask = _math_op(nodes, links, "MULTIPLY", pane_mask, lit_cell, loc=(320, -300))

    office_tint = _mix_rgba(nodes, links, wn_flr.outputs["Value"], (1.0, 0.86, 0.66, 1.0), (0.88, 0.95, 1.0, 1.0), loc=(240, -440))
    em_col = _mix_rgba(nodes, links, lit_mask, (0.0, 0.0, 0.0, 1.0), office_tint, loc=(460, -360))
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1260, 0.0), (1290, 1.20), (1310, 2.40), (1440, 2.40)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_courtyard_playground_warm_material(name="Mat_Courtyard_Playground_Warm") -> bpy.types.Material:
    """Warm oiled timber & Nordic terracotta/teal playground/bench/canopy trim for residential courtyards."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (720, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    zone = nodes.new("ShaderNodeTexVoronoi")
    zone.location = (-580, 120)
    zone.inputs["Scale"].default_value = 0.35
    links.new(geom.outputs["Position"], zone.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexWave")
    grain.location = (-580, -120)
    grain.wave_type = "BANDS"
    grain.bands_direction = "X"
    grain.inputs["Scale"].default_value = 14.0
    grain.inputs["Distortion"].default_value = 3.0
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-280, 120)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.48, 0.28, 0.12, 1.0)  # Warm oiled larch
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.12, 0.34, 0.42, 1.0)  # Nordic teal canopy accent
    e_mid = ramp.color_ramp.elements.new(0.65)
    e_mid.color = (0.58, 0.22, 0.10, 1.0)  # Warm terracotta trim
    links.new(zone.outputs["Distance"], ramp.inputs["Fac"])

    col = _mix_rgba(nodes, links, 0.14, ramp.outputs["Color"], (0.32, 0.18, 0.08, 1.0), loc=(40, 100))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.46, 0.66, loc=(40, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -180)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.015
    links.new(grain.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_olgino_window_warm_material(name="Mat_Olgino_Window_Warm") -> bpy.types.Material:
    """Reflective cottage residential window glass with dark architectural trim & unlinked warm 2800K evening glow."""
    return create_simple_principled(
        name=name,
        color=(0.035, 0.065, 0.110, 1.0),
        metallic=0.28,
        roughness=0.03,
        emission_color=(1.0, 0.72, 0.34, 1.0),
        emission_strength=0.0,
    )


def create_house_clapboard_siding_material(name="Mat_House_Clapboard_Siding") -> bpy.types.Material:
    """Textured horizontal timber clapboard siding with per-house Baltic dacha palette & weathered woodgrain bump."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-740, 140)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    comb_xy = nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (-540, 180)
    links.new(sep_pos.outputs["X"], comb_xy.inputs["X"])
    links.new(sep_pos.outputs["Y"], comb_xy.inputs["Y"])

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-360, 180)
    vor.inputs["Scale"].default_value = 0.055
    links.new(comb_xy.outputs["Vector"], vor.inputs["Vector"])

    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (-160, 180)
    pal.color_ramp.elements[0].position = 0.14
    pal.color_ramp.elements[0].color = (0.52, 0.36, 0.21, 1.0)  # Honey cedar
    pal.color_ramp.elements[1].position = 0.86
    pal.color_ramp.elements[1].color = (0.36, 0.42, 0.37, 1.0)  # Baltic sage timber
    e1 = pal.color_ramp.elements.new(0.45)
    e1.color = (0.66, 0.62, 0.54, 1.0)  # Nordic cream clapboard
    e2 = pal.color_ramp.elements.new(0.68)
    e2.color = (0.58, 0.44, 0.24, 1.0)  # Warm ochre timber
    links.new(vor.outputs["Distance"], pal.inputs["Fac"])

    clap = nodes.new("ShaderNodeTexWave")
    clap.location = (-540, -60)
    clap.wave_type = "BANDS"
    clap.bands_direction = "Z"
    clap.wave_profile = "SAW"
    clap.inputs["Scale"].default_value = 4.2
    links.new(geom.outputs["Position"], clap.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-540, -240)
    grain.inputs["Scale"].default_value = 14.0
    grain.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    tone = _mix_rgba(nodes, links, clap.outputs["Fac"], (0.34, 0.26, 0.18, 1.0), pal.outputs["Color"], loc=(120, 140))
    col = _mix_rgba(nodes, links, 0.16, tone, _mix_rgba(nodes, links, grain.outputs["Fac"], (0.28, 0.22, 0.16, 1.0), (0.68, 0.62, 0.52, 1.0), loc=(-160, -200)), loc=(240, 120))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.66, 0.82, loc=(140, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -180)
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.025
    links.new(_mix_float(nodes, links, 0.25, clap.outputs["Fac"], grain.outputs["Fac"], loc=(-100, -160)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_piterland_cladding_ribbed_material(name="Mat_Piterland_Cladding_Ribbed") -> bpy.types.Material:
    """Metallic articulated Piterland mall facade cladding with vertical rib seams & cassette joints."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (780, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 0)

    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-760, 140)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-760, -80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-580, -80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-400, -80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-220, 80)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_pos.outputs["Z"], comb_uv.inputs["Y"])

    ribs = nodes.new("ShaderNodeTexWave")
    ribs.location = (-20, 160)
    ribs.wave_type = "BANDS"
    ribs.bands_direction = "X"
    ribs.inputs["Scale"].default_value = 1.6
    links.new(comb_uv.outputs["Vector"], ribs.inputs["Vector"])

    cassettes = nodes.new("ShaderNodeTexBrick")
    cassettes.location = (-20, -80)
    cassettes.offset = 0.0
    cassettes.inputs["Scale"].default_value = 1.0
    cassettes.inputs["Brick Width"].default_value = 4.0
    cassettes.inputs["Row Height"].default_value = 2.0
    cassettes.inputs["Mortar Size"].default_value = 0.05
    cassettes.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    cassettes.inputs["Color2"].default_value = (0.94, 0.94, 0.94, 1.0)
    cassettes.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(comb_uv.outputs["Vector"], cassettes.inputs["Vector"])

    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, cassettes.outputs["Fac"], loc=(180, -60))
    rib_col = _mix_rgba(nodes, links, ribs.outputs["Fac"], (0.34, 0.37, 0.40, 1.0), (0.50, 0.53, 0.57, 1.0), loc=(180, 140))
    final_col = _mix_rgba(nodes, links, panel_mask, (0.14, 0.16, 0.19, 1.0), rib_col, loc=(300, 120))
    links.new(final_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.78
    links.new(_mix_float(nodes, links, panel_mask, 0.44, 0.26, loc=(240, 0)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -180)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.025
    links.new(_math_op(nodes, links, "MULTIPLY", ribs.outputs["Fac"], panel_mask, loc=(120, -200)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_pedestrian_apparel_material(name="Mat_Pedestrian_Apparel") -> bpy.types.Material:
    """Varied matte urban jackets & coats driven by Object Info Random + spatial Voronoi seed."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (680, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 0)

    obj_info = nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-680, 140)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, -80)

    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-440, -80)
    vor.inputs["Scale"].default_value = 0.65
    links.new(geom.outputs["Position"], vor.inputs["Vector"])

    # Combine Object Info Random with Voronoi Distance so both individual and batched pedestrian meshes vary colors
    seed_mix = _math_op(nodes, links, "FRACT", _math_op(nodes, links, "ADD", obj_info.outputs["Random"], vor.outputs["Distance"], loc=(-220, 40)), loc=(-40, 40))

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (120, 120)
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (0.05, 0.07, 0.12, 1.0)   # Charcoal navy
    ramp.color_ramp.elements[1].position = 0.92
    ramp.color_ramp.elements[1].color = (0.56, 0.46, 0.22, 1.0)   # Mustard/cream coat
    e1 = ramp.color_ramp.elements.new(0.28)
    e1.color = (0.44, 0.31, 0.18, 1.0)  # Camel wool
    e2 = ramp.color_ramp.elements.new(0.48)
    e2.color = (0.38, 0.07, 0.09, 1.0)  # Burgundy jacket
    e3 = ramp.color_ramp.elements.new(0.68)
    e3.color = (0.14, 0.19, 0.11, 1.0)  # Olive parka
    links.new(seed_mix, ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    bsdf.inputs["Roughness"].default_value = 0.76
    sh = get_principled_socket(bsdf, "Sheen Weight")
    if sh:
        sh.default_value = 0.45

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_water_wake_foam_material(name="Mat_Water_Wake_Foam") -> bpy.types.Material:
    """Aerated white ship/yacht wake foam ribbons over Baltic water."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (360, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, 0)

    foam_noise = nodes.new("ShaderNodeTexNoise")
    foam_noise.location = (-500, 100)
    foam_noise.inputs["Scale"].default_value = 1.4
    foam_noise.inputs["Detail"].default_value = 7.0
    links.new(geom.outputs["Position"], foam_noise.inputs["Vector"])

    bubbles = nodes.new("ShaderNodeTexVoronoi")
    bubbles.location = (-500, -120)
    bubbles.inputs["Scale"].default_value = 4.5
    links.new(geom.outputs["Position"], bubbles.inputs["Vector"])

    foam_fac = _mix_float(nodes, links, 0.45, foam_noise.outputs["Fac"], bubbles.outputs["Distance"], loc=(-220, 40))
    col = _mix_rgba(nodes, links, foam_fac, (0.22, 0.42, 0.48, 1.0), (0.86, 0.92, 0.95, 1.0), loc=(40, 120))
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, foam_fac, 0.32, 0.65, loc=(40, 0)), bsdf.inputs["Roughness"])

    al = get_principled_socket(bsdf, "Alpha")
    if al:
        tc_w = nodes.new("ShaderNodeTexCoord"); tc_w.location = (-780, -280)
        sep_w = nodes.new("ShaderNodeSeparateXYZ"); sep_w.location = (-580, -280)
        links.new(tc_w.outputs["Generated"], sep_w.inputs["Vector"])
        # Feather edges smoothly in X & Y so boat wakes NEVER look like sharp white paper triangles!
        edge_x = _math_op(nodes, links, "SUBTRACT", 1.0, _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", sep_w.outputs["X"], 0.5, loc=(-400, -240)), loc=(-260, -240)), 2.0, loc=(-120, -240)), use_clamp=True, loc=(0, -240))
        edge_y = _math_op(nodes, links, "SUBTRACT", 1.0, _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", sep_w.outputs["Y"], 0.5, loc=(-400, -380)), loc=(-260, -380)), 2.0, loc=(-120, -380)), use_clamp=True, loc=(0, -380))
        edge_f = _math_op(nodes, links, "MULTIPLY", edge_x, edge_y, use_clamp=True, loc=(140, -300))
        links.new(_math_op(nodes, links, "MULTIPLY", _mix_float(nodes, links, foam_fac, 0.05, 0.52, loc=(40, -100)), edge_f, use_clamp=True, loc=(220, -160)), al)
    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.25

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -200)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.04
    links.new(foam_fac, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================
# SPRINT 26 / 27 — ST. PETERSBURG LINE 3 UNDERGROUND METRO & 10.3m TUNNEL PBR SHADERS
# ==============================================================================

def create_metro_tunnel_tubbing_material(name="Mat_Metro_Tunnel_Tubbing") -> bpy.types.Material:
    """
    Photo-calibrated Baltic precast B45 tunnel concrete lining (bp_01b, 0 TEX_IMAGE):
    - Pure organic multi-scale weathered B45 precast concrete + warm rusty-ochre Baltic
      iron-rich groundwater seepage stains streaming across ring seams & upper arch.
    - Mottled formwork & dampness wear (Roughness 0.38..0.90), deeper 2-layer aggregate/pitting
      Bump (0.42), strong AO(0.90) crevice darkening for 3D bolt pockets & ring grooves.
    - Zero painted brick/stripe grids (3D 1.8m tubbing grooves & bolt pockets are real geometry).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1240, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (860, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    # 1. Macro formwork & concrete batch tonal variation (contrast-expanded for OIDN)
    form_n = nodes.new("ShaderNodeTexNoise")
    form_n.location = (-1080, 320)
    form_n.inputs["Scale"].default_value = 0.42
    form_n.inputs["Detail"].default_value = 7.0
    form_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], form_n.inputs["Vector"])

    r_form = nodes.new("ShaderNodeValToRGB")
    r_form.location = (-840, 320)
    r_form.color_ramp.elements[0].position = 0.36
    r_form.color_ramp.elements[1].position = 0.64
    links.new(form_n.outputs["Fac"], r_form.inputs["Fac"])

    # 2. Vertically stretched Baltic underground damp mineral seepage streaks
    damp_map = nodes.new("ShaderNodeMapping")
    damp_map.location = (-1080, 80)
    damp_map.inputs["Scale"].default_value = (0.65, 0.65, 0.16)
    links.new(geom.outputs["Position"], damp_map.inputs["Vector"])

    damp_n = nodes.new("ShaderNodeTexNoise")
    damp_n.location = (-860, 80)
    damp_n.inputs["Scale"].default_value = 1.85
    damp_n.inputs["Detail"].default_value = 9.0
    damp_n.inputs["Roughness"].default_value = 0.76
    links.new(damp_map.outputs["Vector"], damp_n.inputs["Vector"])

    r_damp = nodes.new("ShaderNodeValToRGB")
    r_damp.location = (-620, 80)
    r_damp.color_ramp.elements[0].position = 0.38
    r_damp.color_ramp.elements[1].position = 0.62
    links.new(damp_n.outputs["Fac"], r_damp.inputs["Fac"])

    # 3. Rusty iron-rich Baltic groundwater mineral stain streaks (bp_01b ochre-brown arch stains)
    rust_map = nodes.new("ShaderNodeMapping")
    rust_map.location = (-1080, -140)
    rust_map.inputs["Scale"].default_value = (0.58, 0.58, 0.22)
    rust_map.inputs["Location"].default_value = (13.7, -7.3, 4.1)
    links.new(geom.outputs["Position"], rust_map.inputs["Vector"])

    rust_n = nodes.new("ShaderNodeTexNoise")
    rust_n.location = (-860, -140)
    rust_n.inputs["Scale"].default_value = 1.45
    rust_n.inputs["Detail"].default_value = 8.0
    rust_n.inputs["Roughness"].default_value = 0.74
    links.new(rust_map.outputs["Vector"], rust_n.inputs["Vector"])

    r_rust = nodes.new("ShaderNodeValToRGB")
    r_rust.location = (-620, -140)
    r_rust.color_ramp.elements[0].position = 0.44
    r_rust.color_ramp.elements[1].position = 0.61
    links.new(rust_n.outputs["Fac"], r_rust.inputs["Fac"])

    # 4. Medium & fine concrete aggregate + micro air-void pitting (survives 64-spp OIDN)
    meso_n = nodes.new("ShaderNodeTexNoise")
    meso_n.location = (-1080, -360)
    meso_n.inputs["Scale"].default_value = 4.8
    meso_n.inputs["Detail"].default_value = 10.0
    meso_n.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], meso_n.inputs["Vector"])

    agg_n = nodes.new("ShaderNodeTexNoise")
    agg_n.location = (-1080, -560)
    agg_n.inputs["Scale"].default_value = 26.0
    agg_n.inputs["Detail"].default_value = 12.0
    agg_n.inputs["Roughness"].default_value = 0.88
    links.new(geom.outputs["Position"], agg_n.inputs["Vector"])

    pit_vor = nodes.new("ShaderNodeTexVoronoi")
    pit_vor.location = (-1080, -760)
    pit_vor.inputs["Scale"].default_value = 52.0
    pit_vor.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], pit_vor.inputs["Vector"])

    # Base concrete tones: damp saturated concrete (0.085) -> weathered B45 concrete (0.25)
    mottle_f = _mix_float(nodes, links, 0.54, r_form.outputs["Color"], r_damp.outputs["Color"], loc=(-340, 220))
    dry_wet_col = _mix_rgba(nodes, links, mottle_f, (0.085, 0.088, 0.090, 1.0), (0.255, 0.258, 0.250, 1.0), loc=(-100, 220))

    # Layer rusty-ochre groundwater seepage stains across concrete (bp_01b iron-rich ochre streaks)
    rust_tint = _mix_rgba(nodes, links, r_form.outputs["Color"], (0.145, 0.075, 0.024, 1.0), (0.245, 0.132, 0.044, 1.0), loc=(-340, -100))
    rust_fac = _math_op(nodes, links, "MULTIPLY", r_rust.outputs["Color"], 0.72, loc=(-340, 40))
    seep_col = _mix_rgba(nodes, links, rust_fac, dry_wet_col, rust_tint, loc=(120, 200))

    agg_col = _mix_rgba(
        nodes, links, 0.30,
        seep_col,
        _mix_rgba(nodes, links, agg_n.outputs["Fac"], (0.10, 0.10, 0.10, 1.0), (0.29, 0.285, 0.275, 1.0), loc=(-340, -480)),
        loc=(320, 180),
    )

    # Strong AO(0.90) crevice darkening for 3D bolt pockets, ring grooves & cable racks
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (300, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (580, 200)
    ao_mult.inputs[0].default_value = 0.80
    links.new(agg_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.40, 0.39, 0.38, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(460, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Roughness 0.38..0.90 (damp glossy groundwater seepage vs powdery matte concrete)
    wet_r = _mix_float(nodes, links, r_damp.outputs["Color"], 0.38, 0.90, loc=(440, -20))
    links.new(_mix_float(nodes, links, rust_fac, wet_r, 0.44, loc=(620, -20)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.46

    # Deeper 2-layer chained concrete Bump (macro formwork/plaster relief -> fine aggregate & pitting 0.42)
    bump_macro = nodes.new("ShaderNodeBump")
    bump_macro.location = (280, -300)
    bump_macro.inputs["Strength"].default_value = 0.25
    bump_macro.inputs["Distance"].default_value = 0.038
    links.new(_mix_float(nodes, links, 0.50, r_form.outputs["Color"], meso_n.outputs["Fac"], loc=(-40, -300)), bump_macro.inputs["Height"])

    fine_h = _mix_float(nodes, links, 0.34, agg_n.outputs["Fac"], pit_vor.outputs["Distance"], loc=(-40, -520))
    bump_fine = nodes.new("ShaderNodeBump")
    bump_fine.location = (560, -300)
    bump_fine.inputs["Strength"].default_value = 0.42
    bump_fine.inputs["Distance"].default_value = 0.018
    links.new(fine_h, bump_fine.inputs["Height"])
    links.new(bump_macro.outputs["Normal"], bump_fine.inputs["Normal"])
    links.new(bump_fine.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_tunnel_wet_invert_material(name="Mat_Metro_Tunnel_Wet_Invert") -> bpy.types.Material:
    """
    Dark damp reflective concrete drainage trough / standing puddle floor (bp_01b, mref_01, 0 TEX_IMAGE):
    - Standing-water puddle mask flattens micro-bump & drops Roughness to 0.08 with Coat=0.65..0.85,
      reflecting overhead tunnel LEDs & glossy red fire pipes like a broken dark mirror.
    - Damp silt-stained margins blend up to Roughness 0.48 with concrete aggregate micro-relief.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1180, 0)

    # Elongated longitudinal puddle distribution along tunnel drainage trough
    pud_map = nodes.new("ShaderNodeMapping")
    pud_map.location = (-940, 200)
    pud_map.inputs["Scale"].default_value = (0.28, 0.72, 0.80)
    links.new(geom.outputs["Position"], pud_map.inputs["Vector"])

    pud_n = nodes.new("ShaderNodeTexNoise")
    pud_n.location = (-720, 200)
    pud_n.inputs["Scale"].default_value = 0.85
    pud_n.inputs["Detail"].default_value = 6.0
    pud_n.inputs["Roughness"].default_value = 0.62
    links.new(pud_map.outputs["Vector"], pud_n.inputs["Vector"])

    # Puddle mask: 1.0 = standing reflective water, 0.0 = damp wet concrete trough
    r_pud = nodes.new("ShaderNodeValToRGB")
    r_pud.location = (-480, 200)
    r_pud.color_ramp.elements[0].position = 0.43
    r_pud.color_ramp.elements[1].position = 0.56
    links.new(pud_n.outputs["Fac"], r_pud.inputs["Fac"])

    # Silt & fine aggregate concrete texture underneath water film
    silt_n = nodes.new("ShaderNodeTexNoise")
    silt_n.location = (-720, -40)
    silt_n.inputs["Scale"].default_value = 3.2
    silt_n.inputs["Detail"].default_value = 8.0
    silt_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], silt_n.inputs["Vector"])

    agg_n = nodes.new("ShaderNodeTexNoise")
    agg_n.location = (-720, -260)
    agg_n.inputs["Scale"].default_value = 22.0
    agg_n.inputs["Detail"].default_value = 10.0
    agg_n.inputs["Roughness"].default_value = 0.85
    links.new(geom.outputs["Position"], agg_n.inputs["Vector"])

    # Subtle dark wet concrete & iron-silt tones (darker where water pools)
    damp_col = _mix_rgba(nodes, links, silt_n.outputs["Fac"], (0.045, 0.042, 0.038, 1.0), (0.088, 0.082, 0.074, 1.0), loc=(-180, 40))
    puddle_col = _mix_rgba(nodes, links, silt_n.outputs["Fac"], (0.014, 0.015, 0.015, 1.0), (0.028, 0.026, 0.022, 1.0), loc=(-180, 220))
    wet_col = _mix_rgba(nodes, links, r_pud.outputs["Color"], damp_col, puddle_col, loc=(120, 160))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.75
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (420, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(wet_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.45, 0.44, 0.43, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(300, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Roughness 0.08..0.48 (mirror-wet standing puddles -> damp concrete margins)
    links.new(_mix_float(nodes, links, r_pud.outputs["Color"], 0.48, 0.08, loc=(360, -20)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.62

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, r_pud.outputs["Color"], 0.45, 0.85, loc=(360, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        links.new(_mix_float(nodes, links, r_pud.outputs["Color"], 0.16, 0.02, loc=(360, -180)), cr)
    cior = get_principled_socket(bsdf, "Coat IOR")
    if cior:
        cior.default_value = 1.333

    # Concrete bump attenuated in standing water puddles so water mirrors overhead lights cleanly
    dry_mask = _math_op(nodes, links, "SUBTRACT", 1.0, r_pud.outputs["Color"], loc=(120, -260))
    bump_str = _math_op(nodes, links, "MULTIPLY", dry_mask, 0.28, loc=(300, -260))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (480, -280)
    bump.inputs["Distance"].default_value = 0.018
    links.new(bump_str, bump.inputs["Strength"])
    links.new(_mix_float(nodes, links, 0.45, silt_n.outputs["Fac"], agg_n.outputs["Fac"], loc=(120, -380)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_tunnel_concrete_bed_material(name="Mat_Metro_Tunnel_Concrete_Bed") -> bpy.types.Material:
    """Weathered ballastless LVT concrete invert bed & sleepers w/ dark rail-grease & brake-dust wear."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    # Longitudinal rail-grease & brake-dust streak noise along track axis
    grease_map = nodes.new("ShaderNodeMapping")
    grease_map.location = (-820, 180)
    grease_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-65.0))
    grease_map.inputs["Scale"].default_value = (0.07, 0.55, 0.40)
    links.new(geom.outputs["Position"], grease_map.inputs["Vector"])

    grease_n = nodes.new("ShaderNodeTexNoise")
    grease_n.location = (-600, 180)
    grease_n.inputs["Scale"].default_value = 1.4
    grease_n.inputs["Detail"].default_value = 8.0
    grease_n.inputs["Roughness"].default_value = 0.72
    links.new(grease_map.outputs["Vector"], grease_n.inputs["Vector"])

    r_grease = nodes.new("ShaderNodeValToRGB")
    r_grease.location = (-360, 180)
    r_grease.color_ramp.elements[0].position = 0.36
    r_grease.color_ramp.elements[1].position = 0.64
    links.new(grease_n.outputs["Fac"], r_grease.inputs["Fac"])

    agg_n = nodes.new("ShaderNodeTexNoise")
    agg_n.location = (-600, -100)
    agg_n.inputs["Scale"].default_value = 18.0
    agg_n.inputs["Detail"].default_value = 12.0
    agg_n.inputs["Roughness"].default_value = 0.85
    links.new(geom.outputs["Position"], agg_n.inputs["Vector"])

    bed_col = _mix_rgba(nodes, links, r_grease.outputs["Color"], (0.105, 0.100, 0.095, 1.0), (0.285, 0.282, 0.275, 1.0), loc=(-80, 160))
    col_grain = _mix_rgba(nodes, links, 0.25, bed_col, _mix_rgba(nodes, links, agg_n.outputs["Fac"], (0.14, 0.138, 0.135, 1.0), (0.33, 0.325, 0.315, 1.0), loc=(-260, -100)), loc=(120, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 320)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.70
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 160)
    ao_mult.inputs[0].default_value = 0.72
    links.new(col_grain, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.50, 0.50, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(300, 320)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, r_grease.outputs["Color"], 0.54, 0.88, loc=(240, -40)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.42

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -220)
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.022
    links.new(_mix_float(nodes, links, 0.45, r_grease.outputs["Color"], agg_n.outputs["Fac"], loc=(40, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_steel_rail_material(name="Mat_Metro_Steel_Rail") -> bpy.types.Material:
    """Brushed/polished steel running rail (bright wheel-polished crown vs darker oxidized web)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 0)

    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-700, 180)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    is_crown = _math_op(nodes, links, "GREATER_THAN", sep_n.outputs["Z"], 0.72, loc=(-480, 180))

    streak_map = nodes.new("ShaderNodeMapping")
    streak_map.location = (-700, -80)
    streak_map.inputs["Scale"].default_value = (0.15, 2.8, 2.8)
    links.new(geom.outputs["Position"], streak_map.inputs["Vector"])

    polish = nodes.new("ShaderNodeTexNoise")
    polish.location = (-480, -80)
    polish.inputs["Scale"].default_value = 6.0
    polish.inputs["Detail"].default_value = 8.0
    polish.inputs["Roughness"].default_value = 0.65
    links.new(streak_map.outputs["Vector"], polish.inputs["Vector"])

    crown_col = _mix_rgba(nodes, links, polish.outputs["Fac"], (0.50, 0.52, 0.55, 1.0), (0.68, 0.70, 0.73, 1.0), loc=(-140, 80))
    web_col = _mix_rgba(nodes, links, polish.outputs["Fac"], (0.24, 0.21, 0.19, 1.0), (0.36, 0.34, 0.33, 1.0), loc=(-140, -100))
    links.new(_mix_rgba(nodes, links, is_crown, web_col, crown_col, loc=(180, 140)), bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.96
    crown_r = _mix_float(nodes, links, polish.outputs["Fac"], 0.14, 0.22, loc=(20, -40))
    links.new(_mix_float(nodes, links, is_crown, 0.24, crown_r, loc=(220, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    links.new(polish.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_third_rail_cover_material(name="Mat_Metro_Third_Rail_Cover") -> bpy.types.Material:
    """Authentic St. Petersburg safety orange-yellow ribbed fiberglass 825V contact-rail shroud."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    rib = nodes.new("ShaderNodeTexWave")
    rib.location = (-580, -120)
    rib.wave_type = "BANDS"
    rib.bands_direction = "X"
    rib.inputs["Scale"].default_value = 6.0
    links.new(geom.outputs["Position"], rib.inputs["Vector"])

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-580, 120)
    wear.inputs["Scale"].default_value = 2.2
    wear.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    col = _mix_rgba(nodes, links, wear.outputs["Fac"], (0.78, 0.29, 0.015, 1.0), (0.92, 0.38, 0.025, 1.0), loc=(-120, 120))
    links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.25

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -160)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.012
    links.new(rib.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_begovaya_orange_material(name="Mat_Metro_Begovaya_Orange_Panel") -> bpy.types.Material:
    """
    Signature Station 'Begovaya' deep high-gloss burnt tangerine-orange enamel cladding (bp_02b, 0 TEX_IMAGE):
    - Deep rich burnt tangerine-orange (sRGB #D44E08 -> linear ~(0.65, 0.075, 0.0025)), zero pale pastel peach.
    - Metallic 0.25, Roughness 0.16, Coat Weight 0.75 (Coat Roughness 0.032) for crisp downlight streaks.
    - Ultra-fine 250mm cassette micro-seam + AO(0.45) crevice darkening inside real 3D horizontal slats.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-920, 160)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-920, -80)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-740, -80)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-560, -80)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-360, 100)
    links.new(vm_d.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    # Subtle 250mm horizontal aluminum cassette vertical butt-joints + per-slat micro-tonality
    panels = nodes.new("ShaderNodeTexBrick")
    panels.location = (-160, 140)
    panels.offset = 0.0
    panels.inputs["Scale"].default_value = 1.0
    panels.inputs["Brick Width"].default_value = 2.4
    panels.inputs["Row Height"].default_value = 0.25
    panels.inputs["Mortar Size"].default_value = 0.005
    panels.inputs["Mortar Smooth"].default_value = 0.06
    panels.inputs["Color1"].default_value = (0.500, 0.046, 0.0008, 1.0)
    panels.inputs["Color2"].default_value = (0.580, 0.058, 0.0014, 1.0)
    panels.inputs["Mortar"].default_value = (0.042, 0.008, 0.0010, 1.0)
    links.new(comb_uv.outputs["Vector"], panels.inputs["Vector"])

    # Micro enamel sheen variation so highlights shimmer organically across curved/flat walls
    sheen_n = nodes.new("ShaderNodeTexNoise")
    sheen_n.location = (-160, -180)
    sheen_n.inputs["Scale"].default_value = 6.5
    sheen_n.inputs["Detail"].default_value = 4.0
    sheen_n.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], sheen_n.inputs["Vector"])

    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, panels.outputs["Fac"], loc=(100, 160))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (100, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.45
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (380, 180)
    ao_mult.inputs[0].default_value = 0.65
    links.new(panels.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.38, 0.22, 0.14, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(260, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, panel_mask, 0.48, 0.25, loc=(360, 40)), bsdf.inputs["Metallic"])
    panel_r = _mix_float(nodes, links, sheen_n.outputs["Fac"], 0.145, 0.175, loc=(140, -120))
    links.new(_mix_float(nodes, links, panel_mask, 0.48, panel_r, loc=(360, -40)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.58
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, panel_mask, 0.12, 0.75, loc=(360, -120)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.032

    bump = nodes.new("ShaderNodeBump")
    bump.location = (380, -240)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    links.new(panel_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_zenit_blue_material(name="Mat_Metro_Zenit_Blue_Glass") -> bpy.types.Material:
    """
    Signature Station 'Zenit' deep midnight-navy glossy architectural glass columns (bp_03b, 0 TEX_IMAGE):
    - Deep midnight-navy glass (sRGB #0A1940 -> linear ~(0.004, 0.011, 0.052)), Roughness 0.04, Coat 1.0.
    - Ultra-fine subtle sapphire metallic mica sparkle (Voronoi Scale=280, sparse high threshold & subtle
      contrast so columns mirror overhead ceiling coves with zero bright baby-blue TV snow!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1060, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (680, 0)
    bsdf.inputs["IOR"].default_value = 1.52

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1180, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-940, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-940, -60)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-760, -60)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-580, -60)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-380, 120)
    links.new(vm_d.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    # Fine laminated glass panel joints (deep midnight-navy #0A1940 base)
    panels = nodes.new("ShaderNodeTexBrick")
    panels.location = (-180, 160)
    panels.offset = 0.0
    panels.inputs["Scale"].default_value = 1.0
    panels.inputs["Brick Width"].default_value = 1.5
    panels.inputs["Row Height"].default_value = 1.4
    panels.inputs["Mortar Size"].default_value = 0.006
    panels.inputs["Mortar Smooth"].default_value = 0.05
    panels.inputs["Color1"].default_value = (0.0026, 0.0078, 0.040, 1.0)
    panels.inputs["Color2"].default_value = (0.0040, 0.0105, 0.050, 1.0)
    panels.inputs["Mortar"].default_value = (0.0015, 0.0035, 0.014, 1.0)
    links.new(comb_uv.outputs["Vector"], panels.inputs["Vector"])

    # Gentle deep nautical-sapphire cloud depth beneath the clear glass surface
    depth_n = nodes.new("ShaderNodeTexNoise")
    depth_n.location = (-380, -140)
    depth_n.inputs["Scale"].default_value = 2.6
    depth_n.inputs["Detail"].default_value = 5.0
    depth_n.inputs["Roughness"].default_value = 0.60
    links.new(geom.outputs["Position"], depth_n.inputs["Vector"])

    # Ultra-fine crisp sparkling sapphire metallic mica flecks (Voronoi Scale=260, ~6% bright starry specks, bp_03b)
    vor_sp = nodes.new("ShaderNodeTexVoronoi")
    vor_sp.location = (-380, -340)
    vor_sp.feature = "F1"
    vor_sp.inputs["Scale"].default_value = 260.0
    vor_sp.inputs["Randomness"].default_value = 0.98
    links.new(geom.outputs["Position"], vor_sp.inputs["Vector"])

    sep_sp = nodes.new("ShaderNodeSeparateColor")
    sep_sp.location = (-160, -340)
    links.new(vor_sp.outputs["Color"], sep_sp.inputs["Color"])

    # High-contrast ~6% crisp tiny starry sapphire-silver flecks (0.935..0.965 ramp)
    r_sp = nodes.new("ShaderNodeValToRGB")
    r_sp.location = (40, -340)
    r_sp.color_ramp.elements[0].position = 0.935
    r_sp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    r_sp.color_ramp.elements[1].position = 0.965
    r_sp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(sep_sp.outputs["Red"], r_sp.inputs["Fac"])

    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, panels.outputs["Fac"], loc=(100, 180))
    depth_col = _mix_rgba(
        nodes, links, 0.35,
        panels.outputs["Color"],
        _mix_rgba(nodes, links, depth_n.outputs["Fac"], (0.0025, 0.0075, 0.038, 1.0), (0.0055, 0.0145, 0.066, 1.0), loc=(-100, -140)),
        loc=(180, 100),
    )
    mica_fac = _math_op(nodes, links, "MULTIPLY", r_sp.outputs["Color"], panel_mask, loc=(280, -240))
    final_col = _mix_rgba(nodes, links, mica_fac, depth_col, (0.095, 0.225, 0.620, 1.0), loc=(420, 140))

    links.new(final_col, bsdf.inputs["Base Color"])
    panel_met = _mix_float(nodes, links, mica_fac, 0.12, 0.85, loc=(280, 20))
    links.new(_mix_float(nodes, links, panel_mask, 0.45, panel_met, loc=(440, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, panel_mask, 0.28, 0.04, loc=(440, -60)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.78
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, panel_mask, 0.15, 1.0, loc=(420, -140)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.012

    bump = nodes.new("ShaderNodeBump")
    bump.location = (420, -280)
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.006
    links.new(panel_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_psd_glass_material(name="Mat_Metro_PSD_Glass") -> bpy.types.Material:
    """Crystal-clear laminated architectural glass Platform Screen Doors (PSD)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (580, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)

    bsdf.inputs["Base Color"].default_value = (0.90, 0.96, 0.95, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.02
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.88
    al = get_principled_socket(bsdf, "Alpha")
    if al:
        al.default_value = 0.26
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.85
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_train_green_material(name="Mat_Metro_Train_Line3_Green") -> bpy.types.Material:
    """Authentic St. Petersburg Line 3 emerald-green metallic metro car livery ('NeVa' / 'Baltiets')."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.01, 0.36, 0.14, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.42
    bsdf.inputs["Roughness"].default_value = 0.20
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.85
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.035

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_train_graphite_material(name="Mat_Metro_Train_Graphite") -> bpy.types.Material:
    """Dark satin anthracite lower metro car skirt, window surround & roof shroud."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.09, 0.10, 0.11, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    bsdf.inputs["Roughness"].default_value = 0.28
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_fire_pipe_red_material(name="Mat_Metro_Fire_Pipe_Red") -> bpy.types.Material:
    """Glossy safety-red tunnel fire-suppression standpipe."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.64, 0.035, 0.025, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.30
    bsdf.inputs["Roughness"].default_value = 0.30
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.45

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_cable_jacket_material(name="Mat_Metro_Cable_Jacket") -> bpy.types.Material:
    """Ribbed matte-black heavy 825V traction & signaling tunnel cable jacket."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, 0)

    corrug = nodes.new("ShaderNodeTexWave")
    corrug.location = (-400, -100)
    corrug.wave_type = "BANDS"
    corrug.bands_direction = "X"
    corrug.inputs["Scale"].default_value = 24.0
    links.new(geom.outputs["Position"], corrug.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.045, 0.047, 0.050, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.62

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -140)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.008
    links.new(corrug.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_train_salon_warm_material(name="Mat_Metro_Train_Salon_Warm") -> bpy.types.Material:
    """
    Glossy dark-tinted metro train glass revealing warm illuminated passenger cabin depth:
    - Smoked glass exterior (Coat=1.0, Coat Roughness=0.04, Roughness=0.08, IOR=1.52) reflecting
      tunnel lights & station columns cleanly instead of glowing as flat white stickers.
    - Procedural vertical interior ceiling-shadow / warm 3600K cabin / seat-band gradient
      (Emission Strength=1.65, 0 TEX_IMAGE).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    bsdf.inputs["Base Color"].default_value = (0.032, 0.040, 0.048, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.10
    bsdf.inputs["Roughness"].default_value = 0.08
    bsdf.inputs["IOR"].default_value = 1.52

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.85
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.04

    # Interior cabin vertical depth gradient (seat shadow -> warm lit salon -> upper ceiling trim)
    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, -140)
    sep_obj = nodes.new("ShaderNodeSeparateXYZ")
    sep_obj.location = (-660, -140)
    links.new(tc.outputs["Object"], sep_obj.inputs["Vector"])

    # Window band sits in local Z ~ 1.4..2.5m on metro cars; normalize via MapRange
    mr_v = nodes.new("ShaderNodeMapRange")
    mr_v.location = (-440, -100)
    mr_v.clamp = True
    mr_v.inputs["From Min"].default_value = 1.35
    mr_v.inputs["From Max"].default_value = 2.55
    mr_v.inputs["To Min"].default_value = 0.0
    mr_v.inputs["To Max"].default_value = 1.0
    links.new(sep_obj.outputs["Z"], mr_v.inputs["Value"])

    # Subtle interior pillar/handrail modulation along car length
    cabin_n = nodes.new("ShaderNodeTexNoise")
    cabin_n.location = (-660, -340)
    cabin_n.inputs["Scale"].default_value = 1.4
    cabin_n.inputs["Detail"].default_value = 4.0
    links.new(tc.outputs["Object"], cabin_n.inputs["Vector"])

    ramp_v = nodes.new("ShaderNodeValToRGB")
    ramp_v.location = (-180, -120)
    ramp_v.color_ramp.elements[0].position = 0.08
    ramp_v.color_ramp.elements[0].color = (0.22, 0.16, 0.11, 1.0)  # Lower seat-back shadow
    ramp_v.color_ramp.elements[1].position = 0.94
    ramp_v.color_ramp.elements[1].color = (0.38, 0.34, 0.28, 1.0)  # Upper ceiling cove shadow
    e_mid1 = ramp_v.color_ramp.elements.new(0.36)
    e_mid1.color = (0.88, 0.68, 0.42, 1.0)                         # Warm cabin backrest glow
    e_mid2 = ramp_v.color_ramp.elements.new(0.68)
    e_mid2.color = (1.0, 0.86, 0.62, 1.0)                          # Bright upper cabin light strip
    links.new(mr_v.outputs["Result"], ramp_v.inputs["Fac"])

    mod_col = nodes.new("ShaderNodeMix")
    mod_col.data_type = "RGBA"
    mod_col.blend_type = "MULTIPLY"
    mod_col.location = (200, -180)
    mod_col.inputs[0].default_value = 0.45
    links.new(ramp_v.outputs["Color"], mod_col.inputs[6])
    links.new(_mix_rgba(nodes, links, cabin_n.outputs["Fac"], (0.62, 0.58, 0.54, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(-180, -340)), mod_col.inputs[7])

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(mod_col.outputs[2], ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 1.65

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_chrome_mirror_material(name="Mat_Metro_Chrome_Mirror") -> bpy.types.Material:
    """
    True architectural mirror-polished stainless chrome (bp_02b, 0 TEX_IMAGE):
    - BaseColor ~(0.92, 0.94, 0.96), Metallic 1.0, Roughness 0.035 (micro-varied 0.028..0.042).
    - Designed for Begovaya mirror-chrome columns, 4-blade propeller capitals & curved valance cove.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (460, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, 0)

    # Subtle architectural sheet-metal polish micro-variation (keeps razor-sharp reflections)
    pol_n = nodes.new("ShaderNodeTexNoise")
    pol_n.location = (-460, 120)
    pol_n.inputs["Scale"].default_value = 3.6
    pol_n.inputs["Detail"].default_value = 4.0
    pol_n.inputs["Roughness"].default_value = 0.50
    links.new(geom.outputs["Position"], pol_n.inputs["Vector"])

    oil_n = nodes.new("ShaderNodeTexNoise")
    oil_n.location = (-460, -140)
    oil_n.inputs["Scale"].default_value = 1.3
    oil_n.inputs["Detail"].default_value = 2.0
    oil_n.inputs["Roughness"].default_value = 0.40
    links.new(geom.outputs["Position"], oil_n.inputs["Vector"])

    links.new(
        _mix_rgba(nodes, links, pol_n.outputs["Fac"], (0.91, 0.93, 0.95, 1.0), (0.93, 0.95, 0.97, 1.0), loc=(-100, 140)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 1.0
    links.new(_mix_float(nodes, links, pol_n.outputs["Fac"], 0.028, 0.042, loc=(-100, -20)), bsdf.inputs["Roughness"])

    # Whisper-subtle sheet-metal oil-canning normal micro-variation (0.010)
    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -180)
    bump.inputs["Strength"].default_value = 0.010
    bump.inputs["Distance"].default_value = 0.005
    links.new(oil_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_floor_granite_polished_material(name="Mat_Metro_Floor_Granite_Polished") -> bpy.types.Material:
    """
    Mirror-polished speckled light-grey Baltic station granite floor (bp_02b, bp_03b, 0 TEX_IMAGE):
    - Rectilinear 0.60m granite slabs w/ hairline joints, salt-and-pepper biotite/quartz speckle,
      subtle slab-to-slab tonal variation, Roughness 0.07..0.12, Coat Weight 0.85.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1120, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (740, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    # 0.60m x 0.60m rectilinear polished station granite slabs
    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-780, 220)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 0.60
    slabs.inputs["Row Height"].default_value = 0.60
    slabs.inputs["Mortar Size"].default_value = 0.005
    slabs.inputs["Mortar Smooth"].default_value = 0.04
    slabs.inputs["Color1"].default_value = (0.225, 0.232, 0.236, 1.0)
    slabs.inputs["Color2"].default_value = (0.295, 0.302, 0.306, 1.0)
    slabs.inputs["Mortar"].default_value = (0.048, 0.050, 0.052, 1.0)
    links.new(geom.outputs["Position"], slabs.inputs["Vector"])

    # Salt-and-pepper granite mineral speckle (dark biotite flecks + bright quartz grains)
    biotite = nodes.new("ShaderNodeTexVoronoi")
    biotite.location = (-780, -80)
    biotite.feature = "F1"
    biotite.inputs["Scale"].default_value = 92.0
    biotite.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], biotite.inputs["Vector"])

    sep_bio = nodes.new("ShaderNodeSeparateColor")
    sep_bio.location = (-560, -80)
    links.new(biotite.outputs["Color"], sep_bio.inputs["Color"])

    r_bio = nodes.new("ShaderNodeValToRGB")
    r_bio.location = (-340, -80)
    r_bio.color_ramp.elements[0].position = 0.62
    r_bio.color_ramp.elements[1].position = 0.82
    links.new(sep_bio.outputs["Red"], r_bio.inputs["Fac"])

    quartz = nodes.new("ShaderNodeTexNoise")
    quartz.location = (-780, -300)
    quartz.inputs["Scale"].default_value = 42.0
    quartz.inputs["Detail"].default_value = 10.0
    quartz.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], quartz.inputs["Vector"])

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-780, -500)
    wear.inputs["Scale"].default_value = 0.9
    wear.inputs["Detail"].default_value = 4.0
    wear.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, slabs.outputs["Fac"], loc=(-340, 220))
    bio_in_slab = _math_op(nodes, links, "MULTIPLY", r_bio.outputs["Color"], slab_mask, loc=(-80, -40))

    q_col = _mix_rgba(
        nodes, links, 0.24,
        slabs.outputs["Color"],
        _mix_rgba(nodes, links, quartz.outputs["Fac"], (0.21, 0.215, 0.22, 1.0), (0.46, 0.468, 0.472, 1.0), loc=(-340, -300)),
        loc=(100, 180),
    )
    speck_col = _mix_rgba(nodes, links, _math_op(nodes, links, "MULTIPLY", bio_in_slab, 0.52, loc=(100, -40)), q_col, (0.095, 0.098, 0.102, 1.0), loc=(380, 180))
    links.new(speck_col, bsdf.inputs["Base Color"])

    # Mirror-polished granite roughness 0.07..0.12 on face, 0.52 in hairline joint
    face_r = _mix_float(nodes, links, wear.outputs["Fac"], 0.07, 0.12, loc=(120, -240))
    links.new(_mix_float(nodes, links, slab_mask, 0.52, face_r, loc=(420, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.62
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, slab_mask, 0.08, 0.85, loc=(420, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.025

    bump = nodes.new("ShaderNodeBump")
    bump.location = (440, -240)
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.005
    links.new(slab_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_floor_granite_black_material(name="Mat_Metro_Floor_Granite_Black") -> bpy.types.Material:
    """
    Mirror-polished jet-black gabbro/granite floor (bp_02b, bp_03b, 0 TEX_IMAGE):
    - Deep jet-black BaseColor ~(0.015, 0.016, 0.018), Roughness 0.04..0.08, Coat Weight 0.92.
    - Used for Zenit's 1.8m PSD edge strip & Begovaya diagonal black granite inlay bands.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-680, 180)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 0.80
    slabs.inputs["Row Height"].default_value = 0.80
    slabs.inputs["Mortar Size"].default_value = 0.004
    slabs.inputs["Mortar Smooth"].default_value = 0.04
    slabs.inputs["Color1"].default_value = (0.013, 0.014, 0.016, 1.0)
    slabs.inputs["Color2"].default_value = (0.018, 0.019, 0.022, 1.0)
    slabs.inputs["Mortar"].default_value = (0.005, 0.005, 0.006, 1.0)
    links.new(geom.outputs["Position"], slabs.inputs["Vector"])

    # Subtle dark gabbro mineral shimmer
    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-680, -100)
    grain.inputs["Scale"].default_value = 65.0
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-680, -320)
    wear.inputs["Scale"].default_value = 1.1
    wear.inputs["Detail"].default_value = 4.0
    wear.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, slabs.outputs["Fac"], loc=(-260, 180))
    gabbro_col = _mix_rgba(
        nodes, links, 0.22,
        slabs.outputs["Color"],
        _mix_rgba(nodes, links, grain.outputs["Fac"], (0.010, 0.011, 0.013, 1.0), (0.028, 0.030, 0.034, 1.0), loc=(-260, -100)),
        loc=(180, 160),
    )
    links.new(gabbro_col, bsdf.inputs["Base Color"])

    face_r = _mix_float(nodes, links, wear.outputs["Fac"], 0.04, 0.08, loc=(40, -180))
    links.new(_mix_float(nodes, links, slab_mask, 0.42, face_r, loc=(320, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.68
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, slab_mask, 0.10, 0.92, loc=(320, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.016

    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -240)
    bump.inputs["Strength"].default_value = 0.038
    bump.inputs["Distance"].default_value = 0.004
    links.new(slab_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_floor_granite_ochre_material(name="Mat_Metro_Floor_Granite_Ochre") -> bpy.types.Material:
    """
    Polished warm brown-ochre Baltic granite floor (bp_02b, 0 TEX_IMAGE):
    - Warm ochre-brown BaseColor ~(0.18, 0.10, 0.045), Roughness 0.08..0.13, Coat Weight 0.82.
    - Used for Begovaya platform diagonal ochre-granite architectural inlay bands.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-680, 180)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 0.80
    slabs.inputs["Row Height"].default_value = 0.80
    slabs.inputs["Mortar Size"].default_value = 0.005
    slabs.inputs["Mortar Smooth"].default_value = 0.04
    slabs.inputs["Color1"].default_value = (0.135, 0.068, 0.026, 1.0)
    slabs.inputs["Color2"].default_value = (0.175, 0.092, 0.038, 1.0)
    slabs.inputs["Mortar"].default_value = (0.035, 0.020, 0.009, 1.0)
    links.new(geom.outputs["Position"], slabs.inputs["Vector"])

    # Warm Baltic granite crystal grain (quartz + dark biotite flecks)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-680, -100)
    grain.inputs["Scale"].default_value = 54.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    biotite_o = nodes.new("ShaderNodeTexVoronoi")
    biotite_o.location = (-680, -520)
    biotite_o.feature = "F1"
    biotite_o.inputs["Scale"].default_value = 88.0
    biotite_o.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], biotite_o.inputs["Vector"])

    sep_bo = nodes.new("ShaderNodeSeparateColor")
    sep_bo.location = (-480, -520)
    links.new(biotite_o.outputs["Color"], sep_bo.inputs["Color"])

    r_bo = nodes.new("ShaderNodeValToRGB")
    r_bo.location = (-280, -520)
    r_bo.color_ramp.elements[0].position = 0.66
    r_bo.color_ramp.elements[1].position = 0.84
    links.new(sep_bo.outputs["Red"], r_bo.inputs["Fac"])

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-680, -320)
    wear.inputs["Scale"].default_value = 1.0
    wear.inputs["Detail"].default_value = 4.0
    wear.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, slabs.outputs["Fac"], loc=(-260, 180))
    ochre_base = _mix_rgba(
        nodes, links, 0.30,
        slabs.outputs["Color"],
        _mix_rgba(nodes, links, grain.outputs["Fac"], (0.095, 0.048, 0.018, 1.0), (0.225, 0.125, 0.056, 1.0), loc=(-260, -100)),
        loc=(20, 160),
    )
    bo_fac = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", r_bo.outputs["Color"], slab_mask, loc=(-80, -440)), 0.45, loc=(80, -440))
    ochre_col = _mix_rgba(nodes, links, bo_fac, ochre_base, (0.042, 0.024, 0.012, 1.0), loc=(220, 160))
    links.new(ochre_col, bsdf.inputs["Base Color"])

    face_r = _mix_float(nodes, links, wear.outputs["Fac"], 0.08, 0.13, loc=(40, -180))
    links.new(_mix_float(nodes, links, slab_mask, 0.48, face_r, loc=(320, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.60
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, slab_mask, 0.08, 0.82, loc=(320, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.028

    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -240)
    bump.inputs["Strength"].default_value = 0.042
    bump.inputs["Distance"].default_value = 0.005
    links.new(slab_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_train_glass_tinted_material(name="Mat_Metro_Train_Glass_Tinted") -> bpy.types.Material:
    """
    True transparent dark-tinted 81-556.2 'NeVa' metro windshield & side window glass (bp_04, 0 TEX_IMAGE):
    - BaseColor (0.18, 0.24, 0.26), Transmission Weight 0.84, Roughness 0.025, IOR 1.52,
      Coat Weight 1.0, Thin Wall True so you clearly see into the 3D driver cab & passenger salon!
    - Shadow-ray transparent passthrough prevents refractive shadow blocking inside the cabin.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 120)

    bsdf.inputs["Base Color"].default_value = (0.18, 0.24, 0.26, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.84
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.38
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.012
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    # Architectural Cycles glass: let shadow rays pass tinted light into 3D cabin & driver cab
    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (220, 340)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, -240)
    transp.inputs["Color"].default_value = (0.58, 0.66, 0.68, 1.0)

    mix_s = nodes.new("ShaderNodeMixShader")
    mix_s.location = (560, 40)
    links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_s.inputs[1])
    links.new(transp.outputs["BSDF"], mix_s.inputs[2])

    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_metro_train_white_material(name="Mat_Metro_Train_White_Lacquer") -> bpy.types.Material:
    """
    Glossy automotive white fiberglass/lacquer nose, bumper & stripe on 81-556.2 'NeVa' (bp_04, 0 TEX_IMAGE):
    - BaseColor (0.86, 0.88, 0.89), Roughness 0.16, Coat Weight 0.90 (Coat Roughness 0.025).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (740, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-540, 0)

    lacq_n = nodes.new("ShaderNodeTexNoise")
    lacq_n.location = (-260, -120)
    lacq_n.inputs["Scale"].default_value = 18.0
    lacq_n.inputs["Detail"].default_value = 4.0
    lacq_n.inputs["Roughness"].default_value = 0.50
    links.new(geom.outputs["Position"], lacq_n.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.86, 0.88, 0.89, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.16

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.56
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.90
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.025

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -160)
    bump.inputs["Strength"].default_value = 0.008
    bump.inputs["Distance"].default_value = 0.003
    links.new(lacq_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_train_seat_blue_material(name="Mat_Metro_Train_Seat_Blue") -> bpy.types.Material:
    """
    Authentic St. Petersburg 81-556.2 'NeVa' vivid cobalt-blue woven seat moquette (bp_04b, 0 TEX_IMAGE):
    - Object-space coordinates so swirling moquette pattern locks rigidly to moving metro cars.
    - Rich royal-cobalt plush base (0.012, 0.055, 0.34) interwoven with vivid turquoise-cyan swirling
      wave motif (0.015, 0.34, 0.54) & deep midnight-navy troughs (0.005, 0.016, 0.12).
    - Cobalt-tinted fabric Sheen (Sheen Weight 0.55, Sheen Tint cobalt — ZERO pale-grey washout at
      grazing aisle viewing angles!), matte Roughness 0.86 (0.82..0.90), cross-weave plush bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1060, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (680, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1120, 0)

    # Organic swirling NeVa moquette upholstery ribbons locked to Object space (bp_04b)
    swirl = nodes.new("ShaderNodeTexWave")
    swirl.location = (-760, 200)
    swirl.wave_type = "BANDS"
    swirl.bands_direction = "DIAGONAL"
    swirl.inputs["Scale"].default_value = 12.5
    swirl.inputs["Distortion"].default_value = 9.0
    swirl.inputs["Detail"].default_value = 4.0
    swirl.inputs["Detail Scale"].default_value = 2.0
    links.new(tc.outputs["Object"], swirl.inputs["Vector"])

    ramp_m = nodes.new("ShaderNodeValToRGB")
    ramp_m.location = (-460, 200)
    ramp_m.color_ramp.elements[0].position = 0.16
    ramp_m.color_ramp.elements[0].color = (0.005, 0.016, 0.120, 1.0)   # Deep midnight navy base
    ramp_m.color_ramp.elements[1].position = 0.86
    ramp_m.color_ramp.elements[1].color = (0.015, 0.340, 0.540, 1.0)   # Bright turquoise-cyan swirl line
    e1 = ramp_m.color_ramp.elements.new(0.48)
    e1.color = (0.012, 0.055, 0.340, 1.0)                               # Vivid royal-cobalt plush body
    e2 = ramp_m.color_ramp.elements.new(0.70)
    e2.color = (0.014, 0.185, 0.460, 1.0)                               # Electric cobalt-cyan transition
    links.new(swirl.outputs["Fac"], ramp_m.inputs["Fac"])

    # Fine cross-hatch woven textile micro-structure
    wx = nodes.new("ShaderNodeTexWave")
    wx.location = (-760, -100)
    wx.wave_type = "BANDS"
    wx.bands_direction = "X"
    wx.inputs["Scale"].default_value = 115.0
    links.new(tc.outputs["Object"], wx.inputs["Vector"])

    wy = nodes.new("ShaderNodeTexWave")
    wy.location = (-760, -320)
    wy.wave_type = "BANDS"
    wy.bands_direction = "Y"
    wy.inputs["Scale"].default_value = 115.0
    links.new(tc.outputs["Object"], wy.inputs["Vector"])

    weave_h = _mix_float(nodes, links, 0.50, wx.outputs["Fac"], wy.outputs["Fac"], loc=(-400, -200))

    # AO darkening in seat creases & bolster seams
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.28
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (280, 180)
    ao_mult.inputs[0].default_value = 0.62
    links.new(ramp_m.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.34, 0.38, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(80, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, weave_h, 0.82, 0.90, loc=(260, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.28
    sw = get_principled_socket(bsdf, "Sheen Weight")
    if sw:
        sw.default_value = 0.55
    sr = get_principled_socket(bsdf, "Sheen Roughness")
    if sr:
        sr.default_value = 0.48
    st = get_principled_socket(bsdf, "Sheen Tint")
    if st:
        st.default_value = (0.06, 0.24, 0.78, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -220)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.005
    links.new(weave_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_begovaya_mural_red_material(name="Mat_Metro_Begovaya_Mural_Red") -> bpy.types.Material:
    """
    Station 'Begovaya' glossy glass-covered red/black/white abstract aviation mural (bp_02b, 0 TEX_IMAGE):
    - Wall-tangent projected (U, V) Constructivist aviation graphic: vivid crimson-red backdrop,
      sweeping white wing-arc contours, and bold black/charcoal mechanical fuselage/turbine blocks.
    - Crystal-clear protective glass front (Coat Weight 1.0, Coat Roughness 0.016, Roughness 0.05, IOR 1.52).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1220, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (840, 0)
    bsdf.inputs["IOR"].default_value = 1.52

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)

    # Wall-tangent (U, V) projection so mural reads crisply on any East/West wall or joined mesh
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1080, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-1080, -80)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-900, -80)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-720, -80)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-520, 100)
    links.new(vm_d.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    # 1. Sweeping white aviation ring/wing-arc contour curves (bp_02b curved white halos)
    arc_map = nodes.new("ShaderNodeMapping")
    arc_map.location = (-320, 320)
    arc_map.inputs["Scale"].default_value = (0.65, 0.42, 1.0)
    arc_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(24.0))
    links.new(comb_uv.outputs["Vector"], arc_map.inputs["Vector"])

    arc_w = nodes.new("ShaderNodeTexWave")
    arc_w.location = (-100, 320)
    arc_w.wave_type = "RINGS"
    arc_w.rings_direction = "Z"
    arc_w.inputs["Scale"].default_value = 0.85
    arc_w.inputs["Distortion"].default_value = 1.8
    arc_w.inputs["Detail"].default_value = 2.0
    links.new(arc_map.outputs["Vector"], arc_w.inputs["Vector"])

    r_white = nodes.new("ShaderNodeValToRGB")
    r_white.location = (120, 320)
    r_white.color_ramp.elements[0].position = 0.78
    r_white.color_ramp.elements[1].position = 0.86
    links.new(arc_w.outputs["Fac"], r_white.inputs["Fac"])

    # 2. Constructivist geometric aviation fuselage & mechanical strut blocks (dark charcoal/black)
    geo_map = nodes.new("ShaderNodeMapping")
    geo_map.location = (-320, 40)
    geo_map.inputs["Scale"].default_value = (1.15, 0.72, 1.0)
    links.new(comb_uv.outputs["Vector"], geo_map.inputs["Vector"])

    geo_vor = nodes.new("ShaderNodeTexVoronoi")
    geo_vor.location = (-100, 40)
    geo_vor.feature = "F1"
    geo_vor.distance = "CHEBYCHEV"
    geo_vor.inputs["Scale"].default_value = 1.85
    geo_vor.inputs["Randomness"].default_value = 0.68
    links.new(geo_map.outputs["Vector"], geo_vor.inputs["Vector"])

    sep_gv = nodes.new("ShaderNodeSeparateColor")
    sep_gv.location = (100, 40)
    links.new(geo_vor.outputs["Color"], sep_gv.inputs["Color"])

    # Dark mechanical struts & vertical wing ribs
    rib_br = nodes.new("ShaderNodeTexBrick")
    rib_br.location = (-100, -220)
    rib_br.offset = 0.35
    rib_br.inputs["Scale"].default_value = 1.6
    rib_br.inputs["Brick Width"].default_value = 0.42
    rib_br.inputs["Row Height"].default_value = 0.95
    rib_br.inputs["Mortar Size"].default_value = 0.06
    rib_br.inputs["Mortar Smooth"].default_value = 0.02
    rib_br.inputs["Color1"].default_value = (0.022, 0.024, 0.028, 1.0)
    rib_br.inputs["Color2"].default_value = (0.145, 0.155, 0.165, 1.0)
    rib_br.inputs["Mortar"].default_value = (0.86, 0.86, 0.85, 1.0)
    links.new(comb_uv.outputs["Vector"], rib_br.inputs["Vector"])

    blk_mask = _math_op(nodes, links, "GREATER_THAN", sep_gv.outputs["Red"], 0.56, loc=(280, 40))

    # Compose crimson-red backdrop -> sweeping white arcs -> bold black/gunmetal aviation silhouette
    red_white = _mix_rgba(nodes, links, r_white.outputs["Color"], (0.40, 0.011, 0.009, 1.0), (0.85, 0.85, 0.84, 1.0), loc=(380, 260))
    mural_col = _mix_rgba(nodes, links, blk_mask, red_white, rib_br.outputs["Color"], loc=(580, 160))

    links.new(mural_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.05

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.72
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.016

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_zenit_ceiling_white_material(name="Mat_Metro_Zenit_Ceiling_White") -> bpy.types.Material:
    """
    Station 'Zenit' crisp matte architectural white folded acoustic ceiling panels (bp_03b, 0 TEX_IMAGE):
    - BaseColor (0.82, 0.83, 0.85), Roughness 0.72, Metallic 0.0, fine 1.2m x 2.4m acoustic panel seams,
      micro-plaster texture bump, and AO(0.55) crease accentuation along folded LED coves.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    panels = nodes.new("ShaderNodeTexBrick")
    panels.location = (-620, 180)
    panels.offset = 0.0
    panels.inputs["Scale"].default_value = 1.0
    panels.inputs["Brick Width"].default_value = 2.4
    panels.inputs["Row Height"].default_value = 1.2
    panels.inputs["Mortar Size"].default_value = 0.008
    panels.inputs["Mortar Smooth"].default_value = 0.08
    panels.inputs["Color1"].default_value = (0.81, 0.82, 0.84, 1.0)
    panels.inputs["Color2"].default_value = (0.83, 0.84, 0.86, 1.0)
    panels.inputs["Mortar"].default_value = (0.36, 0.37, 0.39, 1.0)
    links.new(geom.outputs["Position"], panels.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-620, -140)
    grain.inputs["Scale"].default_value = 45.0
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, panels.outputs["Fac"], loc=(-220, 180))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-60, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.55
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (260, 180)
    ao_mult.inputs[0].default_value = 0.55
    links.new(panels.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.62, 0.63, 0.66, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(100, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.69, 0.75, loc=(260, -20)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.38

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -200)
    bump.inputs["Strength"].default_value = 0.09
    bump.inputs["Distance"].default_value = 0.008
    links.new(_mix_float(nodes, links, 0.16, panel_mask, grain.outputs["Fac"], loc=(20, -200)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_begovaya_ceiling_blue_material(name="Mat_Metro_Begovaya_Ceiling_Blue") -> bpy.types.Material:
    """
    Station 'Begovaya' deep architectural slate-navy matte ceiling coffer (bp_02c, 0 TEX_IMAGE):
    - BaseColor (0.045, 0.075, 0.16), Roughness 0.55, subtle cassette panel seams & AO(0.60).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (940, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-920, 0)

    panels = nodes.new("ShaderNodeTexBrick")
    panels.location = (-580, 180)
    panels.offset = 0.0
    panels.inputs["Scale"].default_value = 1.0
    panels.inputs["Brick Width"].default_value = 1.8
    panels.inputs["Row Height"].default_value = 1.2
    panels.inputs["Mortar Size"].default_value = 0.009
    panels.inputs["Mortar Smooth"].default_value = 0.08
    panels.inputs["Color1"].default_value = (0.042, 0.070, 0.150, 1.0)
    panels.inputs["Color2"].default_value = (0.049, 0.080, 0.172, 1.0)
    panels.inputs["Mortar"].default_value = (0.014, 0.024, 0.055, 1.0)
    links.new(geom.outputs["Position"], panels.inputs["Vector"])

    micro = nodes.new("ShaderNodeTexNoise")
    micro.location = (-580, -120)
    micro.inputs["Scale"].default_value = 28.0
    micro.inputs["Detail"].default_value = 6.0
    micro.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], micro.inputs["Vector"])

    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, panels.outputs["Fac"], loc=(-200, 180))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-40, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.60
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (260, 180)
    ao_mult.inputs[0].default_value = 0.60
    links.new(panels.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.45, 0.48, 0.56, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(100, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.12
    links.new(_mix_float(nodes, links, micro.outputs["Fac"], 0.52, 0.58, loc=(240, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -200)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.008
    links.new(panel_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_spb_logo_blue_material(name="Mat_Metro_SPB_Logo_Blue") -> bpy.types.Material:
    """
    Authentic St. Petersburg Metro cobalt-blue 'M' roof cube & nose emblem (mref_05b, 0 TEX_IMAGE):
    - BaseColor (0.015, 0.12, 0.52), Roughness 0.28, subtle backlit emission 0.35.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.015, 0.12, 0.52, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.28

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.02, 0.16, 0.68, 1.0)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.35

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_cube_matte_white_material(name="Mat_Metro_Cube_Matte_White") -> bpy.types.Material:
    """
    Matte architectural white acrylic housing for St. Petersburg Metro roof 'M' cube (mref_05b, 0 TEX_IMAGE):
    - BaseColor (0.86, 0.87, 0.88), Roughness 0.50, low subtle backlit emission 0.22 (matte, never blown out!).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.86, 0.87, 0.88, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.50

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.42
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.88, 0.90, 0.92, 1.0)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.22

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_concrete_threshold_matte_material(name="Mat_Metro_Concrete_Threshold_Matte") -> bpy.types.Material:
    """
    Matte honed light architectural concrete entrance threshold strip (mref_05b, 0 TEX_IMAGE):
    - BaseColor ~(0.58, 0.58, 0.57), Roughness 0.82 (0.78..0.86), Coat Weight 0.0 (zero puddle reflection!).
    - Subtle expansion joints & fine aggregate tactile bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 0)

    joints = nodes.new("ShaderNodeTexBrick")
    joints.location = (-600, 180)
    joints.offset = 0.0
    joints.inputs["Scale"].default_value = 1.0
    joints.inputs["Brick Width"].default_value = 1.2
    joints.inputs["Row Height"].default_value = 0.65
    joints.inputs["Mortar Size"].default_value = 0.008
    joints.inputs["Mortar Smooth"].default_value = 0.10
    joints.inputs["Color1"].default_value = (0.56, 0.56, 0.55, 1.0)
    joints.inputs["Color2"].default_value = (0.60, 0.60, 0.59, 1.0)
    joints.inputs["Mortar"].default_value = (0.28, 0.28, 0.27, 1.0)
    links.new(geom.outputs["Position"], joints.inputs["Vector"])

    agg = nodes.new("ShaderNodeTexNoise")
    agg.location = (-600, -120)
    agg.inputs["Scale"].default_value = 36.0
    agg.inputs["Detail"].default_value = 10.0
    agg.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], agg.inputs["Vector"])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, joints.outputs["Fac"], loc=(-220, 180))
    col = _mix_rgba(
        nodes, links, 0.22,
        joints.outputs["Color"],
        _mix_rgba(nodes, links, agg.outputs["Fac"], (0.46, 0.46, 0.45, 1.0), (0.64, 0.64, 0.63, 1.0), loc=(-220, -120)),
        loc=(200, 160),
    )
    links.new(col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, agg.outputs["Fac"], 0.78, 0.86, loc=(240, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.30
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.0

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -200)
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.012
    links.new(_mix_float(nodes, links, 0.55, slab_mask, agg.outputs["Fac"], loc=(20, -200)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_psd_dark_glass_material(name="Mat_Metro_PSD_Dark_Glass") -> bpy.types.Material:
    """
    Smoked dark laminated Platform Screen Door (PSD) architectural glass (mref_03, bp_03b, 0 TEX_IMAGE):
    - BaseColor (0.14, 0.17, 0.19), Transmission Weight 0.76, Roughness 0.03, IOR 1.52,
      Coat Weight 0.90, Thin Wall True + shadow-ray tinted transparent passthrough.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 120)

    bsdf.inputs["Base Color"].default_value = (0.14, 0.17, 0.19, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.76
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.70
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.90
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.014
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (220, 340)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, -240)
    transp.inputs["Color"].default_value = (0.48, 0.54, 0.56, 1.0)

    mix_s = nodes.new("ShaderNodeMixShader")
    mix_s.location = (560, 40)
    links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_s.inputs[1])
    links.new(transp.outputs["BSDF"], mix_s.inputs[2])

    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_metro_line_map_white_material(name="Mat_Metro_Line_Map_White") -> bpy.types.Material:
    """
    Crisp matte-white St. Petersburg Metro Line 3 PSD route-map plaque decal (mref_03, bp_03b, 0 TEX_IMAGE):
    - Wall-tangent projected (U, V) schematic diagram: crisp white backdrop (0.88, 0.89, 0.90),
      horizontal emerald Line 3 route bar (0.0, 0.44, 0.11), periodic circular station nodes,
      and subtle grey transfer-line & station-label bands. Works cleanly on standalone or merged meshes.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (900, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1360, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1120, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-1120, -80)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-940, -80)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-760, -80)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    # Periodic horizontal U & vertical V via FLOORED_MODULO (works cleanly at negative Z=-15.8m too!)
    v_mod = _math_op(nodes, links, "FLOORED_MODULO", sep_p.outputs["Z"], 0.65, loc=(-540, 220))
    v_norm = _math_op(nodes, links, "DIVIDE", v_mod, 0.65, loc=(-340, 220))

    # Central horizontal Line 3 emerald bar at V in [0.46..0.54]
    v_dist = _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", v_norm, 0.50, loc=(-140, 280)), 0.0, loc=(40, 280))
    emerald_bar = _math_op(nodes, links, "LESS_THAN", v_dist, 0.042, loc=(240, 280))

    # Periodic station dots along the emerald bar every 0.16m
    u_mod = _math_op(nodes, links, "FLOORED_MODULO", vm_d.outputs["Value"], 0.16, loc=(-540, -40))
    u_c = _math_op(nodes, links, "SUBTRACT", u_mod, 0.08, loc=(-340, -40))
    v_c = _math_op(nodes, links, "SUBTRACT", v_mod, 0.325, loc=(-340, 80))
    dot_r2 = _math_op(
        nodes, links, "ADD",
        _math_op(nodes, links, "MULTIPLY", u_c, u_c, loc=(-140, -60)),
        _math_op(nodes, links, "MULTIPLY", v_c, v_c, loc=(-140, 80)),
        loc=(40, 20),
    )
    dot_outer = _math_op(nodes, links, "LESS_THAN", dot_r2, 0.00058, loc=(240, 60))   # r ~ 24mm emerald ring
    dot_inner = _math_op(nodes, links, "LESS_THAN", dot_r2, 0.00022, loc=(240, -60))  # r ~ 15mm crisp white center

    # Fine dark-grey typography & transfer schematic ticks above/below the emerald bar
    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-540, -280)
    links.new(vm_d.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    text_br = nodes.new("ShaderNodeTexBrick")
    text_br.location = (-320, -280)
    text_br.offset = 0.5
    text_br.inputs["Scale"].default_value = 1.0
    text_br.inputs["Brick Width"].default_value = 0.14
    text_br.inputs["Row Height"].default_value = 0.055
    text_br.inputs["Mortar Size"].default_value = 0.040
    text_br.inputs["Mortar Smooth"].default_value = 0.02
    text_br.inputs["Color1"].default_value = (0.28, 0.30, 0.32, 1.0)
    text_br.inputs["Color2"].default_value = (0.45, 0.47, 0.49, 1.0)
    text_br.inputs["Mortar"].default_value = (0.88, 0.89, 0.90, 1.0)
    links.new(comb_uv.outputs["Vector"], text_br.inputs["Vector"])

    # Only show station-name text bands cleanly near the route bar (0.07 < |v - 0.5| < 0.26)
    band_lo = _math_op(nodes, links, "GREATER_THAN", v_dist, 0.085, loc=(40, -200))
    band_hi = _math_op(nodes, links, "LESS_THAN", v_dist, 0.25, loc=(40, -320))
    text_zone = _math_op(nodes, links, "MULTIPLY", band_lo, band_hi, loc=(240, -240))

    # Compose: white plaque -> faint station text ticks -> emerald bar + outer dots -> crisp white dot centers
    base_txt = _mix_rgba(nodes, links, text_zone, (0.88, 0.89, 0.90, 1.0), text_br.outputs["Color"], loc=(440, -140))
    line_mask = _math_op(nodes, links, "MAXIMUM", emerald_bar, dot_outer, loc=(440, 160))
    with_line = _mix_rgba(nodes, links, line_mask, base_txt, (0.005, 0.42, 0.11, 1.0), loc=(600, 120))
    final_col = _mix_rgba(nodes, links, dot_inner, with_line, (0.94, 0.95, 0.96, 1.0), loc=(740, 120))

    links.new(final_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.42

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_train_black_band_material(name="Mat_Metro_Train_Black_Band") -> bpy.types.Material:
    """
    Mirror-glossy jet-black exterior window-band lacquer uniting all windows & doors on 81-556.2 'NeVa' (bp_04, 0 TEX_IMAGE):
    - BaseColor (0.012, 0.014, 0.016), Roughness 0.06, Coat Weight 1.0, Coat Roughness 0.018.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.012, 0.014, 0.016, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.06
    bsdf.inputs["Roughness"].default_value = 0.06

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.68
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.018

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_fire_cabinet_red_material(name="Mat_Metro_Fire_Cabinet_Red") -> bpy.types.Material:
    """
    Glossy fire-safety red enamel for Begovaya recessed wall fire-hydrant boxes (bp_02b, 0 TEX_IMAGE):
    - BaseColor (0.55, 0.025, 0.015), Roughness 0.22, Coat Weight 0.65.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)

    bsdf.inputs["Base Color"].default_value = (0.55, 0.025, 0.015, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.22

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.65
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.04

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_metro_salon_linoleum(
    name: str,
    base_col_a: tuple,
    base_col_b: tuple,
    chip_light: tuple,
    chip_dark: tuple,
    bump_strength: float = 0.14,
) -> bpy.types.Material:
    """
    Shared Object-space builder for matte anti-slip speckled commercial metro vinyl flooring (bp_04b, 0 TEX_IMAGE):
    - Roughness 0.58..0.68, Coat Weight 0.0 (ZERO mirror floor glare!), fine quartz anti-slip chips & pebble bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1080, 0)

    # Subtle traffic wear mottle across aisle / doorway floor
    wear_n = nodes.new("ShaderNodeTexNoise")
    wear_n.location = (-780, 240)
    wear_n.inputs["Scale"].default_value = 1.8
    wear_n.inputs["Detail"].default_value = 5.0
    wear_n.inputs["Roughness"].default_value = 0.65
    links.new(tc.outputs["Object"], wear_n.inputs["Vector"])

    # Anti-slip commercial vinyl speckle chips (light & dark mineral flakes)
    vor_c = nodes.new("ShaderNodeTexVoronoi")
    vor_c.location = (-780, 0)
    vor_c.feature = "F1"
    vor_c.inputs["Scale"].default_value = 135.0
    vor_c.inputs["Randomness"].default_value = 0.96
    links.new(tc.outputs["Object"], vor_c.inputs["Vector"])

    sep_c = nodes.new("ShaderNodeSeparateColor")
    sep_c.location = (-560, 0)
    links.new(vor_c.outputs["Color"], sep_c.inputs["Color"])

    r_hi = nodes.new("ShaderNodeValToRGB")
    r_hi.location = (-340, 80)
    r_hi.color_ramp.elements[0].position = 0.74
    r_hi.color_ramp.elements[1].position = 0.86
    links.new(sep_c.outputs["Red"], r_hi.inputs["Fac"])

    r_lo = nodes.new("ShaderNodeValToRGB")
    r_lo.location = (-340, -100)
    r_lo.color_ramp.elements[0].position = 0.72
    r_lo.color_ramp.elements[1].position = 0.85
    links.new(sep_c.outputs["Green"], r_lo.inputs["Fac"])

    # Fine anti-slip rubber pebble grain
    pebble = nodes.new("ShaderNodeTexNoise")
    pebble.location = (-780, -280)
    pebble.inputs["Scale"].default_value = 85.0
    pebble.inputs["Detail"].default_value = 8.0
    pebble.inputs["Roughness"].default_value = 0.78
    links.new(tc.outputs["Object"], pebble.inputs["Vector"])

    base_c = _mix_rgba(nodes, links, wear_n.outputs["Fac"], base_col_a, base_col_b, loc=(-100, 220))
    with_hi = _mix_rgba(nodes, links, _math_op(nodes, links, "MULTIPLY", r_hi.outputs["Color"], 0.65, loc=(-80, 40)), base_c, chip_light, loc=(120, 180))
    final_c = _mix_rgba(nodes, links, _math_op(nodes, links, "MULTIPLY", r_lo.outputs["Color"], 0.65, loc=(-80, -100)), with_hi, chip_dark, loc=(320, 160))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (220, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.45
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (460, 180)
    ao_mult.inputs[0].default_value = 0.55
    links.new(final_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.48, 0.49, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(340, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, wear_n.outputs["Fac"], 0.58, 0.68, loc=(320, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.34
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.0

    bump = nodes.new("ShaderNodeBump")
    bump.location = (360, -220)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.004
    links.new(_mix_float(nodes, links, 0.35, pebble.outputs["Fac"], vor_c.outputs["Distance"], loc=(60, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_salon_floor_grey_material(name="Mat_Metro_Salon_Floor_Grey") -> bpy.types.Material:
    """Matte anti-slip speckled light cool-grey 'NeVa' aisle linoleum (bp_04b, Roughness 0.58..0.68, Coat 0.0)."""
    return _build_metro_salon_linoleum(
        name=name,
        base_col_a=(0.245, 0.255, 0.265, 1.0),
        base_col_b=(0.275, 0.285, 0.295, 1.0),
        chip_light=(0.44, 0.45, 0.46, 1.0),
        chip_dark=(0.11, 0.115, 0.125, 1.0),
        bump_strength=0.14,
    )


def create_metro_salon_floor_doorzone_material(name="Mat_Metro_Salon_Floor_Doorzone") -> bpy.types.Material:
    """Matte anti-slip speckled dark-graphite 'NeVa' doorway floor pad (bp_04b, Roughness 0.58..0.68, Coat 0.0)."""
    return _build_metro_salon_linoleum(
        name=name,
        base_col_a=(0.075, 0.084, 0.094, 1.0),
        base_col_b=(0.096, 0.106, 0.116, 1.0),
        chip_light=(0.20, 0.21, 0.225, 1.0),
        chip_dark=(0.036, 0.040, 0.045, 1.0),
        bump_strength=0.16,
    )


def create_metro_salon_wall_cream_material(name="Mat_Metro_Salon_Wall_Cream") -> bpy.types.Material:
    """
    Warm satin ivory-beige molded FRP interior liner for 'NeVa' cabin walls, window surrounds & seat shells (bp_04b, 0 TEX_IMAGE):
    - BaseColor (0.68, 0.63, 0.54), Roughness 0.36, Coat Weight 0.22, Object-space subtle FRP micro-grain & AO(0.35).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (880, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (520, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-780, 0)

    frp_n = nodes.new("ShaderNodeTexNoise")
    frp_n.location = (-480, 100)
    frp_n.inputs["Scale"].default_value = 18.0
    frp_n.inputs["Detail"].default_value = 5.0
    frp_n.inputs["Roughness"].default_value = 0.60
    links.new(tc.outputs["Object"], frp_n.inputs["Vector"])

    base_c = _mix_rgba(nodes, links, frp_n.outputs["Fac"], (0.655, 0.605, 0.515, 1.0), (0.705, 0.655, 0.565, 1.0), loc=(-140, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-100, 320)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.35
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 160)
    ao_mult.inputs[0].default_value = 0.45
    links.new(base_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.58, 0.55, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(60, 320)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, frp_n.outputs["Fac"], 0.33, 0.39, loc=(220, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.22
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.14

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -180)
    bump.inputs["Strength"].default_value = 0.02
    bump.inputs["Distance"].default_value = 0.003
    links.new(frp_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_salon_ceiling_metal_material(name="Mat_Metro_Salon_Ceiling_Metal") -> bpy.types.Material:
    """
    Brushed satin stainless/aluminum vaulted center ceiling panel for 'NeVa' salon (bp_04b, 0 TEX_IMAGE):
    - BaseColor (0.62, 0.64, 0.66), Metallic 0.88, Roughness 0.26 (0.22..0.30), Object-space longitudinal brush.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (900, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (540, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.location = (-640, 0)
    brush_map.inputs["Scale"].default_value = (4.0, 42.0, 24.0)
    links.new(tc.outputs["Object"], brush_map.inputs["Vector"])

    brush_n = nodes.new("ShaderNodeTexNoise")
    brush_n.location = (-400, 80)
    brush_n.inputs["Scale"].default_value = 3.2
    brush_n.inputs["Detail"].default_value = 8.0
    brush_n.inputs["Roughness"].default_value = 0.65
    links.new(brush_map.outputs["Vector"], brush_n.inputs["Vector"])

    links.new(
        _mix_rgba(nodes, links, brush_n.outputs["Fac"], (0.585, 0.605, 0.625, 1.0), (0.655, 0.675, 0.695, 1.0), loc=(-80, 120)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.88
    links.new(_mix_float(nodes, links, brush_n.outputs["Fac"], 0.22, 0.30, loc=(180, -20)), bsdf.inputs["Roughness"])

    aniso = get_principled_socket(bsdf, "Anisotropic")
    if aniso:
        aniso.default_value = 0.35

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, -180)
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.003
    links.new(brush_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_salon_windscreen_bronze_material(name="Mat_Metro_Salon_Windscreen_Bronze") -> bpy.types.Material:
    """
    Transparent warm bronze-amber tempered safety glass door-side seat windscreens (bp_04b, 0 TEX_IMAGE):
    - BaseColor (0.52, 0.36, 0.18), Transmission Weight 0.86, Roughness 0.03, IOR 1.52, Coat Weight 0.90,
      Thin Wall True + warm-bronze shadow-ray transparent passthrough so seats & rails behind stay crystal-clear!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 120)

    bsdf.inputs["Base Color"].default_value = (0.52, 0.36, 0.18, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.86
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.68
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.90
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (220, 340)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, -240)
    transp.inputs["Color"].default_value = (0.76, 0.60, 0.40, 1.0)

    mix_s = nodes.new("ShaderNodeMixShader")
    mix_s.location = (560, 40)
    links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_s.inputs[1])
    links.new(transp.outputs["BSDF"], mix_s.inputs[2])

    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_metro_salon_diffuser_led_material(name="Mat_Metro_Salon_Diffuser_LED") -> bpy.types.Material:
    """Smooth frosted warm-neutral 4000K continuous ceiling LED diffuser strip (bp_04b, 0 TEX_IMAGE)."""
    return create_simple_principled(
        name,
        (0.98, 0.96, 0.92, 1.0),
        metallic=0.0,
        roughness=0.25,
        emission_color=(1.0, 0.95, 0.86, 1.0),
        emission_strength=5.2,
    )


def create_metro_salon_door_orange_edge_material(name="Mat_Metro_Salon_Door_Orange_Edge") -> bpy.types.Material:
    """
    Matte safety-orange doorway floor threshold warning strip (bp_04b, 0 TEX_IMAGE):
    - BaseColor (0.82, 0.24, 0.02), Roughness 0.62 (0.58..0.66), Coat Weight 0.0, tactile anti-slip grip bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-620, 0)

    grip = nodes.new("ShaderNodeTexNoise")
    grip.location = (-340, -100)
    grip.inputs["Scale"].default_value = 90.0
    grip.inputs["Detail"].default_value = 8.0
    grip.inputs["Roughness"].default_value = 0.78
    links.new(tc.outputs["Object"], grip.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.76, 0.16, 0.008, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, grip.outputs["Fac"], 0.58, 0.66, loc=(80, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.0

    bump = nodes.new("ShaderNodeBump")
    bump.location = (120, -160)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.004
    links.new(grip.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_salon_info_display_material(name="Mat_Metro_Salon_Info_Display") -> bpy.types.Material:
    """
    Glossy dark glass electronic ticker / over-door route display (bp_04b, 0 TEX_IMAGE):
    - Object-space glossy dark glass (0.012, 0.015, 0.02), Coat 0.88, Roughness 0.07,
      with crisp procedural glowing emerald & amber LED dot-matrix ticker accents.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1140, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (760, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1200, 0)

    sep_o = nodes.new("ShaderNodeSeparateXYZ")
    sep_o.location = (-980, 0)
    links.new(tc.outputs["Object"], sep_o.inputs["Vector"])

    # Combine (X+Y, Z) so 2D LED dot-matrix works identically on X-facing AND Y-facing displays!
    u_2d = _math_op(nodes, links, "ADD", sep_o.outputs["X"], sep_o.outputs["Y"], loc=(-780, 140))
    comb_2d = nodes.new("ShaderNodeCombineXYZ")
    comb_2d.location = (-600, 140)
    links.new(u_2d, comb_2d.inputs["X"])
    links.new(sep_o.outputs["Z"], comb_2d.inputs["Y"])

    # Fine LED dot-matrix pixel lattice locked to Object space
    dots = nodes.new("ShaderNodeTexBrick")
    dots.location = (-400, 200)
    dots.offset = 0.0
    dots.inputs["Scale"].default_value = 1.0
    dots.inputs["Brick Width"].default_value = 0.014
    dots.inputs["Row Height"].default_value = 0.014
    dots.inputs["Mortar Size"].default_value = 0.0035
    dots.inputs["Mortar Smooth"].default_value = 0.05
    dots.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    dots.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    dots.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(comb_2d.outputs["Vector"], dots.inputs["Vector"])

    glyph_n = nodes.new("ShaderNodeTexVoronoi")
    glyph_n.location = (-600, -340)
    glyph_n.feature = "F1"
    glyph_n.distance = "CHEBYCHEV"
    glyph_n.inputs["Scale"].default_value = 28.0
    glyph_n.inputs["Randomness"].default_value = 0.72
    links.new(comb_2d.outputs["Vector"], glyph_n.inputs["Vector"])

    sep_g = nodes.new("ShaderNodeSeparateColor")
    sep_g.location = (-380, -340)
    links.new(glyph_n.outputs["Color"], sep_g.inputs["Color"])

    # Horizontal ticker band every 0.14m in Z so suspended & over-door displays always show crisp LED line
    z_mod = _math_op(nodes, links, "FLOORED_MODULO", sep_o.outputs["Z"], 0.14, loc=(-460, -120))
    z_dist = _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", z_mod, 0.07, loc=(-280, -120)), 0.0, loc=(-100, -120))
    band_m = _math_op(nodes, links, "LESS_THAN", z_dist, 0.028, loc=(80, -120))
    glyph_on = _math_op(nodes, links, "GREATER_THAN", sep_g.outputs["Red"], 0.44, loc=(-160, -340))
    dot_mask = _math_op(nodes, links, "SUBTRACT", 1.0, dots.outputs["Fac"], loc=(-140, 200))
    led_mask = _math_op(nodes, links, "MULTIPLY", dot_mask, _math_op(nodes, links, "MULTIPLY", band_m, glyph_on, loc=(240, -220)), loc=(400, -120))

    # Mix emerald-green & warm-amber LED dots across the matrix
    is_amber = _math_op(nodes, links, "GREATER_THAN", sep_g.outputs["Green"], 0.56, loc=(80, -360))
    led_col = _mix_rgba(nodes, links, is_amber, (0.04, 0.92, 0.28, 1.0), (1.0, 0.56, 0.05, 1.0), loc=(380, -320))
    emit_col = _mix_rgba(nodes, links, led_mask, (0.0, 0.0, 0.0, 1.0), led_col, loc=(560, -220))

    bsdf.inputs["Base Color"].default_value = (0.012, 0.015, 0.020, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = 0.07

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.88
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(emit_col, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 3.20

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_cab_console_mfd_material(name="Mat_Metro_Cab_Console_MFD") -> bpy.types.Material:
    """
    81-556.2 'NeVa' cockpit LCD multi-function display monitor screen (bp_04c2, 0 TEX_IMAGE):
    - Sleek deep-black cockpit LCD (BaseColor (0.008, 0.012, 0.020), Coat 0.85, Roughness 0.06).
    - Crisp fine horizontal green/cyan/white telemetry & consist-status UI micro-bars + thin lime-green
      vertical speed indicator bar (Emission Strength 1.65, zero oversized repeating circular arcs).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1380, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1000, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1320, 0)
    sep_o = nodes.new("ShaderNodeSeparateXYZ")
    sep_o.location = (-1100, 0)
    links.new(tc.outputs["Object"], sep_o.inputs["Vector"])

    # Combine X+Y so screen UV works identically on angled left/right/A-pillar monitors (wide 0.42m cadence)
    u_raw = _math_op(nodes, links, "ADD", sep_o.outputs["X"], sep_o.outputs["Y"], loc=(-880, 160))
    u_mod = _math_op(nodes, links, "FLOORED_MODULO", u_raw, 0.42, loc=(-680, 160))
    v_mod = _math_op(nodes, links, "FLOORED_MODULO", sep_o.outputs["Z"], 0.24, loc=(-680, -80))

    comb_2d = nodes.new("ShaderNodeCombineXYZ")
    comb_2d.location = (-680, -320)
    links.new(u_raw, comb_2d.inputs["X"])
    links.new(sep_o.outputs["Z"], comb_2d.inputs["Y"])

    # 1. Thin lime-green vertical speed indicator bar (matches bp_04c2 right-center MFD!)
    spd_x0 = _math_op(nodes, links, "GREATER_THAN", u_mod, 0.026, loc=(-420, 320))
    spd_x1 = _math_op(nodes, links, "LESS_THAN", u_mod, 0.040, loc=(-420, 200))
    spd_y0 = _math_op(nodes, links, "GREATER_THAN", v_mod, 0.042, loc=(-420, 80))
    spd_y1 = _math_op(nodes, links, "LESS_THAN", v_mod, 0.195, loc=(-420, -40))
    spd_bar = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "MULTIPLY", spd_x0, spd_x1, loc=(-180, 260)),
        _math_op(nodes, links, "MULTIPLY", spd_y0, spd_y1, loc=(-180, 40)),
        loc=(40, 200),
    )
    # Fine horizontal ticks cutting through the vertical lime speed bar
    spd_tick = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "FLOORED_MODULO", v_mod, 0.012, loc=(-180, -120)), 0.0085, loc=(40, 40))
    lime_speed = _math_op(nodes, links, "MULTIPLY", spd_bar, spd_tick, loc=(240, 160))

    # 2. Fine segmented horizontal consist-status & telemetry UI micro-bars (bp_04c2 style!)
    ui_br = nodes.new("ShaderNodeTexBrick")
    ui_br.location = (-420, -320)
    ui_br.offset = 0.0
    ui_br.inputs["Scale"].default_value = 1.0
    ui_br.inputs["Brick Width"].default_value = 0.052
    ui_br.inputs["Row Height"].default_value = 0.024
    ui_br.inputs["Mortar Size"].default_value = 0.0085
    ui_br.inputs["Mortar Smooth"].default_value = 0.02
    ui_br.inputs["Color1"].default_value = (0.72, 0.88, 0.96, 1.0)
    ui_br.inputs["Color2"].default_value = (0.10, 0.68, 0.84, 1.0)
    ui_br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(comb_2d.outputs["Vector"], ui_br.inputs["Vector"])

    ui_vor = nodes.new("ShaderNodeTexVoronoi")
    ui_vor.location = (-420, -560)
    ui_vor.feature = "F1"
    ui_vor.distance = "CHEBYCHEV"
    ui_vor.inputs["Scale"].default_value = 22.0
    ui_vor.inputs["Randomness"].default_value = 0.35
    links.new(comb_2d.outputs["Vector"], ui_vor.inputs["Vector"])

    sep_uv = nodes.new("ShaderNodeSeparateColor")
    sep_uv.location = (-200, -560)
    links.new(ui_vor.outputs["Color"], sep_uv.inputs["Color"])

    # Keep UI micro-bars crisp & sparse inside the main display viewport (clear of speed bar)
    in_ui_x = _math_op(nodes, links, "GREATER_THAN", u_mod, 0.062, loc=(40, -240))
    in_ui_x2 = _math_op(nodes, links, "LESS_THAN", u_mod, 0.390, loc=(40, -360))
    in_ui_y = _math_op(nodes, links, "GREATER_THAN", v_mod, 0.030, loc=(40, -480))
    in_ui_y2 = _math_op(nodes, links, "LESS_THAN", v_mod, 0.205, loc=(40, -600))
    ui_box = _math_op(
        nodes, links, "MULTIPLY",
        _math_op(nodes, links, "MULTIPLY", in_ui_x, in_ui_x2, loc=(220, -280)),
        _math_op(nodes, links, "MULTIPLY", in_ui_y, in_ui_y2, loc=(220, -480)),
        loc=(380, -360),
    )
    bar_active = _math_op(nodes, links, "GREATER_THAN", sep_uv.outputs["Red"], 0.42, loc=(220, -640))
    bar_cell = _math_op(nodes, links, "SUBTRACT", 1.0, ui_br.outputs["Fac"], loc=(220, -140))
    ui_mask = _math_op(nodes, links, "MULTIPLY", ui_box, _math_op(nodes, links, "MULTIPLY", bar_cell, bar_active, loc=(420, -200)), loc=(560, -240))

    # Thin crisp top/bottom UI divider hairlines across the black display
    top_line = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", v_mod, 0.212, loc=(-180, -740)), 0.0, loc=(20, -740)), 0.0022, loc=(220, -740))
    bot_line = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", v_mod, 0.024, loc=(-180, -840)), 0.0, loc=(20, -840)), 0.0022, loc=(220, -840))
    hairlines = _math_op(nodes, links, "MAXIMUM", top_line, bot_line, loc=(420, -780))

    # Color subtle emerald/cyan/white mix for UI telemetry bars
    is_em = _math_op(nodes, links, "GREATER_THAN", sep_uv.outputs["Green"], 0.68, loc=(420, -560))
    bar_col = _mix_rgba(nodes, links, is_em, ui_br.outputs["Color"], (0.12, 0.88, 0.34, 1.0), loc=(600, -460))

    # Compose deep-black LCD background -> thin cyan UI hairlines -> fine telemetry micro-bars -> lime vertical speed bar
    e0 = (0.003, 0.006, 0.011, 1.0)
    e1 = _mix_rgba(nodes, links, hairlines, e0, (0.16, 0.42, 0.56, 1.0), loc=(680, -640))
    e2 = _mix_rgba(nodes, links, ui_mask, e1, bar_col, loc=(780, -240))
    e3 = _mix_rgba(nodes, links, lime_speed, e2, (0.20, 0.94, 0.16, 1.0), loc=(860, 80))

    bsdf.inputs["Base Color"].default_value = (0.008, 0.012, 0.020, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.06

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.85
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(e3, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 1.65

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_salon_brass_trim_material(name="Mat_Metro_Salon_Brass_Trim") -> bpy.types.Material:
    """
    Warm champagne-bronze satin stainless trim for door windscreen clamp bars & bosses (bp_04b, 0 TEX_IMAGE):
    - Object-space brushed BaseColor (0.64, 0.56, 0.42), Metallic 0.88, Roughness 0.24 (0.21..0.27).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (840, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 0)

    brush = nodes.new("ShaderNodeTexNoise")
    brush.location = (-440, 80)
    brush.inputs["Scale"].default_value = 36.0
    brush.inputs["Detail"].default_value = 6.0
    brush.inputs["Roughness"].default_value = 0.60
    links.new(tc.outputs["Object"], brush.inputs["Vector"])

    links.new(
        _mix_rgba(nodes, links, brush.outputs["Fac"], (0.605, 0.525, 0.390, 1.0), (0.675, 0.595, 0.450, 1.0), loc=(-100, 120)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.88
    links.new(_mix_float(nodes, links, brush.outputs["Fac"], 0.21, 0.27, loc=(160, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (200, -160)
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.003
    links.new(brush.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================
# SPRINT 31 — GAZPROM ARENA 1-TO-1 PHOTO-CALIBRATED INTERIOR PBR SHADERS (24 KEYS)
# ==============================================================================

def _arena_local_coords(nodes, links, geom_pos, loc_x=-1160, loc_y=120):
    """Transforms world position into Gazprom Arena local (u, v, z) frame centered at OSM center, yaw -5.5 deg."""
    sub_c = nodes.new("ShaderNodeVectorMath")
    sub_c.operation = "SUBTRACT"
    sub_c.location = (loc_x, loc_y)
    links.new(geom_pos, sub_c.inputs[0])
    sub_c.inputs[1].default_value = (GAZPROM_ARENA_CENTER_XY[0], GAZPROM_ARENA_CENTER_XY[1], 0.0)

    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (loc_x + 200, loc_y)
    rot_map.inputs["Rotation"].default_value = (0.0, 0.0, GAZPROM_ARENA_YAW_RAD)
    links.new(sub_c.outputs["Vector"], rot_map.inputs["Vector"])
    return rot_map.outputs["Vector"]


def create_arena_int_stainless_material(name="Mat_Arena_Int_Stainless") -> bpy.types.Material:
    """
    Brushed Gotschlich stainless steel for turnstiles, escalator balustrades & buffet counters
    (ref_int_02/07/08, #C8CFD6 -> linear ~(0.58, 0.63, 0.67), Metallic 0.92, Roughness 0.22..0.30).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    b_map = nodes.new("ShaderNodeMapping")
    b_map.location = (-640, 0)
    b_map.inputs["Scale"].default_value = (32.0, 4.0, 24.0)
    links.new(geom.outputs["Position"], b_map.inputs["Vector"])

    brush = nodes.new("ShaderNodeTexNoise")
    brush.location = (-400, 80)
    brush.inputs["Scale"].default_value = 3.5
    brush.inputs["Detail"].default_value = 8.0
    brush.inputs["Roughness"].default_value = 0.65
    links.new(b_map.outputs["Vector"], brush.inputs["Vector"])

    links.new(
        _mix_rgba(nodes, links, brush.outputs["Fac"], (0.54, 0.59, 0.63, 1.0), (0.62, 0.67, 0.71, 1.0), loc=(-80, 120)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.92
    links.new(_mix_float(nodes, links, brush.outputs["Fac"], 0.22, 0.30, loc=(180, -20)), bsdf.inputs["Roughness"])
    aniso = get_principled_socket(bsdf, "Anisotropic")
    if aniso:
        aniso.default_value = 0.35

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, -180)
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.003
    links.new(brush.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_canopy_glass_material(name="Mat_Arena_Int_Canopy_Glass") -> bpy.types.Material:
    """
    Frosted translucent laminated skylight canopy glass for Gate 4 КПП canopy (ref_int_01/02, 0 TEX_IMAGE):
    - Transmission 0.45 + Translucent BSDF + shadow-ray daylight passthrough, Roughness 0.28.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 120)

    bsdf.inputs["Base Color"].default_value = (0.86, 0.90, 0.91, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.28
    bsdf.inputs["IOR"].default_value = 1.50

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.45
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    transl = nodes.new("ShaderNodeBsdfTranslucent")
    transl.location = (260, -180)
    transl.inputs["Color"].default_value = (0.88, 0.91, 0.92, 1.0)

    mix_t = nodes.new("ShaderNodeMixShader")
    mix_t.location = (560, 0)
    mix_t.inputs["Fac"].default_value = 0.35
    links.new(bsdf.outputs["BSDF"], mix_t.inputs[1])
    links.new(transl.outputs["BSDF"], mix_t.inputs[2])

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (560, 260)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (560, -220)
    transp.inputs["Color"].default_value = (0.80, 0.84, 0.86, 1.0)

    mix_s = nodes.new("ShaderNodeMixShader")
    mix_s.location = (820, 40)
    links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    links.new(mix_t.outputs["Shader"], mix_s.inputs[1])
    links.new(transp.outputs["BSDF"], mix_s.inputs[2])

    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_arena_int_clear_glass_material(name="Mat_Arena_Int_Clear_Glass") -> bpy.types.Material:
    """
    Crystal-clear architectural pavilion, 7F panoramic curtain wall, VIP sliding door & player tunnel glass
    (ref_int_01/06/10/13, Transmission 0.88, Roughness 0.04, IOR 1.50, Thin Wall + shadow-ray passthrough).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 120)

    bsdf.inputs["Base Color"].default_value = (0.88, 0.94, 0.93, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.50

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.88
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.45
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (220, 340)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (220, -240)
    transp.inputs["Color"].default_value = (0.90, 0.93, 0.94, 1.0)

    mix_s = nodes.new("ShaderNodeMixShader")
    mix_s.location = (560, 40)
    links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_s.inputs[1])
    links.new(transp.outputs["BSDF"], mix_s.inputs[2])

    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_arena_int_fanid_blue_material(name="Mat_Arena_Int_FanID_Blue") -> bpy.types.Material:
    """Zenit cobalt-blue Fan-ID/QR gate pillar & sector lightbox housing (#1055B8, Roughness 0.26, Coat 0.6)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Base Color"].default_value = (0.005, 0.091, 0.480, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.14
    bsdf.inputs["Roughness"].default_value = 0.26
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.60
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.06
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_xray_body_material(name="Mat_Arena_Int_XRay_Body") -> bpy.types.Material:
    """Dark-charcoal industrial powder-coated metal for X-ray introscopes & 7F steel trusses (#252A30, Metallic 0.45, Roughness 0.42)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (780, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-600, 0)
    coat_n = nodes.new("ShaderNodeTexNoise")
    coat_n.location = (-320, -100)
    coat_n.inputs["Scale"].default_value = 65.0
    coat_n.inputs["Detail"].default_value = 8.0
    coat_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], coat_n.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.019, 0.023, 0.030, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.45
    links.new(_mix_float(nodes, links, coat_n.outputs["Fac"], 0.38, 0.46, loc=(100, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (140, -160)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.003
    links.new(coat_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_detector_grey_material(name="Mat_Arena_Int_Detector_Grey") -> bpy.types.Material:
    """Satin light-grey composite & painted canopy steel (#D4D8DC, Roughness 0.36, Coat 0.15)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Base Color"].default_value = (0.66, 0.69, 0.72, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.36
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.15
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.12
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_foyer_navy_material(name="Mat_Arena_Int_Foyer_Navy") -> bpy.types.Material:
    """Matte architectural Zenit-navy wall & structural pier paint (ref_int_05, #184775, Roughness 0.62, roller micro-grain)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, 0)
    roller = nodes.new("ShaderNodeTexNoise")
    roller.location = (-480, 80)
    roller.inputs["Scale"].default_value = 42.0
    roller.inputs["Detail"].default_value = 8.0
    roller.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], roller.inputs["Vector"])

    paint_c = _mix_rgba(nodes, links, roller.outputs["Fac"], (0.008, 0.056, 0.160, 1.0), (0.013, 0.072, 0.198, 1.0), loc=(-140, 120))
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-100, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.65
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.55
    links.new(paint_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.50, 0.52, 0.58, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(60, 300)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, roller.outputs["Fac"], 0.58, 0.66, loc=(220, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -180)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.004
    links.new(roller.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_foyer_tile_material(name="Mat_Arena_Int_Foyer_Tile") -> bpy.types.Material:
    """
    2nd-Floor Main Foyer alternating striped cream (#DDDAD4) & charcoal (#6E7074) satin 600x600mm
    porcelain floor aligned to Gazprom Arena local frame (ref_int_05, Roughness 0.22..0.28).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)
    loc_v = _arena_local_coords(nodes, links, geom.outputs["Position"], loc_x=-1160, loc_y=120)

    sep_l = nodes.new("ShaderNodeSeparateXYZ")
    sep_l.location = (-740, 220)
    links.new(loc_v, sep_l.inputs["Vector"])

    # Alternating wide 1.8m cream & 1.2m charcoal architectural stripes (3.0m full cycle, ref_int_05)
    stripe_f = _math_op(nodes, links, "FLOORED_MODULO", sep_l.outputs["X"], 3.0, loc=(-520, 260))
    is_charcoal = _math_op(nodes, links, "GREATER_THAN", stripe_f, 1.80, loc=(-320, 260))

    # 600x600mm satin porcelain tile grout grid
    tiles = nodes.new("ShaderNodeTexBrick")
    tiles.location = (-520, -40)
    tiles.offset = 0.0
    tiles.inputs["Scale"].default_value = 1.0
    tiles.inputs["Brick Width"].default_value = 0.60
    tiles.inputs["Row Height"].default_value = 0.60
    tiles.inputs["Mortar Size"].default_value = 0.005
    tiles.inputs["Mortar Smooth"].default_value = 0.05
    tiles.inputs["Color1"].default_value = (0.97, 0.97, 0.97, 1.0)
    tiles.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    tiles.inputs["Mortar"].default_value = (0.12, 0.12, 0.13, 1.0)
    links.new(loc_v, tiles.inputs["Vector"])

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-520, -320)
    wear.inputs["Scale"].default_value = 1.4
    wear.inputs["Detail"].default_value = 5.0
    wear.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    tile_mask = _math_op(nodes, links, "SUBTRACT", 1.0, tiles.outputs["Fac"], loc=(-220, -40))
    stripe_col = _mix_rgba(nodes, links, is_charcoal, (0.71, 0.69, 0.65, 1.0), (0.155, 0.162, 0.175, 1.0), loc=(-40, 240))
    tile_var = _mix_rgba(nodes, links, tiles.outputs["Color"], (0.94, 0.94, 0.94, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(-40, 40))

    mult_c = nodes.new("ShaderNodeMix")
    mult_c.data_type = "RGBA"
    mult_c.blend_type = "MULTIPLY"
    mult_c.location = (180, 180)
    mult_c.inputs[0].default_value = 1.0
    links.new(stripe_col, mult_c.inputs[6])
    links.new(tile_var, mult_c.inputs[7])

    final_col = _mix_rgba(nodes, links, tile_mask, (0.10, 0.105, 0.11, 1.0), mult_c.outputs[2], loc=(420, 180))
    links.new(final_col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    face_r = _mix_float(nodes, links, wear.outputs["Fac"], 0.22, 0.28, loc=(180, -120))
    links.new(_mix_float(nodes, links, tile_mask, 0.62, face_r, loc=(420, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, tile_mask, 0.05, 0.38, loc=(420, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08

    bump = nodes.new("ShaderNodeBump")
    bump.location = (440, -240)
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.005
    links.new(tile_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_slate_tile_material(name="Mat_Arena_Int_Slate_Tile") -> bpy.types.Material:
    """
    Semi-gloss dark-slate 600x600mm porcelain floor for 7F Panoramic Concourse & Escalator Atrium
    (ref_int_06/07, #484C52 -> linear ~(0.065, 0.072, 0.084), Roughness 0.20..0.26, crisp grout).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)
    loc_v = _arena_local_coords(nodes, links, geom.outputs["Position"], loc_x=-1100, loc_y=120)

    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-640, 180)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 0.60
    slabs.inputs["Row Height"].default_value = 0.60
    slabs.inputs["Mortar Size"].default_value = 0.006
    slabs.inputs["Mortar Smooth"].default_value = 0.05
    slabs.inputs["Color1"].default_value = (0.056, 0.062, 0.072, 1.0)
    slabs.inputs["Color2"].default_value = (0.076, 0.084, 0.096, 1.0)
    slabs.inputs["Mortar"].default_value = (0.018, 0.020, 0.024, 1.0)
    links.new(loc_v, slabs.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-640, -120)
    grain.inputs["Scale"].default_value = 18.0
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-640, -340)
    wear.inputs["Scale"].default_value = 1.2
    wear.inputs["Detail"].default_value = 4.0
    wear.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    tile_mask = _math_op(nodes, links, "SUBTRACT", 1.0, slabs.outputs["Fac"], loc=(-260, 180))
    col = _mix_rgba(
        nodes, links, 0.18,
        slabs.outputs["Color"],
        _mix_rgba(nodes, links, grain.outputs["Fac"], (0.042, 0.046, 0.054, 1.0), (0.098, 0.106, 0.120, 1.0), loc=(-260, -120)),
        loc=(180, 160),
    )
    links.new(col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.02
    face_r = _mix_float(nodes, links, wear.outputs["Fac"], 0.20, 0.26, loc=(80, -200))
    links.new(_mix_float(nodes, links, tile_mask, 0.60, face_r, loc=(340, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, tile_mask, 0.05, 0.45, loc=(340, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.07

    bump = nodes.new("ShaderNodeBump")
    bump.location = (360, -240)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.005
    links.new(tile_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_tactile_orange_material(name="Mat_Arena_Int_Tactile_Orange") -> bpy.types.Material:
    """
    Bright safety-orange escalator tactile warning mat w/ procedural raised cone-dot bump
    (ref_int_07, #D47812 -> linear ~(0.65, 0.185, 0.006), Roughness 0.55).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (940, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)
    loc_v = _arena_local_coords(nodes, links, geom.outputs["Position"], loc_x=-880, loc_y=0)

    # Regular 3.5cm grid of raised truncated-cone tactile warning studs (Voronoi Randomness=0.0)
    dots = nodes.new("ShaderNodeTexVoronoi")
    dots.location = (-440, -80)
    dots.feature = "F1"
    dots.inputs["Scale"].default_value = 28.0
    dots.inputs["Randomness"].default_value = 0.0
    links.new(loc_v, dots.inputs["Vector"])

    r_cone = nodes.new("ShaderNodeValToRGB")
    r_cone.location = (-180, -80)
    r_cone.color_ramp.elements[0].position = 0.16
    r_cone.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    r_cone.color_ramp.elements[1].position = 0.34
    r_cone.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(dots.outputs["Distance"], r_cone.inputs["Fac"])

    links.new(
        _mix_rgba(nodes, links, r_cone.outputs["Color"], (0.56, 0.150, 0.005, 1.0), (0.69, 0.205, 0.008, 1.0), loc=(160, 120)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.55

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -160)
    bump.inputs["Strength"].default_value = 0.45
    bump.inputs["Distance"].default_value = 0.006
    links.new(r_cone.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_subway_cobalt_material(name="Mat_Arena_Int_Subway_Cobalt") -> bpy.types.Material:
    """
    Glossy deep-cobalt vertical ceramic subway tiles for Silver Club / Food-Court backsplash
    (ref_int_08, #0A246A -> linear ~(0.003, 0.018, 0.145), Roughness 0.08, Coat 0.92, vertical brick bump).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1180, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-940, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-940, -60)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-760, -60)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-580, -60)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-380, 120)
    links.new(vm_d.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    # Vertical ceramic subway tile layout (100mm wide x 250mm tall, staggered)
    tiles = nodes.new("ShaderNodeTexBrick")
    tiles.location = (-180, 140)
    tiles.offset = 0.5
    tiles.inputs["Scale"].default_value = 1.0
    tiles.inputs["Brick Width"].default_value = 0.10
    tiles.inputs["Row Height"].default_value = 0.25
    tiles.inputs["Mortar Size"].default_value = 0.004
    tiles.inputs["Mortar Smooth"].default_value = 0.10
    tiles.inputs["Color1"].default_value = (0.0022, 0.014, 0.115, 1.0)
    tiles.inputs["Color2"].default_value = (0.0048, 0.025, 0.180, 1.0)
    tiles.inputs["Mortar"].default_value = (0.0020, 0.005, 0.024, 1.0)
    links.new(comb_uv.outputs["Vector"], tiles.inputs["Vector"])

    glaze_w = nodes.new("ShaderNodeTexNoise")
    glaze_w.location = (-180, -180)
    glaze_w.inputs["Scale"].default_value = 9.0
    glaze_w.inputs["Detail"].default_value = 3.0
    links.new(geom.outputs["Position"], glaze_w.inputs["Vector"])

    tile_mask = _math_op(nodes, links, "SUBTRACT", 1.0, tiles.outputs["Fac"], loc=(120, 140))
    links.new(tiles.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.04
    links.new(_mix_float(nodes, links, tile_mask, 0.62, 0.08, loc=(360, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, tile_mask, 0.05, 0.92, loc=(360, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.018

    bump = nodes.new("ShaderNodeBump")
    bump.location = (380, -240)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.006
    links.new(_mix_float(nodes, links, 0.10, tile_mask, glaze_w.outputs["Fac"], loc=(160, -240)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_buffet_resin_material(name="Mat_Arena_Int_Buffet_Resin") -> bpy.types.Material:
    """Glossy Zenit-blue poured epoxy/resin food-court floor (ref_int_08, #0D4DA1, Roughness 0.16, Coat 0.75)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (460, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, 0)

    resin_n = nodes.new("ShaderNodeTexNoise")
    resin_n.location = (-400, 60)
    resin_n.inputs["Scale"].default_value = 1.6
    resin_n.inputs["Detail"].default_value = 4.0
    resin_n.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], resin_n.inputs["Vector"])

    links.new(
        _mix_rgba(nodes, links, resin_n.outputs["Fac"], (0.003, 0.066, 0.320, 1.0), (0.006, 0.084, 0.390, 1.0), loc=(-80, 100)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.02
    links.new(_mix_float(nodes, links, resin_n.outputs["Fac"], 0.13, 0.19, loc=(160, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.75
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.035

    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -160)
    bump.inputs["Strength"].default_value = 0.02
    bump.inputs["Distance"].default_value = 0.004
    links.new(resin_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_arena_grilyato_material(
    name: str,
    blade_col: tuple,
    recess_col: tuple,
    roughness_val: float,
    metallic_val: float,
) -> bpy.types.Material:
    """Shared 100x100mm open-cell grilyato architectural ceiling lattice shader (ref_int_05/10, 0 TEX_IMAGE)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)
    loc_v = _arena_local_coords(nodes, links, geom.outputs["Position"], loc_x=-880, loc_y=100)

    grid = nodes.new("ShaderNodeTexBrick")
    grid.location = (-440, 120)
    grid.offset = 0.0
    grid.inputs["Scale"].default_value = 1.0
    grid.inputs["Brick Width"].default_value = 0.10
    grid.inputs["Row Height"].default_value = 0.10
    grid.inputs["Mortar Size"].default_value = 0.016
    grid.inputs["Mortar Smooth"].default_value = 0.04
    grid.inputs["Color1"].default_value = recess_col
    grid.inputs["Color2"].default_value = recess_col
    grid.inputs["Mortar"].default_value = blade_col
    links.new(loc_v, grid.inputs["Vector"])

    # grid.Fac = 1 on aluminum lattice blades, 0 inside recessed open cell
    links.new(grid.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, grid.outputs["Fac"], 0.02, metallic_val, loc=(220, 40)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, grid.outputs["Fac"], 0.90, roughness_val, loc=(220, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -180)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.018
    links.new(grid.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_grilyato_white_material(name="Mat_Arena_Int_Grilyato_White") -> bpy.types.Material:
    """Crisp matte white architectural grilyato open-cell ceiling (ref_int_05, #DCE0E5, Roughness 0.55)."""
    return _build_arena_grilyato_material(
        name=name,
        blade_col=(0.72, 0.75, 0.79, 1.0),
        recess_col=(0.24, 0.26, 0.29, 1.0),
        roughness_val=0.55,
        metallic_val=0.10,
    )


def create_arena_int_grilyato_black_material(name="Mat_Arena_Int_Grilyato_Black") -> bpy.types.Material:
    """Matte charcoal-black architectural grilyato open-cell ceiling (ref_int_10, #14161A, Roughness 0.65)."""
    return _build_arena_grilyato_material(
        name=name,
        blade_col=(0.016, 0.018, 0.022, 1.0),
        recess_col=(0.002, 0.003, 0.004, 1.0),
        roughness_val=0.65,
        metallic_val=0.18,
    )


def create_arena_int_vip_walnut_material(name="Mat_Arena_Int_VIP_Walnut") -> bpy.types.Material:
    """
    Rich oiled dark walnut wood grain for VIP dining table, bar & player tunnel ceiling beams
    (ref_int_10/13, #5E4534 -> linear ~(0.112, 0.059, 0.034), Roughness 0.34, procedural cathedral rings).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    w_map = nodes.new("ShaderNodeMapping")
    w_map.location = (-920, 120)
    w_map.inputs["Scale"].default_value = (1.6, 8.5, 8.5)
    links.new(geom.outputs["Position"], w_map.inputs["Vector"])

    rings = nodes.new("ShaderNodeTexWave")
    rings.location = (-680, 160)
    rings.wave_type = "BANDS"
    rings.bands_direction = "Z"
    rings.inputs["Scale"].default_value = 3.2
    rings.inputs["Distortion"].default_value = 5.4
    rings.inputs["Detail"].default_value = 5.0
    rings.inputs["Detail Scale"].default_value = 2.0
    links.new(w_map.outputs["Vector"], rings.inputs["Vector"])

    pores = nodes.new("ShaderNodeTexNoise")
    pores.location = (-680, -140)
    pores.inputs["Scale"].default_value = 48.0
    pores.inputs["Detail"].default_value = 10.0
    pores.inputs["Roughness"].default_value = 0.78
    links.new(w_map.outputs["Vector"], pores.inputs["Vector"])

    ramp_w = nodes.new("ShaderNodeValToRGB")
    ramp_w.location = (-360, 160)
    ramp_w.color_ramp.elements[0].position = 0.12
    ramp_w.color_ramp.elements[0].color = (0.042, 0.020, 0.010, 1.0)    # Deep espresso walnut heartwood
    ramp_w.color_ramp.elements[1].position = 0.90
    ramp_w.color_ramp.elements[1].color = (0.180, 0.100, 0.054, 1.0)    # Warm golden-walnut grain streak
    emid = ramp_w.color_ramp.elements.new(0.52)
    emid.color = (0.112, 0.059, 0.034, 1.0)                             # Oiled walnut #5E4534 midtone
    links.new(rings.outputs["Fac"], ramp_w.inputs["Fac"])

    col = _mix_rgba(nodes, links, 0.16, ramp_w.outputs["Color"], _mix_rgba(nodes, links, pores.outputs["Fac"], (0.035, 0.016, 0.008, 1.0), (0.16, 0.09, 0.048, 1.0), loc=(-320, -140)), loc=(120, 140))
    links.new(col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, rings.outputs["Fac"], 0.30, 0.38, loc=(320, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.25
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.16

    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -180)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.004
    links.new(_mix_float(nodes, links, 0.45, rings.outputs["Fac"], pores.outputs["Fac"], loc=(60, -180)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_vip_velvet_material(name="Mat_Arena_Int_VIP_Velvet") -> bpy.types.Material:
    """
    Deep royal-blue luxury upholstery velvet for VIP Skybox armchairs (ref_int_10, #092166):
    - BaseColor ~(0.003, 0.015, 0.132), Roughness 0.84, Sheen Weight 0.75 w/ royal-cobalt Sheen Tint
      (zero pale-grey grazing washout!), fine plush pile bump & AO cushion shadow.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (880, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (520, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-820, 0)

    pile = nodes.new("ShaderNodeTexNoise")
    pile.location = (-520, 60)
    pile.inputs["Scale"].default_value = 85.0
    pile.inputs["Detail"].default_value = 10.0
    pile.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], pile.inputs["Vector"])

    vel_c = _mix_rgba(nodes, links, pile.outputs["Fac"], (0.002, 0.011, 0.105, 1.0), (0.005, 0.022, 0.168, 1.0), loc=(-160, 100))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.30
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.60
    links.new(vel_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.30, 0.34, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(60, 300)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.84
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.22
    sw = get_principled_socket(bsdf, "Sheen Weight")
    if sw:
        sw.default_value = 0.75
    sr = get_principled_socket(bsdf, "Sheen Roughness")
    if sr:
        sr.default_value = 0.42
    st = get_principled_socket(bsdf, "Sheen Tint")
    if st:
        st.default_value = (0.04, 0.18, 0.78, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -180)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.003
    links.new(pile.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_vip_carpet_material(name="Mat_Arena_Int_VIP_Carpet") -> bpy.types.Material:
    """Slate-blue woven hospitality carpet for VIP Skybox (ref_int_10, #2C5278, Roughness 0.88, fine weave bump)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-860, 0)

    wx = nodes.new("ShaderNodeTexWave")
    wx.location = (-560, 120)
    wx.wave_type = "BANDS"
    wx.bands_direction = "X"
    wx.inputs["Scale"].default_value = 80.0
    links.new(geom.outputs["Position"], wx.inputs["Vector"])

    wy = nodes.new("ShaderNodeTexWave")
    wy.location = (-560, -100)
    wy.wave_type = "BANDS"
    wy.bands_direction = "Y"
    wy.inputs["Scale"].default_value = 80.0
    links.new(geom.outputs["Position"], wy.inputs["Vector"])

    fleck = nodes.new("ShaderNodeTexNoise")
    fleck.location = (-560, -320)
    fleck.inputs["Scale"].default_value = 45.0
    fleck.inputs["Detail"].default_value = 8.0
    fleck.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], fleck.inputs["Vector"])

    weave = _mix_float(nodes, links, 0.50, wx.outputs["Fac"], wy.outputs["Fac"], loc=(-240, 20))
    links.new(
        _mix_rgba(nodes, links, fleck.outputs["Fac"], (0.016, 0.060, 0.140, 1.0), (0.038, 0.112, 0.238, 1.0), loc=(120, 140)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.88
    sw = get_principled_socket(bsdf, "Sheen Weight")
    if sw:
        sw.default_value = 0.35
    st = get_principled_socket(bsdf, "Sheen Tint")
    if st:
        st.default_value = (0.08, 0.22, 0.45, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -180)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.004
    links.new(_mix_float(nodes, links, 0.45, weave, fleck.outputs["Fac"], loc=(0, -180)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_vip_wall_grey_material(name="Mat_Arena_Int_VIP_Wall_Grey") -> bpy.types.Material:
    """Faceted matte light/mid architectural grey plaster for VIP Skybox walls (ref_int_10/11b, #9EA3A8, Roughness 0.72)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, 0)
    plaster = nodes.new("ShaderNodeTexNoise")
    plaster.location = (-480, 60)
    plaster.inputs["Scale"].default_value = 24.0
    plaster.inputs["Detail"].default_value = 8.0
    plaster.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], plaster.inputs["Vector"])

    wall_c = _mix_rgba(nodes, links, plaster.outputs["Fac"], (0.31, 0.335, 0.36, 1.0), (0.37, 0.395, 0.42, 1.0), loc=(-140, 120))
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-100, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.55
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.50
    links.new(wall_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.60, 0.62, 0.65, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(60, 300)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.72

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -160)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.004
    links.new(plaster.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_tunnel_teal_material(name="Mat_Arena_Int_Tunnel_Teal") -> bpy.types.Material:
    """
    Sculpted faceted Zenit teal/sky-blue architectural wall for Player Exit Tunnel
    (ref_int_13, #16729A -> linear ~(0.008, 0.168, 0.322), Roughness 0.48, Metallic 0.15).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-780, 0)
    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-480, 60)
    grain.inputs["Scale"].default_value = 16.0
    grain.inputs["Detail"].default_value = 6.0
    grain.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    teal_c = _mix_rgba(nodes, links, grain.outputs["Fac"], (0.006, 0.145, 0.285, 1.0), (0.012, 0.195, 0.365, 1.0), loc=(-140, 120))
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-100, 300)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.55
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.55
    links.new(teal_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.45, 0.52, 0.58, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(60, 300)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.15
    bsdf.inputs["Roughness"].default_value = 0.48

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -160)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.004
    links.new(grain.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_tunnel_floor_material(name="Mat_Arena_Int_Tunnel_Floor") -> bpy.types.Material:
    """
    Satin light-grey non-slip large-format floor for Player Exit Tunnel
    (ref_int_13, #D6D8DA -> linear ~(0.67, 0.69, 0.71), Roughness 0.30, subtle 1.0m slab joints).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (620, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1260, 0)
    loc_v = _arena_local_coords(nodes, links, geom.outputs["Position"], loc_x=-1040, loc_y=120)

    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-600, 160)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 1.0
    slabs.inputs["Row Height"].default_value = 1.0
    slabs.inputs["Mortar Size"].default_value = 0.004
    slabs.inputs["Mortar Smooth"].default_value = 0.06
    slabs.inputs["Color1"].default_value = (0.65, 0.67, 0.69, 1.0)
    slabs.inputs["Color2"].default_value = (0.70, 0.72, 0.74, 1.0)
    slabs.inputs["Mortar"].default_value = (0.36, 0.38, 0.40, 1.0)
    links.new(loc_v, slabs.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-600, -140)
    grain.inputs["Scale"].default_value = 28.0
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, slabs.outputs["Fac"], loc=(-220, 160))
    col = _mix_rgba(
        nodes, links, 0.14,
        slabs.outputs["Color"],
        _mix_rgba(nodes, links, grain.outputs["Fac"], (0.56, 0.58, 0.60, 1.0), (0.76, 0.78, 0.80, 1.0), loc=(-220, -140)),
        loc=(200, 140),
    )
    links.new(col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.26, 0.34, loc=(320, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.26
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.12

    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -180)
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.004
    links.new(slab_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_led_white_material(name="Mat_Arena_Int_LED_White") -> bpy.types.Material:
    """Crisp pure white 4500K recessed LED panel, VIP hexagonal ring & tunnel linear blade (Emission 5.5)."""
    return create_simple_principled(
        name,
        (0.96, 0.98, 1.0, 1.0),
        metallic=0.0,
        roughness=0.20,
        emission_color=(0.96, 0.98, 1.0, 1.0),
        emission_strength=5.5,
    )


def create_arena_int_led_sign_blue_material(name="Mat_Arena_Int_LED_Sign_Blue") -> bpy.types.Material:
    """
    Illuminated Zenit cobalt/cyan LED media wall, VIP OLED TV & suspended sector lightboxes
    (ref_int_06/10/13, AgX-calibrated cobalt/cyan w/ subtle diagonal light ribbons & LED scanlines, Emission 2.8).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1060, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (680, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-840, -180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Subtle diagonal Zenit dynamic broadcast ribbon waves (matching ref_int_13 media wall!)
    diag_w = nodes.new("ShaderNodeTexWave")
    diag_w.location = (-600, 160)
    diag_w.wave_type = "BANDS"
    diag_w.bands_direction = "DIAGONAL"
    diag_w.inputs["Scale"].default_value = 0.85
    diag_w.inputs["Distortion"].default_value = 1.6
    diag_w.inputs["Detail"].default_value = 2.0
    links.new(geom.outputs["Position"], diag_w.inputs["Vector"])

    # Fine LED pixel scanlines
    scan = _math_op(nodes, links, "GREATER_THAN", _math_op(nodes, links, "FLOORED_MODULO", sep_p.outputs["Z"], 0.035, loc=(-560, -180)), 0.006, loc=(-320, -180))
    scan_f = _mix_float(nodes, links, scan, 0.78, 1.0, loc=(-80, -180))

    # AgX-calibrated cobalt/cyan so Emission=2.8 stays rich saturated Zenit blue-cyan (never blown pastel!)
    led_base = _mix_rgba(
        nodes, links, diag_w.outputs["Fac"],
        (0.002, 0.065, 0.38, 1.0),
        (0.006, 0.175, 0.56, 1.0),
        loc=(100, 140),
    )

    comb_s = nodes.new("ShaderNodeCombineColor")
    comb_s.location = (140, -140)
    links.new(scan_f, comb_s.inputs["Red"])
    links.new(scan_f, comb_s.inputs["Green"])
    links.new(scan_f, comb_s.inputs["Blue"])

    led_mod = nodes.new("ShaderNodeMix")
    led_mod.data_type = "RGBA"
    led_mod.blend_type = "MULTIPLY"
    led_mod.location = (400, 40)
    led_mod.inputs[0].default_value = 1.0
    links.new(led_base, led_mod.inputs[6])
    links.new(comb_s.outputs["Color"], led_mod.inputs[7])

    links.new(led_mod.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.12

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.75
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.03
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(led_mod.outputs[2], ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 2.8

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_arena_int_led_green_material(name="Mat_Arena_Int_LED_Green") -> bpy.types.Material:
    """Crisp turnstile / metal-detector green pass status LED (AgX-calibrated rich emerald, Emission 3.6)."""
    return create_simple_principled(
        name,
        (0.008, 0.68, 0.05, 1.0),
        metallic=0.0,
        roughness=0.15,
        emission_color=(0.004, 0.72, 0.04, 1.0),
        emission_strength=3.6,
    )


def create_arena_int_led_red_material(name="Mat_Arena_Int_LED_Red") -> bpy.types.Material:
    """Crisp red status indicator / stop light LED (AgX-calibrated rich crimson, Emission 3.6)."""
    return create_simple_principled(
        name,
        (0.78, 0.015, 0.010, 1.0),
        metallic=0.0,
        roughness=0.15,
        emission_color=(0.82, 0.008, 0.005, 1.0),
        emission_strength=3.6,
    )


# ==============================================================================
# SPRINT 32 — WATERFRONT CORRIDOR PBR SHADERS (PITERLAND + PARK 300 + FLAGSHTOK + BRIDGES)
# ==============================================================================

def create_piterland_etfe_pillow_material(name="Mat_Piterland_ETFE_Pillow") -> bpy.types.Material:
    """
    Glossy translucent milky-silver inflated ETFE dome cushion for Aquapark 'Piterland' (ref_cor_01/03, 0 TEX_IMAGE):
    - #CDD5DE -> linear ~(0.62, 0.67, 0.73), Transmission 0.44 + Translucent BSDF + bright shadow-ray daylight
      passthrough (0.84, 0.87, 0.90), Roughness 0.16..0.24, Coat 0.85 so inflated ribs catch crisp sky glints
      outside while flooding warm daylight onto the wooden timber dome & Pirate Frigate inside!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1140, 40)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 120)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-680, 0)

    foil_n = nodes.new("ShaderNodeTexNoise")
    foil_n.location = (-400, 80)
    foil_n.inputs["Scale"].default_value = 0.09
    foil_n.inputs["Detail"].default_value = 4.0
    foil_n.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], foil_n.inputs["Vector"])

    foil_col = _mix_rgba(nodes, links, foil_n.outputs["Fac"], (0.59, 0.64, 0.70, 1.0), (0.68, 0.73, 0.79, 1.0), loc=(-100, 140))
    links.new(foil_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.04
    links.new(_mix_float(nodes, links, foil_n.outputs["Fac"], 0.16, 0.24, loc=(-80, -20)), bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.44

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.44
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.68
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.85
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.045
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    # Subtle warm interior glow at twilight/night when aquapark lights shine through the ETFE pillows
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (1.0, 0.78, 0.46, 1.0)
    _keyframe_emission_strength(mat, bsdf, [(1, 0.0), (1265, 0.0), (1310, 0.22), (1355, 0.42), (1440, 0.42)])

    transl = nodes.new("ShaderNodeBsdfTranslucent")
    transl.location = (320, -200)
    transl.inputs["Color"].default_value = (0.76, 0.80, 0.84, 1.0)

    mix_t = nodes.new("ShaderNodeMixShader")
    mix_t.location = (640, 20)
    mix_t.inputs["Fac"].default_value = 0.30
    links.new(bsdf.outputs["BSDF"], mix_t.inputs[1])
    links.new(transl.outputs["BSDF"], mix_t.inputs[2])

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (640, 260)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (640, -220)
    transp.inputs["Color"].default_value = (0.84, 0.87, 0.90, 1.0)

    mix_s = nodes.new("ShaderNodeMixShader")
    mix_s.location = (900, 40)
    links.new(lp.outputs["Is Shadow Ray"], mix_s.inputs["Fac"])
    links.new(mix_t.outputs["Shader"], mix_s.inputs[1])
    links.new(transp.outputs["BSDF"], mix_s.inputs[2])

    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_piterland_glulam_timber_material(name="Mat_Piterland_Glulam_Timber") -> bpy.types.Material:
    """
    Warm honey-brown laminated glulam arch timber for Piterland's 90m dome (ref_cor_03, 0 TEX_IMAGE):
    - #9E6838 -> linear ~(0.34, 0.14, 0.040), Roughness 0.34, procedural laminated grain & Coat 0.28.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    w_map = nodes.new("ShaderNodeMapping")
    w_map.location = (-840, 100)
    w_map.inputs["Scale"].default_value = (2.4, 2.4, 0.55)
    links.new(geom.outputs["Position"], w_map.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexWave")
    grain.location = (-600, 140)
    grain.wave_type = "BANDS"
    grain.bands_direction = "X"
    grain.inputs["Scale"].default_value = 3.8
    grain.inputs["Distortion"].default_value = 3.6
    grain.inputs["Detail"].default_value = 4.0
    links.new(w_map.outputs["Vector"], grain.inputs["Vector"])

    lam = nodes.new("ShaderNodeTexNoise")
    lam.location = (-600, -120)
    lam.inputs["Scale"].default_value = 18.0
    lam.inputs["Detail"].default_value = 8.0
    lam.inputs["Roughness"].default_value = 0.72
    links.new(w_map.outputs["Vector"], lam.inputs["Vector"])

    wood_c = _mix_rgba(nodes, links, grain.outputs["Fac"], (0.22, 0.085, 0.022, 1.0), (0.44, 0.195, 0.060, 1.0), loc=(-180, 140))
    col = _mix_rgba(nodes, links, 0.18, wood_c, _mix_rgba(nodes, links, lam.outputs["Fac"], (0.18, 0.070, 0.018, 1.0), (0.48, 0.22, 0.072, 1.0), loc=(-200, -120)), loc=(140, 140))
    links.new(col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.30, 0.38, loc=(240, -20)), bsdf.inputs["Roughness"])
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.28
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.14

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -180)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.005
    links.new(_mix_float(nodes, links, 0.45, grain.outputs["Fac"], lam.outputs["Fac"], loc=(20, -180)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_piterland_frigate_oak_material(name="Mat_Piterland_Frigate_Oak") -> bpy.types.Material:
    """
    Warm aged planked oak hull for Pirate Frigate 'Black Pearl' (ref_cor_03/04, 0 TEX_IMAGE):
    - #7B4B24 -> linear ~(0.20, 0.070, 0.018), horizontal ship-hull plank seams + aged oak bump, Roughness 0.52.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1200, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-960, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-960, -60)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-780, -60)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-600, -60)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-400, 120)
    links.new(vm_d.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    planks = nodes.new("ShaderNodeTexBrick")
    planks.location = (-200, 160)
    planks.offset = 0.5
    planks.inputs["Scale"].default_value = 1.0
    planks.inputs["Brick Width"].default_value = 2.8
    planks.inputs["Row Height"].default_value = 0.24
    planks.inputs["Mortar Size"].default_value = 0.009
    planks.inputs["Mortar Smooth"].default_value = 0.12
    planks.inputs["Color1"].default_value = (0.145, 0.048, 0.012, 1.0)
    planks.inputs["Color2"].default_value = (0.255, 0.095, 0.026, 1.0)
    planks.inputs["Mortar"].default_value = (0.032, 0.012, 0.004, 1.0)
    links.new(comb_uv.outputs["Vector"], planks.inputs["Vector"])

    oak_n = nodes.new("ShaderNodeTexWave")
    oak_n.location = (-200, -180)
    oak_n.wave_type = "BANDS"
    oak_n.bands_direction = "Y"
    oak_n.inputs["Scale"].default_value = 8.0
    oak_n.inputs["Distortion"].default_value = 4.5
    oak_n.inputs["Detail"].default_value = 6.0
    links.new(comb_uv.outputs["Vector"], oak_n.inputs["Vector"])

    plank_mask = _math_op(nodes, links, "SUBTRACT", 1.0, planks.outputs["Fac"], loc=(120, 180))
    col = _mix_rgba(nodes, links, 0.22, planks.outputs["Color"], _mix_rgba(nodes, links, oak_n.outputs["Fac"], (0.085, 0.028, 0.007, 1.0), (0.28, 0.108, 0.032, 1.0), loc=(80, -160)), loc=(340, 140))
    links.new(col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, plank_mask, 0.78, 0.52, loc=(380, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (400, -200)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.012
    links.new(_mix_float(nodes, links, 0.28, plank_mask, oak_n.outputs["Fac"], loc=(180, -200)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_piterland_pool_water_material(name="Mat_Piterland_Pool_Water") -> bpy.types.Material:
    """
    Vibrant shimmering turquoise aquapark wave pool & lazy river (ref_cor_03/04, 0 TEX_IMAGE):
    - #18B4D4 -> linear ~(0.010, 0.46, 0.66), Roughness 0.05, Coat 1.0, dual-scale ripple bump &
      subtle caustic underwater turquoise glow (Emission 0.45).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 0)

    wave_m = nodes.new("ShaderNodeTexNoise")
    wave_m.location = (-620, 120)
    wave_m.inputs["Scale"].default_value = 2.8
    wave_m.inputs["Detail"].default_value = 6.0
    wave_m.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], wave_m.inputs["Vector"])

    wave_f = nodes.new("ShaderNodeTexNoise")
    wave_f.location = (-620, -120)
    wave_f.inputs["Scale"].default_value = 12.5
    wave_f.inputs["Detail"].default_value = 8.0
    wave_f.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], wave_f.inputs["Vector"])

    caustic = nodes.new("ShaderNodeTexVoronoi")
    caustic.location = (-620, -340)
    caustic.feature = "DISTANCE_TO_EDGE"
    caustic.inputs["Scale"].default_value = 1.8
    links.new(geom.outputs["Position"], caustic.inputs["Vector"])

    r_caust = nodes.new("ShaderNodeValToRGB")
    r_caust.location = (-360, -340)
    r_caust.color_ramp.elements[0].position = 0.02
    r_caust.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    r_caust.color_ramp.elements[1].position = 0.22
    r_caust.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(caustic.outputs["Distance"], r_caust.inputs["Fac"])

    pool_c = _mix_rgba(nodes, links, wave_m.outputs["Fac"], (0.008, 0.38, 0.58, 1.0), (0.016, 0.52, 0.72, 1.0), loc=(-120, 140))
    caust_c = _mix_rgba(nodes, links, _math_op(nodes, links, "MULTIPLY", r_caust.outputs["Color"], 0.38, loc=(-80, -280)), pool_c, (0.14, 0.78, 0.92, 1.0), loc=(220, 140))
    links.new(caust_c, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.333

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(caust_c, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        es.default_value = 0.45

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -200)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.025
    links.new(_mix_float(nodes, links, 0.42, wave_m.outputs["Fac"], wave_f.outputs["Fac"], loc=(-80, -100)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_piterland_pool_deck_material(name="Mat_Piterland_Pool_Deck") -> bpy.types.Material:
    """Warm cream wet ceramic aquapark pool deck (ref_cor_03/04, #DDD4C4, Roughness 0.28..0.38, 450mm tiles)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (940, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 0)

    tiles = nodes.new("ShaderNodeTexBrick")
    tiles.location = (-580, 160)
    tiles.offset = 0.0
    tiles.inputs["Scale"].default_value = 1.0
    tiles.inputs["Brick Width"].default_value = 0.45
    tiles.inputs["Row Height"].default_value = 0.45
    tiles.inputs["Mortar Size"].default_value = 0.006
    tiles.inputs["Mortar Smooth"].default_value = 0.06
    tiles.inputs["Color1"].default_value = (0.68, 0.62, 0.51, 1.0)
    tiles.inputs["Color2"].default_value = (0.76, 0.70, 0.59, 1.0)
    tiles.inputs["Mortar"].default_value = (0.34, 0.31, 0.26, 1.0)
    links.new(geom.outputs["Position"], tiles.inputs["Vector"])

    wet_n = nodes.new("ShaderNodeTexNoise")
    wet_n.location = (-580, -140)
    wet_n.inputs["Scale"].default_value = 1.2
    wet_n.inputs["Detail"].default_value = 5.0
    wet_n.inputs["Roughness"].default_value = 0.58
    links.new(geom.outputs["Position"], wet_n.inputs["Vector"])

    tile_mask = _math_op(nodes, links, "SUBTRACT", 1.0, tiles.outputs["Fac"], loc=(-200, 160))
    links.new(tiles.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    face_r = _mix_float(nodes, links, wet_n.outputs["Fac"], 0.28, 0.38, loc=(80, -120))
    links.new(_mix_float(nodes, links, tile_mask, 0.68, face_r, loc=(280, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, tile_mask, 0.05, 0.36, loc=(280, -100)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.09

    bump = nodes.new("ShaderNodeBump")
    bump.location = (300, -240)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.006
    links.new(tile_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_piterland_slide_material(name: str, color_rgba: tuple) -> bpy.types.Material:
    """Shared glossy gelcoat fiberglass water-slide shader (Roughness 0.14, Coat 0.90, 0 TEX_IMAGE)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Base Color"].default_value = color_rgba
    bsdf.inputs["Metallic"].default_value = 0.04
    bsdf.inputs["Roughness"].default_value = 0.14
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.62
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.90
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.025
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_piterland_slide_blue_material(name="Mat_Piterland_Slide_Blue") -> bpy.types.Material:
    """Glossy cobalt-blue water slide (#0A6EC8 -> linear (0.004, 0.155, 0.580), Roughness 0.14, Coat 0.90)."""
    return _build_piterland_slide_material(name, (0.004, 0.155, 0.580, 1.0))


def create_piterland_slide_orange_material(name="Mat_Piterland_Slide_Orange") -> bpy.types.Material:
    """Glossy tangerine-orange open spiral slide (#E65614 -> linear (0.78, 0.095, 0.007), Roughness 0.14, Coat 0.90)."""
    return _build_piterland_slide_material(name, (0.780, 0.095, 0.007, 1.0))


def create_piterland_slide_emerald_material(name="Mat_Piterland_Slide_Emerald") -> bpy.types.Material:
    """Glossy emerald-green raft slide (#0E7C3E -> linear (0.005, 0.200, 0.048), Roughness 0.14, Coat 0.90)."""
    return _build_piterland_slide_material(name, (0.005, 0.200, 0.048, 1.0))


def create_piterland_slide_red_material(name="Mat_Piterland_Slide_Red") -> bpy.types.Material:
    """Glossy crimson-red steep 70-deg speed chute (#C81E1E -> linear (0.58, 0.013, 0.013), Roughness 0.14, Coat 0.90)."""
    return _build_piterland_slide_material(name, (0.580, 0.013, 0.013, 1.0))


def create_piterland_slide_lime_material(name="Mat_Piterland_Slide_Lime") -> bpy.types.Material:
    """Glossy lime-green steep 70-deg speed chute (#58B81E -> linear (0.098, 0.480, 0.013), Roughness 0.14, Coat 0.90)."""
    return _build_piterland_slide_material(name, (0.098, 0.480, 0.013, 1.0))


def create_piterland_palm_frond_material(name="Mat_Piterland_Palm_Frond") -> bpy.types.Material:
    """Lush tropical palm foliage inside Aquapark Piterland (#1F6B28, Roughness 0.48, Subsurface 0.28, waxy leaf rib bump)."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-800, 0)

    leaf_n = nodes.new("ShaderNodeTexNoise")
    leaf_n.location = (-500, 120)
    leaf_n.inputs["Scale"].default_value = 4.2
    leaf_n.inputs["Detail"].default_value = 6.0
    leaf_n.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], leaf_n.inputs["Vector"])

    vein = nodes.new("ShaderNodeTexWave")
    vein.location = (-500, -120)
    vein.wave_type = "BANDS"
    vein.bands_direction = "DIAGONAL"
    vein.inputs["Scale"].default_value = 26.0
    links.new(geom.outputs["Position"], vein.inputs["Vector"])

    links.new(
        _mix_rgba(nodes, links, leaf_n.outputs["Fac"], (0.010, 0.110, 0.016, 1.0), (0.028, 0.205, 0.032, 1.0), loc=(-120, 120)),
        bsdf.inputs["Base Color"],
    )
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.48

    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.28
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.16
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.22

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, -160)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.005
    links.new(vein.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_park300_rapakivi_granite_material(name="Mat_Park300_Rapakivi_Granite") -> bpy.types.Material:
    """
    Authentic dark red-brown polished Baltic Rapakivi granite for Park 300 22m Lighthouse Column & Fountain
    (ref_cor_06/07/08, #564642-#6E5852 -> linear ~(0.09..0.155, 0.058..0.098, 0.050..0.082), Roughness 0.24..0.34).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (600, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-920, 0)

    feldspar = nodes.new("ShaderNodeTexVoronoi")
    feldspar.location = (-600, 180)
    feldspar.feature = "F1"
    feldspar.inputs["Scale"].default_value = 55.0
    feldspar.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], feldspar.inputs["Vector"])

    sep_f = nodes.new("ShaderNodeSeparateColor")
    sep_f.location = (-380, 180)
    links.new(feldspar.outputs["Color"], sep_f.inputs["Color"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-600, -100)
    grain.inputs["Scale"].default_value = 24.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    c0 = _mix_rgba(nodes, links, grain.outputs["Fac"], (0.082, 0.052, 0.044, 1.0), (0.148, 0.094, 0.078, 1.0), loc=(-100, -40))
    c1 = _mix_rgba(nodes, links, _math_op(nodes, links, "GREATER_THAN", sep_f.outputs["Red"], 0.70, loc=(-100, 180)), c0, (0.245, 0.138, 0.108, 1.0), loc=(160, 120))
    c2 = _mix_rgba(nodes, links, _math_op(nodes, links, "LESS_THAN", sep_f.outputs["Green"], 0.24, loc=(-100, 320)), c1, (0.032, 0.024, 0.022, 1.0), loc=(320, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (460, 160)
    ao_mult.inputs[0].default_value = 0.80
    links.new(c2, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.72, 0.70, 0.70, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(300, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    damp_macro = nodes.new("ShaderNodeTexNoise")
    damp_macro.location = (-340, -280)
    damp_macro.inputs["Scale"].default_value = 0.09
    damp_macro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], damp_macro.inputs["Vector"])

    bsdf.inputs["Metallic"].default_value = 0.04
    r_blend = _mix_float(nodes, links, 0.55, grain.outputs["Fac"], damp_macro.outputs["Fac"], loc=(120, -60))
    links.new(_mix_float(nodes, links, r_blend, 0.18, 0.40, loc=(320, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.55
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.07

    bump = nodes.new("ShaderNodeBump")
    bump.location = (340, -200)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.008
    links.new(grain.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_park300_fountain_spray_material(name="Mat_Park300_Fountain_Spray") -> bpy.types.Material:
    """
    Sprint 35 Airy Water-Droplet Fountain Spray for Park 300 Lighthouse Fountain (0 TEX_IMAGE):
    - Anisotropically stretched Noise + Voronoi water-droplet streak Alpha breakup (~0.18..0.68
      lacy intermittent spray opacity w/ LayerWeight Facing edge fade via MixShader(Transparent, Spray))
      so fountain arcs look like real sunlit mist & droplets instead of solid white wires!
    - Keyframed Day (f=1..1260): glistening sunlit white mist (Emission (0.94, 0.97, 1.0), Strength 0.45).
    - Keyframed Twilight/Night (f=1265 -> 1310..1440): glowing electric cobalt-blue water mist
      (#1858F0 -> AgX-calibrated (0.008, 0.14, 0.96), Strength 2.20)!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 140)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    # Anisotropically stretched water-jet streaks along vertical/arc flow
    jet_map = nodes.new("ShaderNodeMapping")
    jet_map.location = (-920, 160)
    jet_map.inputs["Scale"].default_value = (3.8, 3.8, 0.85)
    links.new(geom.outputs["Position"], jet_map.inputs["Vector"])

    streak_n = nodes.new("ShaderNodeTexNoise")
    streak_n.location = (-680, 160)
    streak_n.inputs["Scale"].default_value = 6.5
    streak_n.inputs["Detail"].default_value = 10.0
    streak_n.inputs["Roughness"].default_value = 0.80
    streak_n.inputs["Distortion"].default_value = 0.85
    links.new(jet_map.outputs["Vector"], streak_n.inputs["Vector"])

    # Fine sparkling water-droplet beads
    drop_vor = nodes.new("ShaderNodeTexVoronoi")
    drop_vor.feature = "F1"
    drop_vor.location = (-680, -100)
    drop_vor.inputs["Scale"].default_value = 18.0
    drop_vor.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], drop_vor.inputs["Vector"])

    drop_beads = _math_op(nodes, links, "SUBTRACT", 1.0, drop_vor.outputs["Distance"], use_clamp=True, loc=(-440, -100))
    spray_raw = _mix_float(nodes, links, 0.38, streak_n.outputs["Fac"], drop_beads, loc=(-240, 40))

    # Grazing-edge softness so cylindrical/ribbon jet profiles feather into mist
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-680, -340)
    lw.inputs["Blend"].default_value = 0.45
    core_fade = _math_op(nodes, links, "SUBTRACT", 1.0, lw.outputs["Facing"], use_clamp=True, loc=(-440, -340))
    edge_r = nodes.new("ShaderNodeValToRGB")
    edge_r.location = (-240, -340)
    edge_r.color_ramp.elements[0].position = 0.08
    edge_r.color_ramp.elements[0].color = (0.20, 0.20, 0.20, 1.0)
    edge_r.color_ramp.elements[1].position = 0.72
    edge_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(core_fade, edge_r.inputs["Fac"])

    spray_mod = _math_op(nodes, links, "MULTIPLY", spray_raw, edge_r.outputs["Color"], use_clamp=True, loc=(-20, -160))

    # Delicate sparkling sunlit mist opacity (0.0 clear air -> 0.38 airy aerated spray core, never thick opaque white tubes!)
    r_alpha = nodes.new("ShaderNodeValToRGB")
    r_alpha.location = (200, -240)
    r_alpha.color_ramp.elements[0].position = 0.44
    r_alpha.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    r_alpha.color_ramp.elements[1].position = 0.78
    r_alpha.color_ramp.elements[1].color = (0.40, 0.40, 0.40, 1.0)
    links.new(spray_mod, r_alpha.inputs["Fac"])

    bsdf.inputs["Base Color"].default_value = (0.94, 0.98, 1.0, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["IOR"].default_value = 1.333

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.45
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35

    bump = nodes.new("ShaderNodeBump")
    bump.location = (220, 60)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.015
    links.new(spray_raw, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Keyframe Emission Strength first (clears prior animation_data), then Emission Color!
    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.45), (1260, 0.45), (1290, 1.45), (1310, 2.20), (1440, 2.20)],
    )

    # Keyframe Emission Color (sunlit mist -> electric cobalt-blue #1858F0 at twilight/night!)
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        for fnum, rgba in [
            (1, (0.94, 0.97, 1.0, 1.0)),
            (1260, (0.94, 0.97, 1.0, 1.0)),
            (1290, (0.012, 0.18, 0.96, 1.0)),
            (1310, (0.008, 0.14, 0.96, 1.0)),
            (1440, (0.008, 0.14, 0.96, 1.0)),
        ]:
            ec.default_value = rgba
            ec.keyframe_insert(data_path="default_value", frame=int(fnum))
        ec.default_value = (0.94, 0.97, 1.0, 1.0)

    # Backlit mist translucency + lacy Transparent BSDF droplet cutout
    trans_bsdf = nodes.new("ShaderNodeBsdfTranslucent")
    trans_bsdf.location = (480, -140)
    trans_bsdf.inputs["Color"].default_value = (0.92, 0.97, 1.0, 1.0)
    links.new(bump.outputs["Normal"], trans_bsdf.inputs["Normal"])

    mist_sh = nodes.new("ShaderNodeMixShader")
    mist_sh.location = (760, 40)
    mist_sh.inputs["Fac"].default_value = 0.28
    links.new(bsdf.outputs["BSDF"], mist_sh.inputs[1])
    links.new(trans_bsdf.outputs["BSDF"], mist_sh.inputs[2])

    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (760, -180)

    final_sh = nodes.new("ShaderNodeMixShader")
    final_sh.location = (1040, 0)
    links.new(r_alpha.outputs["Color"], final_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], final_sh.inputs[1])
    links.new(mist_sh.outputs["Shader"], final_sh.inputs[2])
    links.new(final_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_park300_boulder_pink_material(name="Mat_Park300_Boulder_Pink") -> bpy.types.Material:
    """
    Sprint 35 Craggy Multi-Tone Weathered Baltic Granite Riprap (0 TEX_IMAGE):
    - Authentic Baltic Rapakivi grey-pink-charcoal rock variation varied per boulder via macro
      world Voronoi + Noise (zero bright orange 'potato' look!).
    - Automatic dark wet-rock waterline band below World Z < 0.45m (base * 0.48, Roughness
      0.16..0.28, wet Coat 0.72) transitioning organically to dry weathered granite (0.72..0.88).
    - Sharp multi-scale crystalline fracture plane bump (0.55) + deep pile AO (1.1m).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1220, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (840, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1220, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-980, 420)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Per-boulder macro rock species variation (charcoal-grey / slate-grey / muted Rapakivi rose-grey)
    boulder_vor = nodes.new("ShaderNodeTexVoronoi")
    boulder_vor.feature = "F1"
    boulder_vor.location = (-960, 180)
    boulder_vor.inputs["Scale"].default_value = 0.55
    boulder_vor.inputs["Randomness"].default_value = 0.94
    links.new(geom.outputs["Position"], boulder_vor.inputs["Vector"])

    sep_bv = nodes.new("ShaderNodeSeparateColor")
    sep_bv.location = (-740, 180)
    links.new(boulder_vor.outputs["Color"], sep_bv.inputs["Color"])

    macro = nodes.new("ShaderNodeTexNoise")
    macro.location = (-960, -40)
    macro.inputs["Scale"].default_value = 1.8
    macro.inputs["Detail"].default_value = 8.0
    macro.inputs["Roughness"].default_value = 0.74
    links.new(geom.outputs["Position"], macro.inputs["Vector"])

    # Angular rock cleavage fracture planes (DISTANCE_TO_EDGE)
    fracture = nodes.new("ShaderNodeTexVoronoi")
    fracture.feature = "DISTANCE_TO_EDGE"
    fracture.location = (-960, -260)
    fracture.inputs["Scale"].default_value = 2.6
    fracture.inputs["Randomness"].default_value = 0.90
    links.new(geom.outputs["Position"], fracture.inputs["Vector"])

    # Fine crystalline granite feldspar & biotite speckle
    cryst = nodes.new("ShaderNodeTexVoronoi")
    cryst.location = (-960, -480)
    cryst.feature = "F1"
    cryst.inputs["Scale"].default_value = 44.0
    cryst.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], cryst.inputs["Vector"])

    fine = nodes.new("ShaderNodeTexNoise")
    fine.location = (-960, -680)
    fine.inputs["Scale"].default_value = 28.0
    fine.inputs["Detail"].default_value = 12.0
    fine.inputs["Roughness"].default_value = 0.86
    links.new(geom.outputs["Position"], fine.inputs["Vector"])

    # Multi-tone Baltic granite boulder palette (distinct per-boulder charcoal/slate/Rapakivi rose-grey)
    rock_sel = _mix_float(nodes, links, 0.18, sep_bv.outputs["Red"], macro.outputs["Fac"], loc=(-500, 140))
    rock_pal = nodes.new("ShaderNodeValToRGB")
    rock_pal.location = (-280, 160)
    rock_pal.color_ramp.elements[0].position = 0.15
    rock_pal.color_ramp.elements[0].color = (0.085, 0.090, 0.098, 1.0)   # Deep Baltic charcoal granite
    rock_pal.color_ramp.elements[1].position = 0.86
    rock_pal.color_ramp.elements[1].color = (0.31, 0.22, 0.185, 1.0)     # Weathered muted Rapakivi rose-grey
    e_g1 = rock_pal.color_ramp.elements.new(0.42)
    e_g1.color = (0.175, 0.175, 0.180, 1.0)                              # Cool weathered slate-grey granite
    e_g2 = rock_pal.color_ramp.elements.new(0.66)
    e_g2.color = (0.255, 0.195, 0.170, 1.0)                              # Dusty Baltic pink-grey granite
    links.new(rock_sel, rock_pal.inputs["Fac"])

    speck_c = _mix_rgba(
        nodes, links, 0.36,
        rock_pal.outputs["Color"],
        _mix_rgba(nodes, links, fine.outputs["Fac"], (0.045, 0.045, 0.048, 1.0), (0.38, 0.34, 0.31, 1.0), loc=(-320, -640)),
        loc=(-40, 160),
    )

    # Automatic dark wet-rock waterline band below World Z < 0.48m (organic wave-splash edge)
    z_splash = _math_op(nodes, links, "ADD", sep_p.outputs["Z"], _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SUBTRACT", macro.outputs["Fac"], 0.5, loc=(-720, 360)), 0.18, loc=(-560, 360)), loc=(-380, 400))
    mr_dry = nodes.new("ShaderNodeMapRange")
    mr_dry.location = (-180, 400)
    mr_dry.interpolation_type = "SMOOTHSTEP"
    mr_dry.clamp = True
    mr_dry.inputs["From Min"].default_value = 0.18
    mr_dry.inputs["From Max"].default_value = 0.54
    mr_dry.inputs["To Min"].default_value = 0.0
    mr_dry.inputs["To Max"].default_value = 1.0
    links.new(z_splash, mr_dry.inputs["Value"])

    # Wet rock darkening (* 0.38 below waterline) + AO crevice darkening
    wet_mult = nodes.new("ShaderNodeMix")
    wet_mult.data_type = "RGBA"
    wet_mult.blend_type = "MULTIPLY"
    wet_mult.location = (200, 220)
    wet_mult.inputs[0].default_value = 1.0
    links.new(speck_c, wet_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, mr_dry.outputs["Result"], (0.38, 0.39, 0.41, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(40, 380)), wet_mult.inputs[7])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (220, 440)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.10
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (520, 220)
    ao_mult.inputs[0].default_value = 0.80
    links.new(wet_mult.outputs[2], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.32, 0.32, 0.34, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(400, 440)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    wet_r = _mix_float(nodes, links, fine.outputs["Fac"], 0.12, 0.24, loc=(260, -20))
    dry_r = _mix_float(nodes, links, macro.outputs["Fac"], 0.72, 0.88, loc=(260, -140))
    links.new(_mix_float(nodes, links, mr_dry.outputs["Result"], wet_r, dry_r, loc=(520, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, mr_dry.outputs["Result"], 0.85, 0.0, loc=(520, -160)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.04

    # Sharp 2-stage craggy rock fracture & crystalline granite bump (0.65)
    frac_h = _mix_float(nodes, links, 0.55, fracture.outputs["Distance"], macro.outputs["Fac"], loc=(-220, -240))
    bump_m = nodes.new("ShaderNodeBump")
    bump_m.location = (240, -320)
    bump_m.inputs["Strength"].default_value = 0.58
    bump_m.inputs["Distance"].default_value = 0.065
    links.new(frac_h, bump_m.inputs["Height"])

    bump_f = nodes.new("ShaderNodeBump")
    bump_f.location = (520, -320)
    bump_f.inputs["Strength"].default_value = 0.65
    bump_f.inputs["Distance"].default_value = 0.025
    links.new(_mix_float(nodes, links, 0.38, fine.outputs["Fac"], cryst.outputs["Distance"], loc=(-120, -480)), bump_f.inputs["Height"])
    links.new(bump_m.outputs["Normal"], bump_f.inputs["Normal"])
    links.new(bump_f.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_park300_shore_foam_material(name="Mat_Park300_Shore_Foam") -> bpy.types.Material:
    """
    Sprint 35 Coastal Surf Foam Ribbon (Park 300, Piterland beach & Flagpole islands, 0 TEX_IMAGE):
    - Lacy frothy translucent white shoreline wave-swash foam via MixShader(Transparent, Principled),
      stretched coastal Noise + fine sea-bubble Voronoi breaking cleanly into water & wet sand.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1140, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (540, 120)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    swash_map = nodes.new("ShaderNodeMapping")
    swash_map.location = (-820, 180)
    swash_map.inputs["Scale"].default_value = (0.65, 1.85, 1.0)
    links.new(geom.outputs["Position"], swash_map.inputs["Vector"])

    surf_n = nodes.new("ShaderNodeTexNoise")
    surf_n.location = (-580, 180)
    surf_n.inputs["Scale"].default_value = 1.85
    surf_n.inputs["Detail"].default_value = 9.0
    surf_n.inputs["Roughness"].default_value = 0.78
    surf_n.inputs["Distortion"].default_value = 0.95
    links.new(swash_map.outputs["Vector"], surf_n.inputs["Vector"])

    bub_vor = nodes.new("ShaderNodeTexVoronoi")
    bub_vor.feature = "F1"
    bub_vor.location = (-580, -80)
    bub_vor.inputs["Scale"].default_value = 13.5
    bub_vor.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], bub_vor.inputs["Vector"])

    lace_n = nodes.new("ShaderNodeTexNoise")
    lace_n.location = (-580, -300)
    lace_n.inputs["Scale"].default_value = 12.0
    lace_n.inputs["Detail"].default_value = 10.0
    lace_n.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], lace_n.inputs["Vector"])

    foam_mid = _mix_float(nodes, links, 0.24, surf_n.outputs["Fac"], bub_vor.outputs["Distance"], loc=(-280, 80))
    foam_fac = _mix_float(nodes, links, 0.34, foam_mid, lace_n.outputs["Fac"], loc=(-80, 80))

    col = _mix_rgba(
        nodes, links, foam_fac,
        (0.58, 0.78, 0.84, 1.0),
        (0.92, 0.96, 0.99, 1.0),
        loc=(200, 180),
    )
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, foam_fac, 0.42, 0.62, loc=(200, 20)), bsdf.inputs["Roughness"])

    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.24
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.45

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -140)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.025
    links.new(foam_fac, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    alpha_ramp = nodes.new("ShaderNodeValToRGB")
    alpha_ramp.location = (240, -340)
    alpha_ramp.color_ramp.elements[0].position = 0.42
    alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    alpha_ramp.color_ramp.elements[1].position = 0.74
    alpha_ramp.color_ramp.elements[1].color = (0.86, 0.86, 0.86, 1.0)
    links.new(foam_fac, alpha_ramp.inputs["Fac"])

    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (540, -180)

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (860, 0)
    links.new(alpha_ramp.outputs["Color"], mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_flagpier_mirror_glass_material(name="Mat_Flagpier_Mirror_Glass") -> bpy.types.Material:
    """
    Sleek dark mirror curtain glass for the 3x 179.5m flagpole circular hydro-pier pavilions (ref_cor_11, 0 TEX_IMAGE):
    - #141A22 -> linear ~(0.008, 0.011, 0.018), Metallic 0.25, Roughness 0.05, Coat 1.0, crisp 1.8m mullions.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (940, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    vm_c = nodes.new("ShaderNodeVectorMath")
    vm_c.operation = "CROSS_PRODUCT"
    vm_c.location = (-800, 120)
    links.new(geom.outputs["Normal"], vm_c.inputs[0])
    vm_c.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_n = nodes.new("ShaderNodeVectorMath")
    vm_n.operation = "NORMALIZE"
    vm_n.location = (-620, 120)
    links.new(vm_c.outputs["Vector"], vm_n.inputs[0])

    vm_d = nodes.new("ShaderNodeVectorMath")
    vm_d.operation = "DOT_PRODUCT"
    vm_d.location = (-440, 120)
    links.new(geom.outputs["Position"], vm_d.inputs[0])
    links.new(vm_n.outputs["Vector"], vm_d.inputs[1])

    m_mod = _math_op(nodes, links, "FLOORED_MODULO", vm_d.outputs["Value"], 1.80, loc=(-240, 120))
    glass_m = _math_op(nodes, links, "GREATER_THAN", m_mod, 0.055, loc=(-40, 120))

    links.new(_mix_rgba(nodes, links, glass_m, (0.025, 0.028, 0.032, 1.0), (0.008, 0.011, 0.018, 1.0), loc=(240, 140)), bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, glass_m, 0.65, 0.25, loc=(240, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, glass_m, 0.34, 0.05, loc=(240, -60)), bsdf.inputs["Roughness"])
    bsdf.inputs["IOR"].default_value = 1.52

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, glass_m, 0.15, 1.0, loc=(240, -140)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.012

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_flagpier_blue_led_material(name="Mat_Flagpier_Blue_LED") -> bpy.types.Material:
    """
    Continuous blazing electric-blue (#1468FF) night perimeter LED strip on the 3x 179.5m flagpole hydro-piers
    (ref_cor_11: f<=1265 -> 0.0 -> f>=1310 -> 6.5, AgX-calibrated electric cobalt-cyan).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)

    bsdf.inputs["Base Color"].default_value = (0.62, 0.68, 0.76, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.22
    bsdf.inputs["Roughness"].default_value = 0.22
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.006, 0.18, 1.0, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1265, 0.0), (1310, 6.5), (1440, 6.5)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_flagstock_warm_garland_material(name="Mat_Flagstock_Warm_Garland") -> bpy.types.Material:
    """
    Warm golden 2700K promenade fairy-light garlands & 'ФЛАГШТОК' waterfront sign glow
    (ref_cor_12/12b: f<=1265 -> 0.2 -> f>=1310 -> 5.5).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)

    bsdf.inputs["Base Color"].default_value = (0.98, 0.84, 0.54, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.20
    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (1.0, 0.68, 0.24, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.2), (1265, 0.2), (1310, 5.5), (1440, 5.5)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_yakhtenny_red_bikelane_material(name="Mat_Yakhtenny_Red_Bikelane") -> bpy.types.Material:
    """
    Authentic terracotta-red 3.5m cycle-lane SMA asphalt on Yakhtenny Bridge (ref_cor_16, 0 TEX_IMAGE):
    - #7A3432 -> linear ~(0.195, 0.034, 0.031), matte Roughness 0.74..0.84, fine SMA aggregate micro-bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-880, 0)

    patch = nodes.new("ShaderNodeTexNoise")
    patch.location = (-580, 140)
    patch.inputs["Scale"].default_value = 0.22
    patch.inputs["Detail"].default_value = 6.0
    patch.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], patch.inputs["Vector"])

    agg = nodes.new("ShaderNodeTexNoise")
    agg.location = (-580, -120)
    agg.inputs["Scale"].default_value = 30.0
    agg.inputs["Detail"].default_value = 12.0
    agg.inputs["Roughness"].default_value = 0.88
    links.new(geom.outputs["Position"], agg.inputs["Vector"])

    base_c = _mix_rgba(nodes, links, patch.outputs["Fac"], (0.155, 0.026, 0.024, 1.0), (0.235, 0.044, 0.040, 1.0), loc=(-120, 140))
    col = _mix_rgba(nodes, links, 0.24, base_c, _mix_rgba(nodes, links, agg.outputs["Fac"], (0.095, 0.018, 0.016, 1.0), (0.29, 0.068, 0.062, 1.0), loc=(-160, -120)), loc=(120, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (80, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 160)
    ao_mult.inputs[0].default_value = 0.80
    links.new(col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.72, 0.70, 0.70, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(240, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    damp_macro = nodes.new("ShaderNodeTexNoise")
    damp_macro.location = (-340, -300)
    damp_macro.inputs["Scale"].default_value = 0.06
    damp_macro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], damp_macro.inputs["Vector"])

    bsdf.inputs["Metallic"].default_value = 0.0
    r_blend = _mix_float(nodes, links, 0.55, patch.outputs["Fac"], damp_macro.outputs["Fac"], loc=(60, -40))
    links.new(_mix_float(nodes, links, r_blend, 0.60, 0.88, loc=(280, -20)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.36

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -200)
    bump.inputs["Strength"].default_value = 0.30
    bump.inputs["Distance"].default_value = 0.014
    links.new(agg.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================
# SPRINT 33 — LIVING WORLD & PHOTOREALISM PBR SHADERS (6 NEW KEYS, 0 TEX_IMAGE)
# ==============================================================================

def create_living_sea_wake_foam_material(name="Mat_Living_Sea_Wake_Foam") -> bpy.types.Material:
    """
    Frothy airy translucent white boat-wake foam behind Meteor hydrofoil & sailing yachts (0 TEX_IMAGE):
    - Aerated sea-foam white (0.92, 0.96, 0.99) w/ turquoise foam trough undertone.
    - Multi-scale Noise + Voronoi bubble lacy Alpha breakup via MixShader(Transparent, Principled)
      so wake ribbons feather organically into the Baltic sea without hard polygon edges.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1120, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (520, 120)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    # Trailing wake turbulence streaks + lacy aerated bubble Voronoi
    streak_map = nodes.new("ShaderNodeMapping")
    streak_map.location = (-820, 180)
    streak_map.inputs["Scale"].default_value = (0.55, 2.15, 1.0)
    links.new(geom.outputs["Position"], streak_map.inputs["Vector"])

    foam_noise = nodes.new("ShaderNodeTexNoise")
    foam_noise.location = (-580, 180)
    foam_noise.inputs["Scale"].default_value = 1.85
    foam_noise.inputs["Detail"].default_value = 9.0
    foam_noise.inputs["Roughness"].default_value = 0.76
    foam_noise.inputs["Distortion"].default_value = 0.75
    links.new(streak_map.outputs["Vector"], foam_noise.inputs["Vector"])

    bubble_vor = nodes.new("ShaderNodeTexVoronoi")
    bubble_vor.location = (-580, -80)
    bubble_vor.feature = "F1"
    bubble_vor.inputs["Scale"].default_value = 11.5
    bubble_vor.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], bubble_vor.inputs["Vector"])

    fine_spray = nodes.new("ShaderNodeTexNoise")
    fine_spray.location = (-580, -300)
    fine_spray.inputs["Scale"].default_value = 14.0
    fine_spray.inputs["Detail"].default_value = 10.0
    fine_spray.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], fine_spray.inputs["Vector"])

    foam_core = _mix_float(nodes, links, 0.22, foam_noise.outputs["Fac"], bubble_vor.outputs["Distance"], loc=(-280, 80))
    foam_lace = _mix_float(nodes, links, 0.34, foam_core, fine_spray.outputs["Fac"], loc=(-80, 80))

    col = _mix_rgba(
        nodes, links, foam_lace,
        (0.60, 0.80, 0.86, 1.0),
        (0.92, 0.96, 0.99, 1.0),
        loc=(200, 180),
    )
    links.new(col, bsdf.inputs["Base Color"])
    links.new(_mix_float(nodes, links, foam_lace, 0.44, 0.62, loc=(200, 20)), bsdf.inputs["Roughness"])

    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.22
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.42

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -140)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.03
    links.new(foam_lace, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Lacy feathered foam alpha with soft edge attenuation (dissolves organically into Baltic waves — zero sharp paper triangles!)
    tc_lk = nodes.new("ShaderNodeTexCoord"); tc_lk.location = (-580, -480)
    sep_lk = nodes.new("ShaderNodeSeparateXYZ"); sep_lk.location = (-380, -480)
    links.new(tc_lk.outputs["Generated"], sep_lk.inputs["Vector"])
    ex_lk = _math_op(nodes, links, "SUBTRACT", 1.0, _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", sep_lk.outputs["X"], 0.5, loc=(-200, -440)), loc=(-60, -440)), 2.0, loc=(60, -440)), use_clamp=True, loc=(160, -440))
    ey_lk = _math_op(nodes, links, "SUBTRACT", 1.0, _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "ABSOLUTE", _math_op(nodes, links, "SUBTRACT", sep_lk.outputs["Y"], 0.5, loc=(-200, -560)), loc=(-60, -560)), 2.0, loc=(60, -560)), use_clamp=True, loc=(160, -560))
    edge_lk = _math_op(nodes, links, "POWER", _math_op(nodes, links, "MULTIPLY", ex_lk, ey_lk, use_clamp=True, loc=(280, -500)), 0.75, use_clamp=True, loc=(400, -500))

    alpha_ramp = nodes.new("ShaderNodeValToRGB")
    alpha_ramp.location = (240, -340)
    alpha_ramp.color_ramp.elements[0].position = 0.44
    alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    alpha_ramp.color_ramp.elements[1].position = 0.78
    alpha_ramp.color_ramp.elements[1].color = (0.52, 0.52, 0.52, 1.0)
    links.new(foam_lace, alpha_ramp.inputs["Fac"])
    alpha_soft = _math_op(nodes, links, "MULTIPLY", alpha_ramp.outputs["Color"], edge_lk, use_clamp=True, loc=(560, -340))

    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (540, -180)

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (860, 0)
    links.new(alpha_soft, mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_living_seagull_white_material(name="Mat_Living_Seagull_White") -> bpy.types.Material:
    """
    Baltic Herring Gull plumage shader (0 TEX_IMAGE):
    - Works seamlessly on both individual bird meshes and merged flocks:
      crisp sunlit gull-white body/belly/head (0.92, 0.93, 0.94), silver-grey dorsal mantle
      on upward-facing wing/back normals (0.52, 0.56, 0.62) w/ subtle charcoal primary accents.
    - Soft matte feather Roughness 0.72, Sheen 0.26, Subsurface 0.14, fine feather-barb bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (600, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-720, 220)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    # Dorsal mantle mask: upward-facing back & upper wing surfaces (Normal.Z > 0.42)
    mantle_ramp = nodes.new("ShaderNodeValToRGB")
    mantle_ramp.location = (-460, 220)
    mantle_ramp.color_ramp.elements[0].position = 0.40
    mantle_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    mantle_ramp.color_ramp.elements[1].position = 0.82
    mantle_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(sep_n.outputs["Z"], mantle_ramp.inputs["Fac"])

    # Subtle slate primary feather tip variation & fine barb grain
    wing_var = nodes.new("ShaderNodeTexNoise")
    wing_var.location = (-720, -40)
    wing_var.inputs["Scale"].default_value = 3.2
    wing_var.inputs["Detail"].default_value = 5.0
    wing_var.inputs["Roughness"].default_value = 0.60
    links.new(geom.outputs["Position"], wing_var.inputs["Vector"])

    barb_n = nodes.new("ShaderNodeTexNoise")
    barb_n.location = (-720, -260)
    barb_n.inputs["Scale"].default_value = 48.0
    barb_n.inputs["Detail"].default_value = 8.0
    barb_n.inputs["Roughness"].default_value = 0.75
    links.new(geom.outputs["Position"], barb_n.inputs["Vector"])

    mantle_col = _mix_rgba(
        nodes, links, wing_var.outputs["Fac"],
        (0.46, 0.50, 0.56, 1.0),   # Cool Baltic silver-grey mantle
        (0.68, 0.71, 0.75, 1.0),   # Pale gull grey
        loc=(-180, 60),
    )
    # Dark slate primary wingtip hint on high-noise dorsal patches
    tip_mask = nodes.new("ShaderNodeValToRGB")
    tip_mask.location = (-460, -40)
    tip_mask.color_ramp.elements[0].position = 0.68
    tip_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    tip_mask.color_ramp.elements[1].position = 0.78
    tip_mask.color_ramp.elements[1].color = (0.85, 0.85, 0.85, 1.0)
    links.new(wing_var.outputs["Fac"], tip_mask.inputs["Fac"])

    mantle_tipped = _mix_rgba(nodes, links, tip_mask.outputs["Color"], mantle_col, (0.045, 0.048, 0.056, 1.0), loc=(60, 60))
    plumage = _mix_rgba(nodes, links, mantle_ramp.outputs["Color"], (0.91, 0.92, 0.93, 1.0), mantle_tipped, loc=(300, 140))
    links.new(plumage, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, barb_n.outputs["Fac"], 0.66, 0.78, loc=(300, -40)), bsdf.inputs["Roughness"])

    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.14
    sh_w = get_principled_socket(bsdf, "Sheen Weight")
    if sh_w:
        sh_w.default_value = 0.28
    sh_r = get_principled_socket(bsdf, "Sheen Roughness")
    if sh_r:
        sh_r.default_value = 0.55
    sh_t = get_principled_socket(bsdf, "Sheen Tint")
    if sh_t:
        sh_t.default_value = (0.90, 0.92, 0.95, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -220)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.008
    links.new(barb_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_living_flower_bloom_material(name="Mat_Living_Flower_Bloom") -> bpy.types.Material:
    """
    Sprint 35 Refined Botanical St. Petersburg Perennial Petals (Park 300, Flagstock & Lakhta, 0 TEX_IMAGE):
    - Natural fine-scale perennial colors (soft lavender, warm marigold gold, muted coral,
      crisp botanical ivory, deep garden rose) calibrated for dense 4-6cm multi-floret plantings,
      with fine petal micro-tonal variation, AO calyx depth, Roughness 0.50..0.64 & backlit
      Translucent BSDF (0.28).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1160, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 100)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    # Perennial planting drifts (~0.9m) + fine 4-6cm floret clusters (Scale=18.0)
    bed_vor = nodes.new("ShaderNodeTexVoronoi")
    bed_vor.location = (-800, 220)
    bed_vor.feature = "F1"
    bed_vor.inputs["Scale"].default_value = 1.15
    bed_vor.inputs["Randomness"].default_value = 0.92
    links.new(geom.outputs["Position"], bed_vor.inputs["Vector"])

    sep_bed = nodes.new("ShaderNodeSeparateColor")
    sep_bed.location = (-580, 220)
    links.new(bed_vor.outputs["Color"], sep_bed.inputs["Color"])

    bloom_vor = nodes.new("ShaderNodeTexVoronoi")
    bloom_vor.location = (-800, -40)
    bloom_vor.feature = "F1"
    bloom_vor.inputs["Scale"].default_value = 18.0
    bloom_vor.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], bloom_vor.inputs["Vector"])

    sep_bl = nodes.new("ShaderNodeSeparateColor")
    sep_bl.location = (-580, -40)
    links.new(bloom_vor.outputs["Color"], sep_bl.inputs["Color"])

    petal_n = nodes.new("ShaderNodeTexNoise")
    petal_n.location = (-800, -280)
    petal_n.inputs["Scale"].default_value = 42.0
    petal_n.inputs["Detail"].default_value = 8.0
    petal_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], petal_n.inputs["Vector"])

    # Natural 5-species St. Petersburg perennial palette (zero neon/cartoon blobs)
    hue_sel = _mix_float(nodes, links, 0.42, sep_bed.outputs["Red"], sep_bl.outputs["Red"], loc=(-340, 140))

    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (-120, 180)
    pal.color_ramp.interpolation = "CONSTANT"
    pal.color_ramp.elements[0].position = 0.0
    pal.color_ramp.elements[0].color = (0.36, 0.25, 0.68, 1.0)     # Soft Baltic lavender
    pal.color_ramp.elements[1].position = 0.24
    pal.color_ramp.elements[1].color = (0.76, 0.42, 0.032, 1.0)    # Warm marigold gold
    e_cor = pal.color_ramp.elements.new(0.46)
    e_cor.color = (0.68, 0.20, 0.14, 1.0)                          # Muted botanical coral
    e_iv = pal.color_ramp.elements.new(0.68)
    e_iv.color = (0.86, 0.83, 0.76, 1.0)                           # Crisp botanical ivory
    e_ros = pal.color_ramp.elements.new(0.84)
    e_ros.color = (0.48, 0.065, 0.16, 1.0)                         # Deep garden rose
    links.new(hue_sel, pal.inputs["Fac"])

    # Delicate micro-tonal petal shading (0.82..1.12) + green calyx crevice depth
    petal_mod = nodes.new("ShaderNodeMix")
    petal_mod.data_type = "RGBA"
    petal_mod.blend_type = "MULTIPLY"
    petal_mod.location = (100, 180)
    petal_mod.inputs[0].default_value = 0.55
    links.new(pal.outputs["Color"], petal_mod.inputs[6])
    links.new(_mix_rgba(nodes, links, petal_n.outputs["Fac"], (0.78, 0.76, 0.74, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(-120, -240)), petal_mod.inputs[7])

    calyx_mask = nodes.new("ShaderNodeValToRGB")
    calyx_mask.location = (-340, -140)
    calyx_mask.color_ramp.elements[0].position = 0.52
    calyx_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    calyx_mask.color_ramp.elements[1].position = 0.72
    calyx_mask.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1.0)
    links.new(bloom_vor.outputs["Distance"], calyx_mask.inputs["Fac"])

    petal_col = _mix_rgba(nodes, links, calyx_mask.outputs["Color"], petal_mod.outputs[2], (0.032, 0.085, 0.020, 1.0), loc=(220, 160))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (140, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.28
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (380, 200)
    ao_mult.inputs[0].default_value = 0.72
    links.new(petal_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.42, 0.42, 0.42, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(260, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, petal_n.outputs["Fac"], 0.50, 0.64, loc=(300, -20)), bsdf.inputs["Roughness"])
    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.26

    bump_h = _mix_float(nodes, links, 0.45, petal_n.outputs["Fac"], _math_op(nodes, links, "SUBTRACT", 1.0, bloom_vor.outputs["Distance"], use_clamp=True, loc=(-120, -280)), loc=(80, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (300, -200)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.012
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Sunlit translucent perennial petals (0.28)
    trans = nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (560, -220)
    links.new(pal.outputs["Color"], trans.inputs["Color"])
    links.new(bump.outputs["Normal"], trans.inputs["Normal"])

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (880, 0)
    mix_sh.inputs["Fac"].default_value = 0.28
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_living_umbrella_stripe_material(name="Mat_Living_Umbrella_Stripe") -> bpy.types.Material:
    """
    Crisp resort striped beach & cafe parasol canvas (0 TEX_IMAGE):
    - Works identically on single umbrellas OR merged umbrella meshes:
      azimuthal normal gore stripes (atan2(Normal.Y, Normal.X) * 6 -> 12 crisp radial panels!)
      alternating warm cream (0.90, 0.86, 0.78) with per-umbrella sky-blue (0.055, 0.28, 0.64)
      or coral-terracotta (0.76, 0.15, 0.09) picked by world-space Voronoi(Scale=0.14).
    - Woven canvas Roughness 0.80, Sheen 0.40, crossed warp/weft bump, subtle sunlit translucency.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1160, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 100)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1140, 0)

    # Radial umbrella gore stripes from surface normal azimuth (works even on merged meshes!)
    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-900, 260)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    ang = _math_op(nodes, links, "ARCTAN2", sep_n.outputs["Y"], sep_n.outputs["X"], loc=(-680, 260))
    ang_k = _math_op(nodes, links, "MULTIPLY", ang, 6.0, loc=(-480, 260))
    ang_sin = _math_op(nodes, links, "SINE", ang_k, loc=(-300, 260))

    stripe_ramp = nodes.new("ShaderNodeValToRGB")
    stripe_ramp.location = (-100, 260)
    stripe_ramp.color_ramp.elements[0].position = 0.46
    stripe_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    stripe_ramp.color_ramp.elements[1].position = 0.54
    stripe_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    ang_01 = _math_op(nodes, links, "ADD", _math_op(nodes, links, "MULTIPLY", ang_sin, 0.5, loc=(-200, 140)), 0.5, use_clamp=True, loc=(-160, 260))
    links.new(ang_01, stripe_ramp.inputs["Fac"])

    # Per-umbrella colorway selector (sky-blue vs coral-terracotta via world Voronoi)
    umb_vor = nodes.new("ShaderNodeTexVoronoi")
    umb_vor.location = (-900, -40)
    umb_vor.feature = "F1"
    umb_vor.inputs["Scale"].default_value = 0.14
    umb_vor.inputs["Randomness"].default_value = 0.90
    links.new(geom.outputs["Position"], umb_vor.inputs["Vector"])

    sep_u = nodes.new("ShaderNodeSeparateColor")
    sep_u.location = (-680, -40)
    links.new(umb_vor.outputs["Color"], sep_u.inputs["Color"])

    accent_pick = _math_op(nodes, links, "GREATER_THAN", sep_u.outputs["Red"], 0.50, loc=(-440, -40))
    accent_col = _mix_rgba(
        nodes, links, accent_pick,
        (0.055, 0.28, 0.64, 1.0),   # Baltic resort sky-blue
        (0.76, 0.15, 0.09, 1.0),    # Warm resort coral-terracotta
        loc=(-180, -40),
    )

    canvas_col = _mix_rgba(
        nodes, links, stripe_ramp.outputs["Color"],
        (0.90, 0.86, 0.78, 1.0),    # Warm sun-bleached cream canvas
        accent_col,
        loc=(180, 140),
    )
    links.new(canvas_col, bsdf.inputs["Base Color"])

    # Fine woven canvas warp & weft texture
    weave_x = nodes.new("ShaderNodeTexWave")
    weave_x.location = (-680, -280)
    weave_x.wave_type = "BANDS"
    weave_x.bands_direction = "X"
    weave_x.inputs["Scale"].default_value = 85.0
    links.new(geom.outputs["Position"], weave_x.inputs["Vector"])

    weave_y = nodes.new("ShaderNodeTexWave")
    weave_y.location = (-680, -460)
    weave_y.wave_type = "BANDS"
    weave_y.bands_direction = "Y"
    weave_y.inputs["Scale"].default_value = 85.0
    links.new(geom.outputs["Position"], weave_y.inputs["Vector"])

    weave_h = _mix_float(nodes, links, 0.50, weave_x.outputs["Fac"], weave_y.outputs["Fac"], loc=(-300, -340))

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, weave_h, 0.76, 0.84, loc=(240, -20)), bsdf.inputs["Roughness"])

    sh_w = get_principled_socket(bsdf, "Sheen Weight")
    if sh_w:
        sh_w.default_value = 0.40
    sh_r = get_principled_socket(bsdf, "Sheen Roughness")
    if sh_r:
        sh_r.default_value = 0.55
    sh_t = get_principled_socket(bsdf, "Sheen Tint")
    if sh_t:
        links.new(canvas_col, sh_t)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -220)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.004
    links.new(weave_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Warm sunlit parasol canvas translucency
    trans = nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (560, -220)
    links.new(canvas_col, trans.inputs["Color"])
    links.new(bump.outputs["Normal"], trans.inputs["Normal"])

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (880, 0)
    mix_sh.inputs["Fac"].default_value = 0.16
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_living_bike_frame_material(name="Mat_Living_Bike_Frame") -> bpy.types.Material:
    """
    Glossy metallic anodized bicycle frame shader (Yakhtenny Bridge & Park 300 cyclists, 0 TEX_IMAGE):
    - Per-bike crisp CONSTANT palette (deep metallic crimson / anodized cobalt / brushed titanium silver)
      varied by world-space Voronoi + Object Info Random so both separate and merged bikes vary cleanly.
    - Metallic 0.85, Roughness 0.22, Coat Weight 0.65, Coat Roughness 0.06, metallic micro-flake sheen.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 80)

    obj_info = nodes.new("ShaderNodeObjectInfo")
    obj_info.location = (-940, -140)

    bike_vor = nodes.new("ShaderNodeTexVoronoi")
    bike_vor.location = (-680, 120)
    bike_vor.feature = "F1"
    bike_vor.inputs["Scale"].default_value = 0.055
    bike_vor.inputs["Randomness"].default_value = 0.94
    links.new(geom.outputs["Position"], bike_vor.inputs["Vector"])

    sep_b = nodes.new("ShaderNodeSeparateColor")
    sep_b.location = (-460, 120)
    links.new(bike_vor.outputs["Color"], sep_b.inputs["Color"])

    # Combine Object Random + spatial Voronoi modulo 1.0 for clean per-bike color assignment
    sel_sum = _math_op(nodes, links, "ADD", sep_b.outputs["Red"], obj_info.outputs["Random"], loc=(-240, 80))
    sel_01 = _math_op(nodes, links, "FRACT", sel_sum, loc=(-60, 80))

    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (160, 140)
    pal.color_ramp.interpolation = "CONSTANT"
    pal.color_ramp.elements[0].position = 0.0
    pal.color_ramp.elements[0].color = (0.54, 0.028, 0.036, 1.0)    # Deep anodized crimson
    pal.color_ramp.elements[1].position = 0.36
    pal.color_ramp.elements[1].color = (0.028, 0.155, 0.50, 1.0)    # Anodized Baltic cobalt
    e_sil = pal.color_ramp.elements.new(0.70)
    e_sil.color = (0.68, 0.71, 0.75, 1.0)                           # Brushed titanium silver
    links.new(sel_01, pal.inputs["Fac"])
    links.new(pal.outputs["Color"], bsdf.inputs["Base Color"])

    flake = nodes.new("ShaderNodeTexNoise")
    flake.location = (-460, -220)
    flake.inputs["Scale"].default_value = 220.0
    flake.inputs["Detail"].default_value = 6.0
    flake.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], flake.inputs["Vector"])

    bsdf.inputs["Metallic"].default_value = 0.85
    links.new(_mix_float(nodes, links, flake.outputs["Fac"], 0.19, 0.25, loc=(240, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.65
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.06

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -220)
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.002
    links.new(flake.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_living_meteor_hull_material(name="Mat_Living_Meteor_Hull") -> bpy.types.Material:
    """
    Iconic St. Petersburg 'Meteor' hydrofoil & sailing yacht glossy marine hull (0 TEX_IMAGE):
    - Gleaming marine gelcoat white (0.90, 0.93, 0.96) above waterline with a crisp Baltic
      navy sheer/boot-top stripe accent (0.016, 0.055, 0.155) along Z = 0.18..0.52m.
    - High-gloss marine clearcoat: Roughness 0.14, Coat Weight 0.95, Coat Roughness 0.035,
      subtle welded aluminum marine plate sheen.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (600, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-940, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-700, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Smooth crisp navy boot-top waterline band (Z = 0.16..0.52m -> Baltic navy; above -> marine white)
    stripe_mr = nodes.new("ShaderNodeMapRange")
    stripe_mr.location = (-460, 180)
    stripe_mr.clamp = True
    stripe_mr.inputs["From Min"].default_value = 0.46
    stripe_mr.inputs["From Max"].default_value = 0.54
    stripe_mr.inputs["To Min"].default_value = 0.0
    stripe_mr.inputs["To Max"].default_value = 1.0
    links.new(sep_p.outputs["Z"], stripe_mr.inputs["Value"])

    # Fine marine plate undulation
    plate_n = nodes.new("ShaderNodeTexNoise")
    plate_n.location = (-700, -140)
    plate_n.inputs["Scale"].default_value = 2.8
    plate_n.inputs["Detail"].default_value = 4.0
    plate_n.inputs["Roughness"].default_value = 0.45
    links.new(geom.outputs["Position"], plate_n.inputs["Vector"])

    hull_col = _mix_rgba(
        nodes, links, stripe_mr.outputs["Result"],
        (0.016, 0.055, 0.155, 1.0),   # St. Petersburg Meteor Baltic navy boot-top
        (0.90, 0.93, 0.96, 1.0),      # Glossy marine gelcoat white
        loc=(180, 140),
    )
    links.new(hull_col, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.08
    links.new(_mix_float(nodes, links, plate_n.outputs["Fac"], 0.12, 0.16, loc=(240, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.62
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.95
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.035

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -200)
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.012
    links.new(plate_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================
# SPRINT 34 — 1-to-1 PHOTO-GRADE «ЛАХТА ЦЕНТР» INTERIORS (14 NEW KEYS, 0 TEX_IMAGE)
# Calibrated directly from official Lakhta Center reference photos (ref_li_01..15)
# ==============================================================================

def _add_equilateral_tri_grid(nodes, links, u_sock, v_sock, edge_m: float, seam_width: float = 0.016, ox: float = -700, oy: float = 0):
    """
    Exact 3-axis procedural equilateral triangular lattice (0 TEX_IMAGE):
    - Given planar/cylindrical (u, v) in meters and triangle edge length edge_m:
      L1 = v / (0.8660254 * edge_m)
      L2 = u / edge_m - 0.5 * L1
      L3 = u / edge_m + 0.5 * L1
    - Returns (cell_rand_sock, seam_mask_sock, edge_dist_sock):
      * cell_rand_sock: uniform per-triangle WhiteNoise Value in [0, 1] (unique for every UP & DOWN triangle)
      * seam_mask_sock: 0.0 inside dark razor-thin panel seam, 1.0 on panel face
      * edge_dist_sock: minimum distance to nearest triangle edge (for subtle bevel bump)
    """
    row_h = 0.8660254 * edge_m
    x = _math_op(nodes, links, "DIVIDE", u_sock, edge_m, loc=(ox, oy + 220))
    l1 = _math_op(nodes, links, "DIVIDE", v_sock, row_h, loc=(ox, oy + 80))
    half_l1 = _math_op(nodes, links, "MULTIPLY", l1, 0.5, loc=(ox + 150, oy + 80))
    l2 = _math_op(nodes, links, "SUBTRACT", x, half_l1, loc=(ox + 300, oy + 220))
    l3 = _math_op(nodes, links, "ADD", x, half_l1, loc=(ox + 300, oy - 40))

    # Unique per-triangle integer triple (floor(L1), floor(L2), floor(L3)) -> 3D WhiteNoise
    id1 = _math_op(nodes, links, "FLOOR", l1, loc=(ox + 480, oy + 240))
    id2 = _math_op(nodes, links, "FLOOR", l2, loc=(ox + 480, oy + 120))
    id3 = _math_op(nodes, links, "FLOOR", l3, loc=(ox + 480, oy + 0))

    comb_id = nodes.new("ShaderNodeCombineXYZ")
    comb_id.location = (ox + 660, oy + 140)
    links.new(id1, comb_id.inputs["X"])
    links.new(id2, comb_id.inputs["Y"])
    links.new(id3, comb_id.inputs["Z"])

    wn = nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    wn.location = (ox + 840, oy + 140)
    links.new(comb_id.outputs["Vector"], wn.inputs["Vector"])

    # Exact distance to nearest edge of the 3 parallel line families
    def _line_dist(l_sock, y_off):
        f = _math_op(nodes, links, "FRACT", l_sock, loc=(ox + 480, y_off))
        inv_f = _math_op(nodes, links, "SUBTRACT", 1.0, f, loc=(ox + 640, y_off - 40))
        return _math_op(nodes, links, "MINIMUM", f, inv_f, loc=(ox + 800, y_off))

    d1 = _line_dist(l1, oy - 160)
    d2 = _line_dist(l2, oy - 280)
    d3 = _line_dist(l3, oy - 400)
    d12 = _math_op(nodes, links, "MINIMUM", d1, d2, loc=(ox + 960, oy - 220))
    d_min = _math_op(nodes, links, "MINIMUM", d12, d3, loc=(ox + 1120, oy - 280))

    seam_ramp = nodes.new("ShaderNodeValToRGB")
    seam_ramp.location = (ox + 1280, oy - 260)
    seam_ramp.color_ramp.elements[0].position = seam_width * 0.65
    seam_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    seam_ramp.color_ramp.elements[1].position = seam_width * 1.45
    seam_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(d_min, seam_ramp.inputs["Fac"])

    return wn.outputs["Value"], seam_ramp.outputs["Color"], d_min


def create_lakhta_int_phytowall_leaf_material(name="Mat_Lakhta_Int_Phytowall_Leaf") -> bpy.types.Material:
    """
    Lush Lakhta Center Entrance 13 / Staircase vertical botanical garden phytowall (ref_li_02, 0 TEX_IMAGE):
    - Flowing diagonal organic ribbons of deep emerald fern (#1C5E26), philodendron green, bright
      chartreuse pothos (#78B828), localized magenta-fuchsia orchid clusters (#B81E9C) & cobalt
      hydrangea clusters (#2A68C8).
    - Real backlit Translucent BSDF (Fac=0.25), crisp Voronoi/Noise leaf-blade bump (0.46),
      waxy leaf sheen, interior AO depth, and feathery procedural leaf-edge Alpha cutout!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (520, 140)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1100, 260)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Sweeping diagonal living plant bands (X + Y)*0.28 + Z*0.52 distorted by organic Noise
    xy_sum = _math_op(nodes, links, "ADD", sep_p.outputs["X"], sep_p.outputs["Y"], loc=(-920, 320))
    diag_u = _math_op(nodes, links, "MULTIPLY", xy_sum, 0.28, loc=(-760, 320))
    diag_v = _math_op(nodes, links, "MULTIPLY", sep_p.outputs["Z"], 0.56, loc=(-760, 200))
    diag_coord = _math_op(nodes, links, "ADD", diag_u, diag_v, loc=(-600, 260))

    swirl_n = nodes.new("ShaderNodeTexNoise")
    swirl_n.location = (-1040, 40)
    swirl_n.inputs["Scale"].default_value = 0.42
    swirl_n.inputs["Detail"].default_value = 5.0
    swirl_n.inputs["Distortion"].default_value = 0.90
    links.new(geom.outputs["Position"], swirl_n.inputs["Vector"])

    band_val = _math_op(nodes, links, "ADD", diag_coord, _math_op(nodes, links, "MULTIPLY", swirl_n.outputs["Fac"], 1.35, loc=(-740, 40)), loc=(-440, 220))
    band_wave = _math_op(nodes, links, "ADD", _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "SINE", _math_op(nodes, links, "MULTIPLY", band_val, 2.2, loc=(-320, 220)), loc=(-200, 220)), 0.5, loc=(-100, 220)), 0.5, use_clamp=True, loc=(0, 220))

    # Lush emerald -> philodendron -> bright chartreuse pothos diagonal ribbons
    green_ramp = nodes.new("ShaderNodeValToRGB")
    green_ramp.location = (-40, 380)
    green_ramp.color_ramp.elements[0].position = 0.14
    green_ramp.color_ramp.elements[0].color = (0.012, 0.088, 0.018, 1.0)    # Deep emerald fern (#1C5E26 shadow)
    green_ramp.color_ramp.elements[1].position = 0.88
    green_ramp.color_ramp.elements[1].color = (0.185, 0.460, 0.022, 1.0)    # Bright chartreuse pothos (#78B828)
    e_mid = green_ramp.color_ramp.elements.new(0.50)
    e_mid.color = (0.028, 0.168, 0.026, 1.0)                                # Rich mid-emerald philodendron
    links.new(band_wave, green_ramp.inputs["Fac"])

    # Compact floral accent pockets (magenta orchids #B81E9C & cobalt hydrangeas #2A68C8)
    floral_n = nodes.new("ShaderNodeTexNoise")
    floral_n.location = (-1040, -180)
    floral_n.inputs["Scale"].default_value = 0.95
    floral_n.inputs["Detail"].default_value = 4.0
    floral_n.inputs["Roughness"].default_value = 0.58
    links.new(geom.outputs["Position"], floral_n.inputs["Vector"])

    # Fine leaf-blade Voronoi & micro-vein Noise (20..26/m)
    vor_leaf = nodes.new("ShaderNodeTexVoronoi")
    vor_leaf.location = (-1040, -380)
    vor_leaf.feature = "F1"
    vor_leaf.inputs["Scale"].default_value = 18.0
    vor_leaf.inputs["Randomness"].default_value = 0.94
    links.new(geom.outputs["Position"], vor_leaf.inputs["Vector"])

    leaf_crown = _math_op(nodes, links, "SUBTRACT", 1.0, vor_leaf.outputs["Distance"], use_clamp=True, loc=(-800, -380))

    micro_n = nodes.new("ShaderNodeTexNoise")
    micro_n.location = (-1040, -560)
    micro_n.inputs["Scale"].default_value = 26.0
    micro_n.inputs["Detail"].default_value = 10.0
    micro_n.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], micro_n.inputs["Vector"])

    # Orchid magenta pocket & cobalt hydrangea pocket calibrated to Noise Fac distribution
    orchid_mask = nodes.new("ShaderNodeValToRGB")
    orchid_mask.location = (-680, -140)
    orchid_mask.color_ramp.elements[0].position = 0.60
    orchid_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    orchid_mask.color_ramp.elements[1].position = 0.65
    orchid_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(floral_n.outputs["Fac"], orchid_mask.inputs["Fac"])

    hydra_mask = nodes.new("ShaderNodeValToRGB")
    hydra_mask.location = (-680, -280)
    hydra_mask.color_ramp.elements[0].position = 0.34
    hydra_mask.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    hydra_mask.color_ramp.elements[1].position = 0.39
    hydra_mask.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(floral_n.outputs["Fac"], hydra_mask.inputs["Fac"])

    # Gate floral dots by Voronoi petals so green leaves peek between blossoms!
    petal_gate = _math_op(nodes, links, "GREATER_THAN", leaf_crown, 0.42, loc=(-460, -340))
    orchid_pet = _math_op(nodes, links, "MULTIPLY", orchid_mask.outputs["Color"], petal_gate, loc=(-360, -140))
    hydra_pet = _math_op(nodes, links, "MULTIPLY", hydra_mask.outputs["Color"], petal_gate, loc=(-360, -260))

    col_w_orch = _mix_rgba(nodes, links, orchid_pet, green_ramp.outputs["Color"], (0.48, 0.015, 0.34, 1.0), loc=(100, 260))
    col_floral = _mix_rgba(nodes, links, hydra_pet, col_w_orch, (0.025, 0.145, 0.58, 1.0), loc=(220, 240))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (80, 460)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.55
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (360, 260)
    ao_mult.inputs[0].default_value = 0.85
    links.new(col_floral, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.28, 0.32, 0.26, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(240, 440)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, micro_n.outputs["Fac"], 0.42, 0.62, loc=(240, 20)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.30
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.14
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.24
    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.22

    bump_h = _mix_float(nodes, links, 0.50, leaf_crown, micro_n.outputs["Fac"], loc=(-60, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -140)
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.028
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Real backlit Translucent BSDF (Fac=0.25)
    trans = nodes.new("ShaderNodeBsdfTranslucent")
    trans.location = (520, -180)
    links.new(col_floral, trans.inputs["Color"])
    links.new(bump.outputs["Normal"], trans.inputs["Normal"])

    leaf_sh = nodes.new("ShaderNodeMixShader")
    leaf_sh.location = (820, 40)
    leaf_sh.inputs["Fac"].default_value = 0.25
    links.new(bsdf.outputs["BSDF"], leaf_sh.inputs[1])
    links.new(trans.outputs["BSDF"], leaf_sh.inputs[2])

    # Crisp feathery leaf-edge Alpha perforation (zero green clay blobs)
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-260, -480)
    lw.inputs["Blend"].default_value = 0.35
    d_eff = _math_op(nodes, links, "SUBTRACT", bump_h, _math_op(nodes, links, "MULTIPLY", lw.outputs["Facing"], 0.14, loc=(-60, -480)), use_clamp=True, loc=(140, -440))

    alpha_ramp = nodes.new("ShaderNodeValToRGB")
    alpha_ramp.location = (460, -440)
    alpha_ramp.color_ramp.elements[0].position = 0.34
    alpha_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    alpha_ramp.color_ramp.elements[1].position = 0.42
    alpha_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(d_eff, alpha_ramp.inputs["Fac"])

    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (820, -180)

    cutout_sh = nodes.new("ShaderNodeMixShader")
    cutout_sh.location = (1080, 0)
    links.new(alpha_ramp.outputs["Color"], cutout_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], cutout_sh.inputs[1])
    links.new(leaf_sh.outputs["Shader"], cutout_sh.inputs[2])
    links.new(cutout_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_lakhta_int_olive_foliage_material(name="Mat_Lakhta_Int_Olive_Foliage") -> bpy.types.Material:
    """
    Delicate silvery-sage Mediterranean ancient olive tree foliage atop the Lakhta staircase (ref_li_02):
    - Authentic #647462-#7C8D78 sage-silver palette w/ powdery leaf sheen, backlit Translucent BSDF (0.25),
      crisp fine lance-leaf bump & feathery procedural Alpha cutout.
    """
    mat = _build_foliage_canopy_material(
        name=name,
        col_shadow=(0.068, 0.098, 0.064, 1.0),
        col_mid=(0.128, 0.172, 0.118, 1.0),
        col_tip=(0.215, 0.268, 0.198, 1.0),
        coarse_scale=1.8,
        fine_scale=24.0,
        bump_strength=0.46,
        ss_weight=0.20,
        leaf_alpha_cutout=True,
        translucency_fac=0.25,
    )
    # Add velvety silvery-sage leaf sheen on the Principled BSDF
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            sw = get_principled_socket(n, "Sheen Weight")
            if sw:
                sw.default_value = 0.26
            sr = get_principled_socket(n, "Sheen Roughness")
            if sr:
                sr.default_value = 0.50
            st = get_principled_socket(n, "Sheen Tint")
            if st:
                st.default_value = (0.76, 0.84, 0.74, 1.0)
            break
    return mat


def create_lakhta_int_lace_chrome_material(name="Mat_Lakhta_Int_Lace_Chrome") -> bpy.types.Material:
    """
    1-to-1 Lakhta 3F curved laser-cut crystalline mirror-stainless lace screen over warm dark bronze (ref_li_07):
    - Undistorted vertical wall tangent coordinate (u_wall, Z) so curved gallery walls never stretch.
    - Dual-scale Voronoi DISTANCE_TO_EDGE geometric crystalline lattice cutout mixing gleaming
      mirror-stainless chrome (#C8CCD0, Metallic 0.96, Roughness 0.08) over recessed warm dark-bronze
      backing wall (#382C24, Metallic 0.65, Roughness 0.34) w/ laser-cut bevel glint!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1100, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Undistorted horizontal wall-tangent coordinate u_wall = dot(Position, normalize(cross(Normal, Z)))
    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-1100, -80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)

    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-920, -80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])

    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-740, -80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-560, 80)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])
    comb_uv.inputs["Z"].default_value = 0.0

    # Primary & secondary laser-cut geometric crystalline lace webs (ref_li_07)
    vor1 = nodes.new("ShaderNodeTexVoronoi")
    vor1.voronoi_dimensions = "2D"
    vor1.feature = "DISTANCE_TO_EDGE"
    vor1.location = (-340, 220)
    vor1.inputs["Scale"].default_value = 3.2
    vor1.inputs["Randomness"].default_value = 0.88
    links.new(comb_uv.outputs["Vector"], vor1.inputs["Vector"])

    map2 = nodes.new("ShaderNodeMapping")
    map2.location = (-560, -140)
    map2.inputs["Location"].default_value = (2.7, 1.3, 0.0)
    map2.inputs["Rotation"].default_value = (0.0, 0.0, 0.48)
    links.new(comb_uv.outputs["Vector"], map2.inputs["Vector"])

    vor2 = nodes.new("ShaderNodeTexVoronoi")
    vor2.voronoi_dimensions = "2D"
    vor2.feature = "DISTANCE_TO_EDGE"
    vor2.location = (-340, -80)
    vor2.inputs["Scale"].default_value = 6.8
    vor2.inputs["Randomness"].default_value = 0.92
    links.new(map2.outputs["Vector"], vor2.inputs["Vector"])

    lace_dist = _math_op(nodes, links, "MINIMUM", vor1.outputs["Distance"], vor2.outputs["Distance"], loc=(-120, 80))

    # Sharp laser-cut metal web (d < 0.052 -> chrome web; d > 0.072 -> dark bronze cutout void)
    lace_ramp = nodes.new("ShaderNodeValToRGB")
    lace_ramp.location = (80, 140)
    lace_ramp.color_ramp.elements[0].position = 0.050
    lace_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    lace_ramp.color_ramp.elements[1].position = 0.074
    lace_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(lace_dist, lace_ramp.inputs["Fac"])

    # Laser-cut edge relief bevel bump
    bevel_bump = nodes.new("ShaderNodeBump")
    bevel_bump.location = (320, -160)
    bevel_bump.inputs["Strength"].default_value = 0.28
    bevel_bump.inputs["Distance"].default_value = 0.012
    links.new(lace_ramp.outputs["Color"], bevel_bump.inputs["Height"])

    # BSDF 1: Recessed warm dark-bronze architectural backing wall (#382C24)
    bsdf_bronze = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_bronze.location = (560, -140)
    bsdf_bronze.inputs["Base Color"].default_value = (0.042, 0.026, 0.018, 1.0)
    bsdf_bronze.inputs["Metallic"].default_value = 0.68
    bsdf_bronze.inputs["Roughness"].default_value = 0.34
    an_b = get_principled_socket(bsdf_bronze, "Anisotropic")
    if an_b:
        an_b.default_value = 0.30

    # BSDF 2: Mirror-polished laser-cut stainless chrome lace (#C8CCD0)
    bsdf_chrome = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_chrome.location = (560, 220)
    bsdf_chrome.inputs["Base Color"].default_value = (0.60, 0.62, 0.65, 1.0)
    bsdf_chrome.inputs["Metallic"].default_value = 0.96
    bsdf_chrome.inputs["Roughness"].default_value = 0.075
    cw = get_principled_socket(bsdf_chrome, "Coat Weight")
    if cw:
        cw.default_value = 0.30
    cr = get_principled_socket(bsdf_chrome, "Coat Roughness")
    if cr:
        cr.default_value = 0.03
    links.new(bevel_bump.outputs["Normal"], bsdf_chrome.inputs["Normal"])

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (920, 40)
    links.new(lace_ramp.outputs["Color"], mix_sh.inputs["Fac"])
    links.new(bsdf_bronze.outputs["BSDF"], mix_sh.inputs[1])
    links.new(bsdf_chrome.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_lakhta_int_emperador_marble_material(name="Mat_Lakhta_Int_Emperador_Marble") -> bpy.types.Material:
    """
    Mirror-polished dark-brown Spanish Emperador marble floor for Lakhta 3F Gallery (ref_li_06/07):
    - Deep espresso-umber matrix (#2A1E18) with delicate brecciated warm cream/amber calcite veins,
      1.2m architectural slab seams, mirror-gloss Roughness 0.06 & Clearcoat 0.92.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1040, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (680, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    # Brecciated dark Emperador clouding
    cloud = nodes.new("ShaderNodeTexNoise")
    cloud.location = (-800, 240)
    cloud.inputs["Scale"].default_value = 1.15
    cloud.inputs["Detail"].default_value = 8.0
    cloud.inputs["Roughness"].default_value = 0.65
    cloud.inputs["Distortion"].default_value = 1.35
    links.new(geom.outputs["Position"], cloud.inputs["Vector"])

    # Delicate calcite mineral veins (distorted organic Wave + fine mineral wisps, zero honeycomb Voronoi)
    vein_w = nodes.new("ShaderNodeTexWave")
    vein_w.location = (-800, 0)
    vein_w.wave_type = "BANDS"
    vein_w.bands_direction = "DIAGONAL"
    vein_w.inputs["Scale"].default_value = 0.55
    vein_w.inputs["Distortion"].default_value = 11.5
    vein_w.inputs["Detail"].default_value = 10.0
    vein_w.inputs["Detail Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], vein_w.inputs["Vector"])

    vein_r = nodes.new("ShaderNodeValToRGB")
    vein_r.location = (-540, 0)
    vein_r.color_ramp.elements[0].position = 0.90
    vein_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    vein_r.color_ramp.elements[1].position = 0.985
    vein_r.color_ramp.elements[1].color = (0.68, 0.68, 0.68, 1.0)
    links.new(vein_w.outputs["Fac"], vein_r.inputs["Fac"])

    wisp_n = nodes.new("ShaderNodeTexNoise")
    wisp_n.location = (-800, -240)
    wisp_n.inputs["Scale"].default_value = 2.4
    wisp_n.inputs["Detail"].default_value = 10.0
    wisp_n.inputs["Roughness"].default_value = 0.72
    wisp_n.inputs["Distortion"].default_value = 2.6
    links.new(geom.outputs["Position"], wisp_n.inputs["Vector"])

    wisp_r = nodes.new("ShaderNodeValToRGB")
    wisp_r.location = (-540, -240)
    wisp_r.color_ramp.elements[0].position = 0.64
    wisp_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    wisp_r.color_ramp.elements[1].position = 0.76
    wisp_r.color_ramp.elements[1].color = (0.38, 0.38, 0.38, 1.0)
    links.new(wisp_n.outputs["Fac"], wisp_r.inputs["Fac"])

    # Large-format 1.2m marble slab hairline seams
    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-800, -460)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 1.2
    slabs.inputs["Row Height"].default_value = 1.2
    slabs.inputs["Mortar Size"].default_value = 0.004
    slabs.inputs["Mortar Smooth"].default_value = 0.15
    links.new(geom.outputs["Position"], slabs.inputs["Vector"])

    base_dark = _mix_rgba(
        nodes, links, cloud.outputs["Fac"],
        (0.016, 0.010, 0.007, 1.0),   # Deep Emperador espresso (#2A1E18)
        (0.044, 0.028, 0.019, 1.0),   # Warm dark umber breccia
        loc=(-260, 220),
    )
    vein_fac = _math_op(nodes, links, "MAXIMUM", vein_r.outputs["Color"], wisp_r.outputs["Color"], use_clamp=True, loc=(-260, -80))
    col_vein = _mix_rgba(nodes, links, vein_fac, base_dark, (0.24, 0.175, 0.115, 1.0), loc=(40, 160))
    col_final = _mix_rgba(nodes, links, slabs.outputs["Fac"], col_vein, (0.012, 0.008, 0.006, 1.0), loc=(320, 160))
    links.new(col_final, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    r_marble = _mix_float(nodes, links, cloud.outputs["Fac"], 0.052, 0.088, loc=(120, -40))
    links.new(_mix_float(nodes, links, slabs.outputs["Fac"], r_marble, 0.36, loc=(340, -40)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.62
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.92
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.024

    bump = nodes.new("ShaderNodeBump")
    bump.location = (360, -220)
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.004
    links.new(_mix_float(nodes, links, slabs.outputs["Fac"], cloud.outputs["Fac"], 0.0, loc=(120, -240)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_ivory_marble_material(name="Mat_Lakhta_Int_Ivory_Marble") -> bpy.types.Material:
    """
    Mirror-polished ivory-cream architectural marble floor for Lakhta 3F Gallery (ref_li_06/07):
    - Warm ivory Crema Marfil (#ECEBE6) with delicate pale-taupe veining, 1.2m slab seams,
      Roughness 0.08, Clearcoat 0.85.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    cloud = nodes.new("ShaderNodeTexNoise")
    cloud.location = (-760, 220)
    cloud.inputs["Scale"].default_value = 0.85
    cloud.inputs["Detail"].default_value = 7.0
    cloud.inputs["Distortion"].default_value = 1.2
    links.new(geom.outputs["Position"], cloud.inputs["Vector"])

    vein_w = nodes.new("ShaderNodeTexWave")
    vein_w.location = (-760, -20)
    vein_w.wave_type = "BANDS"
    vein_w.bands_direction = "DIAGONAL"
    vein_w.inputs["Scale"].default_value = 0.52
    vein_w.inputs["Distortion"].default_value = 8.5
    vein_w.inputs["Detail"].default_value = 9.0
    links.new(geom.outputs["Position"], vein_w.inputs["Vector"])

    vein_r = nodes.new("ShaderNodeValToRGB")
    vein_r.location = (-500, -20)
    vein_r.color_ramp.elements[0].position = 0.82
    vein_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    vein_r.color_ramp.elements[1].position = 0.96
    vein_r.color_ramp.elements[1].color = (0.70, 0.70, 0.70, 1.0)
    links.new(vein_w.outputs["Fac"], vein_r.inputs["Fac"])

    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-760, -280)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 1.2
    slabs.inputs["Row Height"].default_value = 1.2
    slabs.inputs["Mortar Size"].default_value = 0.004
    slabs.inputs["Mortar Smooth"].default_value = 0.15
    links.new(geom.outputs["Position"], slabs.inputs["Vector"])

    base_iv = _mix_rgba(
        nodes, links, cloud.outputs["Fac"],
        (0.76, 0.74, 0.70, 1.0),
        (0.86, 0.85, 0.81, 1.0),    # #ECEBE6 warm architectural ivory marble
        loc=(-220, 200),
    )
    col_vein = _mix_rgba(nodes, links, vein_r.outputs["Color"], base_iv, (0.58, 0.54, 0.49, 1.0), loc=(80, 160))
    col_final = _mix_rgba(nodes, links, slabs.outputs["Fac"], col_vein, (0.48, 0.46, 0.43, 1.0), loc=(320, 160))
    links.new(col_final, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    r_iv = _mix_float(nodes, links, cloud.outputs["Fac"], 0.068, 0.105, loc=(120, -40))
    links.new(_mix_float(nodes, links, slabs.outputs["Fac"], r_iv, 0.42, loc=(340, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.85
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.03

    bump = nodes.new("ShaderNodeBump")
    bump.location = (360, -220)
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.004
    links.new(_mix_float(nodes, links, slabs.outputs["Fac"], cloud.outputs["Fac"], 0.0, loc=(120, -240)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_champagne_bronze_material(name="Mat_Lakhta_Int_Champagne_Bronze") -> bpy.types.Material:
    """
    Satin horizontally-brushed champagne-bronze column cladding for Lakhta 3F Gallery (ref_li_05/06):
    - #8E7C6B -> linear (0.275, 0.202, 0.146), Metallic 0.86, Roughness 0.26, Anisotropic 0.35.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.location = (-720, 80)
    brush_map.inputs["Scale"].default_value = (1.5, 1.5, 42.0)
    links.new(geom.outputs["Position"], brush_map.inputs["Vector"])

    brush_n = nodes.new("ShaderNodeTexNoise")
    brush_n.location = (-480, 80)
    brush_n.inputs["Scale"].default_value = 18.0
    brush_n.inputs["Detail"].default_value = 8.0
    brush_n.inputs["Roughness"].default_value = 0.65
    links.new(brush_map.outputs["Vector"], brush_n.inputs["Vector"])

    # Faint horizontal 1.4m panel seams along Z
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-720, -180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])
    z_mod = _math_op(nodes, links, "FLOORED_MODULO", sep_p.outputs["Z"], 1.4, loc=(-480, -180))
    seam = _math_op(nodes, links, "LESS_THAN", z_mod, 0.008, loc=(-260, -180))

    bronze_c = _mix_rgba(
        nodes, links, brush_n.outputs["Fac"],
        (0.255, 0.188, 0.134, 1.0),
        (0.325, 0.242, 0.178, 1.0),
        loc=(-120, 140),
    )
    col_final = _mix_rgba(nodes, links, seam, bronze_c, (0.045, 0.034, 0.025, 1.0), loc=(200, 140))
    links.new(col_final, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.86
    links.new(_mix_float(nodes, links, brush_n.outputs["Fac"], 0.23, 0.29, loc=(220, -20)), bsdf.inputs["Roughness"])

    aniso = get_principled_socket(bsdf, "Anisotropic")
    if aniso:
        aniso.default_value = 0.35

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -200)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.004
    links.new(_mix_float(nodes, links, seam, brush_n.outputs["Fac"], 0.0, loc=(40, -200)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_corian_white_material(name="Mat_Lakhta_Int_Corian_White") -> bpy.types.Material:
    """
    Glossy sculpted thermoformed white Corian reception desk & parametric wave-bench (ref_li_01/06):
    - Clean architectural white (#EFF1F2 -> linear 0.86, 0.88, 0.89), Roughness 0.14, Coat 0.65,
      subtle acrylic Subsurface 0.06 & AO crevice grounding — ZERO emission, ZERO blowout!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, -120)

    micro = nodes.new("ShaderNodeTexNoise")
    micro.location = (-460, -120)
    micro.inputs["Scale"].default_value = 18.0
    micro.inputs["Detail"].default_value = 4.0
    links.new(geom.outputs["Position"], micro.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-160, 220)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.65

    base_c = _mix_rgba(nodes, links, micro.outputs["Fac"], (0.83, 0.85, 0.86, 1.0), (0.88, 0.90, 0.91, 1.0), loc=(-160, 40))
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.45
    links.new(base_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.78, 0.79, 0.81, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(40, 220)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, micro.outputs["Fac"], 0.125, 0.155, loc=(220, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.65
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.045
    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.06

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_model_map_glow_material(name="Mat_Lakhta_Int_Model_Map_Glow") -> bpy.types.Material:
    """
    Illuminated cobalt-cyan St. Petersburg waterfront map glass plinth for Lakhta 1-2-3 model (ref_li_05):
    - Luminous marbled cobalt-to-cyan Gulf water (#0A68D8-#28A8F8) overlaid with crisp glowing
      ice-cyan peninsula/highway/marina contour lines, Emission 2.0, mirror-gloss glass clearcoat!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    # Luminous marbled Baltic bay backdrop
    sea_n = nodes.new("ShaderNodeTexNoise")
    sea_n.location = (-800, 220)
    sea_n.inputs["Scale"].default_value = 1.4
    sea_n.inputs["Detail"].default_value = 8.0
    sea_n.inputs["Roughness"].default_value = 0.65
    sea_n.inputs["Distortion"].default_value = 1.5
    links.new(geom.outputs["Position"], sea_n.inputs["Vector"])

    sea_ramp = nodes.new("ShaderNodeValToRGB")
    sea_ramp.location = (-520, 220)
    sea_ramp.color_ramp.elements[0].position = 0.28
    sea_ramp.color_ramp.elements[0].color = (0.002, 0.058, 0.44, 1.0)    # Deep AgX Baltic cobalt (#0A68D8)
    sea_ramp.color_ramp.elements[1].position = 0.76
    sea_ramp.color_ramp.elements[1].color = (0.010, 0.26, 0.80, 1.0)     # Luminous turquoise-cyan (#28A8F8)
    links.new(sea_n.outputs["Fac"], sea_ramp.inputs["Fac"])

    # Glowing architectural highway / shoreline contour & fine urban parcel lines
    contour_w = nodes.new("ShaderNodeTexWave")
    contour_w.location = (-800, -40)
    contour_w.wave_type = "RINGS"
    contour_w.rings_direction = "Z"
    contour_w.inputs["Scale"].default_value = 2.2
    contour_w.inputs["Distortion"].default_value = 4.5
    contour_w.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], contour_w.inputs["Vector"])

    contour_r = nodes.new("ShaderNodeValToRGB")
    contour_r.location = (-520, -40)
    contour_r.color_ramp.elements[0].position = 0.93
    contour_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    contour_r.color_ramp.elements[1].position = 0.985
    contour_r.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    links.new(contour_w.outputs["Fac"], contour_r.inputs["Fac"])

    parcel_v = nodes.new("ShaderNodeTexVoronoi")
    parcel_v.feature = "DISTANCE_TO_EDGE"
    parcel_v.location = (-800, -280)
    parcel_v.inputs["Scale"].default_value = 4.2
    parcel_v.inputs["Randomness"].default_value = 0.82
    links.new(geom.outputs["Position"], parcel_v.inputs["Vector"])

    parcel_r = nodes.new("ShaderNodeValToRGB")
    parcel_r.location = (-520, -280)
    parcel_r.color_ramp.elements[0].position = 0.008
    parcel_r.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1.0)
    parcel_r.color_ramp.elements[1].position = 0.022
    parcel_r.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(parcel_v.outputs["Distance"], parcel_r.inputs["Fac"])

    grid_mask = _math_op(nodes, links, "MAXIMUM", contour_r.outputs["Color"], parcel_r.outputs["Color"], use_clamp=True, loc=(-200, -100))
    map_col = _mix_rgba(nodes, links, grid_mask, sea_ramp.outputs["Color"], (0.36, 0.78, 1.0, 1.0), loc=(160, 140))

    links.new(map_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.045

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.95
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02

    em_c = get_principled_socket(bsdf, "Emission Color")
    em_s = get_principled_socket(bsdf, "Emission Strength")
    if em_c:
        links.new(map_col, em_c)
    if em_s:
        em_s.default_value = 1.85

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_obs_core_tri_material(name="Mat_Lakhta_Int_Obs_Core_Tri") -> bpy.types.Material:
    """
    Iconic 83-86F Observation Deck curved central elevator core cladding (ref_li_09/12, 0 TEX_IMAGE):
    - Exact 3-axis procedural equilateral triangular grid (edge=0.68m) wrapped via cylindrical arc-length
      Object coordinates (u = r * atan2(Y, X), v = Z) so triangles stay undistorted on curved cores!
    - Mixes 75% satin champagne-silver (#B8B6AE, Metallic 0.85, Roughness 0.30) with 25% razor-sharp
      mirror-chrome (#E6E8EC, Metallic 0.98, Roughness 0.025) equilateral panels + crisp dark seams!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1380, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (980, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1680, 80)

    sep_o = nodes.new("ShaderNodeSeparateXYZ")
    sep_o.location = (-1460, 80)
    links.new(tc.outputs["Object"], sep_o.inputs["Vector"])

    # Cylindrical arc-length u = sqrt(X^2 + Y^2) * atan2(Y, X), v = Z (exact meters on any centered core!)
    x2 = _math_op(nodes, links, "MULTIPLY", sep_o.outputs["X"], sep_o.outputs["X"], loc=(-1260, 260))
    y2 = _math_op(nodes, links, "MULTIPLY", sep_o.outputs["Y"], sep_o.outputs["Y"], loc=(-1260, 140))
    r_cyl = _math_op(nodes, links, "SQRT", _math_op(nodes, links, "ADD", x2, y2, loc=(-1100, 200)), loc=(-960, 200))
    ang = _math_op(nodes, links, "ARCTAN2", sep_o.outputs["Y"], sep_o.outputs["X"], loc=(-1100, 40))
    u_arc = _math_op(nodes, links, "MULTIPLY", r_cyl, ang, loc=(-820, 160))

    tri_rand, seam_mask, d_edge = _add_equilateral_tri_grid(
        nodes, links, u_arc, sep_o.outputs["Z"], edge_m=0.68, seam_width=0.016, ox=-620, oy=0
    )

    # 75% satin champagne-silver (<= 0.75) vs 25% mirror-chrome (> 0.75)
    is_mirror = _math_op(nodes, links, "GREATER_THAN", tri_rand, 0.75, loc=(420, 220))

    # Subtle panel-to-panel tonal shift on the satin champagne-silver panels (ref_li_09)
    satin_col = _mix_rgba(
        nodes, links, tri_rand,
        (0.43, 0.42, 0.39, 1.0),
        (0.54, 0.53, 0.49, 1.0),      # #B8B6AE satin champagne-silver
        loc=(420, 40),
    )
    panel_col = _mix_rgba(nodes, links, is_mirror, satin_col, (0.80, 0.82, 0.85, 1.0), loc=(640, 160))
    col_final = _mix_rgba(nodes, links, seam_mask, (0.045, 0.045, 0.050, 1.0), panel_col, loc=(800, 160))
    links.new(col_final, bsdf.inputs["Base Color"])

    panel_met = _mix_float(nodes, links, is_mirror, 0.85, 0.98, loc=(640, 20))
    links.new(_mix_float(nodes, links, seam_mask, 0.30, panel_met, loc=(800, 20)), bsdf.inputs["Metallic"])

    panel_rough = _mix_float(nodes, links, is_mirror, 0.30, 0.025, loc=(640, -100))
    links.new(_mix_float(nodes, links, seam_mask, 0.65, panel_rough, loc=(800, -100)), bsdf.inputs["Roughness"])

    aniso = get_principled_socket(bsdf, "Anisotropic")
    if aniso:
        links.new(_mix_float(nodes, links, is_mirror, 0.28, 0.0, loc=(800, -200)), aniso)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (800, -320)
    bump.inputs["Strength"].default_value = 0.24
    bump.inputs["Distance"].default_value = 0.010
    links.new(seam_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_obs_floor_tri_material(name="Mat_Lakhta_Int_Obs_Floor_Tri") -> bpy.types.Material:
    """
    Iconic 83-86F Observation Deck equilateral triangle terrazzo floor (ref_li_10/11/12, 0 TEX_IMAGE):
    - Exact 3-axis equilateral triangular tile mosaic (edge=0.88m) in world (X, Y).
    - 78% smooth warm cream terrazzo (#D8D6CE) inlaid w/ 22% pale-grey triangle tiles (#BEBDB6),
      micro terrazzo aggregate speckle, hairline joints, Roughness 0.26, subtle AO grounding.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1380, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (980, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1140, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-920, 80)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    tri_rand, seam_mask, d_edge = _add_equilateral_tri_grid(
        nodes, links, sep_p.outputs["X"], sep_p.outputs["Y"], edge_m=0.88, seam_width=0.011, ox=-680, oy=0
    )

    # Fine architectural terrazzo micro-speckle
    speck = nodes.new("ShaderNodeTexVoronoi")
    speck.feature = "F1"
    speck.location = (220, -400)
    speck.inputs["Scale"].default_value = 155.0
    speck.inputs["Randomness"].default_value = 0.95
    links.new(geom.outputs["Position"], speck.inputs["Vector"])

    is_grey_tile = _math_op(nodes, links, "GREATER_THAN", tri_rand, 0.78, loc=(360, 200))
    tile_base = _mix_rgba(
        nodes, links, is_grey_tile,
        (0.68, 0.67, 0.62, 1.0),      # #D8D6CE warm cream terrazzo
        (0.50, 0.49, 0.46, 1.0),      # #BEBDB6 pale-grey inlaid triangle tile
        loc=(540, 180),
    )
    tile_speck = _mix_rgba(nodes, links, 0.08, tile_base, _mix_rgba(nodes, links, speck.outputs["Distance"], (0.38, 0.37, 0.35, 1.0), (0.78, 0.77, 0.73, 1.0), loc=(420, -380)), loc=(660, 180))
    col_seamed = _mix_rgba(nodes, links, seam_mask, (0.34, 0.33, 0.31, 1.0), tile_speck, loc=(760, 180))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (560, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (840, 220)
    ao_mult.inputs[0].default_value = 0.52
    links.new(col_seamed, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.68, 0.68, 0.70, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(720, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    r_tile = _mix_float(nodes, links, is_grey_tile, 0.25, 0.29, loc=(660, -40))
    links.new(_mix_float(nodes, links, seam_mask, 0.68, r_tile, loc=(800, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.22
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.14

    bump = nodes.new("ShaderNodeBump")
    bump.location = (800, -220)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.006
    links.new(seam_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_post_blue_material(name="Mat_Lakhta_Int_Post_Blue") -> bpy.types.Material:
    """
    Glossy royal Russian Post cobalt-blue for 84F Post Office counter triangles & mailbox (ref_li_12):
    - #1440A8 -> linear (0.008, 0.052, 0.395), Roughness 0.16, Coat 0.80.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-560, -80)

    micro = nodes.new("ShaderNodeTexNoise")
    micro.location = (-320, -80)
    micro.inputs["Scale"].default_value = 65.0
    micro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], micro.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.008, 0.052, 0.395, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.14
    links.new(_mix_float(nodes, links, micro.outputs["Fac"], 0.14, 0.18, loc=(120, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.80
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.035

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_smoked_glass_material(name="Mat_Lakhta_Int_Smoked_Glass") -> bpy.types.Material:
    """
    Architectural smoked-grey tempered balustrade glass for 83-86F atrium railing (ref_li_10):
    - #262C34 -> linear (0.022, 0.028, 0.038), Transmission 0.72, Roughness 0.05, Coat 1.0,
      with Cycles LightPath shadow-ray passthrough so sunlight casts bright floor reflections!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (340, 120)

    bsdf.inputs["Base Color"].default_value = (0.16, 0.19, 0.22, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.048
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.72
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.78
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    # Clean Cycles shadow-ray passthrough
    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (340, -180)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (340, -340)
    transp.inputs["Color"].default_value = (0.56, 0.60, 0.64, 1.0)

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (660, 0)
    links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_lakhta_int_planetarium_cosmos_material(name="Mat_Lakhta_Int_Planetarium_Cosmos") -> bpy.types.Material:
    """
    Deep cosmic indigo Planetarium 16m dome starfield projection (ref_li_15, 0 TEX_IMAGE):
    - Deep midnight indigo (#040A1E) sky dome with sweeping luminous cyan/violet Milky Way
      nebula band + multi-scale razor-sharp pinpoint stars (crisp white, ice-blue, warm gold)
      at Emission 1.9!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1180, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (800, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1240, 0)

    # Normalize Object/Generated direction vector so stars are uniform across any dome radius!
    dir_norm = nodes.new("ShaderNodeVectorMath")
    dir_norm.operation = "NORMALIZE"
    dir_norm.location = (-1020, 60)
    links.new(tc.outputs["Object"], dir_norm.inputs[0])

    # Sweeping Milky Way nebula band (diagonal galactic plane)
    neb_map = nodes.new("ShaderNodeMapping")
    neb_map.location = (-820, 300)
    neb_map.inputs["Rotation"].default_value = (0.28, 0.58, 0.42)
    neb_map.inputs["Scale"].default_value = (1.0, 2.2, 1.0)
    links.new(dir_norm.outputs["Vector"], neb_map.inputs["Vector"])

    neb_n = nodes.new("ShaderNodeTexNoise")
    neb_n.location = (-580, 300)
    neb_n.inputs["Scale"].default_value = 2.6
    neb_n.inputs["Detail"].default_value = 8.0
    neb_n.inputs["Roughness"].default_value = 0.64
    neb_n.inputs["Distortion"].default_value = 1.8
    links.new(neb_map.outputs["Vector"], neb_n.inputs["Vector"])

    sep_gal = nodes.new("ShaderNodeSeparateXYZ")
    sep_gal.location = (-580, 500)
    links.new(neb_map.outputs["Vector"], sep_gal.inputs["Vector"])

    gal_abs = _math_op(nodes, links, "ABSOLUTE", sep_gal.outputs["Y"], loc=(-380, 500))
    gal_band = nodes.new("ShaderNodeValToRGB")
    gal_band.location = (-180, 500)
    gal_band.color_ramp.elements[0].position = 0.0
    gal_band.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    gal_band.color_ramp.elements[1].position = 1.15
    gal_band.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(gal_abs, gal_band.inputs["Fac"])

    neb_mask = _math_op(nodes, links, "MULTIPLY", gal_band.outputs["Color"], neb_n.outputs["Fac"], loc=(60, 380))
    neb_pal = nodes.new("ShaderNodeValToRGB")
    neb_pal.location = (240, 380)
    neb_pal.color_ramp.elements[0].position = 0.10
    neb_pal.color_ramp.elements[0].color = (0.002, 0.006, 0.024, 1.0)    # #040A1E deep cosmic indigo
    neb_pal.color_ramp.elements[1].position = 0.68
    neb_pal.color_ramp.elements[1].color = (0.075, 0.34, 0.72, 1.0)      # Luminous cyan Milky Way core
    e_vio = neb_pal.color_ramp.elements.new(0.38)
    e_vio.color = (0.18, 0.048, 0.46, 1.0)                               # Deep cosmic violet nebula
    links.new(neb_mask, neb_pal.inputs["Fac"])

    # Layer 1: Hero bright constellation stars (Scale=18 on unit sphere -> razor-sharp pinpoints)
    vor_hero = nodes.new("ShaderNodeTexVoronoi")
    vor_hero.feature = "F1"
    vor_hero.location = (-780, -40)
    vor_hero.inputs["Scale"].default_value = 18.0
    vor_hero.inputs["Randomness"].default_value = 0.96
    links.new(dir_norm.outputs["Vector"], vor_hero.inputs["Vector"])

    star_hero_r = nodes.new("ShaderNodeValToRGB")
    star_hero_r.location = (-520, -40)
    star_hero_r.color_ramp.elements[0].position = 0.0
    star_hero_r.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    star_hero_r.color_ramp.elements[1].position = 0.088
    star_hero_r.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_hero.outputs["Distance"], star_hero_r.inputs["Fac"])

    sep_sc = nodes.new("ShaderNodeSeparateColor")
    sep_sc.location = (-520, -240)
    links.new(vor_hero.outputs["Color"], sep_sc.inputs["Color"])

    star_tint = nodes.new("ShaderNodeValToRGB")
    star_tint.location = (-280, -240)
    star_tint.color_ramp.elements[0].position = 0.20
    star_tint.color_ramp.elements[0].color = (0.55, 0.80, 1.0, 1.0)      # Ice-blue O/B star
    star_tint.color_ramp.elements[1].position = 0.82
    star_tint.color_ramp.elements[1].color = (1.0, 0.78, 0.42, 1.0)      # Warm gold G/K star
    e_wh = star_tint.color_ramp.elements.new(0.50)
    e_wh.color = (1.0, 0.99, 0.98, 1.0)                                  # Pure crisp white star
    links.new(sep_sc.outputs["Red"], star_tint.inputs["Fac"])

    # Layer 2: Dense fine background starfield (Scale=52 on unit sphere)
    vor_fine = nodes.new("ShaderNodeTexVoronoi")
    vor_fine.feature = "F1"
    vor_fine.location = (-780, -440)
    vor_fine.inputs["Scale"].default_value = 52.0
    vor_fine.inputs["Randomness"].default_value = 0.98
    links.new(dir_norm.outputs["Vector"], vor_fine.inputs["Vector"])

    star_fine_r = nodes.new("ShaderNodeValToRGB")
    star_fine_r.location = (-520, -440)
    star_fine_r.color_ramp.elements[0].position = 0.0
    star_fine_r.color_ramp.elements[0].color = (0.72, 0.72, 0.72, 1.0)
    star_fine_r.color_ramp.elements[1].position = 0.068
    star_fine_r.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    links.new(vor_fine.outputs["Distance"], star_fine_r.inputs["Fac"])

    star_all = _math_op(nodes, links, "MAXIMUM", star_hero_r.outputs["Color"], star_fine_r.outputs["Color"], use_clamp=True, loc=(60, -140))

    # Boost star brightness relative to deep indigo nebula so pinpoints sparkle cleanly under AgX
    star_boost = _mix_rgba(nodes, links, star_all, neb_pal.outputs["Color"], star_tint.outputs["Color"], loc=(480, 160))

    links.new(neb_pal.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.08

    em_c = get_principled_socket(bsdf, "Emission Color")
    em_s = get_principled_socket(bsdf, "Emission Strength")
    if em_c:
        links.new(star_boost, em_c)
    if em_s:
        em_s.default_value = 1.9

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_int_planetarium_seat_material(name="Mat_Lakhta_Int_Planetarium_Seat") -> bpy.types.Material:
    """
    Deep royal-navy velvet reclining cinema seating inside the Planetarium (ref_li_15):
    - #182644 -> rich deep royal-navy velvet w/ Fresnel pile sheen, Roughness 0.84, Sheen 0.70,
      royal-navy Sheen Tint (zero grey washout!), fine micro-velvet pile bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (840, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (480, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, -100)

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-460, 140)
    lw.inputs["Blend"].default_value = 0.42

    pile = nodes.new("ShaderNodeTexNoise")
    pile.location = (-460, -120)
    pile.inputs["Scale"].default_value = 180.0
    pile.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], pile.inputs["Vector"])

    velvet_c = _mix_rgba(
        nodes, links, lw.outputs["Facing"],
        (0.011, 0.022, 0.062, 1.0),   # Deep royal navy core (#182644)
        (0.036, 0.068, 0.165, 1.0),   # Grazing velvet royal-navy pile highlight
        loc=(-80, 140),
    )
    links.new(velvet_c, bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.84

    sw = get_principled_socket(bsdf, "Sheen Weight")
    if sw:
        sw.default_value = 0.70
    sr = get_principled_socket(bsdf, "Sheen Roughness")
    if sr:
        sr.default_value = 0.42
    st = get_principled_socket(bsdf, "Sheen Tint")
    if st:
        st.default_value = (0.14, 0.26, 0.56, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (180, -140)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.004
    links.new(pile.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================
# SPRINT 36 — BLOCK V: NOVAYA LAKHTA, HERCULES MARINA, ATLANTIC CITY & PRIMORSKY
# 8 New Procedural PBR Shaders (0 TEX_IMAGE, AgX-calibrated)
# ==============================================================================

def create_hercules_striped_granite_material(name="Mat_Hercules_Striped_Granite") -> bpy.types.Material:
    """
    Hercules Yacht Club architectural striped grey granite waterfront quay terrace (ref_v_05, 0 TEX_IMAGE):
    - Sleek staggered longitudinal mid-grey granite accent ribbons (#6E7278) inlaid inside light-grey
      Baltic granite paving slabs (#B0B4B8), fine mineral speckle, crevice AO (1.4m) & damp sheen.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (720, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    # Slightly rotated terrace alignment matching ref_v_05 waterfront geometry
    rot_m = nodes.new("ShaderNodeMapping")
    rot_m.location = (-920, 200)
    rot_m.inputs["Rotation"].default_value = (0.0, 0.0, 0.32)
    links.new(geom.outputs["Position"], rot_m.inputs["Vector"])

    # Staggered long accent granite stripe bands (11m x 0.85m strips)
    stripes = nodes.new("ShaderNodeTexBrick")
    stripes.location = (-660, 240)
    stripes.offset = 0.5
    stripes.inputs["Scale"].default_value = 1.0
    stripes.inputs["Brick Width"].default_value = 11.0
    stripes.inputs["Row Height"].default_value = 0.85
    stripes.inputs["Mortar Size"].default_value = 0.012
    stripes.inputs["Mortar Smooth"].default_value = 0.12
    stripes.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1.0)
    stripes.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1.0)
    stripes.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(rot_m.outputs["Vector"], stripes.inputs["Vector"])

    # ~28% mid-grey accent ribbons (#6E7278) vs ~72% light-grey quay slabs (#B0B4B8)
    is_dark_band = _math_op(nodes, links, "GREATER_THAN", stripes.outputs["Color"], 0.72, loc=(-360, 260))
    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, stripes.outputs["Fac"], loc=(-360, 120))

    # Fine crystalline granite grain + macro Baltic dampness
    vor_g = nodes.new("ShaderNodeTexVoronoi")
    vor_g.feature = "F1"
    vor_g.location = (-660, -80)
    vor_g.inputs["Scale"].default_value = 125.0
    vor_g.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor_g.inputs["Vector"])

    fine_n = nodes.new("ShaderNodeTexNoise")
    fine_n.location = (-660, -280)
    fine_n.inputs["Scale"].default_value = 38.0
    fine_n.inputs["Detail"].default_value = 10.0
    fine_n.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], fine_n.inputs["Vector"])

    damp_n = nodes.new("ShaderNodeTexNoise")
    damp_n.location = (-660, -480)
    damp_n.inputs["Scale"].default_value = 0.075
    damp_n.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], damp_n.inputs["Vector"])

    band_col = _mix_rgba(
        nodes, links, is_dark_band,
        (0.43, 0.45, 0.48, 1.0),     # Light-grey granite (#B0B4B8)
        (0.155, 0.168, 0.185, 1.0),  # Mid-grey accent stripe (#6E7278)
        loc=(-80, 200),
    )
    speck_col = _mix_rgba(
        nodes, links, 0.18,
        band_col,
        _mix_rgba(nodes, links, vor_g.outputs["Distance"], (0.12, 0.13, 0.14, 1.0), (0.58, 0.60, 0.63, 1.0), loc=(-320, -100)),
        loc=(140, 180),
    )
    seamed_col = _mix_rgba(nodes, links, slab_mask, (0.11, 0.115, 0.125, 1.0), speck_col, loc=(320, 180))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (260, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (520, 200)
    ao_mult.inputs[0].default_value = 0.72
    links.new(seamed_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.64, 0.65, 0.67, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(420, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    r_stone = _mix_float(nodes, links, _mix_float(nodes, links, 0.55, fine_n.outputs["Fac"], damp_n.outputs["Fac"], loc=(-120, -360)), 0.42, 0.72, loc=(220, -40))
    links.new(_mix_float(nodes, links, slab_mask, 0.86, r_stone, loc=(460, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (460, -220)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.014
    links.new(_mix_float(nodes, links, 0.30, slab_mask, fine_n.outputs["Fac"], loc=(180, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_hercules_lighthouse_timber_material(name="Mat_Hercules_Lighthouse_Timber") -> bpy.types.Material:
    """
    Weathered dark marine timber & slate cladding for Hercules Harbor Lighthouse (ref_v_04, 0 TEX_IMAGE):
    - #383430 -> linear (0.036..0.068, 0.032..0.058, 0.028..0.048), Roughness 0.72, plank joints & wood grain bump.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (620, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-820, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-820, -80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)
    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-640, -80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])
    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-460, -80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-280, 120)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    planks = nodes.new("ShaderNodeTexBrick")
    planks.location = (-80, 180)
    planks.offset = 0.5
    planks.inputs["Scale"].default_value = 1.0
    planks.inputs["Brick Width"].default_value = 1.60
    planks.inputs["Row Height"].default_value = 0.22
    planks.inputs["Mortar Size"].default_value = 0.010
    planks.inputs["Mortar Smooth"].default_value = 0.15
    planks.inputs["Color1"].default_value = (0.032, 0.028, 0.024, 1.0)
    planks.inputs["Color2"].default_value = (0.068, 0.058, 0.048, 1.0)
    planks.inputs["Mortar"].default_value = (0.012, 0.010, 0.009, 1.0)
    links.new(comb_uv.outputs["Vector"], planks.inputs["Vector"])

    grain_m = nodes.new("ShaderNodeMapping")
    grain_m.location = (-560, -280)
    grain_m.inputs["Scale"].default_value = (2.5, 2.5, 24.0)
    links.new(geom.outputs["Position"], grain_m.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-320, -280)
    grain.inputs["Scale"].default_value = 6.5
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.76
    links.new(grain_m.outputs["Vector"], grain.inputs["Vector"])

    wood_c = _mix_rgba(
        nodes, links, 0.28,
        planks.outputs["Color"],
        _mix_rgba(nodes, links, grain.outputs["Fac"], (0.024, 0.022, 0.020, 1.0), (0.088, 0.078, 0.068, 1.0), loc=(-60, -240)),
        loc=(180, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (180, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (420, 180)
    ao_mult.inputs[0].default_value = 0.78
    links.new(wood_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.48, 0.46, 0.44, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(320, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.66, 0.80, loc=(340, -20)), bsdf.inputs["Roughness"])

    plank_h = _mix_float(nodes, links, 0.42, _math_op(nodes, links, "SUBTRACT", 1.0, planks.outputs["Fac"], loc=(120, -60)), grain.outputs["Fac"], loc=(240, -200))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (400, -200)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.018
    links.new(plank_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_hercules_crane_yellow_material(name="Mat_Hercules_Crane_Yellow") -> bpy.types.Material:
    """
    Marine 50t boat travelift gantry crane enamel (Hercules Harbor, 0 TEX_IMAGE):
    - #E6B418 -> linear (0.78, 0.45, 0.012), Metallic 0.35, Roughness 0.32, Coat 0.45 + subtle marine wear AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    wear = nodes.new("ShaderNodeTexNoise")
    wear.location = (-460, -80)
    wear.inputs["Scale"].default_value = 8.5
    wear.inputs["Detail"].default_value = 7.0
    wear.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], wear.inputs["Vector"])

    paint_c = _mix_rgba(nodes, links, wear.outputs["Fac"], (0.68, 0.38, 0.010, 1.0), (0.84, 0.50, 0.016, 1.0), loc=(-140, 100))
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 280)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.72
    links.new(paint_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.52, 0.46, 0.38, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(60, 280)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.35
    links.new(_mix_float(nodes, links, wear.outputs["Fac"], 0.28, 0.36, loc=(220, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.45
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.10

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -180)
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.006
    links.new(wear.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_atlantic_podium_cream_material(name="Mat_Atlantic_Podium_Cream") -> bpy.types.Material:
    """
    Warm cream-beige architectural composite cladding for Atlantic City Mall Podium (ref_v_09, 0 TEX_IMAGE):
    - #CFCBC2 -> linear (0.62..0.68, 0.59..0.65, 0.53..0.59), Roughness 0.42, crisp horizontal/vertical
      wall-tangent Alucobond cassette joints (1.8m x 1.1m) & crevice AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-860, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-860, -80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)
    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-680, -80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])
    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-500, -80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-320, 120)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    cassettes = nodes.new("ShaderNodeTexBrick")
    cassettes.location = (-100, 180)
    cassettes.offset = 0.0
    cassettes.inputs["Scale"].default_value = 1.0
    cassettes.inputs["Brick Width"].default_value = 1.80
    cassettes.inputs["Row Height"].default_value = 1.10
    cassettes.inputs["Mortar Size"].default_value = 0.018
    cassettes.inputs["Mortar Smooth"].default_value = 0.08
    cassettes.inputs["Color1"].default_value = (0.61, 0.58, 0.52, 1.0)
    cassettes.inputs["Color2"].default_value = (0.68, 0.65, 0.59, 1.0)   # #CFCBC2 warm composite cream
    cassettes.inputs["Mortar"].default_value = (0.14, 0.135, 0.125, 1.0)
    links.new(comb_uv.outputs["Vector"], cassettes.inputs["Vector"])

    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, cassettes.outputs["Fac"], loc=(120, 80))

    micro = nodes.new("ShaderNodeTexNoise")
    micro.location = (-320, -240)
    micro.inputs["Scale"].default_value = 14.0
    micro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], micro.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (200, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (440, 180)
    ao_mult.inputs[0].default_value = 0.62
    links.new(cassettes.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.66, 0.65, 0.63, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(340, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, panel_mask, 0.05, 0.16, loc=(360, 20)), bsdf.inputs["Metallic"])
    r_pan = _mix_float(nodes, links, micro.outputs["Fac"], 0.38, 0.46, loc=(140, -160))
    links.new(_mix_float(nodes, links, panel_mask, 0.78, r_pan, loc=(380, -60)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (400, -220)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.012
    links.new(panel_mask, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_atlantic_crown_glow_material(name="Mat_Atlantic_Crown_Glow") -> bpy.types.Material:
    """
    Atlantic City 105m tower slanted vertical crown fins (ref_v_08/10, 0 TEX_IMAGE):
    - Day (f=1..1260): matte brushed silver-white aluminum (#DCE0E4, Emission Strength 0.0).
    - Night (f=1265 -> 1310..1440): crisp 4500K architectural white fin glow (Emission Strength 4.5)!
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)

    bsdf.inputs["Base Color"].default_value = (0.71, 0.74, 0.78, 1.0)   # #DCE0E4 silver-white fin
    bsdf.inputs["Metallic"].default_value = 0.62
    bsdf.inputs["Roughness"].default_value = 0.32

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.94, 0.97, 1.0, 1.0)  # Crisp 4500K architectural white

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1260, 0.0), (1290, 2.2), (1310, 4.5), (1440, 4.5)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_courtyard_epdm_material(name: str, col_dark: tuple, col_mid: tuple, col_light: tuple) -> bpy.types.Material:
    """Shared rubberized EPDM playground & mini-sport court surface w/ fine rubber-granule micro-bump & AO."""
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (940, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, 0)

    crumb_v = nodes.new("ShaderNodeTexVoronoi")
    crumb_v.feature = "F1"
    crumb_v.location = (-680, 140)
    crumb_v.inputs["Scale"].default_value = 165.0
    crumb_v.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], crumb_v.inputs["Vector"])

    sep_c = nodes.new("ShaderNodeSeparateColor")
    sep_c.location = (-460, 140)
    links.new(crumb_v.outputs["Color"], sep_c.inputs["Color"])

    wear_n = nodes.new("ShaderNodeTexNoise")
    wear_n.location = (-680, -140)
    wear_n.inputs["Scale"].default_value = 0.35
    wear_n.inputs["Detail"].default_value = 6.0
    wear_n.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], wear_n.inputs["Vector"])

    fine_n = nodes.new("ShaderNodeTexNoise")
    fine_n.location = (-680, -340)
    fine_n.inputs["Scale"].default_value = 52.0
    fine_n.inputs["Detail"].default_value = 10.0
    fine_n.inputs["Roughness"].default_value = 0.85
    links.new(geom.outputs["Position"], fine_n.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-220, 160)
    ramp.color_ramp.elements[0].position = 0.16
    ramp.color_ramp.elements[0].color = col_dark
    ramp.color_ramp.elements[1].position = 0.84
    ramp.color_ramp.elements[1].color = col_light
    e_m = ramp.color_ramp.elements.new(0.50)
    e_m.color = col_mid
    links.new(_mix_float(nodes, links, 0.35, sep_c.outputs["Red"], wear_n.outputs["Fac"], loc=(-320, 80)), ramp.inputs["Fac"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (80, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (340, 160)
    ao_mult.inputs[0].default_value = 0.72
    links.new(ramp.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.62, 0.62, 0.62, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(240, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, wear_n.outputs["Fac"], 0.76, 0.84, loc=(280, -20)), bsdf.inputs["Roughness"])
    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.28

    bump_h = _mix_float(nodes, links, 0.50, fine_n.outputs["Fac"], crumb_v.outputs["Distance"], loc=(40, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (300, -200)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.008
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_courtyard_epdm_red_material(name="Mat_Courtyard_EPDM_Red") -> bpy.types.Material:
    """Rubberized terracotta-red EPDM playground safety surface (#A84434, Roughness 0.80)."""
    return _build_courtyard_epdm_material(
        name=name,
        col_dark=(0.26, 0.036, 0.022, 1.0),
        col_mid=(0.385, 0.058, 0.034, 1.0),
        col_light=(0.50, 0.092, 0.052, 1.0),
    )


def create_courtyard_epdm_green_material(name="Mat_Courtyard_EPDM_Green") -> bpy.types.Material:
    """Rubberized forest-green EPDM mini-football & basketball sports court surface (#2E6B42, Roughness 0.80)."""
    return _build_courtyard_epdm_material(
        name=name,
        col_dark=(0.018, 0.095, 0.036, 1.0),
        col_mid=(0.028, 0.145, 0.054, 1.0),
        col_light=(0.048, 0.210, 0.082, 1.0),
    )


def create_station_granite_red_material(name="Mat_Station_Granite_Red") -> bpy.types.Material:
    """
    Polished/flamed dark red-brown Baltic granite plinth for Novaya Lakhta underpass pavilion (ref_v_02, 0 TEX_IMAGE):
    - #7A5248 -> linear (0.195..0.265, 0.085..0.120, 0.065..0.092), wall-tangent 1.2m x 0.6m ashlar
      granite slab seams, crystalline Rapakivi feldspar/mica speckle, Roughness 0.36, Coat 0.35 & AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1080, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (700, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1160, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-940, 220)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-940, -60)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)
    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-760, -60)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])
    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-580, -60)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-400, 160)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    slabs = nodes.new("ShaderNodeTexBrick")
    slabs.location = (-180, 220)
    slabs.offset = 0.0
    slabs.inputs["Scale"].default_value = 1.0
    slabs.inputs["Brick Width"].default_value = 1.20
    slabs.inputs["Row Height"].default_value = 0.60
    slabs.inputs["Mortar Size"].default_value = 0.010
    slabs.inputs["Mortar Smooth"].default_value = 0.10
    slabs.inputs["Color1"].default_value = (0.88, 0.86, 0.85, 1.0)
    slabs.inputs["Color2"].default_value = (1.0, 0.99, 0.98, 1.0)
    slabs.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(comb_uv.outputs["Vector"], slabs.inputs["Vector"])

    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, slabs.outputs["Fac"], loc=(40, 260))

    # Crystalline red-brown Baltic Rapakivi mineral grain
    vor_f = nodes.new("ShaderNodeTexVoronoi")
    vor_f.feature = "F1"
    vor_f.location = (-680, -240)
    vor_f.inputs["Scale"].default_value = 95.0
    vor_f.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], vor_f.inputs["Vector"])

    sep_f = nodes.new("ShaderNodeSeparateColor")
    sep_f.location = (-460, -240)
    links.new(vor_f.outputs["Color"], sep_f.inputs["Color"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-680, -440)
    grain.inputs["Scale"].default_value = 28.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    c_base = _mix_rgba(nodes, links, grain.outputs["Fac"], (0.165, 0.072, 0.055, 1.0), (0.255, 0.118, 0.088, 1.0), loc=(-200, -340))
    c_pink = _mix_rgba(nodes, links, _math_op(nodes, links, "GREATER_THAN", sep_f.outputs["Red"], 0.68, loc=(-200, -180)), c_base, (0.34, 0.165, 0.125, 1.0), loc=(40, -180))
    c_mica = _mix_rgba(nodes, links, _math_op(nodes, links, "LESS_THAN", sep_f.outputs["Green"], 0.22, loc=(-200, -60)), c_pink, (0.045, 0.032, 0.028, 1.0), loc=(220, -60))

    stone_mod = nodes.new("ShaderNodeMix")
    stone_mod.data_type = "RGBA"
    stone_mod.blend_type = "MULTIPLY"
    stone_mod.location = (320, 140)
    stone_mod.inputs[0].default_value = 0.45
    links.new(c_mica, stone_mod.inputs[6])
    links.new(slabs.outputs["Color"], stone_mod.inputs[7])

    seamed_c = _mix_rgba(nodes, links, slab_mask, (0.07, 0.042, 0.036, 1.0), stone_mod.outputs[2], loc=(440, 160))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (340, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (560, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(seamed_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.64, 0.62, 0.62, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(460, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.03
    r_gran = _mix_float(nodes, links, grain.outputs["Fac"], 0.32, 0.42, loc=(320, -140))
    links.new(_mix_float(nodes, links, slab_mask, 0.80, r_gran, loc=(520, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, slab_mask, 0.0, 0.35, loc=(520, -140)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.09

    bump = nodes.new("ShaderNodeBump")
    bump.location = (520, -260)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.012
    links.new(_mix_float(nodes, links, 0.35, slab_mask, grain.outputs["Fac"], loc=(280, -280)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ==============================================================================
# SPRINT 37 — BLOCK G: MFB ATRIUM, PROMENADE, METRO PAVILIONS & LAKHTA PLAZA
# 9 New Procedural PBR Shaders (0 TEX_IMAGE, AgX Medium High Contrast calibrated)
# ==============================================================================

def create_atrium_corian_white_material(name="Mat_Atrium_Corian_White") -> bpy.types.Material:
    """
    Satin matte-white architectural Corian for MFB Atrium wave seating islands & faceted planters
    (ref_g_03/04, 0 TEX_IMAGE): #ECEEEB calibrated neutral off-white (never blinding white under AgX),
    Roughness 0.22, fine mineral micro-speckle, soft AO crevice shading, Coat Weight 0.15.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (860, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-740, -100)

    speck = nodes.new("ShaderNodeTexNoise")
    speck.location = (-480, -100)
    speck.inputs["Scale"].default_value = 48.0
    speck.inputs["Detail"].default_value = 6.0
    speck.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], speck.inputs["Vector"])

    base_c = _mix_rgba(
        nodes, links, speck.outputs["Fac"],
        (0.71, 0.73, 0.70, 1.0),
        (0.79, 0.81, 0.78, 1.0),    # Balanced neutral #ECEEEB under AgX
        loc=(-180, 60),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-160, 260)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (220, 140)
    ao_mult.inputs[0].default_value = 0.55
    links.new(base_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.74, 0.75, 0.74, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(40, 260)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, speck.outputs["Fac"], 0.20, 0.24, loc=(220, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.15
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.12

    bump = nodes.new("ShaderNodeBump")
    bump.location = (240, -180)
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.004
    links.new(speck.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_atrium_ivy_mound_material(name="Mat_Atrium_Ivy_Mound") -> bpy.types.Material:
    """
    Lush layered multi-tone emerald/deep-forest botanical ivy mounds in MFB Atrium (ref_g_04, 0 TEX_IMAGE):
    - #286126-#4D8C3B multi-octave Voronoi leaf-cluster color variation + crisp bump,
      Subsurface Weight 0.12, Roughness 0.42, interior AO shadows & waxy leaf sheen.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1000, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    macro = nodes.new("ShaderNodeTexNoise")
    macro.location = (-760, 220)
    macro.inputs["Scale"].default_value = 2.4
    macro.inputs["Detail"].default_value = 6.0
    macro.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], macro.inputs["Vector"])

    vor_leaf = nodes.new("ShaderNodeTexVoronoi")
    vor_leaf.feature = "F1"
    vor_leaf.location = (-760, -20)
    vor_leaf.inputs["Scale"].default_value = 22.0
    vor_leaf.inputs["Randomness"].default_value = 0.95
    links.new(geom.outputs["Position"], vor_leaf.inputs["Vector"])

    leaf_crown = _math_op(nodes, links, "SUBTRACT", 1.0, vor_leaf.outputs["Distance"], use_clamp=True, loc=(-520, -20))

    fine = nodes.new("ShaderNodeTexNoise")
    fine.location = (-760, -260)
    fine.inputs["Scale"].default_value = 34.0
    fine.inputs["Detail"].default_value = 10.0
    fine.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], fine.inputs["Vector"])

    blend_f = _mix_float(nodes, links, 0.48, macro.outputs["Fac"], leaf_crown, loc=(-280, 120))
    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (-60, 160)
    pal.color_ramp.elements[0].position = 0.16
    pal.color_ramp.elements[0].color = (0.014, 0.072, 0.014, 1.0)    # Deep forest ivy crevice
    pal.color_ramp.elements[1].position = 0.86
    pal.color_ramp.elements[1].color = (0.075, 0.265, 0.044, 1.0)    # Sunlit #4D8C3B emerald leaf tips
    e_m = pal.color_ramp.elements.new(0.48)
    e_m.color = (0.024, 0.125, 0.022, 1.0)                           # Rich #286126 English ivy mid-green
    links.new(blend_f, pal.inputs["Fac"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (120, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.65
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (380, 180)
    ao_mult.inputs[0].default_value = 0.82
    links.new(pal.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.30, 0.34, 0.28, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(260, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, fine.outputs["Fac"], 0.38, 0.48, loc=(340, -20)), bsdf.inputs["Roughness"])

    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.12
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.14
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.26

    bump_h = _mix_float(nodes, links, 0.45, leaf_crown, fine.outputs["Fac"], loc=(60, -200))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (360, -200)
    bump.inputs["Strength"].default_value = 0.48
    bump.inputs["Distance"].default_value = 0.028
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_atrium_pebble_gravel_material(name="Mat_Atrium_Pebble_Gravel") -> bpy.types.Material:
    """
    Fine architectural Nordic river-pebble aggregate for recessed MFB Atrium pockets (ref_g_03, 0 TEX_IMAGE):
    - #BEB6A6-#9B9283 high-frequency Voronoi pebble color variation + rounded dome bump (0.52), Roughness 0.68.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (620, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 0)

    peb_v = nodes.new("ShaderNodeTexVoronoi")
    peb_v.feature = "F1"
    peb_v.location = (-700, 120)
    peb_v.inputs["Scale"].default_value = 95.0
    peb_v.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], peb_v.inputs["Vector"])

    sep_c = nodes.new("ShaderNodeSeparateColor")
    sep_c.location = (-480, 160)
    links.new(peb_v.outputs["Color"], sep_c.inputs["Color"])

    peb_dome = _math_op(nodes, links, "SUBTRACT", 1.0, peb_v.outputs["Distance"], use_clamp=True, loc=(-480, -60))

    fine = nodes.new("ShaderNodeTexNoise")
    fine.location = (-700, -240)
    fine.inputs["Scale"].default_value = 28.0
    fine.inputs["Detail"].default_value = 8.0
    links.new(geom.outputs["Position"], fine.inputs["Vector"])

    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (-220, 180)
    pal.color_ramp.elements[0].position = 0.10
    pal.color_ramp.elements[0].color = (0.16, 0.15, 0.14, 1.0)      # Dark Nordic river basalt pebble
    pal.color_ramp.elements[1].position = 0.90
    pal.color_ramp.elements[1].color = (0.58, 0.54, 0.47, 1.0)      # Pale #BEB6A6 quartz pebble
    e_m1 = pal.color_ramp.elements.new(0.38)
    e_m1.color = (0.31, 0.28, 0.23, 1.0)                            # Warm #9B9283 river taupe
    e_m2 = pal.color_ramp.elements.new(0.68)
    e_m2.color = (0.48, 0.44, 0.37, 1.0)                            # Warm Nordic sand-grey pebble
    links.new(sep_c.outputs["Red"], pal.inputs["Fac"])

    # Darken pebble interstitial gaps so every pebble pops crisply
    gap_mask = nodes.new("ShaderNodeValToRGB")
    gap_mask.location = (-220, -40)
    gap_mask.color_ramp.elements[0].position = 0.18
    gap_mask.color_ramp.elements[0].color = (0.42, 0.40, 0.38, 1.0)
    gap_mask.color_ramp.elements[1].position = 0.48
    gap_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(peb_dome, gap_mask.inputs["Fac"])

    peb_col = nodes.new("ShaderNodeMix")
    peb_col.data_type = "RGBA"
    peb_col.blend_type = "MULTIPLY"
    peb_col.location = (120, 160)
    peb_col.inputs[0].default_value = 0.85
    links.new(pal.outputs["Color"], peb_col.inputs[6])
    links.new(gap_mask.outputs["Color"], peb_col.inputs[7])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (140, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.45
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (380, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(peb_col.outputs[2], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.58, 0.56, 0.54, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(280, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, fine.outputs["Fac"], 0.64, 0.74, loc=(320, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (360, -200)
    bump.inputs["Strength"].default_value = 0.52
    bump.inputs["Distance"].default_value = 0.018
    links.new(peb_dome, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_atrium_smoked_glass_material(name="Mat_Atrium_Smoked_Glass") -> bpy.types.Material:
    """
    Architectural dark-smoked laminated balustrade glass for MFB Atrium bridges (ref_g_03/04, 0 TEX_IMAGE):
    - #1B2328 with subtle LayerWeight Facing edge darkening, Transmission 0.72, IOR 1.52, Roughness 0.04,
      Coat 1.0, Thin Wall True & Cycles shadow-ray passthrough.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 120)

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-160, 180)
    lw.inputs["Blend"].default_value = 0.32

    glass_col = _mix_rgba(
        nodes, links, lw.outputs["Facing"],
        (0.115, 0.145, 0.168, 1.0),   # Smoked architectural laminated glass core
        (0.014, 0.022, 0.028, 1.0),   # Deep #1B2328 grazing edge darkening
        loc=(100, 180),
    )
    links.new(glass_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.72
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (380, -180)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (380, -340)
    transp.inputs["Color"].default_value = (0.54, 0.58, 0.62, 1.0)

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (700, 0)
    links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_lakhta_plaza_ribbon_white_material(name="Mat_Lakhta_Plaza_Ribbon_White") -> bpy.types.Material:
    """
    Satin pearl-white curved aluminum-composite spandrel panel for Lakhta Plaza cruise-ship building
    & flared mushroom pilotis (ref_g_09, 0 TEX_IMAGE): #E0E4E8 balanced under AgX (never blown out),
    Metallic 0.22, Roughness 0.24, crisp vertical panel-seam micro-grooves & AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-820, 80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)
    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-640, 80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])
    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-460, 80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    # Crisp vertical 1.8m Alucobond panel micro-grooves along curved ribbons
    u_mod = _math_op(nodes, links, "FLOORED_MODULO", vm_dot.outputs["Value"], 1.8, loc=(-240, 120))
    seam_f = _math_op(nodes, links, "GREATER_THAN", u_mod, 0.018, loc=(-40, 120))

    micro = nodes.new("ShaderNodeTexNoise")
    micro.location = (-460, -180)
    micro.inputs["Scale"].default_value = 18.0
    micro.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], micro.inputs["Vector"])

    panel_c = _mix_rgba(
        nodes, links, micro.outputs["Fac"],
        (0.65, 0.68, 0.71, 1.0),
        (0.72, 0.75, 0.78, 1.0),    # Balanced #E0E4E8 pearl-white under AgX
        loc=(-40, -60),
    )
    seamed_c = _mix_rgba(nodes, links, seam_f, (0.24, 0.26, 0.29, 1.0), panel_c, loc=(200, 120))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (180, 340)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (440, 160)
    ao_mult.inputs[0].default_value = 0.62
    links.new(seamed_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.68, 0.70, 0.72, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(320, 340)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    links.new(_mix_float(nodes, links, seam_f, 0.08, 0.22, loc=(360, 0)), bsdf.inputs["Metallic"])
    r_pan = _mix_float(nodes, links, micro.outputs["Fac"], 0.22, 0.26, loc=(160, -140))
    links.new(_mix_float(nodes, links, seam_f, 0.62, r_pan, loc=(380, -80)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.22
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.12

    bump = nodes.new("ShaderNodeBump")
    bump.location = (400, -240)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.008
    links.new(seam_f, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_lakhta_plaza_charcoal_porcelain_material(name="Mat_Lakhta_Plaza_Charcoal_Porcelain") -> bpy.types.Material:
    """
    Deep architectural graphite-charcoal ventilated porcelain for the 5 stepped Lakhta Plaza blocks
    (ref_g_09, 0 TEX_IMAGE): #2B3239, Roughness 0.36, wall-tangent 1.2m x 0.6m panel joint grid & AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-860, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-860, -80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)
    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-680, -80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])
    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-500, -80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-320, 120)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    tiles = nodes.new("ShaderNodeTexBrick")
    tiles.location = (-100, 180)
    tiles.offset = 0.0
    tiles.inputs["Scale"].default_value = 1.0
    tiles.inputs["Brick Width"].default_value = 1.20
    tiles.inputs["Row Height"].default_value = 0.60
    tiles.inputs["Mortar Size"].default_value = 0.012
    tiles.inputs["Mortar Smooth"].default_value = 0.10
    tiles.inputs["Color1"].default_value = (0.022, 0.029, 0.038, 1.0)   # Deep #2B3239 charcoal porcelain
    tiles.inputs["Color2"].default_value = (0.036, 0.045, 0.056, 1.0)
    tiles.inputs["Mortar"].default_value = (0.008, 0.010, 0.013, 1.0)
    links.new(comb_uv.outputs["Vector"], tiles.inputs["Vector"])

    tile_mask = _math_op(nodes, links, "SUBTRACT", 1.0, tiles.outputs["Fac"], loc=(120, 80))

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-320, -240)
    grain.inputs["Scale"].default_value = 24.0
    grain.inputs["Detail"].default_value = 8.0
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (200, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (440, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(tiles.outputs["Color"], ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.52, 0.54, 0.58, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(340, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.06
    r_tile = _mix_float(nodes, links, grain.outputs["Fac"], 0.33, 0.40, loc=(140, -140))
    links.new(_mix_float(nodes, links, tile_mask, 0.76, r_tile, loc=(380, -40)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (400, -220)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.010
    links.new(_mix_float(nodes, links, 0.25, tile_mask, grain.outputs["Fac"], loc=(160, -240)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_zenit_concrete_pier_material(name="Mat_Metro_Zenit_Concrete_Pier") -> bpy.types.Material:
    """
    Matte dark-grey architectural fair-faced concrete for Metro 'Zenit' pavilion end piers (ref_g_05, 0 TEX_IMAGE):
    - #4A4F54, Roughness 0.62, subtle formwork panel joints & tie-rod/casting grain + AO weathering.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1080, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-860, 180)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    vm_cross = nodes.new("ShaderNodeVectorMath")
    vm_cross.operation = "CROSS_PRODUCT"
    vm_cross.location = (-860, -80)
    links.new(geom.outputs["Normal"], vm_cross.inputs[0])
    vm_cross.inputs[1].default_value = (0.0, 0.0, 1.0)
    vm_norm = nodes.new("ShaderNodeVectorMath")
    vm_norm.operation = "NORMALIZE"
    vm_norm.location = (-680, -80)
    links.new(vm_cross.outputs["Vector"], vm_norm.inputs[0])
    vm_dot = nodes.new("ShaderNodeVectorMath")
    vm_dot.operation = "DOT_PRODUCT"
    vm_dot.location = (-500, -80)
    links.new(geom.outputs["Position"], vm_dot.inputs[0])
    links.new(vm_norm.outputs["Vector"], vm_dot.inputs[1])

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-320, 120)
    links.new(vm_dot.outputs["Value"], comb_uv.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_uv.inputs["Y"])

    formwork = nodes.new("ShaderNodeTexBrick")
    formwork.location = (-100, 180)
    formwork.offset = 0.0
    formwork.inputs["Scale"].default_value = 1.0
    formwork.inputs["Brick Width"].default_value = 2.40
    formwork.inputs["Row Height"].default_value = 1.20
    formwork.inputs["Mortar Size"].default_value = 0.008
    formwork.inputs["Mortar Smooth"].default_value = 0.15
    formwork.inputs["Color1"].default_value = (0.068, 0.076, 0.085, 1.0)   # Matte #4A4F54 fair-faced concrete
    formwork.inputs["Color2"].default_value = (0.095, 0.104, 0.114, 1.0)
    formwork.inputs["Mortar"].default_value = (0.036, 0.040, 0.044, 1.0)
    links.new(comb_uv.outputs["Vector"], formwork.inputs["Vector"])

    mottle = nodes.new("ShaderNodeTexNoise")
    mottle.location = (-560, -260)
    mottle.inputs["Scale"].default_value = 1.8
    mottle.inputs["Detail"].default_value = 6.0
    mottle.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], mottle.inputs["Vector"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-320, -260)
    grain.inputs["Scale"].default_value = 38.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    conc_c = _mix_rgba(
        nodes, links, 0.25,
        formwork.outputs["Color"],
        _mix_rgba(nodes, links, mottle.outputs["Fac"], (0.056, 0.062, 0.068, 1.0), (0.115, 0.124, 0.134, 1.0), loc=(-80, -220)),
        loc=(180, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (200, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (440, 180)
    ao_mult.inputs[0].default_value = 0.78
    links.new(conc_c, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.58, 0.60, 0.62, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(340, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, mottle.outputs["Fac"], 0.56, 0.68, loc=(360, -20)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.35, _math_op(nodes, links, "SUBTRACT", 1.0, formwork.outputs["Fac"], loc=(120, -40)), grain.outputs["Fac"], loc=(180, -220))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (400, -220)
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.015
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_metro_green_glass_material(name="Mat_Metro_Green_Glass") -> bpy.types.Material:
    """
    St. Petersburg Metro signature cool sea-green structural curtain glass for Zenit & Begovaya pavilions
    (ref_g_05/06, 0 TEX_IMAGE): #2A656C, Metallic 0.12, Roughness 0.05, Transmission 0.52, Coat 0.80,
    keyframed subtle warm evening interior glow hint at f=1380 + shadow-ray passthrough.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 140)

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.location = (-160, 200)
    lw.inputs["Blend"].default_value = 0.28

    col_g = _mix_rgba(
        nodes, links, lw.outputs["Fresnel"],
        (0.025, 0.130, 0.148, 1.0),   # Signature #2A656C St. Petersburg Metro sea-green
        (0.068, 0.245, 0.268, 1.0),   # Grazing sky-teal reflection tint
        loc=(100, 200),
    )
    links.new(col_g, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.52

    tr = get_principled_socket(bsdf, "Transmission Weight")
    if tr:
        tr.default_value = 0.52
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.80
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02
    tw = get_principled_socket(bsdf, "Thin Wall")
    if tw:
        tw.default_value = True

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (1.0, 0.84, 0.58, 1.0)
    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.0), (1260, 0.0), (1290, 0.22), (1310, 0.45), (1440, 0.45)],
    )

    lp = nodes.new("ShaderNodeLightPath")
    lp.location = (380, -180)
    transp = nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (380, -340)
    transp.inputs["Color"].default_value = (0.48, 0.66, 0.68, 1.0)

    mix_sh = nodes.new("ShaderNodeMixShader")
    mix_sh.location = (700, 0)
    links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    links.new(bsdf.outputs["BSDF"], mix_sh.inputs[1])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_nordic_birch_bark_material(name="Mat_Nordic_Birch_Bark") -> bpy.types.Material:
    """
    Authentic St. Petersburg Silver Birch (Betula pendula) papery white bark w/ dark charcoal
    horizontal lenticels (ref_g_02, 0 TEX_IMAGE): #D2CFC8 papery white + #242220 horizontal streaks.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (620, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    # Horizontally stretched lenticel bands (high Z frequency, low X/Y frequency)
    lent_map = nodes.new("ShaderNodeMapping")
    lent_map.location = (-800, 180)
    lent_map.inputs["Scale"].default_value = (1.6, 1.6, 26.0)
    links.new(geom.outputs["Position"], lent_map.inputs["Vector"])

    lent_n = nodes.new("ShaderNodeTexNoise")
    lent_n.location = (-560, 180)
    lent_n.inputs["Scale"].default_value = 2.4
    lent_n.inputs["Detail"].default_value = 9.0
    lent_n.inputs["Roughness"].default_value = 0.76
    links.new(lent_map.outputs["Vector"], lent_n.inputs["Vector"])

    # Secondary larger dark birch knot/fissure patches
    knot_map = nodes.new("ShaderNodeMapping")
    knot_map.location = (-800, -80)
    knot_map.inputs["Scale"].default_value = (1.2, 1.2, 5.5)
    links.new(geom.outputs["Position"], knot_map.inputs["Vector"])

    knot_n = nodes.new("ShaderNodeTexNoise")
    knot_n.location = (-560, -80)
    knot_n.inputs["Scale"].default_value = 2.8
    knot_n.inputs["Detail"].default_value = 7.0
    knot_n.inputs["Roughness"].default_value = 0.72
    links.new(knot_map.outputs["Vector"], knot_n.inputs["Vector"])

    # Crisp dark charcoal horizontal lenticels (#242220) — readable from close-up & 25m distance
    lent_mask = nodes.new("ShaderNodeValToRGB")
    lent_mask.location = (-300, 200)
    lent_mask.color_ramp.elements[0].position = 0.53
    lent_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    lent_mask.color_ramp.elements[1].position = 0.59
    lent_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(lent_n.outputs["Fac"], lent_mask.inputs["Fac"])

    knot_mask = nodes.new("ShaderNodeValToRGB")
    knot_mask.location = (-300, -60)
    knot_mask.color_ramp.elements[0].position = 0.59
    knot_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    knot_mask.color_ramp.elements[1].position = 0.65
    knot_mask.color_ramp.elements[1].color = (0.96, 0.96, 0.96, 1.0)
    links.new(knot_n.outputs["Fac"], knot_mask.inputs["Fac"])

    dark_mark = _math_op(nodes, links, "MAXIMUM", lent_mask.outputs["Color"], knot_mask.outputs["Color"], use_clamp=True, loc=(-40, 140))

    # Subtle papery warm-cream variation on the white birch bark (#D2CFC8)
    paper_n = nodes.new("ShaderNodeTexNoise")
    paper_n.location = (-560, -320)
    paper_n.inputs["Scale"].default_value = 14.0
    paper_n.inputs["Detail"].default_value = 8.0
    links.new(geom.outputs["Position"], paper_n.inputs["Vector"])

    white_bark = _mix_rgba(
        nodes, links, paper_n.outputs["Fac"],
        (0.56, 0.54, 0.50, 1.0),
        (0.68, 0.66, 0.62, 1.0),    # Authentic #D2CFC8 papery silver-birch white
        loc=(-40, -140),
    )
    col_raw = _mix_rgba(nodes, links, dark_mark, white_bark, (0.018, 0.016, 0.014, 1.0), loc=(200, 140))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (180, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.75
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (420, 160)
    ao_mult.inputs[0].default_value = 0.68
    links.new(col_raw, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.58, 0.57, 0.55, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(320, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, dark_mark, 0.72, 0.90, loc=(340, -20)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.55, paper_n.outputs["Fac"], _math_op(nodes, links, "SUBTRACT", 1.0, dark_mark, loc=(120, -200)), loc=(220, -200))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (400, -200)
    bump.inputs["Strength"].default_value = 0.32
    bump.inputs["Distance"].default_value = 0.016
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# =============================================================================
# SPRINT 38 — BLOCK D.1 MATERIALS (Tri Vetra, Tinkoff Arena / Lakhta Hall, Primorsky Pr.)
# =============================================================================

def _add_triplanar_panel_grid(
    nodes, links, pos_sock, norm_sock,
    brick_w: float, row_h: float, mortar_size: float, mortar_smooth: float,
    col1, col2, mortar_col, offset: float = 0.0, loc_x: int = -760,
):
    """
    Distortion-free triplanar architectural panel grid for curved crescents, cylindrical drums,
    flat walls, and horizontal copings (zero cylinder-center singularity, zero UV dependency).
    Horizontal joints strictly follow World Z around 360-degree curves; vertical joints stay
    uniformly spaced via |Nx| vs |Ny| selection, switching to XY on horizontal faces (|Nz| > 0.707).
    Returns (color_socket, mortar_fac_socket).
    """
    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (loc_x - 360, 160)
    links.new(pos_sock, sep_p.inputs["Vector"])

    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (loc_x - 360, -220)
    links.new(norm_sock, sep_n.inputs["Vector"])

    abs_nx = _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["X"], loc=(loc_x - 180, -140))
    abs_ny = _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["Y"], loc=(loc_x - 180, -240))
    abs_nz = _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["Z"], loc=(loc_x - 180, -340))

    use_yz = _math_op(nodes, links, "GREATER_THAN", abs_nx, abs_ny, loc=(loc_x, -180))
    use_xy = _math_op(nodes, links, "GREATER_THAN", abs_nz, 0.707, loc=(loc_x, -340))

    comb_xz = nodes.new("ShaderNodeCombineXYZ")
    comb_xz.location = (loc_x - 120, 320)
    links.new(sep_p.outputs["X"], comb_xz.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_xz.inputs["Y"])

    comb_yz = nodes.new("ShaderNodeCombineXYZ")
    comb_yz.location = (loc_x - 120, 140)
    links.new(sep_p.outputs["Y"], comb_yz.inputs["X"])
    links.new(sep_p.outputs["Z"], comb_yz.inputs["Y"])

    comb_xy = nodes.new("ShaderNodeCombineXYZ")
    comb_xy.location = (loc_x - 120, -20)
    links.new(sep_p.outputs["X"], comb_xy.inputs["X"])
    links.new(sep_p.outputs["Y"], comb_xy.inputs["Y"])

    def _make_brick(vec_sock, ly):
        b = nodes.new("ShaderNodeTexBrick")
        b.location = (loc_x + 120, ly)
        b.offset = offset
        b.inputs["Scale"].default_value = 1.0
        b.inputs["Brick Width"].default_value = brick_w
        b.inputs["Row Height"].default_value = row_h
        b.inputs["Mortar Size"].default_value = mortar_size
        b.inputs["Mortar Smooth"].default_value = mortar_smooth
        b.inputs["Color1"].default_value = col1
        b.inputs["Color2"].default_value = col2
        b.inputs["Mortar"].default_value = mortar_col
        links.new(vec_sock, b.inputs["Vector"])
        return b

    b_xz = _make_brick(comb_xz.outputs["Vector"], 340)
    b_yz = _make_brick(comb_yz.outputs["Vector"], 120)
    b_xy = _make_brick(comb_xy.outputs["Vector"], -100)

    col_wall = _mix_rgba(nodes, links, use_yz, b_xz.outputs["Color"], b_yz.outputs["Color"], loc=(loc_x + 360, 260))
    col_out = _mix_rgba(nodes, links, use_xy, col_wall, b_xy.outputs["Color"], loc=(loc_x + 540, 220))

    fac_wall = _mix_float(nodes, links, use_yz, b_xz.outputs["Fac"], b_yz.outputs["Fac"], loc=(loc_x + 360, 40))
    fac_out = _mix_float(nodes, links, use_xy, fac_wall, b_xy.outputs["Fac"], loc=(loc_x + 540, 20))
    return col_out, fac_out


def _build_trivetra_porcelain_material(
    name: str, col1, col2, mortar_col, rough_lo: float, rough_hi: float,
    brick_w: float = 1.20, row_h: float = 0.60,
) -> bpy.types.Material:
    """
    Shared builder for LCD 'Tri Vetra' ventilated architectural porcelain facades
    (ref_d1_01, ref_d1_02, ref_d1_03b, 0 TEX_IMAGE):
    - Triplanar 1.2m x 0.6m panel joint grid (crisp on curved crescents & flat parapets).
    - Balanced AgX porcelain albedo, micro-ceramic grain, subtle clearcoat sheen, AO crevices.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1120, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (760, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    tile_col, mortar_fac = _add_triplanar_panel_grid(
        nodes, links, geom.outputs["Position"], geom.outputs["Normal"],
        brick_w=brick_w, row_h=row_h, mortar_size=0.0085, mortar_smooth=0.06,
        col1=col1, col2=col2, mortar_col=mortar_col, offset=0.0, loc_x=-760,
    )
    tile_mask = _math_op(nodes, links, "SUBTRACT", 1.0, mortar_fac, loc=(-40, 60))

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-360, -280)
    grain.inputs["Scale"].default_value = 26.0
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    macro = nodes.new("ShaderNodeTexNoise")
    macro.location = (-360, -480)
    macro.inputs["Scale"].default_value = 0.45
    macro.inputs["Detail"].default_value = 4.0
    macro.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], macro.inputs["Vector"])

    # Subtle coastal weathering tint modulation (kept very tight so panels read clean architectural)
    col_var = _mix_rgba(
        nodes, links,
        _math_op(nodes, links, "MULTIPLY", macro.outputs["Fac"], 0.10, loc=(-80, -340)),
        tile_col,
        (col1[0] * 0.88, col1[1] * 0.88, col1[2] * 0.86, 1.0),
        loc=(180, 180),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (200, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (480, 180)
    ao_mult.inputs[0].default_value = 0.68
    links.new(col_var, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.64, 0.64, 0.62, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(340, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.02
    r_face = _mix_float(nodes, links, grain.outputs["Fac"], rough_lo, rough_hi, loc=(140, -140))
    links.new(_mix_float(nodes, links, tile_mask, 0.78, r_face, loc=(440, -40)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.52
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, tile_mask, 0.0, 0.14, loc=(440, -120)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.24

    bump = nodes.new("ShaderNodeBump")
    bump.location = (460, -260)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.010
    links.new(_mix_float(nodes, links, 0.18, tile_mask, grain.outputs["Fac"], loc=(180, -260)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_trivetra_ivory_porcelain_material(name="Mat_TriVetra_Ivory_Porcelain") -> bpy.types.Material:
    """
    Warm cream-ivory architectural ventilated porcelain for LCD 'Tri Vetra' mega-grid
    (ref_d1_01, ref_d1_03b, 0 TEX_IMAGE): #D6D3C8 AgX-calibrated (zero white blowout),
    Roughness 0.34, crisp 1.2m x 0.6m panel joint grooves + AO crevice darkening.
    """
    return _build_trivetra_porcelain_material(
        name=name,
        col1=(0.545, 0.518, 0.448, 1.0),
        col2=(0.605, 0.576, 0.502, 1.0),
        mortar_col=(0.155, 0.146, 0.130, 1.0),
        rough_lo=0.31,
        rough_hi=0.37,
    )


def create_trivetra_sage_accent_material(name="Mat_TriVetra_Sage_Accent") -> bpy.types.Material:
    """
    Muted Baltic seafoam/sage-green architectural porcelain for 'Mistral' lower vertical piers
    & curved prow accents (ref_d1_01, ref_d1_02, 0 TEX_IMAGE): #728A83, Roughness 0.36, crisp panel seams + AO.
    """
    return _build_trivetra_porcelain_material(
        name=name,
        col1=(0.148, 0.228, 0.202, 1.0),
        col2=(0.186, 0.276, 0.246, 1.0),
        mortar_col=(0.042, 0.062, 0.056, 1.0),
        rough_lo=0.33,
        rough_hi=0.39,
    )


def create_trivetra_greige_porcelain_material(name="Mat_TriVetra_Greige_Porcelain") -> bpy.types.Material:
    """
    Warm taupe-greige ventilated porcelain for 'Briz' & 'Norte' crescents
    (ref_d1_02, 0 TEX_IMAGE): #958D82, Roughness 0.38, crisp panel seams + AO.
    """
    return _build_trivetra_porcelain_material(
        name=name,
        col1=(0.265, 0.234, 0.196, 1.0),
        col2=(0.322, 0.286, 0.242, 1.0),
        mortar_col=(0.070, 0.062, 0.052, 1.0),
        rough_lo=0.35,
        rough_hi=0.41,
    )


def create_trivetra_gabion_stone_material(name="Mat_TriVetra_Gabion_Stone") -> bpy.types.Material:
    """
    Multi-tone angular Baltic granite cobbles packed inside galvanized steel wire-mesh gabion cages
    for the 'Tri Vetra' waterfront terrace (ref_d1_01, 0 TEX_IMAGE):
    - #6B6A66-#969086 multi-tone Voronoi rock facets + dark inter-cobble air voids + granite grain.
    - Crisp triplanar galvanized steel welded wire-grid overlay (0.09m mesh, Metallic 0.85, Roughness 0.34).
    - Stone Roughness 0.76, 2-stage fracture + cobble volume Bump (Strength 0.65) + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (940, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1480, 0)

    # Slight organic warp so Voronoi cobbles look like tumbled angular granite rather than rigid hexagons
    warp_n = nodes.new("ShaderNodeTexNoise")
    warp_n.location = (-1220, 260)
    warp_n.inputs["Scale"].default_value = 8.0
    warp_n.inputs["Detail"].default_value = 4.0
    warp_n.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], warp_n.inputs["Vector"])

    warp_vec = nodes.new("ShaderNodeMix")
    warp_vec.data_type = "VECTOR"
    warp_vec.location = (-980, 220)
    warp_vec.inputs[0].default_value = 0.035
    links.new(geom.outputs["Position"], warp_vec.inputs[4])
    links.new(warp_n.outputs["Color"], warp_vec.inputs[5])

    # 3D Voronoi cobble IDs (13-18cm tumbled Baltic granite cobbles matching ref_d1_01)
    vor_f1 = nodes.new("ShaderNodeTexVoronoi")
    vor_f1.location = (-740, 320)
    vor_f1.feature = "F1"
    vor_f1.inputs["Scale"].default_value = 7.8
    vor_f1.inputs["Randomness"].default_value = 0.92
    links.new(warp_vec.outputs[1], vor_f1.inputs["Vector"])

    vor_edge = nodes.new("ShaderNodeTexVoronoi")
    vor_edge.location = (-740, 60)
    vor_edge.feature = "DISTANCE_TO_EDGE"
    vor_edge.inputs["Scale"].default_value = 7.8
    vor_edge.inputs["Randomness"].default_value = 0.92
    links.new(warp_vec.outputs[1], vor_edge.inputs["Vector"])

    sep_cid = nodes.new("ShaderNodeSeparateColor")
    sep_cid.location = (-500, 360)
    links.new(vor_f1.outputs["Color"], sep_cid.inputs["Color"])

    # Multi-tone granite cobble palette matching ref_d1_01 (#6B6A66 - #969086 + warm Baltic buff/pinkish stones)
    cob_ramp = nodes.new("ShaderNodeValToRGB")
    cob_ramp.location = (-280, 380)
    cob_ramp.color_ramp.elements[0].position = 0.12
    cob_ramp.color_ramp.elements[0].color = (0.105, 0.100, 0.094, 1.0)    # Dark charcoal-grey granite cobble
    cob_ramp.color_ramp.elements[1].position = 0.86
    cob_ramp.color_ramp.elements[1].color = (0.365, 0.325, 0.270, 1.0)    # Warm buff-sandstone/granite cobble (#969086)
    e1 = cob_ramp.color_ramp.elements.new(0.38)
    e1.color = (0.195, 0.188, 0.178, 1.0)                                 # Medium grey granite (#6B6A66)
    e2 = cob_ramp.color_ramp.elements.new(0.64)
    e2.color = (0.295, 0.238, 0.192, 1.0)                                 # Warm pinkish Baltic granite cobble
    links.new(sep_cid.outputs["Red"], cob_ramp.inputs["Fac"])

    # Deep inter-cobble dark air cavities
    cavity = nodes.new("ShaderNodeMapRange")
    cavity.location = (-460, 60)
    cavity.interpolation_type = "SMOOTHSTEP"
    cavity.inputs["From Min"].default_value = 0.015
    cavity.inputs["From Max"].default_value = 0.15
    cavity.inputs["To Min"].default_value = 0.0
    cavity.inputs["To Max"].default_value = 1.0
    links.new(vor_edge.outputs["Distance"], cavity.inputs["Value"])

    # Fine granite mineral fracture grain
    rock_n = nodes.new("ShaderNodeTexNoise")
    rock_n.location = (-740, -220)
    rock_n.inputs["Scale"].default_value = 46.0
    rock_n.inputs["Detail"].default_value = 10.0
    rock_n.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], rock_n.inputs["Vector"])

    stone_tex = _mix_rgba(
        nodes, links, 0.22,
        cob_ramp.outputs["Color"],
        _mix_rgba(nodes, links, rock_n.outputs["Fac"], (0.09, 0.086, 0.080, 1.0), (0.36, 0.33, 0.29, 1.0), loc=(-260, -180)),
        loc=(-20, 300),
    )
    stone_cav = _mix_rgba(nodes, links, cavity.outputs["Result"], (0.020, 0.019, 0.018, 1.0), stone_tex, loc=(180, 260))

    # Crisp delicate triplanar galvanized welded steel wire-mesh gabion cage (0.10m x 0.10m, 3.8mm wire)
    _, wire_fac = _add_triplanar_panel_grid(
        nodes, links, geom.outputs["Position"], geom.outputs["Normal"],
        brick_w=0.10, row_h=0.10, mortar_size=0.0038, mortar_smooth=0.08,
        col1=(0.0, 0.0, 0.0, 1.0), col2=(0.0, 0.0, 0.0, 1.0), mortar_col=(1.0, 1.0, 1.0, 1.0),
        offset=0.0, loc_x=-760,
    )

    # Wire color slightly weathered galvanized steel (#888E94 linear ~0.24..0.27) so cobbles dominate
    col_with_wire = _mix_rgba(nodes, links, wire_fac, stone_cav, (0.24, 0.25, 0.27, 1.0), loc=(420, 220))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (400, 420)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (660, 220)
    ao_mult.inputs[0].default_value = 0.78
    links.new(col_with_wire, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.48, 0.47, 0.45, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(540, 420)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Metallic 0.85 on galvanized wire mesh, 0.0 on granite cobbles
    links.new(_mix_float(nodes, links, wire_fac, 0.0, 0.85, loc=(640, 20)), bsdf.inputs["Metallic"])

    # Roughness 0.72..0.82 (avg 0.76) on granite cobbles, 0.34 on galvanized wire
    r_stone = _mix_float(nodes, links, rock_n.outputs["Fac"], 0.71, 0.82, loc=(360, -80))
    links.new(_mix_float(nodes, links, wire_fac, r_stone, 0.34, loc=(640, -80)), bsdf.inputs["Roughness"])

    # 2-stage chained Bump: fine granite fracture -> strong cobble volume + welded wire relief
    bump_fine = nodes.new("ShaderNodeBump")
    bump_fine.location = (380, -280)
    bump_fine.inputs["Strength"].default_value = 0.42
    bump_fine.inputs["Distance"].default_value = 0.012
    links.new(rock_n.outputs["Fac"], bump_fine.inputs["Height"])

    cob_vol = _math_op(nodes, links, "MAXIMUM", cavity.outputs["Result"], _math_op(nodes, links, "MULTIPLY", wire_fac, 1.15, loc=(220, -140)), loc=(420, -160))
    bump_main = nodes.new("ShaderNodeBump")
    bump_main.location = (660, -240)
    bump_main.inputs["Strength"].default_value = 0.65
    bump_main.inputs["Distance"].default_value = 0.042
    links.new(cob_vol, bump_main.inputs["Height"])
    links.new(bump_fine.outputs["Normal"], bump_main.inputs["Normal"])
    links.new(bump_main.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_tinkoff_drum_composite_material(name="Mat_Tinkoff_Drum_Composite") -> bpy.types.Material:
    """
    Warm satin light-grey/ivory architectural aluminum composite (Alucobond) panels for
    'Tinkoff Arena / Lakhta Hall' cylindrical drum (ref_d1_04, ref_d1_06, 0 TEX_IMAGE):
    - #CFD0CA AgX-calibrated, Metallic 0.28, Roughness 0.28, triplanar 2.4m x 1.2m cassette joints + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1120, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (760, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    # Wide 2.4m x 1.2m satin Alucobond cassette panels wrapping cleanly around the cylindrical drum
    panel_col, seam_fac = _add_triplanar_panel_grid(
        nodes, links, geom.outputs["Position"], geom.outputs["Normal"],
        brick_w=2.40, row_h=1.20, mortar_size=0.015, mortar_smooth=0.06,
        col1=(0.485, 0.490, 0.468, 1.0),
        col2=(0.532, 0.536, 0.512, 1.0),
        mortar_col=(0.045, 0.048, 0.052, 1.0),
        offset=0.0, loc_x=-760,
    )
    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, seam_fac, loc=(-40, 60))

    # Ultra-fine satin anodized micro-grain
    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-360, -260)
    grain.inputs["Scale"].default_value = 34.0
    grain.inputs["Detail"].default_value = 6.0
    grain.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (200, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.6
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (480, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(panel_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.60, 0.61, 0.62, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(340, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Metallic 0.28 on satin composite panel face, 0.05 in dark gasket seam
    links.new(_mix_float(nodes, links, panel_mask, 0.05, 0.28, loc=(440, 40)), bsdf.inputs["Metallic"])

    r_face = _mix_float(nodes, links, grain.outputs["Fac"], 0.25, 0.31, loc=(140, -140))
    links.new(_mix_float(nodes, links, panel_mask, 0.78, r_face, loc=(440, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, panel_mask, 0.0, 0.22, loc=(440, -120)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.16

    bump = nodes.new("ShaderNodeBump")
    bump.location = (460, -240)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.014
    links.new(_mix_float(nodes, links, 0.08, panel_mask, grain.outputs["Fac"], loc=(180, -240)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_tinkoff_visor_charcoal_material(name="Mat_Tinkoff_Visor_Charcoal") -> bpy.types.Material:
    """
    Matte dark-charcoal anodized structural steel for 'Tinkoff Arena / Lakhta Hall' cantilevered
    ribbed perimeter visor & drum trim (ref_d1_04, 0 TEX_IMAGE):
    - #1E242B, Metallic 0.78, Roughness 0.34, subtle directional brushing + AO rib darkening.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (620, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 0)

    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.location = (-740, -120)
    brush_map.inputs["Scale"].default_value = (14.0, 14.0, 2.2)
    links.new(geom.outputs["Position"], brush_map.inputs["Vector"])

    brush_n = nodes.new("ShaderNodeTexNoise")
    brush_n.location = (-480, -120)
    brush_n.inputs["Scale"].default_value = 3.8
    brush_n.inputs["Detail"].default_value = 8.0
    brush_n.inputs["Roughness"].default_value = 0.62
    links.new(brush_map.outputs["Vector"], brush_n.inputs["Vector"])

    fine_n = nodes.new("ShaderNodeTexNoise")
    fine_n.location = (-480, -340)
    fine_n.inputs["Scale"].default_value = 65.0
    fine_n.inputs["Detail"].default_value = 6.0
    links.new(geom.outputs["Position"], fine_n.inputs["Vector"])

    # #1E242B charcoal anodized steel linear base (~0.015..0.028)
    base_col = _mix_rgba(
        nodes, links, brush_n.outputs["Fac"],
        (0.013, 0.018, 0.025, 1.0),
        (0.024, 0.031, 0.042, 1.0),
        loc=(-140, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (260, 180)
    ao_mult.inputs[0].default_value = 0.78
    links.new(base_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.48, 0.50, 0.54, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(80, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.78
    links.new(_mix_float(nodes, links, brush_n.outputs["Fac"], 0.30, 0.38, loc=(240, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -220)
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.005
    links.new(_mix_float(nodes, links, 0.35, brush_n.outputs["Fac"], fine_n.outputs["Fac"], loc=(-40, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_tinkoff_marquee_glow_material(name="Mat_Tinkoff_Marquee_Glow") -> bpy.types.Material:
    """
    Illuminated architectural marquee channel-letter face for 'Tinkoff Arena / Lakhta Hall'
    (ref_d1_04, ref_d1_06, 0 TEX_IMAGE):
    - Crisp glossy white acrylic face (#F4F6F8, Roughness 0.16, Coat 0.45).
    - Keyframed diurnal Emission Strength: f1..1120 = 0.80 -> f1380..1440 = 6.80 (clean crisp
      night marquee glow matching ref_d1_06 without AgX clipping).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)

    bsdf.inputs["Base Color"].default_value = (0.78, 0.81, 0.84, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.16

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.45
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.05

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.96, 0.98, 1.0, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.80), (1120, 0.80), (1260, 1.35), (1310, 4.20), (1380, 6.80), (1440, 6.80)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_primorsky_terracotta_paver_material(name="Mat_Primorsky_Terracotta_Paver") -> bpy.types.Material:
    """
    Authentic St. Petersburg terracotta-brown interlocking 2:1 herringbone concrete plaza pavers
    (ref_d1_09 Savushkina / Mercury Plaza, 0 TEX_IMAGE):
    - Exact zero-overlap procedural 2:1 herringbone lattice (11cm x 22cm bricks rotated 45 deg)
      with unified per-paver WhiteNoise ID across both halves of each brick.
    - #6D5956 muted terracotta-brown with subtle dusty-rose/brown per-paver variation, fine
      sandy granite-concrete aggregate speckle, dark-grey sand joints, dampness Roughness 0.48..0.72,
      crisp chamfered paver bump & AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1560, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1180, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1820, 0)

    # Rotate XY by 45 deg and scale to 11cm paver module (22cm x 11cm authentic SPb brick)
    rot_map = nodes.new("ShaderNodeMapping")
    rot_map.location = (-1560, 120)
    rot_map.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    rot_map.inputs["Scale"].default_value = (1.0 / 0.11, 1.0 / 0.11, 1.0)
    links.new(geom.outputs["Position"], rot_map.inputs["Vector"])

    sep_uv = nodes.new("ShaderNodeSeparateXYZ")
    sep_uv.location = (-1320, 120)
    links.new(rot_map.outputs["Vector"], sep_uv.inputs["Vector"])

    iu = _math_op(nodes, links, "FLOOR", sep_uv.outputs["X"], loc=(-1100, 320))
    iv = _math_op(nodes, links, "FLOOR", sep_uv.outputs["Y"], loc=(-1100, 180))
    fu = _math_op(nodes, links, "FRACT", sep_uv.outputs["X"], loc=(-1100, -40))
    fv = _math_op(nodes, links, "FRACT", sep_uv.outputs["Y"], loc=(-1100, -180))

    # Exact 4-state herringbone tiling parity: q = floored_mod(iu + iv, 4) in {0, 1, 2, 3}
    # q=0,1: horizontal 2x1 brick; q=2,3: vertical 1x2 brick
    sum_i = _math_op(nodes, links, "ADD", iu, iv, loc=(-900, 260))
    q = _math_op(nodes, links, "FLOORED_MODULO", sum_i, 4.0, loc=(-720, 260))

    is_v = _math_op(nodes, links, "GREATER_THAN", q, 1.5, loc=(-520, 320))
    # q_is_1 = (0.5 < q < 1.5), q_is_3 = (q > 2.5)
    q_gt05 = _math_op(nodes, links, "GREATER_THAN", q, 0.5, loc=(-520, 180))
    q_lt15 = _math_op(nodes, links, "LESS_THAN", q, 1.5, loc=(-520, 80))
    q_is_1 = _math_op(nodes, links, "MULTIPLY", q_gt05, q_lt15, loc=(-320, 140))
    q_is_3 = _math_op(nodes, links, "GREATER_THAN", q, 2.5, loc=(-320, 40))

    # Unified Brick ID: (iu - q_is_1, iv - q_is_3, 0) so both halves of a brick share exact ID
    id_x = _math_op(nodes, links, "SUBTRACT", iu, q_is_1, loc=(-100, 320))
    id_y = _math_op(nodes, links, "SUBTRACT", iv, q_is_3, loc=(-100, 180))
    comb_id = nodes.new("ShaderNodeCombineXYZ")
    comb_id.location = (100, 260)
    links.new(id_x, comb_id.inputs["X"])
    links.new(id_y, comb_id.inputs["Y"])

    wn_id = nodes.new("ShaderNodeTexWhiteNoise")
    wn_id.location = (280, 260)
    wn_id.noise_dimensions = "3D"
    links.new(comb_id.outputs["Vector"], wn_id.inputs["Vector"])

    # Exact edge distance to nearest brick mortar seam
    # Horizontal brick (q=0,1): lx = fu + q in [0, 2], short axis = fv in [0, 1]
    lx = _math_op(nodes, links, "ADD", fu, q, loc=(-700, -40))
    d_lx = _math_op(nodes, links, "MINIMUM", lx, _math_op(nodes, links, "SUBTRACT", 2.0, lx, loc=(-520, -100)), loc=(-320, -60))
    d_fv = _math_op(nodes, links, "MINIMUM", fv, _math_op(nodes, links, "SUBTRACT", 1.0, fv, loc=(-520, -220)), loc=(-320, -180))
    dist_h = _math_op(nodes, links, "MINIMUM", d_lx, d_fv, loc=(-120, -100))

    # Vertical brick (q=2,3): ly = fv + (q - 2) in [0, 2], short axis = fu in [0, 1]
    q_m2 = _math_op(nodes, links, "SUBTRACT", q, 2.0, loc=(-700, -300))
    ly = _math_op(nodes, links, "ADD", fv, q_m2, loc=(-520, -340))
    d_ly = _math_op(nodes, links, "MINIMUM", ly, _math_op(nodes, links, "SUBTRACT", 2.0, ly, loc=(-340, -400)), loc=(-140, -340))
    d_fu = _math_op(nodes, links, "MINIMUM", fu, _math_op(nodes, links, "SUBTRACT", 1.0, fu, loc=(-340, -500)), loc=(-140, -460))
    dist_v = _math_op(nodes, links, "MINIMUM", d_ly, d_fu, loc=(60, -380))

    edge_dist = _mix_float(nodes, links, is_v, dist_h, dist_v, loc=(240, -180))

    # Crisp 6mm chamfered sand joint mask: 0 in joint, 1 on paver top face
    paver_mask = nodes.new("ShaderNodeMapRange")
    paver_mask.location = (440, -180)
    paver_mask.interpolation_type = "SMOOTHSTEP"
    paver_mask.inputs["From Min"].default_value = 0.038
    paver_mask.inputs["From Max"].default_value = 0.082
    paver_mask.inputs["To Min"].default_value = 0.0
    paver_mask.inputs["To Max"].default_value = 1.0
    links.new(edge_dist, paver_mask.inputs["Value"])

    # Per-paver authentic St. Petersburg terracotta-brown palette (#6D5956 in ref_d1_09)
    paver_ramp = nodes.new("ShaderNodeValToRGB")
    paver_ramp.location = (480, 280)
    paver_ramp.color_ramp.elements[0].position = 0.12
    paver_ramp.color_ramp.elements[0].color = (0.115, 0.068, 0.062, 1.0)    # Darker damp/fired terracotta
    paver_ramp.color_ramp.elements[1].position = 0.90
    paver_ramp.color_ramp.elements[1].color = (0.205, 0.135, 0.124, 1.0)    # Dusty rose-terracotta paver
    e_mid = paver_ramp.color_ramp.elements.new(0.52)
    e_mid.color = (0.156, 0.100, 0.092, 1.0)                                # Core #6D5956 SPb paver tone
    links.new(wn_id.outputs["Value"], paver_ramp.inputs["Fac"])

    # Fine sandy concrete-granite aggregate speckle & Baltic dampness patches
    speckle = nodes.new("ShaderNodeTexNoise")
    speckle.location = (180, -480)
    speckle.inputs["Scale"].default_value = 135.0
    speckle.inputs["Detail"].default_value = 8.0
    speckle.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], speckle.inputs["Vector"])

    damp = nodes.new("ShaderNodeTexNoise")
    damp.location = (180, -680)
    damp.inputs["Scale"].default_value = 0.36
    damp.inputs["Detail"].default_value = 4.0
    damp.inputs["Roughness"].default_value = 0.58
    links.new(geom.outputs["Position"], damp.inputs["Vector"])

    brick_col = _mix_rgba(
        nodes, links, 0.24,
        paver_ramp.outputs["Color"],
        _mix_rgba(nodes, links, speckle.outputs["Fac"], (0.095, 0.062, 0.058, 1.0), (0.265, 0.215, 0.200, 1.0), loc=(460, -460)),
        loc=(740, 220),
    )
    col_with_mortar = _mix_rgba(nodes, links, paver_mask.outputs["Result"], (0.034, 0.032, 0.030, 1.0), brick_col, loc=(900, 180))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (700, 420)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (1000, 220)
    ao_mult.inputs[0].default_value = 0.70
    links.new(col_with_mortar, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.56, 0.55, 0.54, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(860, 420)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    # Subtle Baltic dampness roughness variation 0.48..0.72 on paver tops, 0.86 in sand mortar joints
    r_paver = _mix_float(nodes, links, damp.outputs["Fac"], 0.48, 0.72, loc=(680, -340))
    links.new(_mix_float(nodes, links, paver_mask.outputs["Result"], 0.86, r_paver, loc=(920, -40)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.16, paver_mask.outputs["Result"], speckle.outputs["Fac"], loc=(740, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (940, -240)
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.012
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_spb_ped_sign_neonyellow_material(name="Mat_SPB_Ped_Sign_NeonYellow") -> bpy.types.Material:
    """
    St. Petersburg / Russian GOST retro-reflective fluorescent yellow-green border for overhead
    pedestrian crossing gantry signs (ref_d1_07, 0 TEX_IMAGE):
    - #C8D824 vivid fluorescent chartreuse-yellow, Roughness 0.22, micro-prismatic diamond
      retro-reflective sheeting facets, subtle Coat Weight 0.65.
    - Keyframed diurnal retro-reflection Emission Strength: f1..1120 = 0.05 -> f1380..1440 = 0.55.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (920, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (560, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-720, 0)

    # Fine micro-prismatic retro-reflective sheeting honeycomb/diamond cells
    prism = nodes.new("ShaderNodeTexVoronoi")
    prism.location = (-440, -100)
    prism.feature = "F1"
    prism.distance = "MANHATTAN"
    prism.inputs["Scale"].default_value = 180.0
    prism.inputs["Randomness"].default_value = 0.12
    links.new(geom.outputs["Position"], prism.inputs["Vector"])

    # Vivid GOST #C8D824 fluorescent yellow-green calibrated for AgX
    col_sign = _mix_rgba(
        nodes, links, prism.outputs["Distance"],
        (0.50, 0.62, 0.018, 1.0),
        (0.60, 0.72, 0.026, 1.0),
        loc=(140, 140),
    )
    links.new(col_sign, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.08
    links.new(_mix_float(nodes, links, prism.outputs["Distance"], 0.18, 0.26, loc=(220, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.65
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.08

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.72, 0.86, 0.04, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.05), (1120, 0.05), (1260, 0.16), (1310, 0.38), (1380, 0.55), (1440, 0.55)],
    )

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -220)
    bump.inputs["Strength"].default_value = 0.035
    bump.inputs["Distance"].default_value = 0.002
    links.new(prism.outputs["Distance"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# =============================================================================
# SPRINT 39 — BLOCK D.2 MATERIALS (Primorsky Victory Park & Krestovsky Island)
# =============================================================================

def create_victory_fountain_granite_material(name="Mat_Victory_Fountain_Granite") -> bpy.types.Material:
    """
    Warm reddish-brown honed Karelian granite for the circular Central Fountain Plaza basin rim
    (ref_d2_03, 0 TEX_IMAGE): #7B5850 w/ pink feldspar, quartz & dark biotite mineral speckle,
    distortion-free triplanar block joints around circular rim, Roughness 0.28..0.38, damp sheen + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (900, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1480, 0)

    # Radial/triplanar Karelian granite coping block joints (2.0m blocks around curved basin)
    block_col, seam_fac = _add_triplanar_panel_grid(
        nodes, links, geom.outputs["Position"], geom.outputs["Normal"],
        brick_w=2.00, row_h=0.95, mortar_size=0.008, mortar_smooth=0.08,
        col1=(0.178, 0.086, 0.072, 1.0),    # Core warm #7B5850 Karelian reddish-brown granite
        col2=(0.222, 0.112, 0.094, 1.0),    # Subtle block-to-block warm tone variation
        mortar_col=(0.048, 0.036, 0.032, 1.0),
        offset=0.5, loc_x=-780,
    )
    stone_mask = _math_op(nodes, links, "SUBTRACT", 1.0, seam_fac, loc=(-40, 60))

    # Pink feldspar & pale quartz crystal grain
    feldspar = nodes.new("ShaderNodeTexNoise")
    feldspar.location = (-560, -240)
    feldspar.inputs["Scale"].default_value = 48.0
    feldspar.inputs["Detail"].default_value = 10.0
    feldspar.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], feldspar.inputs["Vector"])

    # Dark biotite mica flecks
    biotite = nodes.new("ShaderNodeTexVoronoi")
    biotite.location = (-560, -460)
    biotite.feature = "F1"
    biotite.inputs["Scale"].default_value = 95.0
    biotite.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], biotite.inputs["Vector"])

    sep_bio = nodes.new("ShaderNodeSeparateColor")
    sep_bio.location = (-340, -460)
    links.new(biotite.outputs["Color"], sep_bio.inputs["Color"])

    r_bio = nodes.new("ShaderNodeValToRGB")
    r_bio.location = (-140, -460)
    r_bio.color_ramp.elements[0].position = 0.64
    r_bio.color_ramp.elements[1].position = 0.82
    links.new(sep_bio.outputs["Red"], r_bio.inputs["Fac"])

    # Subtle fountain spray dampness variation
    damp = nodes.new("ShaderNodeTexNoise")
    damp.location = (-560, -680)
    damp.inputs["Scale"].default_value = 1.5
    damp.inputs["Detail"].default_value = 4.0
    damp.inputs["Roughness"].default_value = 0.58
    links.new(geom.outputs["Position"], damp.inputs["Vector"])

    gran_f = _mix_rgba(
        nodes, links, 0.30,
        block_col,
        _mix_rgba(nodes, links, feldspar.outputs["Fac"], (0.145, 0.068, 0.056, 1.0), (0.340, 0.195, 0.168, 1.0), loc=(-180, -240)),
        loc=(180, 200),
    )
    bio_fac = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", r_bio.outputs["Color"], stone_mask, loc=(80, -420)), 0.48, loc=(240, -420))
    gran_speck = _mix_rgba(nodes, links, bio_fac, gran_f, (0.032, 0.026, 0.024, 1.0), loc=(420, 180))

    # Subtle damp splash rim darkening
    damp_dark = _mix_rgba(
        nodes, links,
        _math_op(nodes, links, "MULTIPLY", damp.outputs["Fac"], 0.24, loc=(240, -600)),
        gran_speck,
        (0.095, 0.044, 0.036, 1.0),
        loc=(560, 180),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (440, 400)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (700, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(damp_dark, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.56, 0.54, 0.52, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(580, 400)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    # Honed Karelian granite Roughness 0.26..0.38 (smoother in damp splash zones), 0.72 in joint
    r_face = _mix_float(nodes, links, damp.outputs["Fac"], 0.38, 0.26, loc=(440, -80))
    links.new(_mix_float(nodes, links, stone_mask, 0.72, r_face, loc=(660, -40)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        links.new(_mix_float(nodes, links, stone_mask, 0.0, _mix_float(nodes, links, damp.outputs["Fac"], 0.22, 0.55, loc=(440, -180)), loc=(660, -140)), cw)
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.14

    bump = nodes.new("ShaderNodeBump")
    bump.location = (660, -280)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.008
    links.new(_mix_float(nodes, links, 0.35, stone_mask, feldspar.outputs["Fac"], loc=(420, -280)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_victory_rotunda_plaster_material(name="Mat_Victory_Rotunda_Plaster") -> bpy.types.Material:
    """
    Classical St. Petersburg warm alabaster-white architectural stucco/limestone for the 8-column
    Lebyazhy Pond Rotunda & classical pondside flower urns (ref_d2_05/06, 0 TEX_IMAGE):
    - #D8D6CE balanced under AgX (zero sun highlight blowout), Roughness 0.52, micro-plaster grain + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 0)

    # Broad heritage lime-stucco tonal patina
    patina = nodes.new("ShaderNodeTexNoise")
    patina.location = (-680, 180)
    patina.inputs["Scale"].default_value = 1.4
    patina.inputs["Detail"].default_value = 5.0
    patina.inputs["Roughness"].default_value = 0.62
    links.new(geom.outputs["Position"], patina.inputs["Vector"])

    # Fine mineral lime-sand plaster micro-grain
    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-680, -120)
    grain.inputs["Scale"].default_value = 62.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    # AgX-safe warm alabaster-white (#D8D6CE -> linear ~0.51..0.59, never blinding white)
    base_col = _mix_rgba(
        nodes, links, patina.outputs["Fac"],
        (0.505, 0.492, 0.452, 1.0),
        (0.590, 0.576, 0.532, 1.0),
        loc=(-260, 180),
    )
    plaster_col = _mix_rgba(
        nodes, links, 0.10,
        base_col,
        _mix_rgba(nodes, links, grain.outputs["Fac"], (0.42, 0.41, 0.38, 1.0), (0.64, 0.63, 0.59, 1.0), loc=(-260, -100)),
        loc=(40, 180),
    )

    # Strong architectural AO crevice shading inside column fluting, capitals & urn reliefs
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (60, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.90
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (360, 180)
    ao_mult.inputs[0].default_value = 0.78
    links.new(plaster_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.54, 0.53, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(220, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, patina.outputs["Fac"], 0.47, 0.58, loc=(320, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (360, -220)
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.008
    links.new(_mix_float(nodes, links, 0.35, grain.outputs["Fac"], patina.outputs["Fac"], loc=(60, -220)), bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_victory_verdigris_copper_material(name="Mat_Victory_Verdigris_Copper") -> bpy.types.Material:
    """
    Oxidized St. Petersburg verdigris patina copper roof for the Lebyazhy Pond Rotunda dome
    (ref_d2_05, 0 TEX_IMAGE): #52836A-#3B624F mottled patina over dark weathered bronze hints,
    Metallic 0.38, Roughness 0.44, triplanar standing-seam ribs + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1220, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (840, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1320, 0)

    # Organic rainwater-streaked verdigris patina
    streak_map = nodes.new("ShaderNodeMapping")
    streak_map.location = (-1040, 260)
    streak_map.inputs["Scale"].default_value = (2.2, 2.2, 0.65)
    links.new(geom.outputs["Position"], streak_map.inputs["Vector"])

    patina_n = nodes.new("ShaderNodeTexNoise")
    patina_n.location = (-780, 260)
    patina_n.inputs["Scale"].default_value = 1.65
    patina_n.inputs["Detail"].default_value = 8.0
    patina_n.inputs["Roughness"].default_value = 0.66
    links.new(streak_map.outputs["Vector"], patina_n.inputs["Vector"])

    fine_n = nodes.new("ShaderNodeTexNoise")
    fine_n.location = (-780, -40)
    fine_n.inputs["Scale"].default_value = 24.0
    fine_n.inputs["Detail"].default_value = 8.0
    fine_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], fine_n.inputs["Vector"])

    # Classic SPb oxidized copper ramp: dark bronze underside -> deep #3B624F -> bright #52836A verdigris
    pat_ramp = nodes.new("ShaderNodeValToRGB")
    pat_ramp.location = (-440, 280)
    pat_ramp.color_ramp.elements[0].position = 0.22
    pat_ramp.color_ramp.elements[0].color = (0.068, 0.054, 0.036, 1.0)    # Dark oxidized bronze hint
    pat_ramp.color_ramp.elements[1].position = 0.80
    pat_ramp.color_ramp.elements[1].color = (0.105, 0.275, 0.175, 1.0)    # Classic SPb #52836A verdigris
    e1 = pat_ramp.color_ramp.elements.new(0.42)
    e1.color = (0.045, 0.132, 0.084, 1.0)                                 # Deep #3B624F patina
    e2 = pat_ramp.color_ramp.elements.new(0.64)
    e2.color = (0.078, 0.215, 0.138, 1.0)                                 # Mid sea-verdigris copper
    links.new(patina_n.outputs["Fac"], pat_ramp.inputs["Fac"])

    # Subtle standing-seam metal sheet ribs (~0.55m spacing)
    _, seam_fac = _add_triplanar_panel_grid(
        nodes, links, geom.outputs["Position"], geom.outputs["Normal"],
        brick_w=0.55, row_h=3.20, mortar_size=0.018, mortar_smooth=0.14,
        col1=(0.0, 0.0, 0.0, 1.0), col2=(0.0, 0.0, 0.0, 1.0), mortar_col=(1.0, 1.0, 1.0, 1.0),
        offset=0.0, loc_x=-780,
    )

    col_seam = _mix_rgba(nodes, links, seam_fac, pat_ramp.outputs["Color"], (0.036, 0.085, 0.056, 1.0), loc=(180, 220))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (220, 420)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.0
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (480, 220)
    ao_mult.inputs[0].default_value = 0.72
    links.new(col_seam, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.50, 0.54, 0.52, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(360, 420)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Metallic ~0.38 average (more metallic on darker worn bronze, chalkier on bright green patina)
    links.new(_mix_float(nodes, links, patina_n.outputs["Fac"], 0.54, 0.26, loc=(440, 20)), bsdf.inputs["Metallic"])
    links.new(_mix_float(nodes, links, patina_n.outputs["Fac"], 0.36, 0.52, loc=(440, -80)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.25, seam_fac, fine_n.outputs["Fac"], loc=(280, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (520, -240)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.015
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_victory_pond_water_material(name="Mat_Victory_Pond_Water") -> bpy.types.Material:
    """
    Mirror-calm deep olive-slate park pond water for South Pond & Lebyazhy Pond
    (ref_d2_04, ref_d2_05, 0 TEX_IMAGE): #18231D base, ultra-fine low-amplitude wind ripples
    (Bump 0.04), Roughness 0.03, IOR 1.333 for sharp mirror reflections of sky, trees & rotunda.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (620, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    # Subtle broad depth/algal olive-slate tint variation (#18231D)
    depth_n = nodes.new("ShaderNodeTexNoise")
    depth_n.location = (-720, 220)
    depth_n.inputs["Scale"].default_value = 0.18
    depth_n.inputs["Detail"].default_value = 4.0
    depth_n.inputs["Roughness"].default_value = 0.55
    links.new(geom.outputs["Position"], depth_n.inputs["Vector"])

    # Gentle breeze cat's-paw macro wave
    wave_lo = nodes.new("ShaderNodeTexNoise")
    wave_lo.location = (-720, -40)
    wave_lo.inputs["Scale"].default_value = 1.6
    wave_lo.inputs["Detail"].default_value = 4.0
    wave_lo.inputs["Roughness"].default_value = 0.50
    links.new(geom.outputs["Position"], wave_lo.inputs["Vector"])

    # Ultra-fine anisotropic park breeze capillary ripples (matching ref_d2_05 foreground)
    rip_map = nodes.new("ShaderNodeMapping")
    rip_map.location = (-780, -280)
    rip_map.inputs["Scale"].default_value = (1.0, 2.8, 1.0)
    links.new(geom.outputs["Position"], rip_map.inputs["Vector"])

    wave_hi = nodes.new("ShaderNodeTexNoise")
    wave_hi.location = (-520, -280)
    wave_hi.inputs["Scale"].default_value = 9.0
    wave_hi.inputs["Detail"].default_value = 6.0
    wave_hi.inputs["Roughness"].default_value = 0.58
    links.new(rip_map.outputs["Vector"], wave_hi.inputs["Vector"])

    pond_col = _mix_rgba(
        nodes, links, depth_n.outputs["Fac"],
        (0.007, 0.014, 0.010, 1.0),    # Deep olive-slate pond shadow
        (0.014, 0.025, 0.018, 1.0),    # #18231D rich park pond olive-slate
        loc=(180, 200),
    )
    links.new(pond_col, bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.333
    links.new(_mix_float(nodes, links, wave_lo.outputs["Fac"], 0.024, 0.038, loc=(240, 20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.58
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.25
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015

    # 2-octave gentle mirror-preserving pond ripples (final strength 0.04)
    bump_lo = nodes.new("ShaderNodeBump")
    bump_lo.location = (80, -140)
    bump_lo.inputs["Strength"].default_value = 0.024
    bump_lo.inputs["Distance"].default_value = 0.015
    links.new(wave_lo.outputs["Fac"], bump_lo.inputs["Height"])

    bump_hi = nodes.new("ShaderNodeBump")
    bump_hi.location = (340, -220)
    bump_hi.inputs["Strength"].default_value = 0.040
    bump_hi.inputs["Distance"].default_value = 0.008
    links.new(wave_hi.outputs["Fac"], bump_hi.inputs["Height"])
    links.new(bump_lo.outputs["Normal"], bump_hi.inputs["Normal"])
    links.new(bump_hi.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_krestovsky_larsen_oxide_material(name="Mat_Krestovsky_Larsen_Oxide") -> bpy.types.Material:
    """
    Weathered red-oxide ribbed Larsen steel sheet-piling along Krestovsky Island's western coastal
    seawall (ref_d2_08, 0 TEX_IMAGE):
    - #763027 marine red-oxide steel primer, triplanar vertical interlocking Larsen-IV flute ribs
      (0.42m pitch), automatic waterline damp/rust patina (Z < 1.15m), Metallic 0.55, Roughness 0.56.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (940, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1480, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1220, 260)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    sep_n = nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-1220, -220)
    links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    abs_nx = _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["X"], loc=(-1000, -160))
    abs_ny = _math_op(nodes, links, "ABSOLUTE", sep_n.outputs["Y"], loc=(-1000, -260))
    use_y = _math_op(nodes, links, "GREATER_THAN", abs_nx, abs_ny, loc=(-800, -200))

    # Triplanar vertical interlocking Larsen sheet-pile ribs (~0.42m trapezoidal flutes)
    wave_x = nodes.new("ShaderNodeTexWave")
    wave_x.location = (-960, 120)
    wave_x.wave_type = "BANDS"
    wave_x.bands_direction = "X"
    wave_x.wave_profile = "SIN"
    wave_x.inputs["Scale"].default_value = 0.76
    links.new(geom.outputs["Position"], wave_x.inputs["Vector"])

    wave_y = nodes.new("ShaderNodeTexWave")
    wave_y.location = (-960, -40)
    wave_y.wave_type = "BANDS"
    wave_y.bands_direction = "Y"
    wave_y.wave_profile = "SIN"
    wave_y.inputs["Scale"].default_value = 0.76
    links.new(geom.outputs["Position"], wave_y.inputs["Vector"])

    flute_raw = _mix_float(nodes, links, use_y, wave_x.outputs["Fac"], wave_y.outputs["Fac"], loc=(-640, 40))

    # Shape sinusoid into trapezoidal Larsen-IV sheet-pile crests & recessed shadow valleys
    flute_trap = nodes.new("ShaderNodeMapRange")
    flute_trap.location = (-440, 40)
    flute_trap.interpolation_type = "SMOOTHSTEP"
    flute_trap.inputs["From Min"].default_value = 0.24
    flute_trap.inputs["From Max"].default_value = 0.76
    flute_trap.inputs["To Min"].default_value = 0.0
    flute_trap.inputs["To Max"].default_value = 1.0
    links.new(flute_raw, flute_trap.inputs["Value"])

    # Baltic salt-spray rust & weathered oxide patina
    rust_n = nodes.new("ShaderNodeTexNoise")
    rust_n.location = (-680, -340)
    rust_n.inputs["Scale"].default_value = 3.2
    rust_n.inputs["Detail"].default_value = 9.0
    rust_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], rust_n.inputs["Vector"])

    # Automatic waterline damp/algae darkening below Z = 1.15m
    wet_mask = nodes.new("ShaderNodeMapRange")
    wet_mask.location = (-780, 320)
    wet_mask.interpolation_type = "SMOOTHSTEP"
    wet_mask.inputs["From Min"].default_value = 0.45
    wet_mask.inputs["From Max"].default_value = 1.25
    wet_mask.inputs["To Min"].default_value = 1.0
    wet_mask.inputs["To Max"].default_value = 0.0
    links.new(sep_p.outputs["Z"], wet_mask.inputs["Value"])

    # #763027 red-oxide marine primer + deeper rust brown + dark flute shadow recesses
    oxide_base = _mix_rgba(
        nodes, links, rust_n.outputs["Fac"],
        (0.115, 0.022, 0.015, 1.0),    # Deep oxidized marine rust
        (0.215, 0.036, 0.024, 1.0),    # Classic #763027 red-oxide sheet-piling primer
        loc=(-140, 180),
    )
    oxide_rib = _mix_rgba(
        nodes, links, flute_trap.outputs["Result"],
        (0.055, 0.012, 0.009, 1.0),    # Recessed Larsen flute valley shadow
        oxide_base,
        loc=(140, 180),
    )
    oxide_wet = _mix_rgba(
        nodes, links,
        _math_op(nodes, links, "MULTIPLY", wet_mask.outputs["Result"], 0.55, loc=(-120, 340)),
        oxide_rib,
        (0.042, 0.014, 0.010, 1.0),    # Wet wave-splashed waterline darkening
        loc=(380, 200),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (380, 420)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.0
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (660, 200)
    ao_mult.inputs[0].default_value = 0.74
    links.new(oxide_wet, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.48, 0.46, 0.46, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(520, 420)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Metallic ~0.55 on red-oxide steel, slightly lower on heavy rust scale
    links.new(_mix_float(nodes, links, rust_n.outputs["Fac"], 0.38, 0.64, loc=(600, 20)), bsdf.inputs["Metallic"])

    # Roughness ~0.56 dry, dropping to 0.26 in wave-splashed wet waterline zone
    r_dry = _mix_float(nodes, links, rust_n.outputs["Fac"], 0.50, 0.64, loc=(320, -100))
    links.new(_mix_float(nodes, links, wet_mask.outputs["Result"], r_dry, 0.26, loc=(620, -80)), bsdf.inputs["Roughness"])

    bump_fine = nodes.new("ShaderNodeBump")
    bump_fine.location = (360, -280)
    bump_fine.inputs["Strength"].default_value = 0.24
    bump_fine.inputs["Distance"].default_value = 0.010
    links.new(rust_n.outputs["Fac"], bump_fine.inputs["Height"])

    bump_rib = nodes.new("ShaderNodeBump")
    bump_rib.location = (640, -240)
    bump_rib.inputs["Strength"].default_value = 0.55
    bump_rib.inputs["Distance"].default_value = 0.045
    links.new(flute_trap.outputs["Result"], bump_rib.inputs["Height"])
    links.new(bump_fine.outputs["Normal"], bump_rib.inputs["Normal"])
    links.new(bump_rib.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_krestovsky_seawall_concrete_material(name="Mat_Krestovsky_Seawall_Concrete") -> bpy.types.Material:
    """
    Weathered precast light-grey coastal concrete seawall parapet along Krestovsky Island
    (ref_d2_08, ref_d2_09, 0 TEX_IMAGE):
    - #868A82 weathered concrete, triplanar 2.5m vertical expansion joints, blotchy Baltic salt/spray
      weathering, automatic damp lower waterline staining, mineral grain, Roughness 0.68 + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1320, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (940, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1480, 0)

    sep_p = nodes.new("ShaderNodeSeparateXYZ")
    sep_p.location = (-1220, 380)
    links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

    # Triplanar 2.5m vertical precast parapet block expansion joints (row_h=6.0 suppresses extra horizontal seams)
    wall_col, joint_fac = _add_triplanar_panel_grid(
        nodes, links, geom.outputs["Position"], geom.outputs["Normal"],
        brick_w=2.50, row_h=6.00, mortar_size=0.022, mortar_smooth=0.10,
        col1=(0.228, 0.238, 0.214, 1.0),    # #868A82 weathered coastal precast concrete
        col2=(0.272, 0.282, 0.258, 1.0),    # Subtle precast slab batch variation
        mortar_col=(0.052, 0.055, 0.050, 1.0),
        offset=0.0, loc_x=-780,
    )
    slab_mask = _math_op(nodes, links, "SUBTRACT", 1.0, joint_fac, loc=(-40, 60))

    # Blotchy Baltic salt-spray & rain-streak concrete weathering (visible in ref_d2_08 & ref_d2_09)
    mottle = nodes.new("ShaderNodeTexNoise")
    mottle.location = (-620, -240)
    mottle.inputs["Scale"].default_value = 1.45
    mottle.inputs["Detail"].default_value = 8.0
    mottle.inputs["Roughness"].default_value = 0.70
    links.new(geom.outputs["Position"], mottle.inputs["Vector"])

    mottle_ramp = nodes.new("ShaderNodeValToRGB")
    mottle_ramp.location = (-360, -240)
    mottle_ramp.color_ramp.elements[0].position = 0.34
    mottle_ramp.color_ramp.elements[0].color = (0.108, 0.112, 0.100, 1.0)    # Damp coastal concrete stain
    mottle_ramp.color_ramp.elements[1].position = 0.68
    mottle_ramp.color_ramp.elements[1].color = (0.355, 0.362, 0.342, 1.0)    # Sun-bleached weathered precast face
    links.new(mottle.outputs["Fac"], mottle_ramp.inputs["Fac"])

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-620, -480)
    grain.inputs["Scale"].default_value = 38.0
    grain.inputs["Detail"].default_value = 10.0
    grain.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], grain.inputs["Vector"])

    # Damp lower waterline splash staining (below Z = 1.45m)
    damp_z = nodes.new("ShaderNodeMapRange")
    damp_z.location = (-800, 380)
    damp_z.interpolation_type = "SMOOTHSTEP"
    damp_z.inputs["From Min"].default_value = 0.45
    damp_z.inputs["From Max"].default_value = 1.45
    damp_z.inputs["To Min"].default_value = 1.0
    damp_z.inputs["To Max"].default_value = 0.0
    links.new(sep_p.outputs["Z"], damp_z.inputs["Value"])

    # Combine weathered blotches + aggregate grit on slab face, then cut crisp dark 2.5m expansion joints
    conc_face = _mix_rgba(nodes, links, 0.52, wall_col, mottle_ramp.outputs["Color"], loc=(120, 220))
    conc_grit = _mix_rgba(
        nodes, links, 0.18,
        conc_face,
        _mix_rgba(nodes, links, grain.outputs["Fac"], (0.09, 0.092, 0.085, 1.0), (0.36, 0.365, 0.348, 1.0), loc=(-140, -480)),
        loc=(280, 220),
    )
    conc_damp = _mix_rgba(
        nodes, links,
        _math_op(nodes, links, "MULTIPLY", damp_z.outputs["Result"], 0.45, loc=(-120, 380)),
        conc_grit,
        (0.095, 0.092, 0.078, 1.0),
        loc=(420, 220),
    )
    conc_jointed = _mix_rgba(nodes, links, slab_mask, (0.028, 0.030, 0.027, 1.0), conc_damp, loc=(560, 200))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (420, 420)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.4
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (700, 180)
    ao_mult.inputs[0].default_value = 0.74
    links.new(conc_jointed, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.54, 0.55, 0.52, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(560, 420)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    r_dry = _mix_float(nodes, links, mottle.outputs["Fac"], 0.62, 0.74, loc=(340, -100))
    r_slab = _mix_float(nodes, links, damp_z.outputs["Result"], r_dry, 0.42, loc=(520, -100))
    links.new(_mix_float(nodes, links, slab_mask, 0.88, r_slab, loc=(700, -40)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.42, slab_mask, grain.outputs["Fac"], loc=(420, -260))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (680, -240)
    bump.inputs["Strength"].default_value = 0.36
    bump.inputs["Distance"].default_value = 0.020
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_krestovsky_heritage_iron_material(name="Mat_Krestovsky_Heritage_Iron") -> bpy.types.Material:
    """
    Ornate St. Petersburg black cast iron for 3-globe & hexagonal heritage park lampposts,
    bench scroll arms & Martynova railings (ref_d2_02, ref_d2_09, 0 TEX_IMAGE):
    - #181C20 satin-black painted cast iron, Metallic 0.82, Roughness 0.34, foundry micro-texture + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (980, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (620, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-920, 0)

    # Fine sand-cast foundry micro-pitting
    cast_n = nodes.new("ShaderNodeTexNoise")
    cast_n.location = (-560, -120)
    cast_n.inputs["Scale"].default_value = 85.0
    cast_n.inputs["Detail"].default_value = 8.0
    cast_n.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], cast_n.inputs["Vector"])

    wear_n = nodes.new("ShaderNodeTexNoise")
    wear_n.location = (-560, 140)
    wear_n.inputs["Scale"].default_value = 4.5
    wear_n.inputs["Detail"].default_value = 5.0
    links.new(geom.outputs["Position"], wear_n.inputs["Vector"])

    # #181C20 deep heritage cast-iron black linear (~0.009..0.020)
    iron_col = _mix_rgba(
        nodes, links, wear_n.outputs["Fac"],
        (0.009, 0.011, 0.015, 1.0),
        (0.019, 0.023, 0.029, 1.0),
        loc=(-140, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.65
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (260, 180)
    ao_mult.inputs[0].default_value = 0.80
    links.new(iron_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.42, 0.44, 0.48, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(80, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.82
    links.new(_mix_float(nodes, links, cast_n.outputs["Fac"], 0.30, 0.38, loc=(240, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -220)
    bump.inputs["Strength"].default_value = 0.075
    bump.inputs["Distance"].default_value = 0.004
    links.new(cast_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_krestovsky_lamp_globe_material(name="Mat_Krestovsky_Lamp_Globe") -> bpy.types.Material:
    """
    Frosted opal/milk-glass heritage St. Petersburg park lamp globe (ref_d2_02, ref_d2_09, 0 TEX_IMAGE):
    - #F4ECD6 warm frosted milk glass, Roughness 0.22, Coat 0.65, Subsurface 0.25.
    - Keyframed diurnal warm 2800K Emission Strength: f1..1120 = 0.40 -> f1380..1440 = 8.50.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)

    bsdf.inputs["Base Color"].default_value = (0.82, 0.76, 0.60, 1.0)    # Warm #F4ECD6 opal milk-glass
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.22

    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.25
    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.65
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.06

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (1.0, 0.74, 0.36, 1.0)    # Authentic warm 2800K heritage park lantern glow

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.40), (1120, 0.40), (1260, 1.60), (1310, 5.50), (1380, 8.50), (1440, 8.50)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# =============================================================================
# SPRINT 40 — BLOCK D.3 MATERIALS (Lakhta Spire 87-90F, Passage/Cafe, Panoramic Offices)
# =============================================================================

def create_spire_brushed_steel_material(name="Mat_Spire_Brushed_Steel") -> bpy.types.Material:
    """
    Anisotropic vertically brushed marine-grade stainless steel for the 5 converging tubular
    BMU corner rails, fluted corner fins, exterior BMU ladder & conical pinnacle nose cap
    (ref_d3_01, ref_d3_02, 0 TEX_IMAGE): #9097A0, Metallic 0.90, Roughness 0.25 + vertical streaks & AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    brush_map = nodes.new("ShaderNodeMapping")
    brush_map.location = (-780, -80)
    brush_map.inputs["Scale"].default_value = (24.0, 24.0, 1.8)
    links.new(geom.outputs["Position"], brush_map.inputs["Vector"])

    brush_n = nodes.new("ShaderNodeTexNoise")
    brush_n.location = (-520, -80)
    brush_n.inputs["Scale"].default_value = 4.8
    brush_n.inputs["Detail"].default_value = 10.0
    brush_n.inputs["Roughness"].default_value = 0.68
    links.new(brush_map.outputs["Vector"], brush_n.inputs["Vector"])

    # #9097A0 marine brushed stainless steel linear (~0.28..0.44)
    steel_col = _mix_rgba(
        nodes, links, brush_n.outputs["Fac"],
        (0.285, 0.312, 0.352, 1.0),
        (0.415, 0.445, 0.488, 1.0),
        loc=(-140, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (280, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(steel_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.50, 0.52, 0.58, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(80, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.90
    links.new(_mix_float(nodes, links, brush_n.outputs["Fac"], 0.21, 0.29, loc=(240, -20)), bsdf.inputs["Roughness"])

    aniso = get_principled_socket(bsdf, "Anisotropic")
    if aniso:
        aniso.default_value = 0.45

    bump = nodes.new("ShaderNodeBump")
    bump.location = (300, -220)
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.004
    links.new(brush_n.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_spire_beacon_slot_material(name="Mat_Spire_Beacon_Slot") -> bpy.types.Material:
    """
    High-intensity aviation beacon optical lens for Lakhta spire pinnacle vertical beacon slots
    (ref_d3_02, ref_d3_03, 0 TEX_IMAGE):
    - #F8FBFF crisp bright white optical lens, Coat 0.90, Roughness 0.10.
    - Keyframed diurnal Emission Strength: f1..1120 = 4.50 -> f1380..1440 = 18.00.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)

    bsdf.inputs["Base Color"].default_value = (0.86, 0.90, 0.96, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.10

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.90
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (0.94, 0.97, 1.0, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 4.50), (1120, 4.50), (1260, 8.00), (1310, 13.50), (1380, 18.00), (1440, 18.00)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_passage_patina_graphite_material(name="Mat_Passage_Patina_Graphite") -> bpy.types.Material:
    """
    Sculptural matte-patinated architectural zinc/graphite metal for the ovoid 'PA PA POWER COFFEE'
    cafe pod in Lakhta Center's 2-story passage (ref_d3_05, 0 TEX_IMAGE):
    - #565E62 hand-patinated cloudy metal variation across Roughness 0.40..0.56, Metallic 0.48,
      fine triplanar curved sheet seam lines + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (900, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1420, 0)

    # Organic hand-patinated cloudy zinc/graphite patina (signature mottled finish in ref_d3_05)
    cloud_lo = nodes.new("ShaderNodeTexNoise")
    cloud_lo.location = (-960, 260)
    cloud_lo.inputs["Scale"].default_value = 1.6
    cloud_lo.inputs["Detail"].default_value = 7.0
    cloud_lo.inputs["Roughness"].default_value = 0.65
    cloud_lo.inputs["Distortion"].default_value = 0.45
    links.new(geom.outputs["Position"], cloud_lo.inputs["Vector"])

    cloud_hi = nodes.new("ShaderNodeTexNoise")
    cloud_hi.location = (-960, 0)
    cloud_hi.inputs["Scale"].default_value = 8.5
    cloud_hi.inputs["Detail"].default_value = 9.0
    cloud_hi.inputs["Roughness"].default_value = 0.72
    links.new(geom.outputs["Position"], cloud_hi.inputs["Vector"])

    patina_fac = _mix_float(nodes, links, 0.38, cloud_lo.outputs["Fac"], cloud_hi.outputs["Fac"], loc=(-640, 140))

    # Rich #565E62 hand-patinated zinc/graphite color ramp
    pat_ramp = nodes.new("ShaderNodeValToRGB")
    pat_ramp.location = (-400, 180)
    pat_ramp.color_ramp.elements[0].position = 0.28
    pat_ramp.color_ramp.elements[0].color = (0.056, 0.064, 0.070, 1.0)    # Deep smoky graphite shadow cloud
    pat_ramp.color_ramp.elements[1].position = 0.74
    pat_ramp.color_ramp.elements[1].color = (0.168, 0.184, 0.194, 1.0)    # Hand-rubbed silvery zinc patina highlight
    e_mid = pat_ramp.color_ramp.elements.new(0.50)
    e_mid.color = (0.095, 0.112, 0.120, 1.0)                              # Core #565E62 architectural graphite
    links.new(patina_fac, pat_ramp.inputs["Fac"])

    # Subtle curved sheet-metal panel joint lines (~2.2m x 1.8m, fine 5mm dark reveal)
    _, seam_fac = _add_triplanar_panel_grid(
        nodes, links, geom.outputs["Position"], geom.outputs["Normal"],
        brick_w=2.20, row_h=1.80, mortar_size=0.005, mortar_smooth=0.08,
        col1=(0.0, 0.0, 0.0, 1.0), col2=(0.0, 0.0, 0.0, 1.0), mortar_col=(1.0, 1.0, 1.0, 1.0),
        offset=0.35, loc_x=-760,
    )
    panel_mask = _math_op(nodes, links, "SUBTRACT", 1.0, seam_fac, loc=(40, -60))

    col_seamed = _mix_rgba(nodes, links, panel_mask, (0.015, 0.018, 0.020, 1.0), pat_ramp.outputs["Color"], loc=(340, 180))

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (320, 400)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.1
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (620, 180)
    ao_mult.inputs[0].default_value = 0.74
    links.new(col_seamed, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.50, 0.52, 0.54, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(480, 400)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    # Metallic 0.48 on patinated zinc sheet, 0.10 in hairline seam
    links.new(_mix_float(nodes, links, panel_mask, 0.10, 0.48, loc=(600, 20)), bsdf.inputs["Metallic"])

    # Hand-patinated cloud roughness variation 0.40..0.56 across the ovoid shell
    r_cloud = _mix_float(nodes, links, patina_fac, 0.56, 0.40, loc=(340, -80))
    links.new(_mix_float(nodes, links, panel_mask, 0.80, r_cloud, loc=(600, -80)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.28, panel_mask, cloud_hi.outputs["Fac"], loc=(360, -240))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (620, -240)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.008
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_passage_boucle_stone_material(name="Mat_Passage_Boucle_Stone") -> bpy.types.Material:
    """
    Warm pale-stone architectural boucle upholstery for modular passage lounge sofas
    (ref_d3_05, 0 TEX_IMAGE): #B8B5AE, knotted textile Voronoi/Noise micro-bump,
    Roughness 0.88, Sheen Weight 0.45 + cushion-seam AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1060, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (680, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1040, 0)

    # Tactile knotted boucle yarn nubs (fine Voronoi + fibrous weave noise)
    nub_vor = nodes.new("ShaderNodeTexVoronoi")
    nub_vor.location = (-680, 160)
    nub_vor.feature = "F1"
    nub_vor.inputs["Scale"].default_value = 165.0
    nub_vor.inputs["Randomness"].default_value = 0.88
    links.new(geom.outputs["Position"], nub_vor.inputs["Vector"])

    weave_n = nodes.new("ShaderNodeTexNoise")
    weave_n.location = (-680, -120)
    weave_n.inputs["Scale"].default_value = 90.0
    weave_n.inputs["Detail"].default_value = 10.0
    weave_n.inputs["Roughness"].default_value = 0.78
    links.new(geom.outputs["Position"], weave_n.inputs["Vector"])

    boucle_h = _mix_float(nodes, links, 0.45, nub_vor.outputs["Distance"], weave_n.outputs["Fac"], loc=(-340, 20))

    # Warm pale-stone boucle (#B8B5AE -> linear ~0.43..0.52)
    fabric_col = _mix_rgba(
        nodes, links, boucle_h,
        (0.415, 0.402, 0.372, 1.0),
        (0.515, 0.500, 0.466, 1.0),
        loc=(-40, 180),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-20, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.45
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (300, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(fabric_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.56, 0.54, 0.50, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(140, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, boucle_h, 0.84, 0.92, loc=(280, -20)), bsdf.inputs["Roughness"])

    sw = get_principled_socket(bsdf, "Sheen Weight")
    if sw:
        sw.default_value = 0.45
    sr = get_principled_socket(bsdf, "Sheen Roughness")
    if sr:
        sr.default_value = 0.55
    st = get_principled_socket(bsdf, "Sheen Tint")
    if st:
        st.default_value = (0.85, 0.82, 0.76, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -220)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.004
    links.new(boucle_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_office_acoustic_felt_material(name="Mat_Office_Acoustic_Felt") -> bpy.types.Material:
    """
    Cool heather-grey architectural acoustic PET felt for workstation desk dividers & executive
    wingback chairs (ref_d3_08, ref_d3_09, 0 TEX_IMAGE): #7B838A marled heather fibers,
    soft fibrous micro-bump, Roughness 0.90, Sheen Weight 0.25 + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 0)

    fiber_hi = nodes.new("ShaderNodeTexNoise")
    fiber_hi.location = (-660, 140)
    fiber_hi.inputs["Scale"].default_value = 140.0
    fiber_hi.inputs["Detail"].default_value = 10.0
    fiber_hi.inputs["Roughness"].default_value = 0.82
    links.new(geom.outputs["Position"], fiber_hi.inputs["Vector"])

    heather_lo = nodes.new("ShaderNodeTexNoise")
    heather_lo.location = (-660, -140)
    heather_lo.inputs["Scale"].default_value = 18.0
    heather_lo.inputs["Detail"].default_value = 6.0
    heather_lo.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], heather_lo.inputs["Vector"])

    felt_h = _mix_float(nodes, links, 0.35, fiber_hi.outputs["Fac"], heather_lo.outputs["Fac"], loc=(-340, 20))

    # Cool heather-grey #7B838A marled acoustic felt
    felt_col = _mix_rgba(
        nodes, links, felt_h,
        (0.155, 0.178, 0.200, 1.0),
        (0.245, 0.275, 0.305, 1.0),
        loc=(-40, 180),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-20, 380)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.42
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (300, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(felt_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.54, 0.56, 0.60, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(140, 380)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, felt_h, 0.87, 0.93, loc=(280, -20)), bsdf.inputs["Roughness"])

    sw = get_principled_socket(bsdf, "Sheen Weight")
    if sw:
        sw.default_value = 0.25
    sr = get_principled_socket(bsdf, "Sheen Roughness")
    if sr:
        sr.default_value = 0.65

    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -220)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.003
    links.new(felt_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_office_gazprom_coffer_blue_material(name="Mat_Office_Gazprom_Coffer_Blue") -> bpy.types.Material:
    """
    Signature Gazprom deep navy-cobalt architectural acoustic matte for geometric executive
    lounge ceiling coffers (ref_d3_09, 0 TEX_IMAGE): #12487A, Roughness 0.68, micro-acoustic
    pin-perforation texture + strong geometric coffer AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1020, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-980, 0)

    # Fine micro-acoustic pin-perforation ceiling grid
    perf = nodes.new("ShaderNodeTexVoronoi")
    perf.location = (-640, -100)
    perf.feature = "F1"
    perf.inputs["Scale"].default_value = 115.0
    perf.inputs["Randomness"].default_value = 0.05
    links.new(geom.outputs["Position"], perf.inputs["Vector"])

    perf_mask = nodes.new("ShaderNodeMapRange")
    perf_mask.location = (-380, -100)
    perf_mask.interpolation_type = "SMOOTHSTEP"
    perf_mask.inputs["From Min"].default_value = 0.16
    perf_mask.inputs["From Max"].default_value = 0.26
    perf_mask.inputs["To Min"].default_value = 0.0
    perf_mask.inputs["To Max"].default_value = 1.0
    links.new(perf.outputs["Distance"], perf_mask.inputs["Value"])

    # Signature Gazprom deep navy-cobalt (#12487A -> linear (0.006, 0.065, 0.195))
    coffer_col = _mix_rgba(
        nodes, links, perf_mask.outputs["Result"],
        (0.002, 0.022, 0.075, 1.0),
        (0.007, 0.068, 0.205, 1.0),
        loc=(-60, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-40, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.0
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (280, 180)
    ao_mult.inputs[0].default_value = 0.80
    links.new(coffer_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.40, 0.44, 0.52, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(120, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.04
    links.new(_mix_float(nodes, links, perf_mask.outputs["Result"], 0.84, 0.68, loc=(280, -20)), bsdf.inputs["Roughness"])

    bump = nodes.new("ShaderNodeBump")
    bump.location = (320, -220)
    bump.inputs["Strength"].default_value = 0.085
    bump.inputs["Distance"].default_value = 0.004
    links.new(perf_mask.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_office_baffle_led_3500k_material(name="Mat_Office_Baffle_LED_3500K") -> bpy.types.Material:
    """
    Warm-neutral 3500K suspended office ceiling linear/baffle luminaire clearly visible through
    Lakhta Tower's twisted curved glass curtain wall at twilight/night (ref_d3_07, ref_d3_08, 0 TEX_IMAGE):
    - #FFF3DC opal diffuser, Roughness 0.24.
    - Keyframed diurnal Emission Strength: f1..1120 = 2.80 -> f1380..1440 = 6.50.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)

    bsdf.inputs["Base Color"].default_value = (0.90, 0.86, 0.78, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.24

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (1.0, 0.88, 0.68, 1.0)    # Authentic 3500K architectural office LED

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 2.80), (1120, 2.80), (1260, 3.80), (1310, 5.20), (1380, 6.50), (1440, 6.50)],
    )

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# =============================================================================
# SPRINT 41 — VEHICLES, YUNTOLOVO/OLGINO FOREST, PARK OTSEV & NEVA CAB SPEEDO
# =============================================================================

def create_park_gravel_otsev_material(name="Mat_Park_Gravel_Otsev") -> bpy.types.Material:
    """
    Compacted St. Petersburg warm pinkish-grey granite screenings ('granitny otsev') for
    Martynova Embankment towpath & park walkways (0 TEX_IMAGE, ZERO beach sand ripples!):
    - #B6A89D-#9A8E85 multi-tone Voronoi crushed granite mineral grit + foot-traffic compaction
      patches, Roughness 0.78..0.88, crisp granular micro-bump 0.28 + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1220, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (840, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1260, 0)

    # Medium crushed granite chips (~1.2cm)
    grit_med = nodes.new("ShaderNodeTexVoronoi")
    grit_med.location = (-920, 260)
    grit_med.feature = "F1"
    grit_med.inputs["Scale"].default_value = 82.0
    grit_med.inputs["Randomness"].default_value = 0.95
    links.new(geom.outputs["Position"], grit_med.inputs["Vector"])

    sep_gm = nodes.new("ShaderNodeSeparateColor")
    sep_gm.location = (-680, 280)
    links.new(grit_med.outputs["Color"], sep_gm.inputs["Color"])

    # Fine granite sand screenings (~4mm)
    grit_fine = nodes.new("ShaderNodeTexVoronoi")
    grit_fine.location = (-920, -20)
    grit_fine.feature = "F1"
    grit_fine.inputs["Scale"].default_value = 210.0
    grit_fine.inputs["Randomness"].default_value = 0.96
    links.new(geom.outputs["Position"], grit_fine.inputs["Vector"])

    # Foot-traffic compaction & subtle damp patches (broad non-rippled organic noise)
    compact = nodes.new("ShaderNodeTexNoise")
    compact.location = (-920, -300)
    compact.inputs["Scale"].default_value = 0.65
    compact.inputs["Detail"].default_value = 5.0
    compact.inputs["Roughness"].default_value = 0.60
    links.new(geom.outputs["Position"], compact.inputs["Vector"])

    # Authentic St. Petersburg pinkish-grey granite screenings palette (#B6A89D - #9A8E85 + quartz/biotite specks)
    grit_ramp = nodes.new("ShaderNodeValToRGB")
    grit_ramp.location = (-440, 300)
    grit_ramp.color_ramp.elements[0].position = 0.12
    grit_ramp.color_ramp.elements[0].color = (0.115, 0.102, 0.096, 1.0)    # Dark biotite granite chip
    grit_ramp.color_ramp.elements[1].position = 0.88
    grit_ramp.color_ramp.elements[1].color = (0.520, 0.440, 0.388, 1.0)    # Bright warm pinkish quartz/feldspar
    e1 = grit_ramp.color_ramp.elements.new(0.42)
    e1.color = (0.315, 0.262, 0.232, 1.0)                                  # Core #9A8E85 compacted otsev
    e2 = grit_ramp.color_ramp.elements.new(0.68)
    e2.color = (0.435, 0.362, 0.318, 1.0)                                  # Warm #B6A89D granite screenings
    links.new(sep_gm.outputs["Red"], grit_ramp.inputs["Fac"])

    # Blend subtle foot-traffic compaction darkening
    otsev_col = _mix_rgba(
        nodes, links,
        _math_op(nodes, links, "MULTIPLY", compact.outputs["Fac"], 0.22, loc=(-240, -240)),
        grit_ramp.outputs["Color"],
        (0.245, 0.205, 0.182, 1.0),
        loc=(180, 220),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (200, 420)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 1.0
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (500, 200)
    ao_mult.inputs[0].default_value = 0.70
    links.new(otsev_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.56, 0.54, 0.52, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(360, 420)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    # Roughness 0.78 on compacted footpath track -> 0.88 on loose screenings shoulder
    links.new(_mix_float(nodes, links, compact.outputs["Fac"], 0.88, 0.78, loc=(440, -20)), bsdf.inputs["Roughness"])

    bump_h = _mix_float(nodes, links, 0.45, grit_med.outputs["Distance"], grit_fine.outputs["Distance"], loc=(180, -180))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (500, -220)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.010
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_yuntolovo_forest_canopy_material(name="Mat_Yuntolovo_Forest_Canopy") -> bpy.types.Material:
    """
    Rich multi-octave Baltic mixed taiga/birch/spruce forest canopy for Yuntolovo Nature Reserve
    & Olgino Forest Park (0 TEX_IMAGE):
    - #1A3018 deep spruce -> #2D4C22 pine -> #46692B sunlit birch crowns + warm Nordic moss/lichen
      variation across individual crown clusters, strong clump bump 0.55, Roughness 0.78 + AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1280, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (900, 0)

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1380, 0)

    # Organic coordinate warp so tree-crown clusters look like billowing conifers/birches (ZERO straight Voronoi facets!)
    warp_n = nodes.new("ShaderNodeTexNoise")
    warp_n.location = (-1240, 260)
    warp_n.inputs["Scale"].default_value = 0.85
    warp_n.inputs["Detail"].default_value = 5.0
    warp_n.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], warp_n.inputs["Vector"])

    warp_vec = nodes.new("ShaderNodeMix")
    warp_vec.data_type = "VECTOR"
    warp_vec.location = (-1120, 220)
    warp_vec.inputs[0].default_value = 0.32
    links.new(geom.outputs["Position"], warp_vec.inputs[4])
    links.new(warp_n.outputs["Color"], warp_vec.inputs[5])

    # Individual tree-crown domes (~7m stands + ~1.8m individual spruce/birch tops)
    crown_vor = nodes.new("ShaderNodeTexVoronoi")
    crown_vor.location = (-960, 300)
    crown_vor.feature = "F1"
    crown_vor.inputs["Scale"].default_value = 0.14
    crown_vor.inputs["Randomness"].default_value = 0.92
    links.new(warp_vec.outputs[1], crown_vor.inputs["Vector"])

    sub_vor = nodes.new("ShaderNodeTexVoronoi")
    sub_vor.location = (-960, 120)
    sub_vor.feature = "F1"
    sub_vor.inputs["Scale"].default_value = 0.65
    sub_vor.inputs["Randomness"].default_value = 0.94
    links.new(warp_vec.outputs[1], sub_vor.inputs["Vector"])

    # Smooth organic multi-octave species variation (spruce stands vs Scots pine vs sunlit birch groves)
    grove_n = nodes.new("ShaderNodeTexNoise")
    grove_n.location = (-960, -60)
    grove_n.inputs["Scale"].default_value = 0.08
    grove_n.inputs["Detail"].default_value = 7.0
    grove_n.inputs["Roughness"].default_value = 0.64
    links.new(geom.outputs["Position"], grove_n.inputs["Vector"])

    # Medium bough clump relief (~1.0-2.0m foliage boughs)
    bough_n = nodes.new("ShaderNodeTexNoise")
    bough_n.location = (-960, -280)
    bough_n.inputs["Scale"].default_value = 1.65
    bough_n.inputs["Detail"].default_value = 8.0
    bough_n.inputs["Roughness"].default_value = 0.74
    links.new(geom.outputs["Position"], bough_n.inputs["Vector"])

    # Fine needle/leaf spray texture
    leaf_n = nodes.new("ShaderNodeTexNoise")
    leaf_n.location = (-960, -500)
    leaf_n.inputs["Scale"].default_value = 14.0
    leaf_n.inputs["Detail"].default_value = 10.0
    leaf_n.inputs["Roughness"].default_value = 0.80
    links.new(geom.outputs["Position"], leaf_n.inputs["Vector"])

    species_fac = _mix_float(nodes, links, 0.45, grove_n.outputs["Fac"], bough_n.outputs["Fac"], loc=(-520, 260))

    # Multi-species Baltic taiga color ramp (#1A3018 spruce -> #2D4C22 pine -> #46692B sunlit birch + moss)
    canopy_ramp = nodes.new("ShaderNodeValToRGB")
    canopy_ramp.location = (-260, 280)
    canopy_ramp.color_ramp.elements[0].position = 0.28
    canopy_ramp.color_ramp.elements[0].color = (0.009, 0.026, 0.008, 1.0)   # Deep Baltic spruce (#1A3018)
    canopy_ramp.color_ramp.elements[1].position = 0.72
    canopy_ramp.color_ramp.elements[1].color = (0.092, 0.155, 0.026, 1.0)   # Sunlit silver-birch crown + warm moss
    e1 = canopy_ramp.color_ramp.elements.new(0.46)
    e1.color = (0.025, 0.068, 0.016, 1.0)                                   # Rich Scots pine (#2D4C22)
    e2 = canopy_ramp.color_ramp.elements.new(0.60)
    e2.color = (0.056, 0.128, 0.024, 1.0)                                   # Bright birch canopy (#46692B)
    links.new(species_fac, canopy_ramp.inputs["Fac"])

    # Darken inter-crown gaps across both stand & individual-tree scales
    crown_dome = _mix_float(
        nodes, links, 0.52,
        _math_op(nodes, links, "SUBTRACT", 1.0, crown_vor.outputs["Distance"], use_clamp=True, loc=(-580, 60)),
        _math_op(nodes, links, "SUBTRACT", 1.0, sub_vor.outputs["Distance"], use_clamp=True, loc=(-580, -40)),
        loc=(-380, 40),
    )
    canopy_lit = _mix_rgba(
        nodes, links,
        _mix_float(nodes, links, 0.35, crown_dome, bough_n.outputs["Fac"], loc=(-220, 40)),
        (0.008, 0.018, 0.006, 1.0),
        canopy_ramp.outputs["Color"],
        loc=(180, 220),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (220, 420)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 2.2
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (540, 200)
    ao_mult.inputs[0].default_value = 0.78
    links.new(canopy_lit, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.36, 0.42, 0.34, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(380, 420)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, bough_n.outputs["Fac"], 0.72, 0.84, loc=(460, -20)), bsdf.inputs["Roughness"])

    ss = get_principled_socket(bsdf, "Subsurface Weight")
    if ss:
        ss.default_value = 0.12

    # 2-stage multi-octave foliage clump bump (final strength 0.55)
    bump_fine = nodes.new("ShaderNodeBump")
    bump_fine.location = (220, -260)
    bump_fine.inputs["Strength"].default_value = 0.32
    bump_fine.inputs["Distance"].default_value = 0.04
    links.new(leaf_n.outputs["Fac"], bump_fine.inputs["Height"])

    clump_h = _mix_float(nodes, links, 0.45, crown_dome, bough_n.outputs["Fac"], loc=(180, -100))
    bump_main = nodes.new("ShaderNodeBump")
    bump_main.location = (540, -220)
    bump_main.inputs["Strength"].default_value = 0.55
    bump_main.inputs["Distance"].default_value = 0.18
    links.new(clump_h, bump_main.inputs["Height"])
    links.new(bump_fine.outputs["Normal"], bump_main.inputs["Normal"])
    links.new(bump_main.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_car_alloy_wheel_material(name="Mat_Car_Alloy_Wheel") -> bpy.types.Material:
    """
    Machined bright gunmetal-silver automotive alloy rim (0 TEX_IMAGE):
    - #B4BAC2, Metallic 0.92, Roughness 0.20, clear-coated diamond-cut sheen + lug-recess AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (940, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (580, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    brush = nodes.new("ShaderNodeTexNoise")
    brush.location = (-540, -80)
    brush.inputs["Scale"].default_value = 85.0
    brush.inputs["Detail"].default_value = 6.0
    brush.inputs["Roughness"].default_value = 0.55
    links.new(tc.outputs["Object"], brush.inputs["Vector"])

    # #B4BAC2 machined automotive alloy linear (~0.44..0.54)
    alloy_col = _mix_rgba(
        nodes, links, brush.outputs["Fac"],
        (0.435, 0.472, 0.520, 1.0),
        (0.525, 0.562, 0.612, 1.0),
        loc=(-140, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.35
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (240, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(alloy_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.38, 0.40, 0.44, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(80, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.92
    links.new(_mix_float(nodes, links, brush.outputs["Fac"], 0.17, 0.23, loc=(220, -20)), bsdf.inputs["Roughness"])

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.35
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.05

    bump = nodes.new("ShaderNodeBump")
    bump.location = (260, -220)
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.002
    links.new(brush.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_car_rubber_tire_material(name="Mat_Car_Rubber_Tire") -> bpy.types.Material:
    """
    Matte vulcanized dark rubber tire (0 TEX_IMAGE):
    - #131518 dark rubber, fine sidewall/tread micro-bump, Roughness 0.84 + wheel-well AO.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (600, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-920, 0)

    grain = nodes.new("ShaderNodeTexNoise")
    grain.location = (-580, 100)
    grain.inputs["Scale"].default_value = 125.0
    grain.inputs["Detail"].default_value = 8.0
    grain.inputs["Roughness"].default_value = 0.78
    links.new(tc.outputs["Object"], grain.inputs["Vector"])

    tread = nodes.new("ShaderNodeTexWave")
    tread.location = (-580, -160)
    tread.wave_type = "BANDS"
    tread.bands_direction = "DIAGONAL"
    tread.inputs["Scale"].default_value = 34.0
    tread.inputs["Distortion"].default_value = 0.4
    links.new(tc.outputs["Object"], tread.inputs["Vector"])

    # #131518 vulcanized dark rubber linear (~0.007..0.016)
    tire_col = _mix_rgba(
        nodes, links, grain.outputs["Fac"],
        (0.007, 0.008, 0.010, 1.0),
        (0.016, 0.018, 0.020, 1.0),
        loc=(-140, 160),
    )

    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-120, 360)
    ao.samples = 4
    ao.inputs["Distance"].default_value = 0.35
    ao_mult = nodes.new("ShaderNodeMix")
    ao_mult.data_type = "RGBA"
    ao_mult.blend_type = "MULTIPLY"
    ao_mult.location = (240, 180)
    ao_mult.inputs[0].default_value = 0.72
    links.new(tire_col, ao_mult.inputs[6])
    links.new(_mix_rgba(nodes, links, ao.outputs["AO"], (0.45, 0.46, 0.48, 1.0), (1.0, 1.0, 1.0, 1.0), loc=(80, 360)), ao_mult.inputs[7])
    links.new(ao_mult.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.0
    links.new(_mix_float(nodes, links, grain.outputs["Fac"], 0.80, 0.88, loc=(220, -20)), bsdf.inputs["Roughness"])

    spec = get_principled_socket(bsdf, "Specular IOR Level")
    if spec:
        spec.default_value = 0.36

    bump_h = _mix_float(nodes, links, 0.40, grain.outputs["Fac"], tread.outputs["Fac"], loc=(20, -180))
    bump = nodes.new("ShaderNodeBump")
    bump.location = (280, -220)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.005
    links.new(bump_h, bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_car_taillight_red_material(name="Mat_Car_Taillight_Red") -> bpy.types.Material:
    """
    Glossy ruby-crimson automotive LED tailbar (0 TEX_IMAGE):
    - #B81218 deep ruby polycarbonate housing, Roughness 0.08, Coat 1.0, subtle optical rib bump.
    - Keyframed diurnal Emission Strength: f1..1120 = 0.45 -> f1380..1440 = 4.80.
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (820, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-520, -160)
    ribs = nodes.new("ShaderNodeTexWave")
    ribs.location = (-240, -160)
    ribs.wave_type = "BANDS"
    ribs.bands_direction = "X"
    ribs.inputs["Scale"].default_value = 65.0
    links.new(tc.outputs["Object"], ribs.inputs["Vector"])

    bsdf.inputs["Base Color"].default_value = (0.18, 0.002, 0.003, 1.0)    # Deep #B81218 ruby-crimson polycarbonate lens (zero AgX salmon washout)
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.52

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 1.0
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.015

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        ec.default_value = (1.0, 0.010, 0.006, 1.0)

    _keyframe_emission_strength(
        mat, bsdf,
        [(1, 0.45), (1120, 0.45), (1260, 1.60), (1310, 3.40), (1380, 4.80), (1440, 4.80)],
    )

    bump = nodes.new("ShaderNodeBump")
    bump.location = (140, -180)
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.002
    links.new(ribs.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_neva_cab_speedo_material(name="Mat_Neva_Cab_Speedo") -> bpy.types.Material:
    """
    Crisp backlit St. Petersburg Metro 'NeVa' ALS-ARS driver console central display (0 TEX_IMAGE):
    - #09141C dark glass LCD (Roughness 0.10, Coat 0.90) locked to Object space so graphics stay
      rigidly fixed to moving metro trains.
    - Procedural glowing red ALS-ARS top speed-limit bar, emerald-green & cyan speed-bar ticks,
      and lower digital segment telemetry grid (Emission Strength 2.8 on lit HUD elements).
    """
    mat = make_clean_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1580, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1180, 0)

    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1540, 0)
    sep_o = nodes.new("ShaderNodeSeparateXYZ")
    sep_o.location = (-1320, 0)
    links.new(tc.outputs["Object"], sep_o.inputs["Vector"])

    # Normalized local screen coordinates (u, v) in [0, 1] locked cleanly to 0.16m x 0.20m NeVa display cadence
    u_raw = _math_op(nodes, links, "ADD", sep_o.outputs["X"], _math_op(nodes, links, "MULTIPLY", sep_o.outputs["Y"], 0.35, loc=(-1100, 120)), loc=(-920, 160))
    u_norm = _math_op(nodes, links, "DIVIDE", _math_op(nodes, links, "FLOORED_MODULO", _math_op(nodes, links, "ADD", u_raw, 0.36, loc=(-760, 160)), 0.16, loc=(-580, 160)), 0.16, loc=(-400, 160))
    v_norm = _math_op(nodes, links, "DIVIDE", _math_op(nodes, links, "FLOORED_MODULO", _math_op(nodes, links, "SUBTRACT", sep_o.outputs["Z"], 1.72, loc=(-760, -80)), 0.20, loc=(-580, -80)), 0.20, loc=(-400, -80))

    comb_uv = nodes.new("ShaderNodeCombineXYZ")
    comb_uv.location = (-200, -260)
    links.new(u_norm, comb_uv.inputs["X"])
    links.new(v_norm, comb_uv.inputs["Y"])

    # 1. Subtle dark-cyan LCD bezel border & grid hairlines
    grid_br = nodes.new("ShaderNodeTexBrick")
    grid_br.location = (20, -480)
    grid_br.offset = 0.0
    grid_br.inputs["Scale"].default_value = 1.0
    grid_br.inputs["Brick Width"].default_value = 0.20
    grid_br.inputs["Row Height"].default_value = 0.16
    grid_br.inputs["Mortar Size"].default_value = 0.010
    grid_br.inputs["Mortar Smooth"].default_value = 0.02
    grid_br.inputs["Color1"].default_value = (0.0, 0.0, 0.0, 1.0)
    grid_br.inputs["Color2"].default_value = (0.0, 0.0, 0.0, 1.0)
    grid_br.inputs["Mortar"].default_value = (1.0, 1.0, 1.0, 1.0)
    links.new(comb_uv.outputs["Vector"], grid_br.inputs["Vector"])

    # 2. Top red ALS-ARS speed-limit bar (v in [0.78..0.90], u in [0.10..0.90] with segmented ticks)
    red_y = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", v_norm, 0.78, loc=(-160, 420)), _math_op(nodes, links, "LESS_THAN", v_norm, 0.90, loc=(-160, 320)), loc=(40, 380))
    red_x = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", u_norm, 0.10, loc=(-160, 220)), _math_op(nodes, links, "LESS_THAN", u_norm, 0.90, loc=(-160, 120)), loc=(40, 180))
    tick_x = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "FLOORED_MODULO", u_norm, 0.10, loc=(-160, 20)), 0.072, loc=(40, 20))
    red_bar = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", red_y, red_x, loc=(220, 340)), tick_x, loc=(380, 320))

    # 3. Central glowing emerald-green speed-bar ticks (left column u in [0.10..0.34], v in [0.28..0.72])
    em_x = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", u_norm, 0.10, loc=(-160, -80)), _math_op(nodes, links, "LESS_THAN", u_norm, 0.34, loc=(-160, -180)), loc=(40, -120))
    em_y = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", v_norm, 0.28, loc=(-160, -280)), _math_op(nodes, links, "LESS_THAN", v_norm, 0.72, loc=(-160, -380)), loc=(40, -320))
    tick_y = _math_op(nodes, links, "LESS_THAN", _math_op(nodes, links, "FLOORED_MODULO", v_norm, 0.062, loc=(40, -220)), 0.038, loc=(220, -220))
    emerald_bars = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", em_x, em_y, loc=(220, -100)), tick_y, loc=(380, -80))

    # 4. Right-center cyan digital telemetry/speed segment readout (u in [0.42..0.90], v in [0.32..0.72])
    seg_br = nodes.new("ShaderNodeTexBrick")
    seg_br.location = (20, -720)
    seg_br.offset = 0.0
    seg_br.inputs["Scale"].default_value = 1.0
    seg_br.inputs["Brick Width"].default_value = 0.14
    seg_br.inputs["Row Height"].default_value = 0.085
    seg_br.inputs["Mortar Size"].default_value = 0.022
    seg_br.inputs["Mortar Smooth"].default_value = 0.02
    seg_br.inputs["Color1"].default_value = (1.0, 1.0, 1.0, 1.0)
    seg_br.inputs["Color2"].default_value = (0.35, 0.35, 0.35, 1.0)
    seg_br.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1.0)
    links.new(comb_uv.outputs["Vector"], seg_br.inputs["Vector"])

    cy_x = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", u_norm, 0.42, loc=(220, -480)), _math_op(nodes, links, "LESS_THAN", u_norm, 0.90, loc=(220, -580)), loc=(380, -500))
    cy_y = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", v_norm, 0.32, loc=(220, -680)), _math_op(nodes, links, "LESS_THAN", v_norm, 0.72, loc=(220, -780)), loc=(380, -660))
    seg_cell = _math_op(nodes, links, "SUBTRACT", 1.0, seg_br.outputs["Fac"], loc=(220, -360))
    cyan_readout = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", cy_x, cy_y, loc=(520, -560)), seg_cell, loc=(660, -520))

    # 5. Bottom amber/cyan status indicator strip (v in [0.09..0.20], u in [0.10..0.90])
    bot_y = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "GREATER_THAN", v_norm, 0.09, loc=(220, 40)), _math_op(nodes, links, "LESS_THAN", v_norm, 0.20, loc=(220, -40)), loc=(380, 40))
    bot_strip = _math_op(nodes, links, "MULTIPLY", _math_op(nodes, links, "MULTIPLY", bot_y, red_x, loc=(520, 100)), tick_x, loc=(660, 100))

    # Compose emission color across dark #09141C LCD glass
    em_c0 = _mix_rgba(nodes, links, grid_br.outputs["Fac"], (0.004, 0.012, 0.020, 1.0), (0.025, 0.085, 0.115, 1.0), loc=(580, 320))
    em_c1 = _mix_rgba(nodes, links, bot_strip, em_c0, (0.95, 0.62, 0.06, 1.0), loc=(760, 260))
    em_c2 = _mix_rgba(nodes, links, cyan_readout, em_c1, (0.05, 0.80, 0.98, 1.0), loc=(880, 180))
    em_c3 = _mix_rgba(nodes, links, emerald_bars, em_c2, (0.04, 0.96, 0.42, 1.0), loc=(960, 100))
    em_col = _mix_rgba(nodes, links, red_bar, em_c3, (1.0, 0.07, 0.05, 1.0), loc=(1020, 20))

    lit_mask = _math_op(
        nodes, links, "MAXIMUM",
        _math_op(nodes, links, "MAXIMUM", red_bar, emerald_bars, loc=(660, -140)),
        _math_op(nodes, links, "MAXIMUM", cyan_readout, bot_strip, loc=(660, -280)),
        use_clamp=True, loc=(840, -180),
    )

    bsdf.inputs["Base Color"].default_value = (0.003, 0.008, 0.013, 1.0)    # Deep #09141C dark LCD glass
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.10

    cw = get_principled_socket(bsdf, "Coat Weight")
    if cw:
        cw.default_value = 0.90
    cr = get_principled_socket(bsdf, "Coat Roughness")
    if cr:
        cr.default_value = 0.02

    ec = get_principled_socket(bsdf, "Emission Color")
    if ec:
        links.new(em_col, ec)
    es = get_principled_socket(bsdf, "Emission Strength")
    if es:
        # 2.8 on lit HUD elements, 0.25 faint dark-cyan grid backlight on dark LCD glass
        links.new(_mix_float(nodes, links, lit_mask, 0.25, 2.80, loc=(980, -200)), es)

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_all_materials() -> dict:
    """Creates and returns the complete dictionary of Lakhta Center materials."""
    materials = {
        "glass": create_glass_material(),
        "concrete_core": create_concrete_material("Mat_Lakhta_Concrete_Core", base_val=0.55, roughness_val=0.72),
        "concrete_slab": create_concrete_material("Mat_Lakhta_Concrete_Slab", base_val=0.48, roughness_val=0.78),
        "concrete_foundation": create_concrete_material("Mat_Lakhta_Foundation_Slab", base_val=0.40, roughness_val=0.85),
        "slurry_wall": create_slurry_wall_material(),
        "rebar": create_rebar_material(),
        "crane_yellow": create_crane_yellow_material(),
        "crane_dark": create_structural_steel_material("Mat_Lakhta_Crane_Dark", metallic_val=0.75, roughness_val=0.45),
        "acs_blue": create_acs_blue_material(),
        "steel_columns": create_structural_steel_material("Mat_Lakhta_Steel_Columns", metallic_val=0.88, roughness_val=0.28),
        "steel_spire": create_spire_steel_material(),
        "spire_louver_glass": create_spire_louver_glass_material(),
        "spire_beacon_slit": create_simple_principled("Mat_Spire_Beacon_Slit", (1.0, 0.98, 0.95, 1.0), roughness=0.2, emission_color=(0.95, 0.97, 1.0, 1.0), emission_strength=8.5),
        "mullion": create_mullion_material(),
        "planetarium": create_planetarium_material(),
        "etfe_membrane": create_etfe_membrane_material(),
        "atrium_clear_glass": create_atrium_clear_glass_material(),
        "beacon": create_aviation_beacon_material(),
        "led_rib": create_led_rib_material(),
        "water_gulf": create_water_material(),
        "embankment": create_embankment_material(),
        "ground": create_site_ground_material(),
        "podium": create_podium_material(),
        "construction_cabin": create_construction_cabin_material(),
        "mfb_interior": create_mfb_interior_material(),
        "mainland": create_mainland_coast_material(),
        "visitor_white_sculpt": create_simple_principled("Mat_Visitor_White_Sculptural", (0.85, 0.86, 0.87, 1.0), roughness=0.22),
        "visitor_light_terrazzo": create_visitor_light_terrazzo_material(),
        "visitor_oak_treads": create_visitor_oak_treads_material(),
        "visitor_dark_slot": create_simple_principled("Mat_Visitor_Dark_Slot", (0.045, 0.048, 0.055, 1.0), metallic=0.28, roughness=0.62),
        "visitor_silver_origami": create_visitor_silver_origami_material(),
        "visitor_foliage_canopy": _build_foliage_canopy_material(
            name="Mat_Visitor_Foliage_Canopy",
            col_shadow=(0.028, 0.056, 0.016, 1.0),
            col_mid=(0.058, 0.102, 0.026, 1.0),
            col_tip=(0.112, 0.155, 0.040, 1.0),
            coarse_scale=1.3,
            fine_scale=18.0,
            bump_strength=0.52,
            ss_weight=0.25,
        ),
        "visitor_tree_bark": create_tree_trunk_bark_material("Mat_Visitor_Tree_Bark"),
        "planetarium_geodesic_seam": create_simple_principled("Mat_Planetarium_Geodesic_Seam", (0.032, 0.035, 0.042, 1.0), metallic=0.75, roughness=0.34),
        "planetarium_collar_bronze": create_simple_principled("Mat_Planetarium_Collar_Bronze", (0.48, 0.34, 0.20, 1.0), metallic=0.55, roughness=0.34),
        "exhibition_cobalt_blue": create_simple_principled("Mat_MFB_Exhibition_Cobalt", (0.022, 0.092, 0.42, 1.0), metallic=0.16, roughness=0.40),
        "visitor_moss_emerald": create_visitor_moss_emerald_material(),
        "visitor_living_wall": create_visitor_living_wall_material(),
        "brass_stanchion": create_simple_principled("Mat_Visitor_Brass_Stanchion", (0.78, 0.58, 0.22, 1.0), metallic=0.95, roughness=0.16),
        "stanchion_navy_rope": create_simple_principled("Mat_Visitor_Navy_Rope", (0.025, 0.048, 0.135, 1.0), roughness=0.78),
        "skybridge_warm_led": create_simple_principled("Mat_Visitor_Skybridge_Warm_LED", (1.0, 0.82, 0.50, 1.0), roughness=0.20, emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=7.0),
        "visitor_voronoi_wall": create_visitor_voronoi_wall_material(),
        "visitor_wood_slat": create_visitor_wood_slat_material(),
        "visitor_wc_tile": create_visitor_wc_tile_material(),
        "visitor_dark_marble": create_visitor_dark_marble_material(),
        "visitor_frosted_glass": create_simple_principled("Mat_Visitor_Frosted_Glass", (0.84, 0.90, 0.92, 1.0), roughness=0.36, transmission=0.82, ior=1.50),
        "visitor_ceramic": create_simple_principled("Mat_Visitor_Ceramic_Sanitary", (0.94, 0.95, 0.96, 1.0), roughness=0.07),
        "visitor_mirror": create_simple_principled("Mat_Visitor_Mirror", (0.86, 0.89, 0.92, 1.0), metallic=0.98, roughness=0.03),
        "visitor_table_led": create_simple_principled("Mat_Visitor_Table_Aqua_LED", (0.02, 0.30, 0.72, 1.0), roughness=0.14, emission_color=(0.03, 0.38, 0.86, 1.0), emission_strength=2.0),
        "visitor_tactile_yellow": create_simple_principled("Mat_Visitor_Tactile_Yellow", (0.92, 0.74, 0.08, 1.0), roughness=0.55),
        "planetarium_carpet": create_simple_principled("Mat_Planetarium_Carpet", (0.08, 0.085, 0.095, 1.0), roughness=0.88),
        "planetarium_seat": create_simple_principled("Mat_Planetarium_Seat", (0.14, 0.145, 0.16, 1.0), roughness=0.82),
        "promenade_granite": create_promenade_granite_material(),
        "promenade_lawn": create_promenade_lawn_material(),
        "plaza_warm_led": create_simple_principled("Mat_Plaza_Warm_Flush_LED", (1.0, 0.76, 0.38, 1.0), roughness=0.25, emission_color=(1.0, 0.72, 0.32, 1.0), emission_strength=0.0),
        "promenade_blue_led": create_simple_principled("Mat_Promenade_Blue_Accent_LED", (1.0, 0.68, 0.26, 1.0), roughness=0.18, emission_color=(1.0, 0.62, 0.20, 1.0), emission_strength=0.0),
        "osm_city_building": create_osm_city_building_material(),
        "road_asphalt": create_road_asphalt_material(),
        "exposed_aggregate_concrete": create_exposed_aggregate_concrete_material(),
        "waterfront_granite": create_waterfront_granite_material(),
        "street_lamp_warm": create_street_lamp_warm_material(),
        "brushed_stainless": create_brushed_stainless_material(),
        "hall_acoustic_panel": create_hall_acoustic_panel_material(),
        "hall_velvet_seat": create_hall_velvet_seat_material(),
        "hall_stage_podium": create_hall_stage_podium_material(),
        "hall_rigging_steel": create_hall_rigging_steel_material(),
        "planetarium_dome_screen": create_planetarium_dome_screen_material(),
        "fireproof_steel": create_fireproof_steel_material(),
        "tunnel_concrete": create_tunnel_concrete_material(),
        "watermist_pipe_red": create_watermist_pipe_red_material(),
        "schindler_port_panel": create_schindler_port_panel_material(),
        "structural_glass_fin": create_structural_glass_fin_material(),
        "catwalk_grating_steel": create_catwalk_grating_steel_material(),
        "exit_sign_green": create_exit_sign_green_material(),
        "mfb_perforated_roof": create_mfb_perforated_roof_material(),
        "fluted_corner_alu": create_fluted_corner_alu_material(),
        "plaza_prism_skylight": create_plaza_prism_skylight_material(),
        "east_pavilion_stone": create_east_pavilion_stone_material(),
        "gulf_water": create_gulf_water_material(),
        "razliv_water": create_razliv_water_material(),
        "primorsky_brick_warm": create_primorsky_brick_warm_material(),
        "primorsky_porcelain_cream": create_primorsky_porcelain_cream_material(),
        "primorsky_porcelain_grey": create_primorsky_porcelain_grey_material(),
        "spb_roof_zinc_green": create_spb_roof_zinc_green_material(),
        "spb_roof_terracotta_slate": create_spb_roof_terracotta_slate_material(),
        "cottage_wall_wood": create_cottage_wall_wood_material(),
        "cottage_roof_slate": create_cottage_roof_slate_material(),
        "kz2_curtain_wall": create_kz2_curtain_wall_material(),
        "kz2_diagrid_skylight": create_kz2_diagrid_skylight_material(),
        "highway_acoustic_screen": create_highway_acoustic_screen_material(),
        "plaza_granite_radial": create_plaza_granite_radial_material(),
        "sandy_beach": create_sandy_beach_material(),
        "breakwater_boulder": create_breakwater_boulder_material(),
        "baltic_pine_foliage": create_baltic_pine_foliage_material(),
        "baltic_birch_foliage": create_baltic_birch_foliage_material(),
        "wetland_reed_foliage": create_wetland_reed_foliage_material(),
        "tree_trunk_bark": create_tree_trunk_bark_material(),
        "gazprom_arena_glow": create_gazprom_arena_glow_material(),
        "gazprom_etfe_membrane": create_gazprom_etfe_membrane_material(),
        "gazprom_hull_belly": create_gazprom_hull_belly_material(),
        "gazprom_mast_steel": create_gazprom_mast_steel_material(),
        "gazprom_lunette_glass": create_gazprom_lunette_glass_material(),
        "gazprom_nikolsky_stone": create_gazprom_nikolsky_stone_material(),
        "gazprom_nikolsky_window_glass": create_gazprom_nikolsky_window_glass_material(),
        "gazprom_sign_blue": create_gazprom_sign_blue_material(),
        "gazprom_sign_white_glow": create_gazprom_sign_white_glow_material(),
        "gazprom_led_ribbon": create_gazprom_led_ribbon_material(),
        "gazprom_jumbotron_screen": create_gazprom_jumbotron_screen_material(),
        "gazprom_vip_lounge_glass": create_gazprom_vip_lounge_glass_material(),
        "gazprom_goal_net": create_gazprom_goal_net_material(),
        "gazprom_interior_truss_white": create_gazprom_interior_truss_white_material(),
        "gazprom_aisle_concrete": create_gazprom_aisle_concrete_material(),
        "gazprom_pitch_apron": create_gazprom_pitch_apron_material(),
        "gazprom_dugout_glass": create_gazprom_dugout_glass_material(),
        "gazprom_kirov_bronze": create_gazprom_kirov_bronze_material(),
        "gazprom_kirov_granite": create_gazprom_kirov_granite_material(),
        "gazprom_podium_asphalt": create_gazprom_podium_asphalt_material(),
        "piterland_dome": create_piterland_dome_material(),
        "waterfront_step_cove_led": create_waterfront_step_cove_led_material(),
        "railway_ballast": create_railway_ballast_material(),
        "urban_ground_distant": create_urban_ground_distant_material(),
        "harbor_reclamation_gravel": create_harbor_reclamation_gravel_material(),
        "terrain_biome_grass": create_terrain_biome_grass_material(),
        "terrain_biome_forest_floor": create_terrain_biome_forest_floor_material(),
        "brick_industrial_tpk": create_brick_industrial_tpk_material(),
        "travertine_warm": create_travertine_warm_material(),
        "aluminum_louver": create_aluminum_louver_material(),
        "flag_russia_tricolor": create_flag_russia_tricolor_material(),
        "flag_empire_tricolor": create_flag_empire_tricolor_material(),
        "flag_ussr_emblem": create_flag_ussr_emblem_material(),
        "phytowall_living_green": create_phytowall_living_green_material(),
        "perforated_champagne_triangle": create_perforated_champagne_triangle_material(),
        "outrigger_dark_louver": create_outrigger_dark_louver_material(),
        "liebherr_yellow": create_liebherr_yellow_material(),
        "liebherr_hazard_stripe": create_liebherr_hazard_stripe_material(),
        "peri_acs_red": create_peri_acs_red_material(),
        "machined_guide_rail_steel": create_machined_guide_rail_steel_material(),
        "cast_aluminum_bracket": create_cast_aluminum_bracket_material(),
        "histar_primer_steel": create_histar_primer_steel_material(),
        "tmd_mass_gold_steel": create_tmd_mass_gold_steel_material(),
        "hvac_insulated_duct": create_hvac_insulated_duct_material(),
        "outrigger_glass": create_outrigger_glass_material(),
        "spire_perforated_mesh": create_spire_perforated_mesh_material(),
        "begovaya_metro_glass": create_begovaya_metro_glass_material(),
        "begovaya_metro_green_led": create_begovaya_metro_green_led_material(),
        "park300_granite_warm": create_park300_granite_warm_material(),
        "park300_fountain_water": create_park300_fountain_water_material(),
        "park300_beach_sand": create_park300_beach_sand_material(),
        "gazprom_arena_saucer": create_gazprom_arena_saucer_material(),
        "zsd_concrete_pylon": create_zsd_concrete_pylon_material(),
        "zsd_stay_cable": create_zsd_stay_cable_material(),
        "yakhtenny_gold_rail": create_yakhtenny_gold_rail_material(),
        "begovaya_sign_bg_emerald": create_begovaya_sign_bg_emerald_material(),
        "crosswalk_white_paint": create_crosswalk_white_paint_material(),
        "tram_rails_steel": create_tram_rails_steel_material(),
        "gazprom_pitch_turf": create_gazprom_pitch_turf_material(),
        "gazprom_bowl_blue": create_gazprom_bowl_blue_material(),
        "park300_shore_boulder": create_park300_shore_boulder_material(),
        "rzd_lastochka_silver": create_rzd_lastochka_silver_material(),
        "rzd_lastochka_red": create_rzd_lastochka_red_material(),
        "rzd_lastochka_cabin_glass": create_rzd_lastochka_cabin_glass_material(),
        "piterland_etfe_glow": create_piterland_etfe_glow_material(),
        "atlantic_curtain_blue": create_atlantic_curtain_blue_material(),
        "courtyard_playground_warm": create_courtyard_playground_warm_material(),
        "olgino_window_warm": create_olgino_window_warm_material(),
        "house_clapboard_siding": create_house_clapboard_siding_material(),
        "piterland_cladding_ribbed": create_piterland_cladding_ribbed_material(),
        "pedestrian_apparel": create_pedestrian_apparel_material(),
        "water_wake_foam": create_water_wake_foam_material(),
        "metro_tunnel_tubbing": create_metro_tunnel_tubbing_material(),
        "metro_tunnel_wet_invert": create_metro_tunnel_wet_invert_material(),
        "metro_tunnel_concrete_bed": create_metro_tunnel_concrete_bed_material(),
        "metro_steel_rail": create_metro_steel_rail_material(),
        "metro_third_rail_cover": create_metro_third_rail_cover_material(),
        "metro_begovaya_orange": create_metro_begovaya_orange_material(),
        "metro_begovaya_ceiling_blue": create_metro_begovaya_ceiling_blue_material(),
        "metro_zenit_blue": create_metro_zenit_blue_material(),
        "metro_zenit_ceiling_white": create_metro_zenit_ceiling_white_material(),
        "metro_spb_logo_blue": create_metro_spb_logo_blue_material(),
        "metro_cube_matte_white": create_metro_cube_matte_white_material(),
        "metro_concrete_threshold_matte": create_metro_concrete_threshold_matte_material(),
        "metro_chrome_mirror": create_metro_chrome_mirror_material(),
        "metro_floor_granite_polished": create_metro_floor_granite_polished_material(),
        "metro_floor_granite_black": create_metro_floor_granite_black_material(),
        "metro_floor_granite_ochre": create_metro_floor_granite_ochre_material(),
        "metro_psd_glass": create_metro_psd_glass_material(),
        "metro_psd_dark_glass": create_metro_psd_dark_glass_material(),
        "metro_line_map_white": create_metro_line_map_white_material(),
        "metro_train_green": create_metro_train_green_material(),
        "metro_train_graphite": create_metro_train_graphite_material(),
        "metro_train_black_band": create_metro_train_black_band_material(),
        "metro_train_glass_tinted": create_metro_train_glass_tinted_material(),
        "metro_train_white": create_metro_train_white_material(),
        "metro_train_seat_blue": create_metro_train_seat_blue_material(),
        "metro_salon_floor_grey": create_metro_salon_floor_grey_material(),
        "metro_salon_floor_doorzone": create_metro_salon_floor_doorzone_material(),
        "metro_salon_wall_cream": create_metro_salon_wall_cream_material(),
        "metro_salon_ceiling_metal": create_metro_salon_ceiling_metal_material(),
        "metro_salon_windscreen_bronze": create_metro_salon_windscreen_bronze_material(),
        "metro_salon_diffuser_led": create_metro_salon_diffuser_led_material(),
        "metro_salon_door_orange_edge": create_metro_salon_door_orange_edge_material(),
        "metro_salon_info_display": create_metro_salon_info_display_material(),
        "metro_cab_console_mfd": create_metro_cab_console_mfd_material(),
        "metro_salon_brass_trim": create_metro_salon_brass_trim_material(),
        "metro_begovaya_mural_red": create_metro_begovaya_mural_red_material(),
        "metro_fire_cabinet_red": create_metro_fire_cabinet_red_material(),
        "metro_tunnel_led": create_simple_principled("Mat_Metro_Tunnel_LED", (0.96, 0.98, 1.0, 1.0), roughness=0.18, emission_color=(0.94, 0.97, 1.0, 1.0), emission_strength=6.5),
        "metro_exit_green_led": create_simple_principled("Mat_Metro_Exit_Green_LED", (0.0, 0.43, 0.08, 1.0), roughness=0.22, emission_color=(0.0, 0.52, 0.10, 1.0), emission_strength=5.5),
        "metro_signal_green": create_simple_principled("Mat_Metro_Signal_Green", (0.02, 0.72, 0.16, 1.0), roughness=0.14, emission_color=(0.04, 0.95, 0.22, 1.0), emission_strength=14.0),
        "metro_signal_red": create_simple_principled("Mat_Metro_Signal_Red", (0.78, 0.03, 0.02, 1.0), roughness=0.14, emission_color=(1.0, 0.05, 0.03, 1.0), emission_strength=14.0),
        "metro_signal_amber": create_simple_principled("Mat_Metro_Signal_Amber", (0.85, 0.48, 0.02, 1.0), roughness=0.14, emission_color=(1.0, 0.60, 0.04, 1.0), emission_strength=12.0),
        "metro_fire_pipe_red": create_metro_fire_pipe_red_material(),
        "metro_cable_jacket": create_metro_cable_jacket_material(),
        "metro_train_headlight": create_simple_principled("Mat_Metro_Train_Headlight", (1.0, 0.98, 0.94, 1.0), roughness=0.08, emission_color=(1.0, 0.97, 0.91, 1.0), emission_strength=22.0),
        "metro_train_salon_warm": create_metro_train_salon_warm_material(),
        "arena_int_stainless": create_arena_int_stainless_material(),
        "arena_int_canopy_glass": create_arena_int_canopy_glass_material(),
        "arena_int_clear_glass": create_arena_int_clear_glass_material(),
        "arena_int_fanid_blue": create_arena_int_fanid_blue_material(),
        "arena_int_xray_body": create_arena_int_xray_body_material(),
        "arena_int_detector_grey": create_arena_int_detector_grey_material(),
        "arena_int_foyer_navy": create_arena_int_foyer_navy_material(),
        "arena_int_foyer_tile": create_arena_int_foyer_tile_material(),
        "arena_int_slate_tile": create_arena_int_slate_tile_material(),
        "arena_int_tactile_orange": create_arena_int_tactile_orange_material(),
        "arena_int_subway_cobalt": create_arena_int_subway_cobalt_material(),
        "arena_int_buffet_resin": create_arena_int_buffet_resin_material(),
        "arena_int_grilyato_white": create_arena_int_grilyato_white_material(),
        "arena_int_grilyato_black": create_arena_int_grilyato_black_material(),
        "arena_int_vip_walnut": create_arena_int_vip_walnut_material(),
        "arena_int_vip_velvet": create_arena_int_vip_velvet_material(),
        "arena_int_vip_carpet": create_arena_int_vip_carpet_material(),
        "arena_int_vip_wall_grey": create_arena_int_vip_wall_grey_material(),
        "arena_int_tunnel_teal": create_arena_int_tunnel_teal_material(),
        "arena_int_tunnel_floor": create_arena_int_tunnel_floor_material(),
        "arena_int_led_white": create_arena_int_led_white_material(),
        "arena_int_led_sign_blue": create_arena_int_led_sign_blue_material(),
        "arena_int_led_green": create_arena_int_led_green_material(),
        "arena_int_led_red": create_arena_int_led_red_material(),
        "piterland_etfe_pillow": create_piterland_etfe_pillow_material(),
        "piterland_glulam_timber": create_piterland_glulam_timber_material(),
        "piterland_frigate_oak": create_piterland_frigate_oak_material(),
        "piterland_pool_water": create_piterland_pool_water_material(),
        "piterland_pool_deck": create_piterland_pool_deck_material(),
        "piterland_slide_blue": create_piterland_slide_blue_material(),
        "piterland_slide_orange": create_piterland_slide_orange_material(),
        "piterland_slide_emerald": create_piterland_slide_emerald_material(),
        "piterland_slide_red": create_piterland_slide_red_material(),
        "piterland_slide_lime": create_piterland_slide_lime_material(),
        "piterland_palm_frond": create_piterland_palm_frond_material(),
        "park300_rapakivi_granite": create_park300_rapakivi_granite_material(),
        "park300_fountain_spray": create_park300_fountain_spray_material(),
        "park300_boulder_pink": create_park300_boulder_pink_material(),
        "park300_shore_foam": create_park300_shore_foam_material(),
        "flagpier_mirror_glass": create_flagpier_mirror_glass_material(),
        "flagpier_blue_led": create_flagpier_blue_led_material(),
        "flagstock_warm_garland": create_flagstock_warm_garland_material(),
        "yakhtenny_red_bikelane": create_yakhtenny_red_bikelane_material(),
        "living_sea_wake_foam": create_living_sea_wake_foam_material(),
        "living_seagull_white": create_living_seagull_white_material(),
        "living_flower_bloom": create_living_flower_bloom_material(),
        "living_umbrella_stripe": create_living_umbrella_stripe_material(),
        "living_bike_frame": create_living_bike_frame_material(),
        "living_meteor_hull": create_living_meteor_hull_material(),
        "lakhta_int_phytowall_leaf": create_lakhta_int_phytowall_leaf_material(),
        "lakhta_int_olive_foliage": create_lakhta_int_olive_foliage_material(),
        "lakhta_int_lace_chrome": create_lakhta_int_lace_chrome_material(),
        "lakhta_int_emperador_marble": create_lakhta_int_emperador_marble_material(),
        "lakhta_int_ivory_marble": create_lakhta_int_ivory_marble_material(),
        "lakhta_int_champagne_bronze": create_lakhta_int_champagne_bronze_material(),
        "lakhta_int_corian_white": create_lakhta_int_corian_white_material(),
        "lakhta_int_model_map_glow": create_lakhta_int_model_map_glow_material(),
        "lakhta_int_obs_core_tri": create_lakhta_int_obs_core_tri_material(),
        "lakhta_int_obs_floor_tri": create_lakhta_int_obs_floor_tri_material(),
        "lakhta_int_post_blue": create_lakhta_int_post_blue_material(),
        "lakhta_int_smoked_glass": create_lakhta_int_smoked_glass_material(),
        "lakhta_int_planetarium_cosmos": create_lakhta_int_planetarium_cosmos_material(),
        "lakhta_int_planetarium_seat": create_lakhta_int_planetarium_seat_material(),
        "hercules_striped_granite": create_hercules_striped_granite_material(),
        "hercules_lighthouse_timber": create_hercules_lighthouse_timber_material(),
        "hercules_crane_yellow": create_hercules_crane_yellow_material(),
        "atlantic_podium_cream": create_atlantic_podium_cream_material(),
        "atlantic_crown_glow": create_atlantic_crown_glow_material(),
        "courtyard_epdm_red": create_courtyard_epdm_red_material(),
        "courtyard_epdm_green": create_courtyard_epdm_green_material(),
        "station_granite_red": create_station_granite_red_material(),
        "atrium_corian_white": create_atrium_corian_white_material(),
        "atrium_ivy_mound": create_atrium_ivy_mound_material(),
        "atrium_pebble_gravel": create_atrium_pebble_gravel_material(),
        "atrium_smoked_glass": create_atrium_smoked_glass_material(),
        "lakhta_plaza_ribbon_white": create_lakhta_plaza_ribbon_white_material(),
        "lakhta_plaza_charcoal_porcelain": create_lakhta_plaza_charcoal_porcelain_material(),
        "metro_zenit_concrete_pier": create_metro_zenit_concrete_pier_material(),
        "metro_green_glass": create_metro_green_glass_material(),
        "nordic_birch_bark": create_nordic_birch_bark_material(),
        "trivetra_ivory_porcelain": create_trivetra_ivory_porcelain_material(),
        "trivetra_sage_accent": create_trivetra_sage_accent_material(),
        "trivetra_greige_porcelain": create_trivetra_greige_porcelain_material(),
        "trivetra_gabion_stone": create_trivetra_gabion_stone_material(),
        "tinkoff_drum_composite": create_tinkoff_drum_composite_material(),
        "tinkoff_visor_charcoal": create_tinkoff_visor_charcoal_material(),
        "tinkoff_marquee_glow": create_tinkoff_marquee_glow_material(),
        "primorsky_terracotta_paver": create_primorsky_terracotta_paver_material(),
        "spb_ped_sign_neonyellow": create_spb_ped_sign_neonyellow_material(),
        "victory_fountain_granite": create_victory_fountain_granite_material(),
        "victory_rotunda_plaster": create_victory_rotunda_plaster_material(),
        "victory_verdigris_copper": create_victory_verdigris_copper_material(),
        "victory_pond_water": create_victory_pond_water_material(),
        "krestovsky_larsen_oxide": create_krestovsky_larsen_oxide_material(),
        "krestovsky_seawall_concrete": create_krestovsky_seawall_concrete_material(),
        "krestovsky_heritage_iron": create_krestovsky_heritage_iron_material(),
        "krestovsky_lamp_globe": create_krestovsky_lamp_globe_material(),
        "spire_brushed_steel": create_spire_brushed_steel_material(),
        "spire_beacon_slot": create_spire_beacon_slot_material(),
        "passage_patina_graphite": create_passage_patina_graphite_material(),
        "passage_boucle_stone": create_passage_boucle_stone_material(),
        "office_acoustic_felt": create_office_acoustic_felt_material(),
        "office_gazprom_coffer_blue": create_office_gazprom_coffer_blue_material(),
        "office_baffle_led_3500k": create_office_baffle_led_3500k_material(),
        "park_gravel_otsev": create_park_gravel_otsev_material(),
        "yuntolovo_forest_canopy": create_yuntolovo_forest_canopy_material(),
        "car_alloy_wheel": create_car_alloy_wheel_material(),
        "car_rubber_tire": create_car_rubber_tire_material(),
        "car_taillight_red": create_car_taillight_red_material(),
        "neva_cab_speedo": create_neva_cab_speedo_material(),
    }
    _upgrade_materials_to_real_pbr(materials)
    return materials


# ==============================================================================
# STAGE 1 REAL PHOTO PBR TEXTURE ENGINE (2K CC0 Poly Haven Triplanar Anti-Tiling)
# ==============================================================================

_PBR_TEX_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textures_pbr")


def _load_pbr_img(set_name: str, channel: str, colorspace: str):
    """Loads each real 2K PBR map from `textures_pbr/<set_name>/<channel>.(jpg|png)` EXACTLY ONCE (deduplicated by unique name)."""
    img_name = f"PBR_{set_name}_{channel}"
    existing = bpy.data.images.get(img_name)
    if existing is not None:
        return existing
    set_dir = os.path.join(_PBR_TEX_ROOT, set_name)
    found = None
    for ext in ("jpg", "png"):
        cand = os.path.join(set_dir, f"{channel}.{ext}")
        if os.path.isfile(cand) and os.path.getsize(cand) > 10000:
            found = cand
            break
    if not found:
        return None
    img = bpy.data.images.load(found, check_existing=True)
    img.name = img_name
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    return img


def _apply_real_pbr_to_mat(
    mat,
    set_name: str,
    tile_m: float = 6.0,
    tint_rgb=None,
    tint_fac: float = 0.28,
    val_mult: float = 1.0,
    normal_strength: float = 0.60,
    rough_min: float = 0.35,
    rough_max: float = 0.92,
    macro_breakup: float = 0.24,
    blend_existing_color: bool = False,
    wet_shore_z: float = None,
    metallic_override: float = None,
    bump_distance: float = 0.035,
):
    """
    Upgrades an existing Principled BSDF material to real 2K CC0 photo PBR textures using
    world-space meter-scaled Triplanar BOX projection + large-scale anti-tiling macro breakup.
    Preserves all existing Emission / keyframed day-night animations untouched!
    """
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return False
    # Never double-apply PBR nodes if already upgraded
    if any(n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("PBR_") for n in mat.node_tree.nodes):
        return False
    img_col = _load_pbr_img(set_name, "color", "sRGB")
    img_nor = _load_pbr_img(set_name, "normal", "Non-Color")
    img_rgh = _load_pbr_img(set_name, "roughness", "Non-Color")
    if img_col is None:
        return False

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False
    if metallic_override is not None:
        met_in = get_principled_socket(bsdf, "Metallic")
        if met_in is not None and not met_in.is_linked:
            met_in.default_value = float(metallic_override)

    # World-space meter-scaled triplanar coordinates (zero UV stretching on procedural BMesh city!)
    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1350, -520)

    v_scale = nodes.new("ShaderNodeVectorMath")
    v_scale.operation = "SCALE"
    v_scale.location = (-1120, -520)
    v_scale.inputs["Scale"].default_value = 1.0 / max(0.25, float(tile_m))
    links.new(geom.outputs["Position"], v_scale.inputs[0])

    # Color (Albedo) Image Texture — Dual-Scale Triplanar BOX projection (Micro photo detail + Rotated Macro 6.5x photo layer so textures stay 100% real from BOTH 3m AND 350m drone altitude!)
    tex_col = nodes.new("ShaderNodeTexImage")
    tex_col.image = img_col
    tex_col.projection = "BOX"
    tex_col.projection_blend = 0.25
    tex_col.location = (-860, -340)
    links.new(v_scale.outputs["Vector"], tex_col.inputs["Vector"])
    col_soc = tex_col.outputs["Color"]

    # Linear-safe Dual-Scale 2K Photo Modulation (NEVER uses linear OVERLAY which crushes dark sRGB-decoded photos to black!)
    # Samples rotated 37-deg macro 2K photo, normalizes luminance around 1.0 (0.58..1.42), and MULTIPLIES onto crisp micro 2K photo.
    _dual_scale_sets = {
        "beach_sand": ("beach_sand", 5.8, 0.42),
        "baltic_fine_sand": ("baltic_fine_sand", 5.6, 0.36),
        "granite_light": ("concrete_raw", 4.6, 0.32),
        "plaza_concrete_pale": ("concrete_raw", 5.2, 0.24),
        "granite_dark": ("concrete_raw", 4.8, 0.30),
        "paver_stone": ("concrete_raw", 5.2, 0.32),
        "park_grass": ("forest_ground", 6.2, 0.44),
        "park_meadow_grass": ("forest_ground", 5.8, 0.44),
        "stadium_turf": ("forest_ground", 6.4, 0.46),
        "asphalt_road": ("concrete_raw", 5.2, 0.28),
        "urban_ground": ("concrete_raw", 5.4, 0.32),
    }
    macro_tex_rgh_soc = None
    if set_name in _dual_scale_sets and not blend_existing_color:
        _mac_set, _mac_mult, _mac_amp = _dual_scale_sets[set_name]
        _img_mac_col = _load_pbr_img(_mac_set, "color", "sRGB")
        if _img_mac_col is not None:
            mp_mac = nodes.new("ShaderNodeMapping")
            mp_mac.location = (-1120, -240)
            mp_mac.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(37.0))
            _ms = 1.0 / max(1.0, float(tile_m) * _mac_mult)
            mp_mac.inputs["Scale"].default_value = (_ms, _ms, _ms)
            links.new(geom.outputs["Position"], mp_mac.inputs["Vector"])

            tex_mac = nodes.new("ShaderNodeTexImage")
            tex_mac.image = _img_mac_col
            tex_mac.projection = "BOX"
            tex_mac.projection_blend = 0.28
            tex_mac.location = (-860, -140)
            links.new(mp_mac.outputs["Vector"], tex_mac.inputs["Vector"])

            bw_mac = nodes.new("ShaderNodeRGBToBW")
            bw_mac.location = (-720, -140)
            links.new(tex_mac.outputs["Color"], bw_mac.inputs["Color"])

            mr_mac = nodes.new("ShaderNodeMapRange")
            mr_mac.clamp = True
            mr_mac.location = (-580, -140)
            mr_mac.inputs["From Min"].default_value = 0.06
            mr_mac.inputs["From Max"].default_value = 0.36
            mr_mac.inputs["To Min"].default_value = max(0.50, 1.0 - float(_mac_amp))
            mr_mac.inputs["To Max"].default_value = min(1.50, 1.0 + float(_mac_amp))
            links.new(bw_mac.outputs["Val"], mr_mac.inputs["Value"])

            mx_ds = nodes.new("ShaderNodeMix")
            mx_ds.data_type = "RGBA"
            mx_ds.blend_type = "MULTIPLY"
            mx_ds.clamp_factor = True
            mx_ds.location = (-440, -320)
            mx_ds.inputs["Factor"].default_value = 1.0
            links.new(col_soc, mx_ds.inputs[6])
            links.new(mr_mac.outputs["Result"], mx_ds.inputs[7])
            col_soc = mx_ds.outputs[2]

            _img_mac_rgh = _load_pbr_img(_mac_set, "roughness", "Non-Color")
            if _img_mac_rgh is not None:
                tex_mr = nodes.new("ShaderNodeTexImage")
                tex_mr.image = _img_mac_rgh
                tex_mr.projection = "BOX"
                tex_mr.projection_blend = 0.28
                tex_mr.location = (-860, -480)
                links.new(mp_mac.outputs["Vector"], tex_mr.inputs["Vector"])
                macro_tex_rgh_soc = tex_mr.outputs["Color"]

    # Luminance-preserving photographic color calibration (ZERO opaque MIX fog on ground/stone sets!)
    _photo_ground_hsv = {
        "beach_sand": (0.504, 0.72, 1.82, (1.10, 1.03, 0.88)),
        "baltic_fine_sand": (0.502, 0.62, 1.96, (1.10, 1.04, 0.90)),
        "granite_light": (0.500, 0.16, 1.88, (1.02, 1.04, 1.07)),
        "plaza_concrete_pale": (0.500, 0.22, 1.52, (1.04, 1.04, 1.05)),
        "granite_dark": (0.500, 0.22, 1.18, (0.94, 0.96, 1.00)),
        "paver_stone": (0.500, 0.28, 1.68, (1.02, 1.02, 1.04)),
        "stadium_turf": (0.562, 1.72, 1.38, (0.76, 1.26, 0.56)),
        "park_meadow_grass": (0.556, 1.62, 1.34, (0.82, 1.24, 0.56)),
        "park_grass": (0.558, 1.62, 1.34, (0.78, 1.22, 0.58)),
    }
    if set_name in _photo_ground_hsv and not blend_existing_color:
        _ph_h, _ph_s, _ph_v, _ph_m = _photo_ground_hsv[set_name]
        hsv_p = nodes.new("ShaderNodeHueSaturation")
        hsv_p.location = (-360, -300)
        hsv_p.inputs["Hue"].default_value = float(_ph_h)
        hsv_p.inputs["Saturation"].default_value = float(_ph_s)
        hsv_p.inputs["Value"].default_value = float(_ph_v) * float(val_mult)
        links.new(col_soc, hsv_p.inputs["Color"])
        mx_pm = nodes.new("ShaderNodeMix")
        mx_pm.data_type = "RGBA"
        mx_pm.blend_type = "MULTIPLY"
        mx_pm.clamp_factor = True
        mx_pm.location = (-220, -300)
        mx_pm.inputs["Factor"].default_value = 1.0
        links.new(hsv_p.outputs["Color"], mx_pm.inputs[6])
        mx_pm.inputs[7].default_value = (_ph_m[0], _ph_m[1], _ph_m[2], 1.0)
        col_soc = mx_pm.outputs[2]
    else:
        # Optional St. Petersburg architectural color tint calibration
        if tint_rgb is not None and tint_fac > 0.001:
            mx_t = nodes.new("ShaderNodeMix")
            mx_t.data_type = "RGBA"
            mx_t.blend_type = "MIX"
            mx_t.clamp_factor = True
            mx_t.location = (-540, -300)
            mx_t.inputs["Factor"].default_value = float(tint_fac)
            links.new(col_soc, mx_t.inputs[6])
            mx_t.inputs[7].default_value = (tint_rgb[0], tint_rgb[1], tint_rgb[2], 1.0)
            col_soc = mx_t.outputs[2]

        # Exposure / value calibration (prevents washed-out asphalt or overly bright roofs under AgX)
        if abs(val_mult - 1.0) > 0.01:
            hsv = nodes.new("ShaderNodeHueSaturation")
            hsv.location = (-360, -300)
            hsv.inputs["Value"].default_value = float(val_mult)
            links.new(col_soc, hsv.inputs["Color"])
            col_soc = hsv.outputs["Color"]

    # Large-scale organic anti-tiling macro modulation (eliminates repeating tiles from 2.2 km satellite view!)
    if macro_breakup > 0.01:
        mac_n = nodes.new("ShaderNodeTexNoise")
        mac_n.location = (-860, -90)
        mac_n.inputs["Scale"].default_value = 0.018
        mac_n.inputs["Detail"].default_value = 4.5
        mac_n.inputs["Roughness"].default_value = 0.62
        links.new(geom.outputs["Position"], mac_n.inputs["Vector"])

        mr_m = nodes.new("ShaderNodeMapRange")
        mr_m.clamp = True
        mr_m.location = (-640, -90)
        mr_m.inputs["From Min"].default_value = 0.22
        mr_m.inputs["From Max"].default_value = 0.78
        mr_m.inputs["To Min"].default_value = max(0.45, 1.0 - macro_breakup)
        mr_m.inputs["To Max"].default_value = min(1.35, 1.0 + macro_breakup * 0.55)
        links.new(mac_n.outputs["Fac"], mr_m.inputs["Value"])

        # Organic sun-dappled mowed summer park grass modulation (real golden-straw dry summer patches, crisp mowing stripes & lush shade!)
        if set_name in ("park_grass", "stadium_turf", "park_meadow_grass"):
            n_g1 = nodes.new("ShaderNodeTexNoise")
            n_g1.location = (-860, 260)
            n_g1.inputs["Scale"].default_value = 0.045
            n_g1.inputs["Detail"].default_value = 7.5
            n_g1.inputs["Roughness"].default_value = 0.72
            links.new(geom.outputs["Position"], n_g1.inputs["Vector"])

            n_g2 = nodes.new("ShaderNodeTexNoise")
            n_g2.location = (-860, 420)
            n_g2.inputs["Scale"].default_value = 0.22
            n_g2.inputs["Detail"].default_value = 6.5
            n_g2.inputs["Roughness"].default_value = 0.76
            links.new(geom.outputs["Position"], n_g2.inputs["Vector"])

            w_mow = nodes.new("ShaderNodeTexWave")
            w_mow.wave_type = "BANDS"
            w_mow.bands_direction = "X"
            w_mow.location = (-860, 580)
            w_mow.inputs["Scale"].default_value = 0.14
            w_mow.inputs["Distortion"].default_value = 0.28
            links.new(geom.outputs["Position"], w_mow.inputs["Vector"])

            g_ramp = nodes.new("ShaderNodeValToRGB")
            g_ramp.location = (-580, 320)
            g_ramp.color_ramp.elements[0].position = 0.26
            g_ramp.color_ramp.elements[0].color = (0.48, 0.74, 0.44, 1.0)
            g_ramp.color_ramp.elements[1].position = 0.74
            g_ramp.color_ramp.elements[1].color = (1.58, 1.28, 0.64, 1.0)
            g_mid = g_ramp.color_ramp.elements.new(0.50)
            g_mid.color = (0.94, 1.04, 0.86, 1.0)
            mx_gn = nodes.new("ShaderNodeMix"); mx_gn.data_type = "FLOAT"; mx_gn.location = (-700, 320)
            mx_gn.inputs[0].default_value = 0.42
            links.new(n_g1.outputs["Fac"], mx_gn.inputs[2])
            links.new(n_g2.outputs["Fac"], mx_gn.inputs[3])
            links.new(mx_gn.outputs[0], g_ramp.inputs["Fac"])

            # Multiplicative meadow patch variation preserves 100% of real 2K turf + forest_ground photo detail!
            mx_gc = nodes.new("ShaderNodeMix"); mx_gc.data_type = "RGBA"; mx_gc.blend_type = "MULTIPLY"; mx_gc.location = (-360, 260)
            mx_gc.inputs[0].default_value = 0.92
            links.new(col_soc, mx_gc.inputs[6])
            links.new(g_ramp.outputs["Color"], mx_gc.inputs[7])

            mr_mow = nodes.new("ShaderNodeMapRange"); mr_mow.clamp = True; mr_mow.location = (-580, 580)
            mr_mow.inputs["To Min"].default_value = 0.86
            mr_mow.inputs["To Max"].default_value = 1.14
            links.new(w_mow.outputs["Fac"], mr_mow.inputs["Value"])

            mx_mow = nodes.new("ShaderNodeMix"); mx_mow.data_type = "RGBA"; mx_mow.blend_type = "MULTIPLY"; mx_mow.location = (-160, 260)
            mx_mow.inputs[0].default_value = 1.0
            links.new(mx_gc.outputs[2], mx_mow.inputs[6])
            links.new(mr_mow.outputs["Result"], mx_mow.inputs[7])
            col_soc = mx_mow.outputs[2]
            spec_g = get_principled_socket(bsdf, "Specular IOR Level")
            if spec_g:
                spec_g.default_value = 0.14
            sw_g = get_principled_socket(bsdf, "Sheen Weight")
            if sw_g:
                sw_g.default_value = 0.72
            sr_g = get_principled_socket(bsdf, "Sheen Roughness")
            if sr_g:
                sr_g.default_value = 0.58
            st_g = get_principled_socket(bsdf, "Sheen Tint")
            if st_g:
                st_g.default_value = (0.72, 0.78, 0.36, 1.0)
            n_bl_c = nodes.new("ShaderNodeTexNoise")
            n_bl_c.location = (-580, 740)
            n_bl_c.inputs["Scale"].default_value = 32.0
            n_bl_c.inputs["Detail"].default_value = 10.0
            n_bl_c.inputs["Roughness"].default_value = 0.86
            links.new(geom.outputs["Position"], n_bl_c.inputs["Vector"])
            mr_bl_c = nodes.new("ShaderNodeMapRange"); mr_bl_c.clamp = True; mr_bl_c.location = (-360, 740)
            mr_bl_c.inputs["From Min"].default_value = 0.25
            mr_bl_c.inputs["From Max"].default_value = 0.75
            mr_bl_c.inputs["To Min"].default_value = 0.68
            mr_bl_c.inputs["To Max"].default_value = 1.20
            links.new(n_bl_c.outputs["Fac"], mr_bl_c.inputs["Value"])
            mx_bl_c = nodes.new("ShaderNodeMix"); mx_bl_c.data_type = "RGBA"; mx_bl_c.blend_type = "MULTIPLY"; mx_bl_c.location = (-40, 420)
            mx_bl_c.inputs[0].default_value = 1.0
            links.new(col_soc, mx_bl_c.inputs[6])
            links.new(mr_bl_c.outputs["Result"], mx_bl_c.inputs[7])
            col_soc = mx_bl_c.outputs[2]
        elif set_name in ("beach_sand", "baltic_fine_sand"):
            n_sd = nodes.new("ShaderNodeTexNoise")
            n_sd.location = (-860, 260)
            n_sd.inputs["Scale"].default_value = 0.055
            n_sd.inputs["Detail"].default_value = 7.0
            n_sd.inputs["Roughness"].default_value = 0.68
            n_sd.inputs["Distortion"].default_value = 0.55
            links.new(geom.outputs["Position"], n_sd.inputs["Vector"])
            mr_sd = nodes.new("ShaderNodeMapRange"); mr_sd.clamp = True; mr_sd.location = (-580, 260)
            mr_sd.inputs["From Min"].default_value = 0.24
            mr_sd.inputs["From Max"].default_value = 0.76
            mr_sd.inputs["To Min"].default_value = 0.74
            mr_sd.inputs["To Max"].default_value = 1.22
            links.new(n_sd.outputs["Fac"], mr_sd.inputs["Value"])
            mx_sd = nodes.new("ShaderNodeMix"); mx_sd.data_type = "RGBA"; mx_sd.blend_type = "MULTIPLY"; mx_sd.location = (-260, 260)
            mx_sd.inputs[0].default_value = 1.0
            links.new(col_soc, mx_sd.inputs[6])
            links.new(mr_sd.outputs["Result"], mx_sd.inputs[7])
            col_soc = mx_sd.outputs[2]
            spec_s = get_principled_socket(bsdf, "Specular IOR Level")
            if spec_s:
                spec_s.default_value = 0.14
            cw_s = get_principled_socket(bsdf, "Coat Weight")
            if cw_s:
                for lk in list(cw_s.links):
                    links.remove(lk)
                cw_s.default_value = 0.0
        elif set_name in ("paver_stone", "granite_light") and not blend_existing_color:
            br_st = nodes.new("ShaderNodeTexBrick")
            br_st.location = (-860, 260)
            br_st.offset = 0.5
            br_st.inputs["Color1"].default_value = (0.86, 0.86, 0.85, 1.0)
            br_st.inputs["Color2"].default_value = (1.12, 1.11, 1.08, 1.0)
            br_st.inputs["Mortar"].default_value = (0.54, 0.54, 0.56, 1.0)
            br_st.inputs["Scale"].default_value = 1.0
            br_st.inputs["Brick Width"].default_value = 4.2
            br_st.inputs["Row Height"].default_value = 4.2
            br_st.inputs["Mortar Size"].default_value = 0.05
            br_st.inputs["Mortar Smooth"].default_value = 0.25
            links.new(geom.outputs["Position"], br_st.inputs["Vector"])
            mx_st = nodes.new("ShaderNodeMix"); mx_st.data_type = "RGBA"; mx_st.blend_type = "MULTIPLY"; mx_st.location = (-260, 260)
            mx_st.inputs[0].default_value = 0.78
            links.new(col_soc, mx_st.inputs[6])
            links.new(br_st.outputs["Color"], mx_st.inputs[7])
            col_soc = mx_st.outputs[2]

        mx_m = nodes.new("ShaderNodeMix")
        mx_m.data_type = "RGBA"
        mx_m.blend_type = "MULTIPLY"
        mx_m.clamp_factor = True
        mx_m.location = (-180, -260)
        mx_m.inputs["Factor"].default_value = 1.0
        links.new(col_soc, mx_m.inputs[6])
        links.new(mr_m.outputs["Result"], mx_m.inputs[7])
        col_soc = mx_m.outputs[2]

    # Optional wet-shoreline darkening for real Baltic beach sand (Z < wet_shore_z glistens dark & damp!)
    wet_fac_soc = None
    if wet_shore_z is not None:
        sep_z = nodes.new("ShaderNodeSeparateXYZ")
        sep_z.location = (-860, 120)
        links.new(geom.outputs["Position"], sep_z.inputs["Vector"])
        mr_w = nodes.new("ShaderNodeMapRange")
        mr_w.clamp = True
        mr_w.location = (-640, 120)
        mr_w.inputs["From Min"].default_value = wet_shore_z - 0.30
        mr_w.inputs["From Max"].default_value = wet_shore_z + 0.12
        mr_w.inputs["To Min"].default_value = 1.0
        mr_w.inputs["To Max"].default_value = 0.0
        links.new(sep_z.outputs["Z"], mr_w.inputs["Value"])
        wet_fac_soc = mr_w.outputs["Result"]

        mx_w = nodes.new("ShaderNodeMix")
        mx_w.data_type = "RGBA"
        mx_w.blend_type = "MULTIPLY"
        mx_w.clamp_factor = True
        mx_w.location = (-20, -180)
        links.new(wet_fac_soc, mx_w.inputs["Factor"])
        links.new(col_soc, mx_w.inputs[6])
        mx_w.inputs[7].default_value = (0.48, 0.44, 0.38, 1.0)
        col_soc = mx_w.outputs[2]

    base_in = get_principled_socket(bsdf, "Base Color")
    if base_in is not None:
        if blend_existing_color and base_in.is_linked:
            # Linear-safe normalized surface-detail MULTIPLY (ZERO dark linear OVERLAY crushing on sunlit white/brick facades!)
            orig_soc = base_in.links[0].from_socket
            bw_ov = nodes.new("ShaderNodeRGBToBW")
            bw_ov.location = (-80, -180)
            links.new(col_soc, bw_ov.inputs["Color"])
            mr_ov = nodes.new("ShaderNodeMapRange")
            mr_ov.clamp = True
            mr_ov.location = (40, -180)
            mr_ov.inputs["From Min"].default_value = 0.06
            mr_ov.inputs["From Max"].default_value = 0.42
            mr_ov.inputs["To Min"].default_value = 0.84
            mr_ov.inputs["To Max"].default_value = 1.14
            links.new(bw_ov.outputs["Val"], mr_ov.inputs["Value"])
            mx_ov = nodes.new("ShaderNodeMix")
            mx_ov.data_type = "RGBA"
            mx_ov.blend_type = "MULTIPLY"
            mx_ov.clamp_factor = True
            mx_ov.location = (180, -180)
            mx_ov.inputs["Factor"].default_value = 0.85
            links.new(orig_soc, mx_ov.inputs[6])
            links.new(mr_ov.outputs["Result"], mx_ov.inputs[7])
            links.new(mx_ov.outputs[2], base_in)
        else:
            links.new(col_soc, base_in)

    # Roughness Image Texture (Non-Color, remapped cleanly to physical range)
    rgh_in = get_principled_socket(bsdf, "Roughness")
    if img_rgh is not None and rgh_in is not None and not blend_existing_color:
        tex_rgh = nodes.new("ShaderNodeTexImage")
        tex_rgh.image = img_rgh
        tex_rgh.projection = "BOX"
        tex_rgh.projection_blend = 0.25
        tex_rgh.location = (-860, -640)
        links.new(v_scale.outputs["Vector"], tex_rgh.inputs["Vector"])

        mr_r = nodes.new("ShaderNodeMapRange")
        mr_r.clamp = True
        mr_r.location = (-440, -640)
        mr_r.inputs["From Min"].default_value = 0.0
        mr_r.inputs["From Max"].default_value = 1.0
        mr_r.inputs["To Min"].default_value = float(rough_min)
        mr_r.inputs["To Max"].default_value = float(rough_max)
        if macro_tex_rgh_soc is not None:
            mx_rr = nodes.new("ShaderNodeMix"); mx_rr.data_type = "FLOAT"; mx_rr.location = (-640, -640)
            mx_rr.inputs[0].default_value = 0.45
            links.new(tex_rgh.outputs["Color"], mx_rr.inputs[2])
            links.new(macro_tex_rgh_soc, mx_rr.inputs[3])
            links.new(mx_rr.outputs[0], mr_r.inputs["Value"])
        else:
            links.new(tex_rgh.outputs["Color"], mr_r.inputs["Value"])
        rgh_soc = mr_r.outputs["Result"]

        if wet_fac_soc is not None:
            mx_wr = nodes.new("ShaderNodeMix")
            mx_wr.data_type = "FLOAT"
            mx_wr.clamp_factor = True
            mx_wr.location = (-160, -640)
            links.new(wet_fac_soc, mx_wr.inputs["Factor"])
            links.new(rgh_soc, mx_wr.inputs[2])
            mx_wr.inputs[3].default_value = 0.22
            rgh_soc = mx_wr.outputs[0]
            cw_w = get_principled_socket(bsdf, "Coat Weight")
            if cw_w is not None:
                for lk in list(cw_w.links):
                    links.remove(lk)
                mx_cw = nodes.new("ShaderNodeMix")
                mx_cw.data_type = "FLOAT"
                mx_cw.clamp_factor = True
                mx_cw.location = (-160, -520)
                links.new(wet_fac_soc, mx_cw.inputs["Factor"])
                mx_cw.inputs[2].default_value = 0.0
                mx_cw.inputs[3].default_value = 0.18
                links.new(mx_cw.outputs[0], cw_w)
        links.new(rgh_soc, rgh_in)

    # Normal / Micro-Relief Bump Map (Non-Color, World-Space Box-Projected -> works cleanly without UV seams!)
    norm_in = get_principled_socket(bsdf, "Normal")
    if img_nor is not None and norm_in is not None and normal_strength > 0.01:
        tex_nor = nodes.new("ShaderNodeTexImage")
        tex_nor.image = img_nor
        tex_nor.projection = "BOX"
        tex_nor.projection_blend = 0.25
        tex_nor.location = (-860, -940)
        links.new(v_scale.outputs["Vector"], tex_nor.inputs["Vector"])

        # Combine real photo albedo micro-relief + normal X-slope into crisp UV-free triplanar Bump relief!
        sep_n = nodes.new("ShaderNodeSeparateColor")
        sep_n.location = (-580, -940)
        links.new(tex_nor.outputs["Color"], sep_n.inputs["Color"])

        bw_c = nodes.new("ShaderNodeRGBToBW")
        bw_c.location = (-580, -780)
        links.new(tex_col.outputs["Color"], bw_c.inputs["Color"])

        mx_h = nodes.new("ShaderNodeMix")
        mx_h.data_type = "FLOAT"
        mx_h.clamp_factor = True
        mx_h.location = (-400, -880)
        mx_h.inputs["Factor"].default_value = 0.45
        links.new(bw_c.outputs["Val"], mx_h.inputs[2])
        links.new(sep_n.outputs["Red"], mx_h.inputs[3])

        bump = nodes.new("ShaderNodeBump")
        bump.location = (-200, -900)
        bump.inputs["Strength"].default_value = float(normal_strength)
        bump.inputs["Distance"].default_value = float(bump_distance)
        links.new(mx_h.outputs[0], bump.inputs["Height"])
        if norm_in.is_linked:
            orig_norm = norm_in.links[0].from_socket
            links.new(orig_norm, bump.inputs["Normal"])
        if set_name in ("park_grass", "stadium_turf", "park_meadow_grass"):
            # Chain razor-crisp spiky 3D grass-blade micro-relief (Voronoi tufts Scale=18 + sharp blades Scale=62) so grass NEVER looks smooth!
            vor_bl = nodes.new("ShaderNodeTexVoronoi")
            vor_bl.location = (-580, -1120)
            vor_bl.feature = "F1"
            vor_bl.inputs["Scale"].default_value = 18.0
            vor_bl.inputs["Randomness"].default_value = 0.96
            links.new(geom.outputs["Position"], vor_bl.inputs["Vector"])

            n_bl = nodes.new("ShaderNodeTexNoise")
            n_bl.location = (-580, -1300)
            n_bl.inputs["Scale"].default_value = 62.0
            n_bl.inputs["Detail"].default_value = 10.0
            n_bl.inputs["Roughness"].default_value = 0.86
            links.new(geom.outputs["Position"], n_bl.inputs["Vector"])

            mx_bl_h = nodes.new("ShaderNodeMix"); mx_bl_h.data_type = "FLOAT"; mx_bl_h.location = (-340, -1200)
            mx_bl_h.inputs[0].default_value = 0.55
            links.new(vor_bl.outputs["Distance"], mx_bl_h.inputs[2])
            links.new(n_bl.outputs["Fac"], mx_bl_h.inputs[3])

            bump_bl = nodes.new("ShaderNodeBump")
            bump_bl.location = (20, -1060)
            bump_bl.inputs["Strength"].default_value = 0.92
            bump_bl.inputs["Distance"].default_value = 0.075
            links.new(mx_bl_h.outputs[0], bump_bl.inputs["Height"])
            links.new(bump.outputs["Normal"], bump_bl.inputs["Normal"])
            links.new(bump_bl.outputs["Normal"], norm_in)
        else:
            links.new(bump.outputs["Normal"], norm_in)

    return True


def _upgrade_materials_to_real_pbr(materials: dict):
    """Stage 1 Real Photo PBR Upgrade: applies 14 downloaded CC0 2K Poly Haven texture sets across 40 core materials."""
    if not os.path.isdir(_PBR_TEX_ROOT):
        return 0
    # (mat_key, set_name, tile_m, tint_rgb, tint_fac, val_mult, norm_str, r_min, r_max, macro_b, blend_existing, wet_z)
    specs = [
        # 1. Asphalt Roads, Boulevards & Embankments
        ("road_asphalt", "asphalt_road", 8.0, (0.075, 0.080, 0.090), 0.35, 0.72, 0.55, 0.58, 0.88, 0.22, False, None),
        ("gazprom_podium_asphalt", "asphalt_road", 7.5, (0.095, 0.100, 0.110), 0.30, 0.78, 0.50, 0.55, 0.86, 0.20, False, None),
        # 2. Light St. Petersburg Granite Plazas & Promenades
        ("promenade_granite", "granite_light", 4.8, (0.60, 0.56, 0.52), 0.25, 0.92, 0.55, 0.38, 0.68, 0.18, False, None),
        ("plaza_granite_radial", "granite_light", 5.2, (0.58, 0.55, 0.52), 0.24, 0.90, 0.52, 0.38, 0.66, 0.16, False, None),
        ("park300_granite_warm", "plaza_concrete_pale", 4.8, (0.76, 0.77, 0.78), 0.0, 1.08, 0.54, 0.56, 0.88, 0.24, False, None),
        ("hercules_striped_granite", "granite_light", 4.5, (0.56, 0.54, 0.52), 0.22, 0.88, 0.50, 0.40, 0.70, 0.16, False, None),
        ("east_pavilion_stone", "granite_light", 4.2, (0.66, 0.63, 0.59), 0.22, 0.95, 0.48, 0.44, 0.72, 0.14, False, None),
        # 3. Dark Granite Seawalls & Curbs
        ("waterfront_granite", "granite_dark", 4.5, (0.28, 0.29, 0.31), 0.25, 0.84, 0.62, 0.44, 0.78, 0.18, False, None),
        ("embankment", "granite_dark", 4.8, (0.30, 0.29, 0.28), 0.25, 0.86, 0.62, 0.45, 0.78, 0.20, False, None),
        ("gazprom_kirov_granite", "granite_dark", 4.0, (0.32, 0.30, 0.29), 0.22, 0.88, 0.55, 0.36, 0.68, 0.14, False, None),
        # 4. Warm Red-Brown Karelian Rapakivi Granite
        ("park300_rapakivi_granite", "granite_rapakivi", 4.2, (0.42, 0.24, 0.19), 0.34, 0.86, 0.55, 0.30, 0.62, 0.14, False, None),
        ("victory_fountain_granite", "granite_rapakivi", 3.8, (0.44, 0.25, 0.20), 0.34, 0.88, 0.52, 0.28, 0.58, 0.12, False, None),
        ("station_granite_red", "granite_rapakivi", 4.2, (0.40, 0.22, 0.18), 0.32, 0.86, 0.52, 0.32, 0.62, 0.14, False, None),
        # 5. Dual-Scale Real 2K Golden Fine Baltic Beach Sand (`dense_sand`, matte dry sand, ZERO mirror clearcoat!)
        ("park300_beach_sand", "baltic_fine_sand", 3.6, (0.90, 0.72, 0.42), 0.0, 1.04, 0.72, 0.86, 0.98, 0.26, False, -0.36),
        ("sandy_beach", "baltic_fine_sand", 4.0, (0.88, 0.70, 0.40), 0.0, 1.02, 0.72, 0.86, 0.98, 0.26, False, -0.36),
        # 6. Dual-Scale Real 2K Living Summer Park Lawns (`grass_ground` + `forest_ground` macro + straw/mowing stripes + 3D grass carpet!)
        ("promenade_lawn", "park_meadow_grass", 3.0, (0.145, 0.305, 0.046), 0.0, 1.12, 0.88, 0.86, 0.98, 0.30, False, None),
        ("terrain_biome_grass", "park_meadow_grass", 4.0, (0.135, 0.285, 0.044), 0.0, 1.08, 0.85, 0.86, 0.98, 0.32, False, None),
        # 7. Urban Courtyard Ground, Gravel & Park Towpaths
        ("urban_ground_distant", "urban_ground", 12.0, (0.28, 0.28, 0.27), 0.26, 0.86, 0.50, 0.72, 0.92, 0.26, False, None),
        ("harbor_reclamation_gravel", "urban_ground", 11.0, (0.34, 0.32, 0.29), 0.25, 0.90, 0.55, 0.74, 0.94, 0.26, False, None),
        ("park_gravel_otsev", "urban_ground", 6.5, (0.48, 0.44, 0.39), 0.30, 0.94, 0.55, 0.74, 0.92, 0.20, False, None),
        ("exposed_aggregate_concrete", "urban_ground", 5.5, (0.42, 0.41, 0.39), 0.24, 0.92, 0.55, 0.68, 0.88, 0.18, False, None),
        # 8. Architectural Concrete (ZSD Viaducts, Seawalls, Tunnels, Core)
        ("zsd_concrete_pylon", "concrete_raw", 7.5, (0.56, 0.58, 0.60), 0.26, 0.92, 0.52, 0.58, 0.82, 0.20, False, None),
        ("krestovsky_seawall_concrete", "concrete_raw", 6.0, (0.48, 0.49, 0.50), 0.24, 0.88, 0.58, 0.62, 0.86, 0.22, False, None),
        ("tunnel_concrete", "concrete_raw", 6.5, (0.38, 0.39, 0.40), 0.25, 0.82, 0.58, 0.66, 0.88, 0.20, False, None),
        ("concrete_core", "concrete_raw", 7.0, (0.50, 0.51, 0.52), 0.24, 0.90, 0.52, 0.62, 0.84, 0.18, False, None),
        ("concrete_slab", "concrete_raw", 7.0, (0.46, 0.47, 0.48), 0.24, 0.88, 0.52, 0.65, 0.86, 0.18, False, None),
        ("gazprom_aisle_concrete", "concrete_raw", 6.0, (0.52, 0.53, 0.55), 0.24, 0.92, 0.48, 0.56, 0.80, 0.16, False, None),
        # 9. Real Flat Residential St. Petersburg Gravel Roofs & Stone Podiums
        ("travertine_warm", "roof_gravel", 11.0, (0.58, 0.54, 0.48), 0.32, 0.95, 0.52, 0.72, 0.92, 0.26, False, None),
        ("podium", "roof_gravel", 10.0, (0.50, 0.49, 0.47), 0.28, 0.90, 0.50, 0.68, 0.88, 0.22, False, None),
        # 10. Historic St. Petersburg Patinated Green & Terracotta Metal Roofs
        ("spb_roof_zinc_green", "roof_metal_green", 8.0, (0.14, 0.28, 0.22), 0.62, 0.86, 0.52, 0.38, 0.68, 0.24, False, None),
        ("victory_verdigris_copper", "roof_metal_green", 5.5, (0.18, 0.38, 0.30), 0.62, 0.92, 0.48, 0.36, 0.64, 0.18, False, None),
        ("spb_roof_terracotta_slate", "roof_metal_terra", 8.0, (0.40, 0.17, 0.12), 0.62, 0.88, 0.52, 0.42, 0.72, 0.24, False, None),
        ("cottage_roof_slate", "roof_metal_terra", 6.5, (0.36, 0.18, 0.14), 0.55, 0.86, 0.55, 0.46, 0.76, 0.22, False, None),
        # 11. Architectural Timber Decking, Amphitheater & Piers
        ("visitor_wood_slat", "timber_deck", 3.6, (0.46, 0.28, 0.14), 0.32, 0.92, 0.52, 0.52, 0.78, 0.16, False, None),
        ("hercules_lighthouse_timber", "timber_deck", 3.8, (0.40, 0.24, 0.12), 0.32, 0.88, 0.55, 0.56, 0.82, 0.18, False, None),
        ("piterland_frigate_oak", "timber_deck", 3.4, (0.34, 0.19, 0.09), 0.34, 0.86, 0.55, 0.54, 0.80, 0.16, False, None),
        # 12. Pure Masonry & Stucco Facades
        ("brick_industrial_tpk", "brick_facade", 4.5, (0.46, 0.26, 0.18), 0.30, 0.90, 0.60, 0.66, 0.88, 0.20, False, None),
        ("victory_rotunda_plaster", "plaster_facade", 5.0, (0.82, 0.78, 0.68), 0.38, 0.96, 0.42, 0.60, 0.82, 0.14, False, None),
        ("atlantic_podium_cream", "plaster_facade", 6.0, (0.76, 0.72, 0.64), 0.36, 0.94, 0.40, 0.54, 0.78, 0.16, False, None),
        # 13. Non-Destructive Real Brick & Plaster Detail Overlay on Windowed SPb Facades (preserves 100% of windows & night lights!)
        ("primorsky_brick_warm", "brick_facade", 4.5, None, 0.0, 1.0, 0.45, 0.60, 0.85, 0.18, True, None),
        ("primorsky_porcelain_cream", "plaster_facade", 6.0, None, 0.0, 1.0, 0.35, 0.50, 0.78, 0.16, True, None),
        ("primorsky_porcelain_grey", "concrete_raw", 6.5, None, 0.0, 1.0, 0.38, 0.52, 0.80, 0.18, True, None),
        ("osm_city_building", "plaster_facade", 7.0, None, 0.0, 1.0, 0.38, 0.58, 0.84, 0.20, True, None),
    ]
    upgraded = 0
    for row in specs:
        mkey, sname, tm, tint, tfac, vmul, nstr, r0, r1, mb, b_ex, wz = row
        m = materials.get(mkey)
        if m is not None:
            if _apply_real_pbr_to_mat(
                m, sname, tile_m=tm, tint_rgb=tint, tint_fac=tfac, val_mult=vmul,
                normal_strength=nstr, rough_min=r0, rough_max=r1, macro_breakup=mb,
                blend_existing_color=b_ex, wet_shore_z=wz,
            ):
                upgraded += 1
    print(f"[Lakhta Materials] Stage-1 Real 2K CC0 PBR upgraded {upgraded}/{len(specs)} materials from textures_pbr/")
    return upgraded


def upgrade_scene_materials_stage2_pbr():
    """
    Stage 2 Real 2K CC0 PBR Upgrade (post-build pass across ALL bpy.data.materials):
    Upgrades architectural brushed metals, mullions, spire steel, champagne bronze,
    Gazprom Arena saucer/masts/interiors, Piterland glulam/cladding, Entrance 13 & lobby
    marbles/terrazzo/oak/walnut, Metro tunnels & granite, coastal Baltic boulders,
    railway ballast, interlocking pavers, Nordic birch/pine bark, auditorium velvet/felt,
    and stadium turf/forest ground using studio-scanned 2K Poly Haven CC0 maps.
    """
    if not os.path.isdir(_PBR_TEX_ROOT):
        return 0
    # (mat_name, set_name, tile_m, tint_rgb, tint_fac, val_mult, norm_str, r_min, r_max, macro_b, blend_ex, met_ovr, bump_d)
    stage2_specs = [
        # --- 1. Architectural Brushed Stainless, Spire, Mullions & Gazprom Arena Metal ---
        ("Mat_Lakhta_Brushed_Stainless", "brushed_metal", 2.2, (0.76, 0.78, 0.81), 0.58, 1.05, 0.22, 0.16, 0.34, 0.10, False, 0.92, 0.006),
        ("Mat_Lakhta_Mullion", "brushed_metal", 2.8, (0.48, 0.52, 0.57), 0.58, 0.96, 0.20, 0.20, 0.38, 0.12, False, 0.88, 0.006),
        ("Mat_Lakhta_Spire_Steel", "brushed_metal", 3.5, (0.74, 0.77, 0.80), 0.58, 1.02, 0.22, 0.18, 0.36, 0.12, False, 0.90, 0.007),
        ("Mat_Spire_Brushed_Steel", "brushed_metal", 2.4, (0.76, 0.78, 0.81), 0.58, 1.04, 0.22, 0.16, 0.34, 0.10, False, 0.92, 0.006),
        ("Mat_Lakhta_Obs_Silver_Steel", "brushed_metal", 2.0, (0.80, 0.82, 0.85), 0.62, 1.08, 0.18, 0.15, 0.30, 0.08, False, 0.90, 0.005),
        ("Mat_Lakhta_Steel_Columns", "brushed_metal", 3.0, (0.64, 0.67, 0.70), 0.55, 0.98, 0.24, 0.22, 0.40, 0.12, False, 0.86, 0.008),
        ("Mat_Lakhta_Fluted_Corner_Alu", "brushed_metal", 2.2, (0.68, 0.71, 0.75), 0.58, 1.00, 0.20, 0.18, 0.34, 0.10, False, 0.90, 0.006),
        ("Mat_Interior_Elevator_Stainless", "brushed_metal", 1.8, (0.76, 0.78, 0.80), 0.58, 1.04, 0.18, 0.16, 0.30, 0.08, False, 0.92, 0.005),
        ("Mat_Elevator_Stainless", "brushed_metal", 1.8, (0.76, 0.78, 0.80), 0.58, 1.04, 0.18, 0.16, 0.30, 0.08, False, 0.92, 0.005),
        ("Mat_Arena_Int_Stainless", "brushed_metal", 1.8, (0.75, 0.77, 0.80), 0.58, 1.04, 0.18, 0.16, 0.32, 0.08, False, 0.92, 0.005),
        ("Mat_Metro_Chrome_Mirror", "brushed_metal", 1.6, (0.84, 0.86, 0.88), 0.65, 1.08, 0.12, 0.08, 0.20, 0.06, False, 0.96, 0.004),
        ("Mat_Machined_Guide_Rail_Steel", "brushed_metal", 2.0, (0.60, 0.63, 0.66), 0.52, 0.96, 0.24, 0.20, 0.38, 0.10, False, 0.90, 0.006),
        ("Mat_Cast_Aluminum_Bracket", "brushed_metal", 1.6, (0.66, 0.68, 0.71), 0.55, 0.98, 0.22, 0.22, 0.40, 0.10, False, 0.86, 0.006),
        ("Mat_Interior_Stair_Rail", "brushed_metal", 1.5, (0.76, 0.78, 0.80), 0.60, 1.04, 0.18, 0.16, 0.30, 0.08, False, 0.92, 0.005),
        ("Mat_Lakhta_Catwalk_Grating_Steel", "brushed_metal", 2.0, (0.42, 0.44, 0.47), 0.50, 0.90, 0.30, 0.28, 0.48, 0.12, False, 0.85, 0.009),
        ("Mat_Lakhta_Int_Lace_Chrome", "brushed_metal", 1.5, (0.82, 0.83, 0.85), 0.65, 1.08, 0.14, 0.10, 0.24, 0.06, False, 0.94, 0.004),
        ("Mat_HVAC_Insulated_Duct", "brushed_metal", 2.6, (0.64, 0.66, 0.68), 0.52, 0.96, 0.26, 0.26, 0.46, 0.14, False, 0.82, 0.008),
        ("Mat_Gazprom_Arena_Saucer", "brushed_metal", 9.0, (0.76, 0.80, 0.84), 0.60, 1.04, 0.24, 0.24, 0.44, 0.18, False, 0.78, 0.010),
        ("Mat_Gazprom_Hull_Belly", "brushed_metal", 8.0, (0.62, 0.66, 0.71), 0.56, 0.96, 0.26, 0.28, 0.48, 0.18, False, 0.72, 0.012),
        ("Mat_Gazprom_Mast_Steel", "brushed_metal", 5.5, (0.78, 0.80, 0.83), 0.62, 1.02, 0.22, 0.24, 0.42, 0.14, False, 0.75, 0.009),
        ("Mat_Gazprom_Interior_Truss_White", "brushed_metal", 4.5, (0.82, 0.84, 0.86), 0.66, 1.05, 0.20, 0.28, 0.46, 0.12, False, 0.40, 0.008),
        ("Mat_Tinkoff_Drum_Composite", "brushed_metal", 4.2, (0.72, 0.75, 0.79), 0.60, 1.02, 0.22, 0.22, 0.40, 0.14, False, 0.80, 0.008),
        # --- 2. Champagne Bronze, Architectural Brass & Monumental Bronze ---
        ("Mat_Lakhta_Int_Champagne_Bronze", "brushed_metal", 1.8, (0.76, 0.60, 0.38), 0.72, 1.04, 0.18, 0.18, 0.34, 0.08, False, 0.92, 0.005),
        ("Mat_Visitor_Brass_Stanchion", "brushed_metal", 1.4, (0.80, 0.64, 0.32), 0.74, 1.06, 0.16, 0.14, 0.28, 0.06, False, 0.94, 0.004),
        ("Mat_Planetarium_Collar_Bronze", "brushed_metal", 2.0, (0.68, 0.50, 0.30), 0.72, 1.00, 0.18, 0.20, 0.36, 0.08, False, 0.92, 0.005),
        ("Mat_Metro_Salon_Brass_Trim", "brushed_metal", 1.4, (0.78, 0.62, 0.32), 0.74, 1.04, 0.16, 0.16, 0.30, 0.06, False, 0.92, 0.004),
        ("Mat_Yakhtenny_Gold_Rail", "brushed_metal", 2.2, (0.78, 0.60, 0.28), 0.72, 1.02, 0.20, 0.20, 0.36, 0.10, False, 0.88, 0.006),
        ("Mat_Gazprom_Kirov_Bronze", "brushed_metal", 1.8, (0.24, 0.18, 0.12), 0.70, 0.86, 0.28, 0.28, 0.52, 0.12, False, 0.86, 0.009),
        ("Mat_TMD_Mass_Gold_Steel", "brushed_metal", 2.4, (0.78, 0.62, 0.26), 0.72, 1.02, 0.20, 0.20, 0.36, 0.10, False, 0.90, 0.006),
        ("Mat_SPB_Cathedral_Gold", "brushed_metal", 3.0, (0.90, 0.72, 0.24), 0.78, 1.12, 0.14, 0.10, 0.24, 0.08, False, 0.96, 0.004),
        # --- 3. Dark Structural Steel, Ribbed Cladding, Louvers & Rail Tracks ---
        ("Mat_Lakhta_Hall_Rigging_Steel", "ribbed_metal", 2.8, (0.10, 0.11, 0.12), 0.62, 0.76, 0.24, 0.32, 0.52, 0.10, False, 0.84, 0.009),
        ("Mat_Interior_Steel_Beam", "ribbed_metal", 3.4, (0.20, 0.22, 0.25), 0.58, 0.84, 0.26, 0.34, 0.54, 0.12, False, 0.82, 0.010),
        ("Mat_HISTAR_Primer_Steel", "ribbed_metal", 3.2, (0.34, 0.20, 0.16), 0.64, 0.88, 0.28, 0.42, 0.64, 0.14, False, 0.48, 0.010),
        ("Mat_Lakhta_Crane_Dark", "ribbed_metal", 3.6, (0.14, 0.16, 0.18), 0.62, 0.80, 0.26, 0.34, 0.54, 0.12, False, 0.78, 0.010),
        ("Mat_Outrigger_Dark_Louver", "ribbed_metal", 2.4, (0.12, 0.14, 0.16), 0.64, 0.78, 0.30, 0.30, 0.50, 0.12, False, 0.82, 0.010),
        ("Mat_Aluminum_Louver", "ribbed_metal", 2.2, (0.58, 0.61, 0.65), 0.60, 0.96, 0.28, 0.24, 0.42, 0.10, False, 0.86, 0.008),
        ("Mat_Passage_Patina_Graphite", "ribbed_metal", 2.6, (0.15, 0.16, 0.18), 0.62, 0.82, 0.24, 0.28, 0.48, 0.10, False, 0.82, 0.008),
        ("Mat_Krestovsky_Heritage_Iron", "ribbed_metal", 2.4, (0.09, 0.10, 0.11), 0.66, 0.76, 0.28, 0.34, 0.56, 0.12, False, 0.84, 0.009),
        ("Arena_Fallback_DarkSteel", "ribbed_metal", 3.5, (0.16, 0.18, 0.20), 0.62, 0.82, 0.26, 0.32, 0.52, 0.12, False, 0.82, 0.010),
        ("Mat_Piterland_Cladding_Ribbed", "ribbed_metal", 4.0, (0.34, 0.38, 0.43), 0.56, 0.90, 0.36, 0.30, 0.52, 0.16, False, 0.68, 0.014),
        ("Mat_Lakhta_MFB_Perforated_Roof", "ribbed_metal", 6.0, (0.48, 0.51, 0.55), 0.55, 0.94, 0.32, 0.34, 0.56, 0.18, False, 0.72, 0.012),
        ("Mat_Tram_Rails_Steel", "brushed_metal", 2.4, (0.38, 0.36, 0.35), 0.50, 0.86, 0.26, 0.22, 0.46, 0.12, False, 0.88, 0.008),
        ("Mat_Metro_Steel_Rail", "brushed_metal", 2.4, (0.40, 0.38, 0.36), 0.50, 0.88, 0.26, 0.20, 0.44, 0.12, False, 0.90, 0.008),
        ("Mat_Arena_Int_Grilyato_Black", "ribbed_metal", 2.0, (0.08, 0.09, 0.10), 0.68, 0.74, 0.22, 0.38, 0.58, 0.08, False, 0.65, 0.007),
        ("Mat_Arena_Int_Grilyato_White", "ribbed_metal", 2.0, (0.82, 0.83, 0.85), 0.68, 1.04, 0.20, 0.36, 0.54, 0.08, False, 0.35, 0.006),
        # --- 4. Polished Ivory/White Marble, Corian & Architectural Limestone ---
        ("Mat_Lakhta_Int_Ivory_Marble", "marble_white", 3.2, (0.88, 0.85, 0.80), 0.32, 1.02, 0.16, 0.08, 0.20, 0.08, False, 0.0, 0.004),
        ("Mat_Interior_Lobby_Floor", "marble_white", 3.8, (0.80, 0.79, 0.76), 0.30, 0.98, 0.18, 0.10, 0.24, 0.10, False, 0.0, 0.005),
        ("Mat_Visitor_White_Sculptural", "marble_white", 3.6, (0.88, 0.88, 0.86), 0.44, 1.04, 0.14, 0.18, 0.34, 0.08, False, 0.0, 0.004),
        ("Mat_Lakhta_Int_Corian_White", "marble_white", 3.2, (0.90, 0.90, 0.89), 0.52, 1.04, 0.12, 0.16, 0.30, 0.06, False, 0.0, 0.003),
        ("Mat_Atrium_Corian_White", "marble_white", 3.2, (0.90, 0.90, 0.89), 0.52, 1.04, 0.12, 0.16, 0.30, 0.06, False, 0.0, 0.003),
        ("Mat_Lakhta_Int_Ent13_Ceil_Ivory", "marble_white", 4.5, (0.88, 0.86, 0.82), 0.56, 1.02, 0.12, 0.44, 0.64, 0.06, False, 0.0, 0.004),
        ("Mat_Lakhta_Plaza_Ribbon_White", "marble_white", 4.5, (0.86, 0.86, 0.85), 0.46, 1.02, 0.18, 0.24, 0.42, 0.10, False, 0.0, 0.006),
        ("Mat_Gazprom_Nikolsky_Stone", "marble_white", 4.2, (0.78, 0.74, 0.66), 0.44, 0.96, 0.30, 0.42, 0.66, 0.14, False, 0.0, 0.012),
        ("Mat_Metro_Cube_Matte_White", "marble_white", 3.8, (0.86, 0.86, 0.85), 0.54, 1.02, 0.16, 0.36, 0.56, 0.08, False, 0.0, 0.005),
        ("Mat_TriVetra_Ivory_Porcelain", "marble_white", 4.8, (0.82, 0.80, 0.75), 0.42, 0.98, 0.22, 0.28, 0.48, 0.12, False, 0.0, 0.008),
        # --- 5. Dark Slate, Polished Black Granite & Emperador Marble ---
        ("Mat_Lakhta_Int_Emperador_Marble", "slate_dark", 2.8, (0.24, 0.17, 0.13), 0.48, 0.88, 0.20, 0.10, 0.24, 0.08, False, 0.0, 0.005),
        ("Mat_Visitor_Dark_Marble", "slate_dark", 3.0, (0.14, 0.15, 0.16), 0.42, 0.84, 0.20, 0.10, 0.24, 0.08, False, 0.0, 0.005),
        ("Mat_Metro_Floor_Granite_Black", "slate_dark", 3.2, (0.10, 0.11, 0.12), 0.44, 0.80, 0.24, 0.14, 0.30, 0.10, False, 0.0, 0.006),
        ("Mat_Metro_Floor_Granite_Polished", "slate_dark", 3.4, (0.26, 0.27, 0.29), 0.38, 0.92, 0.22, 0.12, 0.28, 0.10, False, 0.0, 0.006),
        ("Mat_Lakhta_Plaza_Charcoal_Porcelain", "slate_dark", 4.0, (0.14, 0.15, 0.17), 0.40, 0.84, 0.28, 0.24, 0.44, 0.12, False, 0.0, 0.008),
        ("Mat_Arena_Int_Slate_Tile", "slate_dark", 3.0, (0.18, 0.19, 0.22), 0.40, 0.88, 0.26, 0.20, 0.38, 0.10, False, 0.0, 0.007),
        ("Mat_Visitor_Dark_Slot", "slate_dark", 2.6, (0.08, 0.09, 0.10), 0.50, 0.76, 0.22, 0.28, 0.48, 0.08, False, 0.0, 0.006),
        # --- 6. Architectural Terrazzo, Porcelain Tiles & Interior Stairs ---
        ("Mat_Visitor_Light_Terrazzo", "terrazzo_tile", 3.0, (0.78, 0.76, 0.72), 0.32, 0.98, 0.22, 0.18, 0.36, 0.10, False, 0.0, 0.006),
        ("Mat_Visitor_WC_Beige_Tile", "terrazzo_tile", 2.4, (0.76, 0.70, 0.62), 0.38, 0.96, 0.22, 0.18, 0.36, 0.08, False, 0.0, 0.006),
        ("Mat_Arena_Int_Foyer_Tile", "terrazzo_tile", 3.6, (0.72, 0.74, 0.76), 0.34, 0.96, 0.22, 0.16, 0.34, 0.10, False, 0.0, 0.006),
        ("Mat_Metro_Floor_Granite_Ochre", "terrazzo_tile", 3.2, (0.64, 0.52, 0.36), 0.44, 0.94, 0.26, 0.22, 0.42, 0.10, False, 0.0, 0.008),
        ("Mat_TriVetra_Greige_Porcelain", "terrazzo_tile", 4.5, (0.58, 0.55, 0.50), 0.38, 0.94, 0.24, 0.28, 0.48, 0.12, False, 0.0, 0.008),
        ("Mat_Interior_Stair_Steps", "terrazzo_tile", 2.8, (0.66, 0.66, 0.64), 0.34, 0.94, 0.26, 0.32, 0.52, 0.10, False, 0.0, 0.008),
        ("Mat_Piterland_Pool_Deck", "terrazzo_tile", 3.4, (0.74, 0.70, 0.64), 0.34, 0.96, 0.28, 0.20, 0.44, 0.12, False, 0.0, 0.009),
        ("Mat_Lakhta_Int_Obs_Floor_Tri", "terrazzo_tile", 3.2, (0.68, 0.70, 0.73), 0.38, 0.96, 0.20, 0.18, 0.36, 0.08, False, 0.0, 0.006),
        ("Mat_Lakhta_Int_Obs_Core_Tri", "terrazzo_tile", 3.4, (0.76, 0.78, 0.80), 0.44, 0.98, 0.20, 0.26, 0.44, 0.08, False, 0.0, 0.006),
        # --- 7. Architectural Light Oak & Dark Smoked Walnut Veneers ---
        ("Mat_Visitor_Oak_Treads", "oak_veneer", 2.4, (0.62, 0.44, 0.26), 0.30, 0.96, 0.28, 0.34, 0.56, 0.10, False, 0.0, 0.008),
        ("Mat_Piterland_Glulam_Timber", "oak_veneer", 4.2, (0.56, 0.38, 0.20), 0.32, 0.94, 0.32, 0.38, 0.62, 0.12, False, 0.0, 0.010),
        ("Mat_Arena_Int_VIP_Walnut", "walnut_veneer", 2.6, (0.26, 0.16, 0.10), 0.32, 0.90, 0.26, 0.28, 0.50, 0.10, False, 0.0, 0.008),
        ("Mat_Lakhta_Hall_Acoustic_Panel", "walnut_veneer", 2.8, (0.14, 0.10, 0.08), 0.42, 0.84, 0.32, 0.44, 0.66, 0.10, False, 0.0, 0.012),
        ("Mat_Lakhta_Hall_Stage_Podium", "walnut_veneer", 3.2, (0.09, 0.08, 0.08), 0.52, 0.78, 0.24, 0.42, 0.62, 0.10, False, 0.0, 0.008),
        # --- 8. Precast Concrete, Fireproofing, Metro Tunnels & Gypsum Partitions ---
        ("Mat_Lakhta_Fireproof_Steel", "precast_concrete", 4.0, (0.38, 0.40, 0.42), 0.34, 0.90, 0.48, 0.72, 0.90, 0.16, False, 0.04, 0.022),
        ("Mat_Lakhta_Foundation_Slab", "precast_concrete", 8.0, (0.46, 0.47, 0.48), 0.28, 0.90, 0.52, 0.66, 0.88, 0.22, False, 0.0, 0.026),
        ("Mat_Lakhta_Slurry_Wall", "precast_concrete", 6.5, (0.40, 0.41, 0.41), 0.30, 0.86, 0.56, 0.70, 0.90, 0.22, False, 0.0, 0.030),
        ("Mat_Metro_Tunnel_Concrete_Bed", "precast_concrete", 5.5, (0.34, 0.35, 0.36), 0.32, 0.84, 0.52, 0.64, 0.86, 0.18, False, 0.0, 0.024),
        ("Mat_Metro_Tunnel_Tubbing", "precast_concrete", 5.0, (0.38, 0.40, 0.42), 0.32, 0.86, 0.54, 0.66, 0.88, 0.18, False, 0.0, 0.028),
        ("Mat_Metro_Tunnel_Wet_Invert", "precast_concrete", 4.8, (0.20, 0.22, 0.23), 0.38, 0.76, 0.44, 0.18, 0.46, 0.18, False, 0.0, 0.020),
        ("Mat_Metro_Zenit_Concrete_Pier", "precast_concrete", 5.5, (0.54, 0.56, 0.58), 0.30, 0.92, 0.48, 0.58, 0.82, 0.18, False, 0.0, 0.022),
        ("Mat_Metro_Concrete_Threshold_Matte", "precast_concrete", 4.0, (0.44, 0.45, 0.46), 0.30, 0.90, 0.46, 0.62, 0.84, 0.16, False, 0.0, 0.018),
        ("Mat_Arena_Int_Tunnel_Floor", "precast_concrete", 4.5, (0.30, 0.34, 0.38), 0.40, 0.86, 0.36, 0.40, 0.68, 0.14, False, 0.0, 0.014),
        ("Mat_Interior_Partition_Wall", "plaster_facade", 4.2, (0.86, 0.86, 0.85), 0.52, 1.00, 0.18, 0.58, 0.78, 0.08, False, 0.0, 0.006),
        ("Mat_Arena_Int_VIP_Wall_Grey", "plaster_facade", 3.6, (0.32, 0.34, 0.37), 0.52, 0.90, 0.22, 0.54, 0.76, 0.10, False, 0.0, 0.008),
        # --- 9. Coastal Baltic Granite Boulders, Riprap & Railway Ballast ---
        ("Mat_Breakwater_Granite_Boulder", "granite_boulder", 4.5, (0.36, 0.34, 0.33), 0.28, 0.88, 0.72, 0.64, 0.90, 0.24, False, 0.0, 0.055),
        ("Mat_Park300_Shore_Boulder", "granite_boulder", 4.2, (0.38, 0.35, 0.33), 0.28, 0.90, 0.72, 0.62, 0.88, 0.24, False, 0.0, 0.055),
        ("Mat_Park300_Boulder_Pink", "granite_boulder", 4.0, (0.48, 0.34, 0.29), 0.36, 0.90, 0.70, 0.60, 0.86, 0.22, False, 0.0, 0.050),
        ("Mat_TriVetra_Gabion_Stone", "granite_boulder", 2.8, (0.42, 0.40, 0.38), 0.26, 0.90, 0.70, 0.66, 0.90, 0.20, False, 0.0, 0.045),
        ("Mat_Sestroretsk_Railway_Ballast", "railway_ballast", 4.5, (0.34, 0.33, 0.32), 0.26, 0.88, 0.68, 0.72, 0.94, 0.24, False, 0.0, 0.045),
        # --- 10. Interlocking Architectural Pavers & Red Bike Lanes ---
        ("Mat_Primorsky_Terracotta_Paver", "paver_brick", 3.4, (0.48, 0.24, 0.18), 0.36, 0.90, 0.56, 0.60, 0.86, 0.18, False, 0.0, 0.018),
        ("Mat_Yakhtenny_Red_Bikelane", "paver_brick", 3.8, (0.50, 0.14, 0.12), 0.52, 0.88, 0.44, 0.58, 0.84, 0.16, False, 0.0, 0.014),
        ("Mat_Passage_Boucle_Stone", "paver_stone", 3.6, (0.58, 0.56, 0.52), 0.32, 0.94, 0.48, 0.50, 0.78, 0.16, False, 0.0, 0.015),
        ("Mat_Gazprom_Pitch_Apron", "paver_stone", 5.5, (0.22, 0.34, 0.52), 0.56, 0.90, 0.36, 0.54, 0.80, 0.16, False, 0.0, 0.012),
        # --- 11. Real Nordic Birch & Baltic Scots Pine Tree Bark ---
        ("Mat_Nordic_Birch_Bark", "birch_bark", 1.8, (0.84, 0.82, 0.78), 0.48, 1.12, 0.58, 0.68, 0.92, 0.14, False, 0.0, 0.025),
        ("Mat_Baltic_Tree_Bark", "pine_bark", 2.2, (0.28, 0.19, 0.13), 0.30, 0.88, 0.68, 0.74, 0.94, 0.18, False, 0.0, 0.032),
        ("Mat_Visitor_Tree_Bark", "pine_bark", 1.8, (0.30, 0.22, 0.15), 0.30, 0.90, 0.64, 0.72, 0.92, 0.16, False, 0.0, 0.028),
        # --- 12. Auditorium Velvet, Acoustic Felt & VIP Carpets ---
        ("Mat_Lakhta_Hall_Velvet_Seat", "velvet_fabric", 1.2, (0.36, 0.05, 0.07), 0.66, 0.88, 0.28, 0.78, 0.94, 0.08, False, 0.0, 0.006),
        ("Mat_Arena_Int_VIP_Velvet", "velvet_fabric", 1.2, (0.10, 0.22, 0.44), 0.66, 0.88, 0.28, 0.76, 0.94, 0.08, False, 0.0, 0.006),
        ("Mat_Office_Acoustic_Felt", "velvet_fabric", 1.6, (0.48, 0.50, 0.54), 0.60, 0.94, 0.26, 0.80, 0.95, 0.08, False, 0.0, 0.006),
        ("Mat_Arena_Int_VIP_Carpet", "velvet_fabric", 2.0, (0.14, 0.18, 0.26), 0.64, 0.86, 0.30, 0.82, 0.95, 0.10, False, 0.0, 0.007),
        ("Mat_Planetarium_Carpet", "velvet_fabric", 2.0, (0.08, 0.10, 0.18), 0.68, 0.82, 0.28, 0.82, 0.95, 0.10, False, 0.0, 0.007),
        ("Mat_Interior_Ceiling_Acoustic", "velvet_fabric", 2.4, (0.80, 0.81, 0.82), 0.68, 1.00, 0.22, 0.76, 0.92, 0.08, False, 0.0, 0.005),
        # --- 13. Stadium Turf (preserving white FIFA lines!) & Boreal Forest/Marsh Ground ---
        ("Mat_Gazprom_Pitch_Turf", "stadium_turf", 6.5, (0.09, 0.28, 0.06), 0.35, 0.95, 0.42, 0.72, 0.92, 0.16, True, 0.0, 0.015),
        ("Mat_Yuntolovo_Marsh_Ground", "forest_ground", 16.0, (0.10, 0.16, 0.07), 0.44, 0.78, 0.55, 0.76, 0.95, 0.30, False, 0.0, 0.035),
        ("Mat_Regional_Mainland_32km", "forest_ground", 28.0, (0.11, 0.17, 0.08), 0.42, 0.80, 0.48, 0.78, 0.95, 0.30, True, 0.0, 0.035),
        # --- 14. Stage-3 Botanical Greenery Micro-Detail Overlay (preserving phytowall/olive/reed palettes!) ---
        ("Mat_Yuntolovo_Wetland_Reed", "foliage_leaves", 2.4, (0.18, 0.24, 0.09), 0.30, 0.92, 0.44, 0.52, 0.80, 0.22, True, 0.0, 0.018),
        ("Mat_Lakhta_Int_Olive_Foliage", "foliage_leaves", 0.95, (0.36, 0.44, 0.34), 0.32, 0.98, 0.42, 0.42, 0.68, 0.10, True, 0.0, 0.012),
        ("Mat_Lakhta_Int_Phytowall_Leaf", "foliage_leaves", 1.10, (0.14, 0.34, 0.10), 0.25, 0.98, 0.45, 0.38, 0.64, 0.10, True, 0.0, 0.012),
        ("Mat_Phytowall_Living_Green", "foliage_leaves", 1.10, (0.14, 0.34, 0.10), 0.25, 0.98, 0.45, 0.38, 0.64, 0.10, True, 0.0, 0.012),
        ("Mat_Piterland_Palm_Frond", "foliage_leaves", 1.60, (0.12, 0.36, 0.10), 0.35, 0.96, 0.42, 0.36, 0.60, 0.12, True, 0.0, 0.014),
        ("Mat_Visitor_Moss_Emerald", "foliage_leaves", 0.85, (0.10, 0.26, 0.06), 0.40, 0.92, 0.55, 0.68, 0.92, 0.14, True, 0.0, 0.016),
    ]
    upgraded = 0
    for row in stage2_specs:
        mname, sname, tm, tint, tfac, vmul, nstr, r0, r1, mb, b_ex, movr, bdist = row
        m = bpy.data.materials.get(mname)
        if m is not None:
            if _apply_real_pbr_to_mat(
                m, sname, tile_m=tm, tint_rgb=tint, tint_fac=tfac, val_mult=vmul,
                normal_strength=nstr, rough_min=r0, rough_max=r1, macro_breakup=mb,
                blend_existing_color=b_ex, metallic_override=movr, bump_distance=bdist,
            ):
                upgraded += 1
    print(f"[Lakhta Materials] Stage-2 Real 2K CC0 PBR upgraded {upgraded}/{len(stage2_specs)} additional materials across scene!")
    return upgraded

if __name__ == "__main__":
    mats = create_all_materials()
    print(f"Successfully generated {len(mats)} Lakhta Center procedural materials.")
