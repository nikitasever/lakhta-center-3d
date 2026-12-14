"""
lakhta_photomatch_v7_trees.py — Architectural Park 300 Landscape & Photo-Match Pass (v7.3)
Matches the real Google Maps Park 300 aerial & street photos 1-to-1:
  1. Replaces random "salt-shaker" tree scatter (`SPB_Park300_Trees`, `NB3_V5_Primorsky_Trees_3D`)
     with real St. Petersburg Park 300 landscape architecture:
       - Formal double-row alley avenues along actual `SPB_Park300_Alleys_And_Plazas` walkways
       - Continuous dense multi-row conical Blue-Green Spruce windbreak belt along the beach edge
       - Tight, species-grouped billowy tree islands ("куртины"): Bright Lime-Yellow Weeping Willow
         clusters on the right/foreground, Dark Emerald Linden/Poplar groves framing the central
         avenue & western circular meadow, and neat Silver Birch boulevard rows along Primorsky
       - 6 wide, completely open, velvety deep-emerald sunlit meadows between the groves!
  2. Builds 5 dense volumetric Northern 3D tree species with slender trunks (`r=0.14m`), tightly
     packed real Poly Haven leaf sprigs, and baked 3D CrownAO vertex shading (`PM7_CrownGrad`).
  3. Rotates daytime Sun (`Sun_Lakhta`) to SE `(+0.56, -0.54, +0.63)` (`E=10.2`, `angle=0.54 deg`)
     so Primorsky Prospekt facades blaze in warm sunlit white & red terracotta brick.
  4. Calibrates crystal-clear Baltic July Azure-Cyan sky (`#2A94DE`), silky mirror-gradient bay,
     deep velvety emerald lawns (`Val=0.58`), warm golden-beige otsev paths, View-Z distance-faded
     3D grass tufts, wet-shoreline golden sand, and subtle DSLR compositor Fog Glow.
"""

from __future__ import annotations

import math
import random
from typing import List, Sequence, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

import lakhta_photomatch_lookdev as pm6


# ---------------------------------------------------------------------------
# 1. MATERIALS FOR 5 NORTHERN BALTIC TREE SPECIES
# ---------------------------------------------------------------------------

def _make_northern_leaf_material(
    name: str,
    src_mat: bpy.types.Material,
    tint_shadow: Tuple[float, float, float],
    tint_sunlit: Tuple[float, float, float],
    sss_weight: float = 0.42,
    roughness: float = 0.36,
) -> bpy.types.Material:
    """Clone real Poly Haven alpha-cutout leaf shader driven by baked 3D CrownAO (`PM7_CrownGrad`)."""
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = src_mat.copy()
    mat.name = name
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return mat

    for n in list(nt.nodes):
        if n.name.startswith(("PM6_", "PM7_")):
            nt.nodes.remove(n)

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.name = "PM7_CrownAttr"
    attr.attribute_name = "PM7_CrownGrad"
    attr.location = (bsdf.location.x - 900, bsdf.location.y + 420)

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.name = "PM7_CrownRamp"
    ramp.location = (bsdf.location.x - 660, bsdf.location.y + 420)
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (*tint_shadow, 1.0)
    ramp.color_ramp.elements[-1].position = 0.88
    ramp.color_ramp.elements[-1].color = (*tint_sunlit, 1.0)
    # Use Color output from bmesh Color Attribute so CrownAO dark core -> sunlit top reads 100% accurately!
    nt.links.new(attr.outputs["Color"], ramp.inputs["Fac"])

    oinfo = nt.nodes.new("ShaderNodeObjectInfo")
    oinfo.name = "PM7_ObjInfo"
    oinfo.location = (bsdf.location.x - 900, bsdf.location.y + 660)

    mr_var = nt.nodes.new("ShaderNodeMapRange")
    mr_var.name = "PM7_ObjVar"
    mr_var.inputs["To Min"].default_value = 0.78
    mr_var.inputs["To Max"].default_value = 1.18
    mr_var.location = (bsdf.location.x - 660, bsdf.location.y + 660)
    nt.links.new(oinfo.outputs["Random"], mr_var.inputs["Value"])

    mr_hue = nt.nodes.new("ShaderNodeMapRange")
    mr_hue.name = "PM7_ObjHue"
    mr_hue.inputs["To Min"].default_value = 0.474
    mr_hue.inputs["To Max"].default_value = 0.526
    mr_hue.location = (bsdf.location.x - 660, bsdf.location.y + 840)
    nt.links.new(oinfo.outputs["Random"], mr_hue.inputs["Value"])

    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        orig_tex = bc.links[0].from_socket
        gam = nt.nodes.new("ShaderNodeGamma")
        gam.name = "PM7_LeafTexGam"
        gam.inputs["Gamma"].default_value = 0.45
        gam.location = (bsdf.location.x - 660, bsdf.location.y + 160)
        nt.links.new(orig_tex, gam.inputs["Color"])

        mix_c = nt.nodes.new("ShaderNodeMix")
        mix_c.name = "PM7_LeafTint"
        mix_c.data_type = "RGBA"
        mix_c.blend_type = "MULTIPLY"
        mix_c.inputs[0].default_value = 0.94
        mix_c.location = (bsdf.location.x - 360, bsdf.location.y + 300)
        nt.links.new(gam.outputs["Color"], mix_c.inputs[6])
        nt.links.new(ramp.outputs["Color"], mix_c.inputs[7])

        hsv_v = nt.nodes.new("ShaderNodeHueSaturation")
        hsv_v.name = "PM7_LeafHueVar"
        hsv_v.location = (bsdf.location.x - 160, bsdf.location.y + 300)
        nt.links.new(mr_hue.outputs["Result"], hsv_v.inputs["Hue"])
        nt.links.new(mr_var.outputs["Result"], hsv_v.inputs["Value"])
        nt.links.new(mix_c.outputs[2], hsv_v.inputs["Color"])
        nt.links.new(hsv_v.outputs["Color"], bc)
    else:
        nt.links.new(ramp.outputs["Color"], bc)

    if "Subsurface Weight" in bsdf.inputs and not bsdf.inputs["Subsurface Weight"].is_linked:
        bsdf.inputs["Subsurface Weight"].default_value = sss_weight
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.08
    if "Roughness" in bsdf.inputs:
        if bsdf.inputs["Roughness"].is_linked:
            for l in list(bsdf.inputs["Roughness"].links):
                nt.links.remove(l)
        # Authentic waxy July summer leaf cuticle -> crisp sky-specular glints on sunlit upper leaves!
        bsdf.inputs["Roughness"].default_value = max(0.40, min(0.56, roughness))
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.44
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
        bsdf.inputs["Coat Roughness"].default_value = 0.34
    return mat


def _make_bark_material(name: str, is_birch: bool = False) -> bpy.types.Material:
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.88
    if is_birch:
        geo = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.5, 1.5, 12.0)
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 3.2
        ns.inputs["Detail"].default_value = 8.0
        rmp = nt.nodes.new("ShaderNodeValToRGB")
        rmp.color_ramp.elements[0].position = 0.28
        rmp.color_ramp.elements[0].color = (0.04, 0.038, 0.035, 1.0)
        rmp.color_ramp.elements[-1].position = 0.42
        rmp.color_ramp.elements[-1].color = (0.72, 0.70, 0.66, 1.0)
        nt.links.new(geo.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
        nt.links.new(ns.outputs["Fac"], rmp.inputs["Fac"])
        nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (0.058, 0.046, 0.034, 1.0)
    return mat


# ---------------------------------------------------------------------------
# 2. PROCEDURAL VOLUMETRIC 3D TREE PROTOTYPES (SLENDER TRUNKS + LUSH CROWNS)
# ---------------------------------------------------------------------------

def _append_tapered_branch(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: float, mat_idx: int, segs: int = 6):
    d = p1 - p0
    if d.length < 1e-4:
        return
    z_ax = d.normalized()
    up = Vector((0, 0, 1)) if abs(z_ax.z) < 0.92 else Vector((1, 0, 0))
    x_ax = up.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    ring0, ring1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        off = x_ax * math.cos(a) + y_ax * math.sin(a)
        ring0.append(bm.verts.new(p0 + off * r0))
        ring1.append(bm.verts.new(p1 + off * r1))
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_idx
        f.smooth = True


def _build_dense_broadleaf_prototype(
    name: str,
    leaf_src_obj: bpy.types.Object,
    leaf_mat: bpy.types.Material,
    bark_mat: bpy.types.Material,
    seed: int,
    trunk_h: float,
    crown_center_z: float,
    crown_rx: float,
    crown_rz: float,
    num_lobes: int,
    num_sprigs: int,
    sprig_scale: float,
    trunk_r0: float = 0.145,
) -> bpy.types.Object:
    """Build a real-scale (9-15m tall!) dense billowy Northern broadleaf tree with graceful slender trunk."""
    rng = random.Random(seed)
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    src_me = leaf_src_obj.data
    src_verts = [v.co.copy() for v in src_me.vertices]
    center_s = sum(src_verts, Vector((0, 0, 0))) / max(1, len(src_verts))
    src_verts = [v - center_s for v in src_verts]
    src_polys = [list(p.vertices) for p in src_me.polygons]
    uv_src = src_me.uv_layers.active.data if src_me.uv_layers.active else None
    src_poly_uvs = [[uv_src[li].uv.copy() for li in p.loop_indices] for p in src_me.polygons] if uv_src else []

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    col_layer = bm.loops.layers.color.new("PM7_CrownGrad")

    # Graceful slender real-meter trunk (base r = 0.14-0.18m for 10-14m tree!)
    p_base = Vector((0.0, 0.0, -0.20))
    p_mid = Vector((rng.uniform(-0.10, 0.10), rng.uniform(-0.10, 0.10), trunk_h * 0.62))
    p_top = Vector((rng.uniform(-0.14, 0.14), rng.uniform(-0.14, 0.14), trunk_h))
    _append_tapered_branch(bm, p_base, p_mid, trunk_r0, trunk_r0 * 0.76, mat_idx=0, segs=7)
    _append_tapered_branch(bm, p_mid, p_top, trunk_r0 * 0.76, trunk_r0 * 0.48, mat_idx=0, segs=6)

    # Billowy puffy multi-lobe crown silhouette (merges seamlessly in tight groves!)
    lobes = [(Vector((0.0, 0.0, crown_center_z + crown_rz * 0.28)), crown_rx * 0.74, crown_rz * 0.68)]
    for i in range(num_lobes):
        ang = (2.0 * math.pi * i / num_lobes) + rng.uniform(-0.26, 0.26)
        rad = crown_rx * rng.uniform(0.36, 0.60)
        lz = crown_center_z + crown_rz * rng.uniform(-0.34, 0.32)
        lpos = Vector((math.cos(ang) * rad, math.sin(ang) * rad, lz))
        lrx = crown_rx * rng.uniform(0.48, 0.65)
        lrz = crown_rz * rng.uniform(0.46, 0.65)
        lobes.append((lpos, lrx, lrz))
        _append_tapered_branch(bm, p_mid.lerp(p_top, rng.uniform(0.4, 1.0)), lpos * 0.80 + Vector((0, 0, crown_center_z * 0.20)), trunk_r0 * 0.45, trunk_r0 * 0.18, mat_idx=0, segs=5)

    # Soft inner shadowed core spheres (zero hollow sky holes through dense canopies!)
    for lpos, lrx, lrz in lobes:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in ret["verts"]:
            nj = 0.85 + 0.30 * rng.random()
            v.co = Vector((lpos.x + v.co.x * lrx * 0.58 * nj, lpos.y + v.co.y * lrx * 0.58 * nj, lpos.z + v.co.z * lrz * 0.54 * nj))
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = 1
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
                lp[col_layer] = (0.24, 0.24, 0.24, 1.0)

    # Dense overlapping outer leaf sprigs + 3D spherical CrownAO
    crown_c = Vector((0.0, 0.0, crown_center_z))
    for i in range(num_sprigs):
        lpos, lrx, lrz = lobes[i % len(lobes)]
        u = rng.uniform(-1.0, 1.0)
        th = rng.uniform(0.0, 2.0 * math.pi)
        s = math.sqrt(max(0.0, 1.0 - u * u))
        r_shell = rng.uniform(0.44, 1.06)
        pos = Vector((
            lpos.x + s * math.cos(th) * lrx * r_shell,
            lpos.y + s * math.sin(th) * lrx * r_shell,
            lpos.z + u * lrz * r_shell,
        ))
        out_dir = (pos - crown_c)
        if out_dir.length < 1e-3:
            out_dir = Vector((0, 0, 1))
        rot_q = out_dir.normalized().to_track_quat("Z", "Y")
        rot_j = Euler((rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.uniform(0, 6.283))).to_quaternion()
        sc = sprig_scale * rng.uniform(0.80, 1.25)
        mat_xform = Matrix.Translation(pos) @ (rot_q @ rot_j).to_matrix().to_4x4() @ Matrix.Scale(sc, 4)

        rel_h = max(0.0, min(1.0, (pos.z - (crown_center_z - crown_rz)) / max(0.1, 2.0 * crown_rz)))
        rel_r = max(0.0, min(1.0, (pos - crown_c).length / max(0.1, max(crown_rx, crown_rz))))
        ao_val = max(0.10, min(1.0, 0.60 * rel_h + 0.40 * rel_r + rng.uniform(-0.08, 0.08)))

        new_verts = [bm.verts.new(mat_xform @ sv) for sv in src_verts]
        for pi, poly in enumerate(src_polys):
            try:
                f = bm.faces.new([new_verts[vi] for vi in poly])
            except ValueError:
                continue
            f.material_index = 1
            f.smooth = True
            puv = src_poly_uvs[pi] if pi < len(src_poly_uvs) else None
            for li, lp in enumerate(f.loops):
                if puv and li < len(puv):
                    lp[uv_layer].uv = puv[li]
                lp[col_layer] = (ao_val, ao_val, ao_val, 1.0)

    me = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bark_mat)
    me.materials.append(leaf_mat)
    me.update()
    return bpy.data.objects.new(name, me)


def _build_conical_spruce_prototype(
    name: str,
    leaf_src_obj: bpy.types.Object,
    needle_mat: bpy.types.Material,
    bark_mat: bpy.types.Material,
    seed: int = 77,
) -> bpy.types.Object:
    """Fluffy photo-realistic conical Baltic Blue-Green Spruce (`Picea pungens`, 11.5m tall) using 165 real sprigs!"""
    rng = random.Random(seed)
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    src_me = leaf_src_obj.data
    src_verts = [v.co.copy() for v in src_me.vertices]
    center_s = sum(src_verts, Vector((0, 0, 0))) / max(1, len(src_verts))
    src_verts = [v - center_s for v in src_verts]
    src_polys = [list(p.vertices) for p in src_me.polygons]
    uv_src = src_me.uv_layers.active.data if src_me.uv_layers.active else None
    src_poly_uvs = [[uv_src[li].uv.copy() for li in p.loop_indices] for p in src_me.polygons] if uv_src else []

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    col_layer = bm.loops.layers.color.new("PM7_CrownGrad")
    H = 11.5
    _append_tapered_branch(bm, Vector((0, 0, -0.15)), Vector((0, 0, H * 0.94)), 0.16, 0.03, mat_idx=0, segs=6)

    for zc, rc in [(2.6, 1.45), (5.0, 1.08), (7.4, 0.68), (9.5, 0.32)]:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in ret["verts"]:
            v.co = Vector((v.co.x * rc, v.co.y * rc, zc + v.co.z * (rc * 1.15)))
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = 1
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
                lp[col_layer] = (0.18, 0.18, 0.18, 1.0)

    n_sprigs = 165
    for i in range(n_sprigs):
        frac = (i / float(n_sprigs)) ** 0.85
        z = 0.70 + frac * (H - 0.80)
        max_r = 2.95 * (1.0 - 0.90 * frac) + 0.18
        r = max_r * rng.uniform(0.45, 1.05)
        ang = i * 2.39996 + rng.uniform(-0.22, 0.22)
        pos = Vector((math.cos(ang) * r, math.sin(ang) * r, z + rng.uniform(-0.18, 0.18)))
        out_dir = Vector((math.cos(ang), math.sin(ang), -0.35 + 0.65 * frac)).normalized()
        rot_q = out_dir.to_track_quat("Z", "Y")
        rot_j = Euler((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0, 6.283))).to_quaternion()
        sc = (2.80 * (1.0 - 0.55 * frac) + 0.75) * rng.uniform(0.85, 1.22)
        mat_xform = Matrix.Translation(pos) @ (rot_q @ rot_j).to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
        ao_val = max(0.14, min(1.0, 0.52 * frac + 0.48 * (r / max(0.2, max_r)) + rng.uniform(-0.08, 0.08)))

        new_verts = [bm.verts.new(mat_xform @ sv) for sv in src_verts]
        for pi, poly in enumerate(src_polys):
            try:
                f = bm.faces.new([new_verts[vi] for vi in poly])
            except ValueError:
                continue
            f.material_index = 1
            f.smooth = True
            puv = src_poly_uvs[pi] if pi < len(src_poly_uvs) else None
            for li, lp in enumerate(f.loops):
                if puv and li < len(puv):
                    lp[uv_layer].uv = puv[li]
                lp[col_layer] = (ao_val, ao_val, ao_val, 1.0)

    me = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(bark_mat)
    me.materials.append(needle_mat)
    me.update()
    return bpy.data.objects.new(name, me)


# ---------------------------------------------------------------------------
# 3. ARCHITECTURAL PARK 300 LANDSCAPE LAYOUT (NO RANDOM SALT-SHAKER SCATTER!)
# ---------------------------------------------------------------------------

def _make_zone_scatterer(
    name: str,
    pts: Sequence[Tuple],
    proto_col: bpy.types.Collection,
    target_col: bpy.types.Collection,
    seed: int = 101,
) -> bpy.types.Object:
    """Create Geometry Nodes instance scatterer supporting asymmetric 3D scale (sx,sy,sz), organic lean (rx,ry,yaw) & randomized prototype selection!"""
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    me.from_pydata([(p[0], p[1], p[2]) for p in pts], [], [])
    me.update()

    # Support both legacy 5-tuple (x,y,z,s,yaw) and v10 9-tuple (x,y,z, sx,sy,sz, rx,ry,yaw)
    a_sc = me.attributes.new("gn_scale_vec", "FLOAT_VECTOR", "POINT")
    a_rot = me.attributes.new("gn_rot", "FLOAT_VECTOR", "POINT")
    a_idx = me.attributes.new("gn_proto_idx", "INT", "POINT")
    rng_i = random.Random(seed)
    sflat: List[float] = []
    rflat: List[float] = []
    iflat: List[int] = []
    for p in pts:
        if len(p) >= 9:
            sflat.extend([p[3], p[4], p[5]])
            rflat.extend([p[6], p[7], p[8]])
        else:
            sflat.extend([p[3], p[3], p[3]])
            rflat.extend([0.0, 0.0, p[4]])
        iflat.append(rng_i.randint(0, 9999))
    a_sc.data.foreach_set("vector", sflat)
    a_rot.data.foreach_set("vector", rflat)
    a_idx.data.foreach_set("value", iflat)

    obj = bpy.data.objects.new(name, me)
    target_col.objects.link(obj)
    mod = obj.modifiers.new("GN_Zone", "NODES")
    ng = bpy.data.node_groups.new(f"GN_{name}", "GeometryNodeTree")
    mod.node_group = ng
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ni = ng.nodes.new("NodeGroupInput")
    no = ng.nodes.new("NodeGroupOutput")
    nc = ng.nodes.new("GeometryNodeCollectionInfo")
    nc.inputs["Collection"].default_value = proto_col
    nc.inputs["Separate Children"].default_value = True
    nc.inputs["Reset Children"].default_value = True
    ns = ng.nodes.new("GeometryNodeInputNamedAttribute")
    ns.data_type = "FLOAT_VECTOR"
    ns.inputs["Name"].default_value = "gn_scale_vec"
    nr = ng.nodes.new("GeometryNodeInputNamedAttribute")
    nr.data_type = "FLOAT_VECTOR"
    nr.inputs["Name"].default_value = "gn_rot"
    nidx = ng.nodes.new("GeometryNodeInputNamedAttribute")
    nidx.data_type = "INT"
    nidx.inputs["Name"].default_value = "gn_proto_idx"
    nin = ng.nodes.new("GeometryNodeInstanceOnPoints")
    nin.inputs["Pick Instance"].default_value = True
    ng.links.new(ni.outputs["Geometry"], nin.inputs["Points"])
    ng.links.new(nc.outputs["Instances"], nin.inputs["Instance"])
    ng.links.new(nidx.outputs["Attribute"], nin.inputs["Instance Index"])
    ng.links.new(nr.outputs["Attribute"], nin.inputs["Rotation"])
    ng.links.new(ns.outputs["Attribute"], nin.inputs["Scale"])
    ng.links.new(nin.outputs["Instances"], no.inputs["Geometry"])

    # Stage-1 isolation keyframes (hidden f=1..261, visible f=262..1440)
    obj.hide_viewport = True
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_viewport", frame=1)
    obj.keyframe_insert(data_path="hide_render", frame=1)
    obj.keyframe_insert(data_path="hide_viewport", frame=261)
    obj.keyframe_insert(data_path="hide_render", frame=261)
    obj.hide_viewport = False
    obj.hide_render = False
    obj.keyframe_insert(data_path="hide_viewport", frame=262)
    obj.keyframe_insert(data_path="hide_render", frame=262)
    return obj


def _resample_poly(pts: Sequence[Tuple[float, float]], step: float) -> List[Tuple[float, float, float]]:
    out = []
    for i in range(len(pts) - 1):
        a = Vector(pts[i])
        b = Vector(pts[i + 1])
        d = b - a
        L = d.length
        if L < 1e-3:
            continue
        yaw = math.atan2(d.y, d.x)
        n = max(1, int(L / step))
        for k in range(n + (1 if i == len(pts) - 2 else 0)):
            p = a.lerp(b, k / float(n))
            out.append((p.x, p.y, yaw))
    return out


def build_architectural_park300_landscape(scene) -> dict:
    """
    Replace random salt-shaker tree scatter with structured Park 300 landscape architecture:
      - Formal double-row tree avenues framing the real alleys & central axis
      - Dense continuous conical Blue-Green Spruce windbreak belt along the left beach edge
      - Tight species-grouped billowy tree islands ("куртины"): bright lime-yellow Willows on the
        right/foreground, lush dark-emerald Lindens/Poplars along avenues & western circle rim,
        white-bark Silver Birches along Primorsky Prospekt & Lighthouse colonnade backdrop
      - Wide, clean, velvety deep-emerald open sunlit meadows between the groves!
    """
    leaf_src = bpy.data.objects.get("tree_small_02_leaves_b_LOD1")
    src_leaf_mat = bpy.data.materials.get("tree_small_02_leaves")
    if not leaf_src or not src_leaf_mat:
        return {"ok": False}

    # Build 4 dedicated single-species prototype collections so zones are botanically cohesive (NOT confetti!)
    m_linden = _make_northern_leaf_material("PM7_Mat_Linden_Leaf",      src_leaf_mat, (0.015, 0.048, 0.010), (0.14, 0.34, 0.038), sss_weight=0.38)
    m_poplar = _make_northern_leaf_material("PM7_Mat_Poplar_Leaf",      src_leaf_mat, (0.010, 0.036, 0.008), (0.10, 0.26, 0.030), sss_weight=0.35)
    m_willow = _make_northern_leaf_material("PM7_Mat_Willow_Lime",      src_leaf_mat, (0.042, 0.098, 0.014), (0.32, 0.50, 0.050), sss_weight=0.50)
    m_birch  = _make_northern_leaf_material("PM7_Mat_Birch_Leaf",       src_leaf_mat, (0.022, 0.072, 0.012), (0.21, 0.42, 0.048), sss_weight=0.44)
    # Deep cool glaucous blue-green spruce matching the iconic dark evergreen wedge on bottom-left of real photo!
    m_spruce = _make_northern_leaf_material("PM7_Mat_Spruce_BlueGreen", src_leaf_mat, (0.006, 0.024, 0.020), (0.038, 0.092, 0.068), sss_weight=0.16, roughness=0.56)

    m_bark_dark  = _make_bark_material("PM7_Mat_Bark_Dark",  is_birch=False)
    m_bark_birch = _make_bark_material("PM7_Mat_Bark_Birch", is_birch=True)

    def _fresh_proto_col(cname: str):
        c = bpy.data.collections.get(cname)
        if c is None:
            c = bpy.data.collections.new(cname)
            scene.collection.children.link(c)
        for o in list(c.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        return c

    c_linden = _fresh_proto_col("PM7_Proto_Linden_Oak")
    c_willow = _fresh_proto_col("PM7_Proto_Willow_Lime")
    c_birch  = _fresh_proto_col("PM7_Proto_Birch_Silver")
    c_spruce = _fresh_proto_col("PM7_Proto_Spruce_BlueGreen")

    # Real-meter scale prototypes (height 10..15m, slender realistic trunks r=0.14-0.17m!)
    c_linden.objects.link(_build_dense_broadleaf_prototype("PM7_Tree_Linden_Lush",  leaf_src, m_linden, m_bark_dark,  701, 3.6, 6.8, 3.85, 3.55, 7, 130, 3.7, trunk_r0=0.16))
    c_linden.objects.link(_build_dense_broadleaf_prototype("PM7_Tree_Poplar_Tall",  leaf_src, m_poplar, m_bark_dark,  704, 4.2, 8.6, 3.45, 4.65, 8, 138, 3.8, trunk_r0=0.17))
    c_willow.objects.link(_build_dense_broadleaf_prototype("PM7_Tree_Willow_Lime",  leaf_src, m_willow, m_bark_dark,  702, 2.8, 5.8, 4.35, 3.45, 8, 140, 4.1, trunk_r0=0.15))
    c_birch.objects.link( _build_dense_broadleaf_prototype("PM7_Tree_Birch_Silver", leaf_src, m_birch,  m_bark_birch, 703, 4.4, 7.6, 3.25, 3.95, 7, 125, 3.5, trunk_r0=0.13))
    c_spruce.objects.link(_build_conical_spruce_prototype( "PM7_Tree_Spruce_BlueGreen", leaf_src, m_spruce, m_bark_dark, seed=709))

    # Exclude all prototype collections from ViewLayer
    proto_names = {"PM7_Proto_Linden_Oak", "PM7_Proto_Willow_Lime", "PM7_Proto_Birch_Silver", "PM7_Proto_Spruce_BlueGreen"}
    for lc in scene.view_layers[0].layer_collection.children:
        if lc.name in proto_names:
            lc.exclude = True

    # Build fast BVH over `SPB_Park300_Alleys_And_Plazas` so ZERO trees land on granite walkways or plazas!
    o_park = bpy.data.objects.get("SPB_Park300_Alleys_And_Plazas")
    bvh_park = None
    park_mats: List[str] = []
    park_pmats: List[int] = []
    if o_park and o_park.type == "MESH":
        bm_p = bmesh.new()
        bm_p.from_mesh(o_park.data)
        bm_p.transform(o_park.matrix_world)
        bvh_park = BVHTree.FromBMesh(bm_p)
        park_mats = [s.material.name.lower() if s.material else "" for s in o_park.material_slots]
        park_pmats = [f.material_index for f in bm_p.faces]
        bm_p.free()

    def _ground_check(x: float, y: float) -> Tuple[bool, float]:
        """Return (is_allowed_lawn, z). Strictly rejects granite walkways, plazas, Primorsky asphalt & beach sand!"""
        # Keep Primorsky Prospekt asphalt completely clear
        y_road = -138.0 - 0.283 * (x - 800.0)
        if abs(y - y_road) < 15.0:
            return False, 0.42
        # Keep hero Primorsky bus-stop sightline clear
        if 1518.0 <= x <= 1586.0 and -386.0 <= y <= -344.0:
            return False, 0.42
        # Keep Lighthouse Plaza & fountain basin clear (radius 44m)
        if math.hypot(x - 1265.5, y + 613.5) < 44.0:
            return False, 0.44
        if bvh_park is not None:
            loc, _nrm, idx, _dist = bvh_park.ray_cast(Vector((x, y, 25.0)), Vector((0.0, 0.0, -1.0)), 35.0)
            if loc is not None and idx < len(park_pmats):
                mi = park_pmats[idx]
                mname = park_mats[mi] if 0 <= mi < len(park_mats) else ""
                if "granite" in mname or "fountain" in mname or "mullion" in mname:
                    return False, float(loc.z)
                if "lawn" in mname:
                    return True, float(loc.z)
        return True, 0.42

    # Open sunlit emerald meadows matching real Google Maps drone photo (NO stray trees inside!)
    open_meadows = [
        # (cx, cy, rx, ry, rot_rad)
        (925.0,  -415.0, 62.0, 56.0, 0.0),    # 1. Iconic Western Circular Open Emerald Lawn (near Lakhta/bay!)
        (1465.0, -515.0, 64.0, 42.0, -0.32),  # 2. Central-East Wide Sunlit Meadow (between central axis & Primorsky!)
        (1520.0, -618.0, 48.0, 30.0, -0.25),  # 3. Foreground-Left Sunlit Lawn (right behind beach spruce wall!)
        (1140.0, -495.0, 50.0, 38.0, -0.20),  # 4. Central-West Open Meadow (between Lighthouse & Western Circle!)
        (1345.0, -415.0, 44.0, 30.0, -0.28),  # 5. North-Central Open Clearing alongside Primorsky boulevard!
    ]

    def _in_open_meadow(x: float, y: float) -> bool:
        for cx, cy, rx, ry, ang in open_meadows:
            dx, dy = x - cx, y - cy
            ca, sa = math.cos(-ang), math.sin(-ang)
            lx = dx * ca - dy * sa
            ly = dx * sa + dy * ca
            if (lx / rx) ** 2 + (ly / ry) ** 2 < 1.0:
                return True
        return False

    rng = random.Random(7300)
    pts_spruce: List[Tuple] = []
    pts_linden: List[Tuple] = []
    pts_willow: List[Tuple] = []
    pts_birch:  List[Tuple] = []

    def _add_pt(
        bucket: list,
        x: float,
        y: float,
        sc_lo: float,
        sc_hi: float,
        respect_meadows: bool = True,
        xy_asym: float = 0.22,
        z_asym: float = 0.22,
        max_tilt_deg: float = 5.5,
    ):
        if respect_meadows and _in_open_meadow(x, y):
            return
        ok, z = _ground_check(x, y)
        if not ok:
            return
        base = rng.uniform(sc_lo, sc_hi)
        # Subtle natural age variety without giant monster outliers (hard-clamped to natural St. Petersburg heights!)
        r_age = rng.random()
        if r_age < 0.14:
            base *= rng.uniform(0.76, 0.88)
        elif r_age > 0.88:
            base *= rng.uniform(1.06, 1.15)
        sx = max(0.65, min(sc_hi * 1.18, base * rng.uniform(1.0 - xy_asym, 1.0 + xy_asym)))
        sy = max(0.65, min(sc_hi * 1.18, base * rng.uniform(1.0 - xy_asym, 1.0 + xy_asym)))
        sz = max(0.66, min(sc_hi * 1.18, base * rng.uniform(1.0 - z_asym,  1.0 + z_asym)))
        tilt = math.radians(max_tilt_deg)
        rx = rng.uniform(-tilt, tilt)
        ry = rng.uniform(-tilt, tilt)
        yaw = rng.uniform(0.0, 6.283)
        bucket.append((x, y, z, sx, sy, sz, rx, ry, yaw))

    # ------------------------------------------------------------------
    # FORMATION 1: Dense Natural Spiky Blue-Green Spruce Windbreak Wedge along Left Beach Edge!
    # Matches the iconic jagged dark blue-green conifer wedge on bottom-left of Real Photo #1!
    # ------------------------------------------------------------------
    beach_spruce_lines = [
        [(1665.0, -712.0), (1525.0, -686.0), (1382.0, -658.0)],  # East beach foreground spruce wedge!
        [(1185.0, -612.0), (1030.0, -552.0), (860.0,  -482.0)],  # West beach coastal spruce belt!
    ]
    for line in beach_spruce_lines:
        for px, py, yaw in _resample_poly(line, step=4.2):
            nx, ny = -math.sin(yaw), math.cos(yaw)
            for r_idx, row_d in enumerate((6.8, 12.2, 18.0, 24.5, 31.0)):
                if r_idx >= 4 and rng.random() < 0.42:
                    continue
                sx = px + nx * (row_d + rng.uniform(-2.2, 2.2)) + math.cos(yaw) * rng.uniform(-2.0, 2.0)
                sy = py + ny * (row_d + rng.uniform(-2.2, 2.2)) + math.sin(yaw) * rng.uniform(-2.0, 2.0)
                if math.hypot(sx - 1265.5, sy + 613.5) < 68.0:
                    continue
                h_lo, h_hi = (0.72, 0.96) if r_idx >= 3 else (0.90, 1.22)
                _add_pt(pts_spruce, sx, sy, h_lo, h_hi, respect_meadows=False, xy_asym=0.14, z_asym=0.18, max_tilt_deg=2.5)

    # ------------------------------------------------------------------
    # FORMATION 2: Lush Cohesive Multi-Species Park 300 Alley Woodlands (True 8-14m overlapping canopy bands!)
    # Keeps the warm peach-beige central otsev avenue clearly open while building rich continuous groves!
    # ------------------------------------------------------------------
    formal_alleys = [
        [(1620.0, -605.0), (1440.0, -552.0), (1265.0, -498.0), (1085.0, -445.0), (985.0, -418.0)],
        [(1310.0, -580.0), (1410.0, -515.0), (1515.0, -445.0)],
        [(1220.0, -580.0), (1105.0, -518.0), (995.0,  -455.0)],
        [(1265.5, -562.0), (1265.5, -455.0), (1265.5, -355.0)],
        [(845.0,  -458.0), (765.0,  -385.0), (690.0,  -305.0)],
    ]
    for alley in formal_alleys:
        for px, py, yaw in _resample_poly(alley, step=6.2):
            nx, ny = -math.sin(yaw), math.cos(yaw)
            for side in (-1.0, 1.0):
                for row_off in (10.8, 17.5, 24.2):
                    if row_off > 20.0 and rng.random() < 0.45:
                        continue
                    if 14.0 < row_off <= 20.0 and rng.random() < 0.16:
                        continue
                    if row_off <= 14.0 and rng.random() < 0.06:
                        continue
                    lat_j = rng.uniform(-2.6, 4.2) if row_off > 14.0 else rng.uniform(-0.8, 2.8)
                    lon_j = rng.uniform(-2.8, 2.8)
                    ax = px + nx * side * (row_off + lat_j) + math.cos(yaw) * lon_j
                    ay = py + ny * side * (row_off + lat_j) + math.sin(yaw) * lon_j
                    sp_roll = rng.random()
                    if row_off > 14.0 and sp_roll < 0.12:
                        _add_pt(pts_birch, ax, ay, 0.86, 1.16, respect_meadows=True, xy_asym=0.20, z_asym=0.20, max_tilt_deg=5.5)
                    elif row_off > 14.0 and sp_roll < 0.22:
                        _add_pt(pts_willow, ax, ay, 0.90, 1.20, respect_meadows=True, xy_asym=0.22, z_asym=0.18, max_tilt_deg=5.0)
                    else:
                        _add_pt(pts_linden, ax, ay, 0.90, 1.24, respect_meadows=(row_off > 14.0), xy_asym=0.24, z_asym=0.22, max_tilt_deg=5.0)

    # Lush continuous woodland ring framing the iconic Western Circular Open Emerald Lawn (r = 64..96m)!
    for k in range(54):
        ang = 2.0 * math.pi * k / 54.0 + rng.uniform(-0.03, 0.03)
        for r_i, dr in enumerate((65.0, 76.0, 88.0)):
            if r_i == 2 and rng.random() < 0.18:
                continue
            rad_j = dr + rng.uniform(-3.2, 3.8)
            rx = 925.0 + math.cos(ang) * rad_j
            ry = -415.0 + math.sin(ang) * rad_j
            if -555.0 < ry < -215.0:
                if r_i == 2 and rng.random() < 0.16:
                    _add_pt(pts_willow, rx, ry, 0.92, 1.22, respect_meadows=False, xy_asym=0.22, z_asym=0.18, max_tilt_deg=5.0)
                else:
                    _add_pt(pts_linden, rx, ry, 0.92, 1.26, respect_meadows=False, xy_asym=0.24, z_asym=0.22, max_tilt_deg=5.0)

    # Dense lush backdrop wall behind Lighthouse Colonnade — calibrated 7.5-11m height matching Real Photo #2!
    for k in range(58):
        ang = math.radians(12.0 + k * (156.0 / 57.0)) + rng.uniform(-0.02, 0.02)
        for dr in (48.0, 58.0, 69.0, 81.0):
            bx = 1265.5 + math.cos(ang) * (dr + rng.uniform(-2.6, 3.0))
            by = -613.5 + math.sin(ang) * (dr + rng.uniform(-2.6, 3.0))
            if dr < 55.0 and rng.random() < 0.30:
                _add_pt(pts_birch, bx, by, 0.78, 1.00, respect_meadows=False, xy_asym=0.18, z_asym=0.16, max_tilt_deg=4.5)
            else:
                _add_pt(pts_linden, bx, by, 0.80, 1.06, respect_meadows=False, xy_asym=0.20, z_asym=0.16, max_tilt_deg=4.5)

    # ------------------------------------------------------------------
    # FORMATION 3: Lush Overlapping Billowy Golden-Lime Weeping Willow & Woodland Islands!
    # ------------------------------------------------------------------
    willow_islands = [
        (1605.0, -525.0, 48.0, 36.0, 74),  # Foreground-right iconic billowy lime willow cluster!
        (1535.0, -440.0, 44.0, 34.0, 62),  # Mid-right willow island next to Primorsky!
        (1385.0, -485.0, 44.0, 32.0, 60),  # Center-right sunlit willow grove!
        (1245.0, -385.0, 48.0, 32.0, 68),  # North-center willow grove framing Primorsky!
        (1095.0, -335.0, 50.0, 32.0, 68),  # Mid-west willow cluster alongside Primorsky!
        (1475.0, -642.0, 34.0, 24.0, 38),  # Foreground-left willow accent behind spruce wall!
        (1580.0, -405.0, 38.0, 24.0, 46),  # Far-right corner framing Primorsky avenue!
        (1555.0, -560.0, 34.0, 24.0, 42),  # Foreground-right rolling willow cluster balancing Real Photo #1!
        (1635.0, -475.0, 36.0, 24.0, 44),  # Far-right lush golden-lime border along meadow edge!
    ]
    for cx, cy, rx, ry, cnt in willow_islands:
        for _ in range(cnt):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rad = math.sqrt(rng.random()) * (0.88 + 0.22 * math.sin(ang * 3.0))
            wx = cx + math.cos(ang) * rx * rad
            wy = cy + math.sin(ang) * ry * rad
            if rng.random() < 0.24:
                _add_pt(pts_linden, wx, wy, 0.88, 1.22, respect_meadows=True, xy_asym=0.24, z_asym=0.22, max_tilt_deg=5.0)
            else:
                _add_pt(pts_willow, wx, wy, 0.94, 1.28, respect_meadows=True, xy_asym=0.24, z_asym=0.20, max_tilt_deg=5.0)

    # Lush Continuous Dark-Emerald Maple/Poplar/Linden Woodland Groves framing the bright open meadows!
    linden_islands = [
        (1365.0, -595.0, 48.0, 34.0, 76),  # East of Lighthouse grove
        (1195.0, -565.0, 44.0, 32.0, 64),  # West of Lighthouse grove
        (1035.0, -495.0, 48.0, 36.0, 74),  # West-central dense grove
        (825.0,  -355.0, 58.0, 40.0, 96),  # Far-west dense coastal forest massing toward Lakhta!
        (735.0,  -285.0, 54.0, 38.0, 82),  # Northwest park tip massing!
        (1585.0, -635.0, 40.0, 28.0, 60),  # Foreground-center entrance woodland
        (1415.0, -395.0, 42.0, 28.0, 58),  # North-east dense grove separating central & east meadows
        (1155.0, -395.0, 44.0, 30.0, 60),  # Mid-park central grove
        (1505.0, -655.0, 38.0, 22.0, 52),  # Continuous foreground woodland curtain directly behind beach spruces!
    ]
    for cx, cy, rx, ry, cnt in linden_islands:
        for _ in range(cnt):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rad = math.sqrt(rng.random()) * (0.86 + 0.24 * math.cos(ang * 3.0 + 0.8))
            lx = cx + math.cos(ang) * rx * rad
            ly = cy + math.sin(ang) * ry * rad
            if rng.random() < 0.14:
                _add_pt(pts_birch, lx, ly, 0.86, 1.16, respect_meadows=True, xy_asym=0.20, z_asym=0.20, max_tilt_deg=5.5)
            else:
                _add_pt(pts_linden, lx, ly, 0.90, 1.26, respect_meadows=True, xy_asym=0.24, z_asym=0.22, max_tilt_deg=5.0)

    # ------------------------------------------------------------------
    # FORMATION 4: Lush Silver Birch Boulevard along Primorsky Prospekt!
    # ------------------------------------------------------------------
    for x in range(740, 1920, 10):
        y_road = -138.0 - 0.283 * (x - 800.0)
        for dy_side in (-19.5, 19.5):
            bx = x + rng.uniform(-1.8, 1.8)
            by = y_road + dy_side + rng.uniform(-1.5, 1.5)
            _add_pt(pts_birch, bx, by, 0.84, 1.14, respect_meadows=False, xy_asym=0.18, z_asym=0.20, max_tilt_deg=4.5)

    # Hide legacy random salt-shaker tree scatterers in Park 300 & Primorsky!
    for legacy_name in ("SPB_Park300_Trees", "NB3_V5_Primorsky_Trees_3D"):
        lo = bpy.data.objects.get(legacy_name)
        if lo is not None:
            lo.hide_viewport = True
            lo.hide_render = True
            if lo.animation_data:
                lo.animation_data_clear()

    # Remove old v7.1 single spruce row if present
    old_sp = bpy.data.objects.get("PM7_Park300_Beach_Spruce_Row")
    if old_sp is not None:
        bpy.data.objects.remove(old_sp, do_unlink=True)

    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    _make_zone_scatterer("PM7_Zone_Beach_Spruces",   pts_spruce, c_spruce, inst_col, seed=101)
    _make_zone_scatterer("PM7_Zone_Alley_Lindens",   pts_linden, c_linden, inst_col, seed=202)
    _make_zone_scatterer("PM7_Zone_Willow_Groves",   pts_willow, c_willow, inst_col, seed=303)
    _make_zone_scatterer("PM7_Zone_Birch_Boulevard", pts_birch,  c_birch,  inst_col, seed=404)

    total = len(pts_spruce) + len(pts_linden) + len(pts_willow) + len(pts_birch)
    print(
        f"[PM7_LANDSCAPE] Structured Park 300 layout: spruces={len(pts_spruce)}, "
        f"alley_lindens={len(pts_linden)}, willow_groves={len(pts_willow)}, birch_blvd={len(pts_birch)} | total={total}"
    )
    return {
        "ok": True,
        "spruces": len(pts_spruce),
        "lindens": len(pts_linden),
        "willows": len(pts_willow),
        "birches": len(pts_birch),
        "total": total,
    }


# ---------------------------------------------------------------------------
# 4. PHOTO-MATCH SE SUN, CRYSTAL AZURE SKY, SILKY BAY, DEEP EMERALD LAWN & COMPOSITOR
# ---------------------------------------------------------------------------

def upgrade_v7_lighting_sky_lawn_and_compositor(scene) -> dict:
    # A. Rotate daytime Sun (`Sun_Lakhta`) 1-to-1 to the real Google Maps drone photo (SE +0.56,-0.54,+0.63)!
    sun = bpy.data.objects.get("Sun_Lakhta")
    sun_dir = Vector((-0.56, 0.54, -0.63)).normalized()
    sun_rot = sun_dir.to_track_quat("-Z", "Y").to_euler("XYZ")
    if sun and sun.type == "LIGHT" and sun.data.type == "SUN":
        sun.rotation_euler = sun_rot
        sun.data.energy = 10.0
        sun.data.angle = math.radians(0.54)
        sun.data.color = (1.0, 0.965, 0.88)
        for ad in (sun.animation_data, sun.data.animation_data):
            if not ad or not ad.action:
                continue
            for fc in pm6._iter_fcurves(ad.action):
                if fc.data_path == "rotation_euler":
                    tv = sun_rot[fc.array_index]
                    for kp in fc.keyframe_points:
                        if kp.co[0] <= 1236:
                            kp.co[1] = tv
                            kp.handle_left[1] = tv
                            kp.handle_right[1] = tv
                    fc.update()
                elif fc.data_path == "energy":
                    for kp in fc.keyframe_points:
                        if kp.co[0] <= 1236:
                            kp.co[1] = 10.0
                            kp.handle_left[1] = 10.0
                            kp.handle_right[1] = 10.0
                    fc.update()
                elif fc.data_path == "color":
                    tv = (1.0, 0.965, 0.88)[fc.array_index]
                    for kp in fc.keyframe_points:
                        if kp.co[0] <= 1236:
                            kp.co[1] = tv
                            kp.handle_left[1] = tv
                            kp.handle_right[1] = tv
                    fc.update()

    # B. Crystal-Clear Baltic July Azure-Cyan Sky (`#2A94DE` zenith -> `#8EC8EE` horizon, sparse wispy clouds!)
    world = scene.world
    if world and world.use_nodes and world.node_tree:
        nt = world.node_tree
        ramp_sky = nt.nodes.get("PM6_SKY_GradRamp")
        if ramp_sky:
            els = ramp_sky.color_ramp.elements
            els[0].position = 0.00
            els[0].color = (0.20, 0.50, 0.78, 1.0)
            if len(els) > 2:
                els[1].position = 0.07
                els[1].color = (0.055, 0.34, 0.72, 1.0)
                els[2].position = 0.17
                els[2].color = (0.020, 0.22, 0.62, 1.0)
            els[-1].position = 0.34
            els[-1].color = (0.012, 0.14, 0.48, 1.0)

        mr_val = nt.nodes.get("PM6_SKY_CloudVal")
        if mr_val:
            mr_val.inputs["From Min"].default_value = 0.72
            mr_val.inputs["From Max"].default_value = 0.94
        mul_str = nt.nodes.get("PM6_SKY_CloudWeight")
        if mul_str:
            mul_str.inputs[1].default_value = 0.40
        bg_diff = nt.nodes.get("BG_Day_Diff")
        bg_vis = nt.nodes.get("BG_Day_Vis")
        if bg_diff and not bg_diff.inputs["Strength"].is_linked:
            bg_diff.inputs["Strength"].default_value = 0.88
        if bg_vis and not bg_vis.inputs["Strength"].is_linked:
            bg_vis.inputs["Strength"].default_value = 1.24

    # C. Silky Mirror-Gradient Gulf of Finland Water
    for wname in ("Mat_Gulf_Water", "Mat_Lakhta_Water_Gulf", "Mat_Razliv_Water"):
        mat_w = bpy.data.materials.get(wname)
        nt_w, bsdf_w = pm6._find_bsdf(mat_w)
        if nt_w and bsdf_w:
            bsdf_w.inputs["Base Color"].default_value = (0.010, 0.048, 0.108, 1.0)
            bsdf_w.inputs["Roughness"].default_value = 0.016
            nrm_a = nt_w.nodes.get("NB3_V5_WATER_NrmA")
            nrm_b = nt_w.nodes.get("NB3_V5_WATER_NrmB")
            if nrm_a:
                nrm_a.inputs["Strength"].default_value = 0.065
            if nrm_b:
                nrm_b.inputs["Strength"].default_value = 0.032

    # D. Clean Camera-Only Distance Fade on `grass_medium_01` (`8m -> 20m`) + invisible to ALL indirect/shadow rays!
    #    Guarantees 100% velvety emerald lawns with ZERO dark AO speckles at aerial/promenade distance!
    g_mat = bpy.data.materials.get("grass_medium_01")
    nt_g, bsdf_g = pm6._find_bsdf(g_mat)
    if nt_g and bsdf_g:
        pm6._remove_prefixed_nodes(nt_g, "PM7_GRASS_")
        out_g = pm6._find_output(nt_g)
        if out_g and out_g.inputs["Surface"].is_linked:
            surf_sock = out_g.inputs["Surface"].links[0].from_socket
            cam_d = nt_g.nodes.new("ShaderNodeCameraData")
            cam_d.name = "PM7_GRASS_CamData"
            cam_d.location = (out_g.location.x - 680, out_g.location.y - 180)

            mr_d = nt_g.nodes.new("ShaderNodeMapRange")
            mr_d.name = "PM7_GRASS_DistFade"
            mr_d.clamp = True
            mr_d.inputs["From Min"].default_value = 8.0
            mr_d.inputs["From Max"].default_value = 20.0
            mr_d.location = (out_g.location.x - 460, out_g.location.y - 180)
            nt_g.links.new(cam_d.outputs["View Z Depth"], mr_d.inputs["Value"])

            # Non-camera rays (shadow, diffuse AO bounce, glossy) -> 100% transparent so zero dark speckles!
            lp = nt_g.nodes.new("ShaderNodeLightPath")
            lp.name = "PM7_GRASS_LP"
            lp.location = (out_g.location.x - 680, out_g.location.y - 380)

            inv_cam = nt_g.nodes.new("ShaderNodeMath")
            inv_cam.name = "PM7_GRASS_NotCam"
            inv_cam.operation = "SUBTRACT"
            inv_cam.use_clamp = True
            inv_cam.inputs[0].default_value = 1.0
            inv_cam.location = (out_g.location.x - 460, out_g.location.y - 380)
            nt_g.links.new(lp.outputs["Is Camera Ray"], inv_cam.inputs[1])

            mx_f = nt_g.nodes.new("ShaderNodeMath")
            mx_f.name = "PM7_GRASS_MaxFade"
            mx_f.operation = "MAXIMUM"
            mx_f.use_clamp = True
            mx_f.location = (out_g.location.x - 220, out_g.location.y - 240)
            nt_g.links.new(mr_d.outputs["Result"], mx_f.inputs[0])
            nt_g.links.new(inv_cam.outputs["Value"], mx_f.inputs[1])

            tr = nt_g.nodes.new("ShaderNodeBsdfTransparent")
            tr.name = "PM7_GRASS_DistTr"
            tr.location = (out_g.location.x - 220, out_g.location.y - 440)

            mx = nt_g.nodes.new("ShaderNodeMixShader")
            mx.name = "PM7_GRASS_DistMix"
            mx.location = (out_g.location.x + 120, out_g.location.y)
            nt_g.links.new(mx_f.outputs["Value"], mx.inputs["Fac"])
            nt_g.links.new(surf_sock, mx.inputs[1])
            nt_g.links.new(tr.outputs["BSDF"], mx.inputs[2])
            nt_g.links.new(mx.outputs["Shader"], out_g.inputs["Surface"])

    # E. Matte Deep Velvety July Emerald-Lime Open Meadows (AND fix existing NB3_V5_MEADOW_MacroMul RGBA sockets!)
    for lname in ("Mat_Promenade_Lawn", "Mat_Terrain_Biome_Grass", "Mat_Satellite_Ortho_z16"):
        mat_l = bpy.data.materials.get(lname)
        nt_l, bsdf_l = pm6._find_bsdf(mat_l)
        if nt_l and bsdf_l:
            # Fix legacy broken Float-socket wiring on NB3_V5_MEADOW_MacroMul if present in loaded .blend!
            m_mac = nt_l.nodes.get("NB3_V5_MEADOW_MacroMul")
            n_gam = nt_l.nodes.get("NB3_V5_MEADOW_Gamma")
            n_rmp = nt_l.nodes.get("NB3_V5_MEADOW_MacroRamp")
            n_hsv = nt_l.nodes.get("PM6_LAWN_HSV")
            if m_mac and n_gam and n_rmp:
                nt_l.links.new(n_gam.outputs["Color"], m_mac.inputs[6])
                nt_l.links.new(n_rmp.outputs["Color"], m_mac.inputs[7])
                if n_hsv:
                    nt_l.links.new(m_mac.outputs[2], n_hsv.inputs["Color"])
            # Grass MUST be matte with ZERO white Sheen dust (`Sheen=0.72` was bleaching the entire Park 300 lawn pale beige!)
            if bsdf_l.inputs["Roughness"].is_linked:
                for l in list(bsdf_l.inputs["Roughness"].links):
                    nt_l.links.remove(l)
            bsdf_l.inputs["Roughness"].default_value = 0.94
            if "Specular IOR Level" in bsdf_l.inputs:
                bsdf_l.inputs["Specular IOR Level"].default_value = 0.10
            if "Sheen Weight" in bsdf_l.inputs:
                bsdf_l.inputs["Sheen Weight"].default_value = 0.0
            if "Coat Weight" in bsdf_l.inputs:
                bsdf_l.inputs["Coat Weight"].default_value = 0.0
            if n_hsv:
                n_hsv.inputs["Hue"].default_value = 0.515
                n_hsv.inputs["Saturation"].default_value = 1.48
                n_hsv.inputs["Value"].default_value = 1.15 if lname == "Mat_Promenade_Lawn" else 1.08

    # F. Subtle Optical DSLR Compositor Bloom
    comp_ok = False
    try:
        scene.use_nodes = True
        cnt = scene.node_tree
        if cnt:
            for n in list(cnt.nodes):
                if n.name.startswith("PM7_COMP_"):
                    cnt.nodes.remove(n)
            rl = next((n for n in cnt.nodes if n.type == "R_LAYERS"), None)
            co = next((n for n in cnt.nodes if n.type == "COMPOSITE"), None)
            if rl and co:
                gl = cnt.nodes.new("CompositorNodeGlare")
                gl.name = "PM7_COMP_Glare"
                gl.glare_type = "FOG_GLOW"
                gl.quality = "HIGH"
                gl.threshold = 1.45
                gl.size = 7
                if hasattr(gl, "mix"):
                    gl.mix = -0.84
                gl.location = ((rl.location.x + co.location.x) * 0.5, rl.location.y)
                cnt.links.new(rl.outputs["Image"], gl.inputs["Image"])
                cnt.links.new(gl.outputs["Image"], co.inputs["Image"])
                comp_ok = True
    except Exception as ex:
        print(f"[PM7_COMP] Skipped compositor glow: {ex}")

    scene.view_settings.exposure = -0.10
    print(f"[PM7_LIGHT] SE Sun E=10.0 | Crystal Azure Sky | Silky Bay | Deep Emerald Meadows | Compositor={comp_ok}")
    return {"sun_rot_deg": tuple(round(math.degrees(a), 1) for a in sun_rot), "compositor": comp_ok}


def apply_v7_breakthrough(scene=None) -> dict:
    if scene is None:
        scene = bpy.context.scene
    r6 = pm6.apply_photomatch_lookdev(scene)
    r_trees = build_architectural_park300_landscape(scene)
    r_light = upgrade_v7_lighting_sky_lawn_and_compositor(scene)
    return {"pm6": r6, "v7_landscape": r_trees, "v7_light": r_light}


if __name__ == "__main__":
    res = apply_v7_breakthrough(bpy.context.scene)
    print("[PM7_DONE]", res)
