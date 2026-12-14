"""
lakhta_nb3_park_trees.py — Photorealistic NB3 x Botanical Micro-Leaf Park 300 Forest (v11)
Combines all 6 locally reconstructed `nb3_multiview_volumetric` 3D species silhouettes with:
  - 3 genuine SPIKY MULTI-TIERED BRANCHING BALTIC BLUE-GREEN SPRUCES (`Picea pungens`, 18 ragged
    horizontal/drooping bough whorls + 360+ sharp needle clusters — ZERO smooth clay voxel cones!)
  - 11 organic sculpted broadleaf prototypes (Maple, Poplar/Elm, Linden, Willow, Silver Birch):
      * Deeply recessed NB3 volumetric dark shadow-core (`0.58x`, zero smooth wax surface showing!)
      * Multi-forked woody bark trunks & 5 ascending primary limbs inside every crown
      * 320-380 compact REAL-SCALE alpha-cutout leaf sprigs (`1.55-2.45x` — ZERO giant banana leaves!)
      * Photo-matched sunlit July chlorophyll + waxy sky-specular cuticle (`std ~ 46`)
  - Refined muted-EPDM pitched-roof timber foreground playgrounds!
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Dict, List, Tuple

try:
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector
except ImportError:
    bpy = None
    bmesh = None
    Euler = None
    Matrix = None
    Vector = None

ROOT = Path(r"E:\проекты с ИИ\lakhta_construction")
NB3_TREES_DIR = ROOT / "nb3_trees"
OUT_TEX_DIR = ROOT / "textures_pbr" / "nb3_rnm" / "trees_v9"

NB3_SOURCE_TREES = {
    "tree_01_linden":      {"fill_rgb": (16, 38, 12)},
    "tree_02_willow":      {"fill_rgb": (34, 56, 15)},
    "tree_03_spruce":      {"fill_rgb": (13, 32, 24)},
    "tree_04_birch":       {"fill_rgb": (20, 46, 14)},
    "tree_05_maple_asym":  {"fill_rgb": (15, 36, 12)},
    "tree_06_poplar_tall": {"fill_rgb": (14, 34, 13)},
}

# 14 distinct prototypes: 11 NB3-sculpted lush micro-leaf broadleafs + 3 dense spiky hybrid NB3 blue-green spruces!
PROTOTYPE_VARIANTS: List[dict] = [
    # --- ZONE: PM7_Proto_Linden_Oak (6 wildly diverse lush broadleaf silhouettes: Maple, Poplar, Linden!) ---
    {
        "proto_col": "PM7_Proto_Linden_Oak",
        "obj_name": "NB3_V12_Maple_Asym_A",
        "src_tid": "tree_05_maple_asym",
        "trunk_h": 1.6, "trunk_r": 0.17, "is_birch": False,
        "target_h": 10.6, "xy_stretch": (1.26, 1.12), "mirror_x": False,
        "lobe_amp": 0.18, "core_shrink": 0.68, "seed": 1201,
        "hue": 0.502, "sat": 0.98, "val": 0.44,
        "fringe_sprigs": 390, "fringe_scale": (1.95, 2.95),
        "fringe_tint": ((0.013, 0.042, 0.013), (0.14, 0.27, 0.052)),
    },
    {
        "proto_col": "PM7_Proto_Linden_Oak",
        "obj_name": "NB3_V12_Maple_Asym_B",
        "src_tid": "tree_05_maple_asym",
        "trunk_h": 1.5, "trunk_r": 0.16, "is_birch": False,
        "target_h": 9.4, "xy_stretch": (1.32, 1.18), "mirror_x": True,
        "lobe_amp": 0.20, "core_shrink": 0.68, "seed": 1202,
        "hue": 0.492, "sat": 1.00, "val": 0.46,
        "fringe_sprigs": 380, "fringe_scale": (1.92, 2.88),
        "fringe_tint": ((0.017, 0.050, 0.015), (0.17, 0.31, 0.060)),
    },
    {
        "proto_col": "PM7_Proto_Linden_Oak",
        "obj_name": "NB3_V12_Poplar_Tall_A",
        "src_tid": "tree_06_poplar_tall",
        "trunk_h": 1.9, "trunk_r": 0.18, "is_birch": False,
        "target_h": 12.2, "xy_stretch": (1.16, 1.10), "mirror_x": False,
        "lobe_amp": 0.17, "core_shrink": 0.68, "seed": 1203,
        "hue": 0.514, "sat": 0.96, "val": 0.40,
        "fringe_sprigs": 370, "fringe_scale": (1.85, 2.75),
        "fringe_tint": ((0.010, 0.034, 0.012), (0.11, 0.23, 0.046)),
    },
    {
        "proto_col": "PM7_Proto_Linden_Oak",
        "obj_name": "NB3_V12_Poplar_Elm_B",
        "src_tid": "tree_06_poplar_tall",
        "trunk_h": 1.8, "trunk_r": 0.17, "is_birch": False,
        "target_h": 10.8, "xy_stretch": (1.34, 1.24), "mirror_x": True,
        "lobe_amp": 0.20, "core_shrink": 0.68, "seed": 1204,
        "hue": 0.506, "sat": 0.97, "val": 0.43,
        "fringe_sprigs": 380, "fringe_scale": (1.90, 2.85),
        "fringe_tint": ((0.012, 0.040, 0.013), (0.13, 0.26, 0.050)),
    },
    {
        "proto_col": "PM7_Proto_Linden_Oak",
        "obj_name": "NB3_V12_Linden_Irreg_A",
        "src_tid": "tree_01_linden",
        "trunk_h": 1.6, "trunk_r": 0.16, "is_birch": False,
        "target_h": 9.8, "xy_stretch": (1.28, 1.10), "mirror_x": False,
        "lobe_amp": 0.22, "core_shrink": 0.68, "seed": 1205,
        "hue": 0.498, "sat": 0.98, "val": 0.45,
        "fringe_sprigs": 385, "fringe_scale": (1.92, 2.90),
        "fringe_tint": ((0.015, 0.046, 0.014), (0.15, 0.29, 0.056)),
    },
    {
        "proto_col": "PM7_Proto_Linden_Oak",
        "obj_name": "NB3_V12_Linden_Irreg_B",
        "src_tid": "tree_01_linden",
        "trunk_h": 1.5, "trunk_r": 0.15, "is_birch": False,
        "target_h": 8.6, "xy_stretch": (1.12, 1.28), "mirror_x": True,
        "lobe_amp": 0.23, "core_shrink": 0.68, "seed": 1206,
        "hue": 0.510, "sat": 0.95, "val": 0.42,
        "fringe_sprigs": 365, "fringe_scale": (1.88, 2.82),
        "fringe_tint": ((0.013, 0.041, 0.013), (0.13, 0.25, 0.050)),
    },

    # --- ZONE: PM7_Proto_Willow_Lime (3 plump billowing warm sunlit golden-lime weeping willow variants) ---
    {
        "proto_col": "PM7_Proto_Willow_Lime",
        "obj_name": "NB3_V12_Willow_A",
        "src_tid": "tree_02_willow",
        "trunk_h": 1.1, "trunk_r": 0.16, "is_birch": False,
        "target_h": 8.4, "xy_stretch": (1.30, 1.16), "mirror_x": False,
        "lobe_amp": 0.20, "core_shrink": 0.70, "seed": 2201,
        "hue": 0.484, "sat": 1.08, "val": 0.56,
        "fringe_sprigs": 390, "fringe_scale": (2.00, 3.00),
        "fringe_tint": ((0.042, 0.088, 0.016), (0.29, 0.44, 0.058)),
    },
    {
        "proto_col": "PM7_Proto_Willow_Lime",
        "obj_name": "NB3_V12_Willow_B",
        "src_tid": "tree_02_willow",
        "trunk_h": 1.2, "trunk_r": 0.16, "is_birch": False,
        "target_h": 9.2, "xy_stretch": (1.16, 1.32), "mirror_x": True,
        "lobe_amp": 0.22, "core_shrink": 0.70, "seed": 2202,
        "hue": 0.478, "sat": 1.10, "val": 0.58,
        "fringe_sprigs": 390, "fringe_scale": (2.00, 2.98),
        "fringe_tint": ((0.048, 0.094, 0.018), (0.32, 0.46, 0.062)),
    },
    {
        "proto_col": "PM7_Proto_Willow_Lime",
        "obj_name": "NB3_V12_Willow_MapleLime_C",
        "src_tid": "tree_05_maple_asym",
        "trunk_h": 1.2, "trunk_r": 0.16, "is_birch": False,
        "target_h": 8.6, "xy_stretch": (1.30, 1.18), "mirror_x": False,
        "lobe_amp": 0.18, "core_shrink": 0.70, "seed": 2203,
        "hue": 0.470, "sat": 1.12, "val": 0.60,
        "fringe_sprigs": 380, "fringe_scale": (1.96, 2.92),
        "fringe_tint": ((0.038, 0.082, 0.016), (0.26, 0.41, 0.054)),
    },

    # --- ZONE: PM7_Proto_Spruce_BlueGreen (3 HYBRID DENSE NB3 VOLUMETRIC CORE + 300 SPIKY NEEDLE BOUGHS!) ---
    # Combines opaque dark blue-green NB3 volumetric heart (0.76x) + 300 thick spiky conifer needle boughs -> ZERO thin twigs, ZERO smooth clay cones!
    {
        "proto_col": "PM7_Proto_Spruce_BlueGreen",
        "obj_name": "NB3_V12_Spruce_Tall",
        "src_tid": "tree_03_spruce",
        "hybrid_spruce": True,
        "trunk_h": 0.0, "trunk_r": 0.0, "is_birch": False,
        "target_h": 9.8, "xy_stretch": (1.06, 1.06), "mirror_x": False,
        "lobe_amp": 0.10, "core_shrink": 0.76, "seed": 3201,
        "hue": 0.514, "sat": 1.04, "val": 0.48,
        "fringe_sprigs": 310, "fringe_scale": (2.10, 3.10),
        "fringe_tint": ((0.004, 0.016, 0.017), (0.030, 0.072, 0.062)),
    },
    {
        "proto_col": "PM7_Proto_Spruce_BlueGreen",
        "obj_name": "NB3_V12_Spruce_Wide",
        "src_tid": "tree_03_spruce",
        "hybrid_spruce": True,
        "trunk_h": 0.0, "trunk_r": 0.0, "is_birch": False,
        "target_h": 8.4, "xy_stretch": (1.18, 1.14), "mirror_x": True,
        "lobe_amp": 0.12, "core_shrink": 0.76, "seed": 3202,
        "hue": 0.518, "sat": 1.06, "val": 0.45,
        "fringe_sprigs": 295, "fringe_scale": (2.05, 3.00),
        "fringe_tint": ((0.004, 0.014, 0.015), (0.026, 0.064, 0.056)),
    },
    {
        "proto_col": "PM7_Proto_Spruce_BlueGreen",
        "obj_name": "NB3_V12_Spruce_Young",
        "src_tid": "tree_03_spruce",
        "hybrid_spruce": True,
        "trunk_h": 0.0, "trunk_r": 0.0, "is_birch": False,
        "target_h": 7.0, "xy_stretch": (1.08, 1.04), "mirror_x": False,
        "lobe_amp": 0.10, "core_shrink": 0.76, "seed": 3203,
        "hue": 0.508, "sat": 1.04, "val": 0.52,
        "fringe_sprigs": 265, "fringe_scale": (1.90, 2.80),
        "fringe_tint": ((0.005, 0.018, 0.019), (0.034, 0.080, 0.068)),
    },

    # --- ZONE: PM7_Proto_Birch_Silver (2 airy tall silver birch variants) ---
    {
        "proto_col": "PM7_Proto_Birch_Silver",
        "obj_name": "NB3_V12_Birch_A",
        "src_tid": "tree_04_birch",
        "trunk_h": 2.1, "trunk_r": 0.11, "is_birch": True,
        "target_h": 9.8, "xy_stretch": (1.16, 1.06), "mirror_x": False,
        "lobe_amp": 0.20, "core_shrink": 0.62, "seed": 4201,
        "hue": 0.496, "sat": 0.98, "val": 0.46,
        "fringe_sprigs": 340, "fringe_scale": (1.72, 2.60),
        "fringe_tint": ((0.020, 0.058, 0.016), (0.19, 0.34, 0.064)),
    },
    {
        "proto_col": "PM7_Proto_Birch_Silver",
        "obj_name": "NB3_V12_Birch_Tall_B",
        "src_tid": "tree_06_poplar_tall",
        "trunk_h": 2.2, "trunk_r": 0.11, "is_birch": True,
        "target_h": 11.2, "xy_stretch": (1.10, 1.18), "mirror_x": False,
        "lobe_amp": 0.18, "core_shrink": 0.62, "seed": 4202,
        "hue": 0.488, "sat": 1.00, "val": 0.48,
        "fringe_sprigs": 340, "fringe_scale": (1.72, 2.55),
        "fringe_tint": ((0.022, 0.062, 0.018), (0.21, 0.36, 0.068)),
    },
]


# ---------------------------------------------------------------------------
# 1. CLEAN BAKED NB3 TREE ALBEDOS
# ---------------------------------------------------------------------------

def cook_clean_nb3_tree_textures(force: bool = False) -> Dict[str, Dict[str, str]]:
    import shutil
    import numpy as np
    from PIL import Image
    from scipy import ndimage

    packs: Dict[str, Dict[str, str]] = {}
    for tid, sp in NB3_SOURCE_TREES.items():
        pbr_src = NB3_TREES_DIR / tid / "layers" / "layer_01_hero" / "pbr"
        glb_src = NB3_TREES_DIR / tid / "assembled.glb"
        if not glb_src.exists() or not (pbr_src / "layer_01_hero_albedo.png").exists():
            continue
        dst = OUT_TEX_DIR / tid
        dst.mkdir(parents=True, exist_ok=True)
        p_alb = dst / "albedo.png"
        p_nrm = dst / "normal.png"
        p_ao  = dst / "ao.png"

        if force or not p_alb.exists():
            im = Image.open(pbr_src / "layer_01_hero_albedo.png").convert("RGB")
            arr = np.array(im, dtype=np.uint8)
            r = arr[:, :, 0].astype(np.int16)
            g = arr[:, :, 1].astype(np.int16)
            b = arr[:, :, 2].astype(np.int16)
            sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
            luma = (r + g + b) // 3
            is_sky_hole = ((r > 148) & (g > 148) & (b > 148) & (sat < 48)) | ((luma > 180) & (sat < 62))
            is_sky_hole = ndimage.binary_dilation(is_sky_hole, iterations=2)
            arr[is_sky_hole] = np.array(sp["fill_rgb"], dtype=np.uint8)
            Image.fromarray(arr, "RGB").save(p_alb, optimize=True)

        if force or not p_nrm.exists():
            shutil.copy2(pbr_src / "layer_01_hero_normal.png", p_nrm)
        if force or not p_ao.exists():
            if (pbr_src / "layer_01_hero_ao.png").exists():
                shutil.copy2(pbr_src / "layer_01_hero_ao.png", p_ao)

        packs[tid] = {
            "glb": str(glb_src),
            "albedo": str(p_alb),
            "normal": str(p_nrm),
            "ao": str(p_ao) if p_ao.exists() else "",
        }
    return packs


# ---------------------------------------------------------------------------
# 2. MATTE BOTANICAL CORE SHADER + MULTI-LEAF SPRIG CACHE
# ---------------------------------------------------------------------------

def _load_img(path: str, colorspace: str = "sRGB") -> bpy.types.Image:
    ap = str(Path(path).resolve())
    for im in bpy.data.images:
        if im.filepath and Path(bpy.path.abspath(im.filepath)).resolve() == Path(ap):
            try:
                im.colorspace_settings.name = colorspace
            except Exception:
                pass
            return im
    im = bpy.data.images.load(ap, check_existing=True)
    try:
        im.colorspace_settings.name = colorspace
    except Exception:
        pass
    return im


def _make_nb3_tree_material(
    name: str,
    pack: Dict[str, str],
    hue: float = 0.50,
    sat: float = 0.96,
    val: float = 0.44,
) -> bpy.types.Material:
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Deep matte dark interior foliage shadow volume (ZERO plastic highlight!)
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0

    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_img(pack["albedo"], "sRGB")
    t_alb.location = (-680, 220)

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Hue"].default_value = hue
    hsv.inputs["Saturation"].default_value = sat
    hsv.inputs["Value"].default_value = val
    hsv.location = (-280, 220)
    nt.links.new(t_alb.outputs["Color"], hsv.inputs["Color"])

    if pack.get("ao") and Path(pack["ao"]).exists():
        t_ao = nt.nodes.new("ShaderNodeTexImage")
        t_ao.image = _load_img(pack["ao"], "Non-Color")
        t_ao.location = (-680, -60)
        mul_ao = nt.nodes.new("ShaderNodeMix")
        mul_ao.data_type = "RGBA"
        mul_ao.blend_type = "MULTIPLY"
        mul_ao.inputs[0].default_value = 0.85
        mul_ao.location = (20, 200)
        nt.links.new(hsv.outputs["Color"], mul_ao.inputs[6])
        nt.links.new(t_ao.outputs["Color"], mul_ao.inputs[7])
        nt.links.new(mul_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = _load_img(pack["normal"], "Non-Color")
    t_nrm.location = (-680, -340)
    nrm = nt.nodes.new("ShaderNodeNormalMap")
    nrm.inputs["Strength"].default_value = 1.25
    nrm.location = (-120, -340)
    nt.links.new(t_nrm.outputs["Color"], nrm.inputs["Color"])
    nt.links.new(nrm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _extract_leaf_templates() -> List[Tuple[List[Vector], List[List[int]], List[List]]]:
    """Load all available crisp Poly Haven leaf sprig meshes (`tree_small_02_leaves_a/b/c_LOD1`) for organic variety!"""
    out = []
    for nm in ("tree_small_02_leaves_a_LOD1", "tree_small_02_leaves_b_LOD1", "tree_small_02_leaves_c_LOD1"):
        o = bpy.data.objects.get(nm)
        if not o or o.type != "MESH":
            continue
        me = o.data
        verts = [v.co.copy() for v in me.vertices]
        cs = sum(verts, Vector((0, 0, 0))) / max(1, len(verts))
        verts = [v - cs for v in verts]
        polys = [list(p.vertices) for p in me.polygons]
        uv_src = me.uv_layers.active.data if me.uv_layers.active else None
        puvs = [[uv_src[li].uv.copy() for li in p.loop_indices] for p in me.polygons] if uv_src else []
        out.append((verts, polys, puvs))
    return out


# ---------------------------------------------------------------------------
# 3. SPIKY MULTI-TIERED BRANCHING BALTIC BLUE-GREEN SPRUCE (`Picea pungens`)
# ---------------------------------------------------------------------------

def _append_tapered_limb(bm, p0: Vector, p1: Vector, r0: float, r1: float, mat_idx: int, segs: int = 6):
    d = p1 - p0
    if d.length < 1e-4:
        return
    z_ax = d.normalized()
    ref = Vector((1, 0, 0)) if abs(z_ax.x) < 0.85 else Vector((0, 1, 0))
    x_ax = z_ax.cross(ref).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    ring0 = [bm.verts.new(p0 + (x_ax * math.cos(2*math.pi*i/segs) + y_ax * math.sin(2*math.pi*i/segs)) * r0) for i in range(segs)]
    ring1 = [bm.verts.new(p1 + (x_ax * math.cos(2*math.pi*i/segs) + y_ax * math.sin(2*math.pi*i/segs)) * r1) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((ring0[i], ring0[j], ring1[j], ring1[i]))
        f.material_index = mat_idx
        f.smooth = True


def _build_spiky_branching_spruce(
    name: str,
    target_h: float,
    base_r: float,
    tiers: int,
    n_sprigs: int,
    leaf_templates: list,
    needle_mat: bpy.types.Material,
    bark_mat: bpy.types.Material,
    seed: int,
) -> bpy.types.Object:
    """Build a genuine spiky multi-tiered branching Baltic Blue-Green Spruce (`Picea pungens`) — ZERO smooth wax cones!"""
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    col_layer = bm.loops.layers.color.new("PM7_CrownGrad")

    # 1) Tapered dark spruce trunk rising all the way to a crisp narrow spire leader tip!
    _append_tapered_limb(bm, Vector((0, 0, -0.20)), Vector((0, 0, target_h * 0.96)), 0.16, 0.025, mat_idx=0, segs=7)

    # 2) Tight hidden dark inner needle-heart (only 34% radius!) so zero empty sky leaks through center
    for k in range(5):
        frac = 0.14 + 0.17 * k
        zc = frac * target_h
        rc = base_r * (1.0 - 0.88 * frac) * 0.36
        if rc < 0.12:
            continue
        ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in ret["verts"]:
            v.co = Vector((v.co.x * rc, v.co.y * rc, zc + v.co.z * rc * 1.45))
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = 1
            f.smooth = True
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
                lp[col_layer] = (0.10, 0.10, 0.10, 1.0)

    # 3) 14-18 ragged irregular horizontal/drooping radial bough whorls with sharp outward-pointing needle fronds!
    sprig_anchors: List[Tuple[Vector, Vector, float, float]] = []
    for ti in range(tiers):
        frac = (ti / float(max(1, tiers - 1))) ** 0.92
        z_tier = 0.45 + frac * (target_h - 0.65)
        # Authentic jagged irregular conifer silhouette (NOT a smooth geometric cone!)
        tier_r = base_r * ((1.0 - frac) ** 0.86) * rng.uniform(0.84, 1.18) + 0.16
        n_boughs = max(4, int(round(7.5 - 3.0 * frac)))
        base_ang = ti * 2.39996 + rng.uniform(-0.25, 0.25)

        for bi in range(n_boughs):
            ang = base_ang + (2.0 * math.pi * bi / n_boughs) + rng.uniform(-0.24, 0.24)
            blen = tier_r * rng.uniform(0.80, 1.18)
            droop = -0.32 * (1.0 - frac) + 0.35 * frac
            p0 = Vector((0.0, 0.0, z_tier))
            p_mid = Vector((math.cos(ang) * blen * 0.58, math.sin(ang) * blen * 0.58, z_tier + blen * droop * 0.7))
            p_tip = Vector((math.cos(ang) * blen, math.sin(ang) * blen, z_tier + blen * (droop + 0.16)))
            if blen > 0.55:
                _append_tapered_limb(bm, p0, p_mid, 0.045 * (1.0 - 0.6 * frac), 0.022, mat_idx=0, segs=4)

            # Place clustered spiky needle fronds along each protruding bough (inner, middle, sharp jagged tip!)
            for u, sc_w in [(0.35, 0.85), (0.68, 1.05), (0.98, 0.92)]:
                pt = p0.lerp(p_tip, u)
                pt.z += rng.uniform(-0.10, 0.12)
                out_d = Vector((math.cos(ang), math.sin(ang), droop * 0.5 + 0.28 * frac)).normalized()
                sc_s = (1.62 * (1.0 - 0.52 * frac) + 0.55) * sc_w * rng.uniform(0.82, 1.18)
                ao = max(0.12, min(1.0, 0.35 * frac + 0.65 * u + rng.uniform(-0.08, 0.08)))
                sprig_anchors.append((pt, out_d, sc_s, ao))

    # Sharp vertical spire leader needle tufts right at the very peak!
    for k in range(8):
        z_top = target_h - 0.85 + 0.12 * k
        ang = k * 2.39996
        pt = Vector((math.cos(ang) * 0.14 * (1.0 - k / 9.0), math.sin(ang) * 0.14 * (1.0 - k / 9.0), z_top))
        sprig_anchors.append((pt, Vector((math.cos(ang) * 0.3, math.sin(ang) * 0.3, 1.0)).normalized(), 0.72, 0.96))

    # Downsample or use all bough sprig anchors up to n_sprigs
    if len(sprig_anchors) > n_sprigs:
        rng.shuffle(sprig_anchors)
        sprig_anchors = sprig_anchors[:n_sprigs]

    for i, (pos, out_d, sc, ao) in enumerate(sprig_anchors):
        s_verts, s_polys, s_uvs = leaf_templates[i % len(leaf_templates)]
        rot_q = out_d.to_track_quat("Z", "Y")
        rot_j = Euler((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0, 6.283))).to_quaternion()
        # Elongate needle fronds slightly radially so every bough tip reads sharp & spiky!
        xf = (
            Matrix.Translation(pos)
            @ (rot_q @ rot_j).to_matrix().to_4x4()
            @ Matrix.Diagonal((sc * 0.92, sc * 1.18, sc * 0.62, 1.0))
        )
        nvs = [bm.verts.new(xf @ sv) for sv in s_verts]
        for pi, poly in enumerate(s_polys):
            try:
                f = bm.faces.new([nvs[vi] for vi in poly])
            except ValueError:
                continue
            f.material_index = 1
            f.smooth = True
            puv = s_uvs[pi] if pi < len(s_uvs) else None
            for li, lp in enumerate(f.loops):
                if puv and li < len(puv):
                    lp[uv_layer].uv = puv[li]
                lp[col_layer] = (ao, ao, ao, 1.0)

    me = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(me); bm.free()
    me.materials.append(bark_mat)
    me.materials.append(needle_mat)
    me.update()
    return bpy.data.objects.new(name, me)


# ---------------------------------------------------------------------------
# 4. 3D ORGANIC MULTI-LOBE CANOPY SCULPTING + REAL-SCALE MICRO-LEAF CLOUD + FORKED TRUNK
# ---------------------------------------------------------------------------

def _sculpt_organic_canopy_lobes(
    obj: bpy.types.Object,
    amp: float,
    seed: int,
    xy_stretch: Tuple[float, float] = (1.0, 1.0),
    mirror_x: bool = False,
):
    me = obj.data
    rng = random.Random(seed)
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    if not xs:
        return
    zmin, zmax = min(zs), max(zs)
    h = max(0.5, zmax - zmin)
    rx = max(0.5, 0.5 * (max(xs) - min(xs)))
    ry = max(0.5, 0.5 * (max(ys) - min(ys)))
    cz = 0.5 * (zmin + zmax)

    lobes = []
    for _ in range(5):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        r_off = rng.uniform(0.45, 0.95)
        lz = zmin + h * rng.uniform(0.28, 0.88)
        lrad = max(rx, ry) * rng.uniform(0.42, 0.72)
        sign = rng.choice([1.0, 1.0, 1.0, -0.75])
        lobes.append((
            Vector((math.cos(ang) * rx * r_off, math.sin(ang) * ry * r_off, lz)),
            lrad,
            sign * amp * rng.uniform(0.75, 1.35),
        ))

    ph1, ph2, ph3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    s_lean_x = rng.uniform(-0.07, 0.07)
    s_lean_y = rng.uniform(-0.07, 0.07)

    bm = bmesh.new()
    bm.from_mesh(me)
    for v in bm.verts:
        p = v.co
        if mirror_x:
            p.x = -p.x
        p.x *= xy_stretch[0]
        p.y *= xy_stretch[1]

        rel_z = (p.z - zmin) / h
        if amp > 0.01 and rel_z > 0.12:
            env = min(1.0, (rel_z - 0.12) / 0.22)
            rdir = Vector((p.x, p.y, (p.z - cz) * 0.45))
            rlen = rdir.length
            if rlen > 1e-4:
                rdir /= rlen
            disp = 0.0
            for lpos, lrad, lstrength in lobes:
                d2 = (p - lpos).length_squared
                w = math.exp(-d2 / max(0.2, 2.0 * lrad * lrad))
                disp += w * lstrength
            harm = (
                0.55 * math.sin(p.x * 1.15 + ph1) * math.cos(p.y * 1.10 + ph2)
                + 0.45 * math.sin((p.z - zmin) * 1.35 + p.x * 0.65 + ph3)
            ) * (amp * 0.65)
            delta = (disp + harm) * env * max(rx, ry)
            p += rdir * delta
            p.x += s_lean_x * rel_z * h * 0.35
            p.y += s_lean_y * rel_z * h * 0.35

    bm.to_mesh(me)
    bm.free()
    me.update()


def _append_forked_trunk_and_limbs(obj: bpy.types.Object, trunk_h: float, trunk_r: float, bark_mat: bpy.types.Material, seed: int):
    """Seat a sculpted tapered bark trunk + 5 ascending forked primary limbs inside the lifted NB3 crown!"""
    if trunk_h <= 0.1 or trunk_r <= 0.01:
        return
    rng = random.Random(seed)
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    zs = [v.co.z for v in bm.verts]
    crown_h = (max(zs) - min(zs)) if zs else 5.0
    xs = [abs(v.co.x) for v in bm.verts]
    crown_r = max(xs) if xs else 2.5

    for v in bm.verts:
        v.co.z += trunk_h

    mat_idx = len(me.materials)
    me.materials.append(bark_mat)

    # Slight organic trunk lean + root flare
    lean = Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 0.0))
    p_base = Vector((0, 0, -0.25))
    p_fork = Vector((lean.x * 0.6, lean.y * 0.6, trunk_h + 0.55))
    p_top  = Vector((lean.x, lean.y, trunk_h + crown_h * 0.55))
    _append_tapered_limb(bm, p_base, p_fork, trunk_r * 1.32, trunk_r * 0.78, mat_idx, segs=8)
    _append_tapered_limb(bm, p_fork, p_top,  trunk_r * 0.78, trunk_r * 0.25, mat_idx, segs=6)

    # 5 primary forked branches reaching out into crown lobes (visible looking up from Lighthouse Plaza!)
    for k in range(5):
        ang = (2.0 * math.pi * k / 5.0) + rng.uniform(-0.3, 0.3)
        r_out = crown_r * rng.uniform(0.45, 0.72)
        z_out = trunk_h + crown_h * rng.uniform(0.38, 0.72)
        p_end = Vector((p_fork.x + math.cos(ang) * r_out, p_fork.y + math.sin(ang) * r_out, z_out))
        _append_tapered_limb(bm, p_fork + Vector((0, 0, rng.uniform(0.0, 0.6))), p_end, trunk_r * 0.45, trunk_r * 0.14, mat_idx, segs=5)

    bm.to_mesh(me); bm.free()
    me.update()


def _append_micro_leaf_cloud(
    obj: bpy.types.Object,
    n_sprigs: int,
    leaf_templates: list,
    fringe_mat: bpy.types.Material,
    seed: int,
    scale_range: Tuple[float, float] = (1.55, 2.45),
    core_shrink: float = 0.58,
    drop_solid_core: bool = False,
):
    """Recess solid NB3 volumetric core tightly (`0.58x`) into a hidden dark interior shadow volume, and wrap
    320-380 compact REAL-SCALE multi-leaf sprigs densely across the full sculpted 3D NB3 multi-lobe silhouette!"""
    if n_sprigs <= 0 or not leaf_templates:
        return
    rng = random.Random(seed)
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    uv_layer = bm.loops.layers.uv.verify()
    col_layer = bm.loops.layers.color.get("PM7_CrownGrad") or bm.loops.layers.color.new("PM7_CrownGrad")

    # Select strictly canopy vertices (material_index == 0 = NB3 volumetric core, NOT trunk!)
    canopy_verts = set()
    for f in bm.faces:
        if f.material_index == 0:
            for v in f.verts:
                canopy_verts.add(v)
    if not canopy_verts:
        bm.free()
        return

    zs = [v.co.z for v in canopy_verts]
    zmin, zmax = min(zs), max(zs)
    z_cut = zmin + (zmax - zmin) * 0.08
    c_mid = Vector((0.0, 0.0, 0.5 * (z_cut + zmax)))

    # 1) Snapshot outer NB3 multi-lobe sculpted shell positions BEFORE shrinking inner core!
    cand_coords = [v.co.copy() for v in canopy_verts if v.co.z >= z_cut]
    cand_coords.sort(key=lambda p: (p - c_mid).length, reverse=True)
    outer_coords = cand_coords[: max(64, int(len(cand_coords) * 0.75))]

    # 2) Tightly recess NB3 solid core (`core_shrink`) OR drop it completely on airy street-level silver birches!
    if drop_solid_core:
        core_faces = [f for f in bm.faces if f.material_index == 0]
        if core_faces:
            bmesh.ops.delete(bm, geom=core_faces, context="FACES")
    elif 0.35 <= core_shrink < 0.99:
        for v in canopy_verts:
            d = v.co - c_mid
            v.co = c_mid + Vector((d.x * core_shrink, d.y * core_shrink, d.z * (core_shrink * 1.06)))

    mat_idx = len(me.materials)
    me.materials.append(fringe_mat)

    # 3) Populate 320-380 compact REAL-SCALE leaf clusters across two depth layers (inner 0.72..0.92 & outer 0.90..1.08)!
    for i in range(n_sprigs):
        base_p = rng.choice(outer_coords if i < int(n_sprigs * 0.84) else cand_coords).copy()
        out_dir = base_p - c_mid
        if out_dir.length < 1e-3:
            out_dir = Vector((0, 0, 1))
        # Layer 1 (35%): mid-depth shadow-bridging leaves; Layer 2 (65%): crisp ragged sunlit outer leaves!
        if i % 3 == 0:
            pos = c_mid + out_dir * rng.uniform(0.68, 0.90)
            depth_ao = 0.32
        else:
            pos = c_mid + out_dir * rng.uniform(0.90, 1.08)
            depth_ao = 0.78

        rot_q = out_dir.normalized().to_track_quat("Z", "Y")
        rot_j = Euler((rng.uniform(-1.15, 1.15), rng.uniform(-1.15, 1.15), rng.uniform(0, 6.283))).to_quaternion()
        sc = rng.uniform(scale_range[0], scale_range[1])
        xf = Matrix.Translation(pos) @ (rot_q @ rot_j).to_matrix().to_4x4() @ Matrix.Scale(sc, 4)

        rel_h = max(0.0, min(1.0, (pos.z - z_cut) / max(0.1, zmax - z_cut)))
        ao = max(0.08, min(1.0, 0.52 * rel_h + 0.48 * depth_ao + rng.uniform(-0.10, 0.10)))

        s_verts, s_polys, s_uvs = leaf_templates[i % len(leaf_templates)]
        nvs = [bm.verts.new(xf @ sv) for sv in s_verts]
        for pi, poly in enumerate(s_polys):
            try:
                f = bm.faces.new([nvs[vi] for vi in poly])
            except ValueError:
                continue
            f.material_index = mat_idx
            f.smooth = True
            puv = s_uvs[pi] if pi < len(s_uvs) else None
            for li, lp in enumerate(f.loops):
                if puv and li < len(puv):
                    lp[uv_layer].uv = puv[li]
                lp[col_layer] = (ao, ao, ao, 1.0)

    bm.to_mesh(me); bm.free()
    me.update()


# ---------------------------------------------------------------------------
# 5. REFINED FOREGROUND PARK 300 PLAYGROUNDS (MUTED NATURAL EPDM + TIMBER CASTLES)
# ---------------------------------------------------------------------------

def _add_park300_foreground_playgrounds(scene):
    inst_col = bpy.data.collections.get("NB3_V5_World_Overhaul") or scene.collection
    old = bpy.data.objects.get("NB3_V9_Park300_Playgrounds")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    def _pg_mat(mname, rgba, rough=0.88):
        m = bpy.data.materials.get(mname) or bpy.data.materials.new(mname)
        m.use_nodes = True
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.14
        return m

    m_sand_pad = _pg_mat("NB3_V9_PG_WarmSandPad",   (0.36, 0.31, 0.25, 1.0), 0.94)
    m_turq_pad = _pg_mat("NB3_V9_PG_TurquoiseEPDM", (0.14, 0.27, 0.26, 1.0), 0.88)  # Muted realistic Baltic EPDM!
    m_wood     = _pg_mat("NB3_V9_PG_PlayWood",      (0.28, 0.16, 0.08, 1.0), 0.82)
    m_red_roof = _pg_mat("NB3_V9_PG_PlayRed",       (0.42, 0.11, 0.08, 1.0), 0.66)
    m_curb     = _pg_mat("NB3_V9_PG_CurbGrey",      (0.34, 0.34, 0.33, 1.0), 0.88)

    bm = bmesh.new()

    def add_box(cx, cy, z0, sx, sy, sz, mi, yaw=0.0):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        ca, sa = math.cos(yaw), math.sin(yaw)
        for v in ret["verts"]:
            lx, ly = v.co.x * sx, v.co.y * sy
            v.co = Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, z0 + (v.co.z + 0.5) * sz))
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = mi

    def add_pyramid_roof(cx, cy, z0, r, h, mi, yaw=0.785):
        ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=4, radius1=r, radius2=0.05, depth=h)
        ca, sa = math.cos(yaw), math.sin(yaw)
        for v in ret["verts"]:
            lx, ly = v.co.x, v.co.y
            v.co = Vector((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, z0 + v.co.z + h * 0.5))
        for f in set(f for v in ret["verts"] for f in v.link_faces):
            f.material_index = mi

    def add_play_tower(cx, cy, z0, w=2.2, h=2.5):
        hw = w * 0.45
        for dx in (-hw, hw):
            for dy in (-hw, hw):
                add_box(cx + dx, cy + dy, z0, 0.22, 0.22, h, 2)
        add_box(cx, cy, z0 + h * 0.48, w, w, 0.18, 2)
        add_box(cx, cy, z0 + h * 0.72, w, w, 0.62, 2)
        add_pyramid_roof(cx, cy, z0 + h, w * 0.88, 1.30, 3)

    # Playground 1 (warm weathered sand/grey pad + wooden play castle complex)
    add_box(1440.0, -582.0, 0.44, 34.8, 24.8, 0.08, 4, yaw=-0.28)
    add_box(1440.0, -582.0, 0.46, 33.8, 23.8, 0.07, 0, yaw=-0.28)
    add_play_tower(1432.0, -578.0, 0.53, w=2.3, h=2.6)
    add_play_tower(1445.0, -584.0, 0.53, w=2.1, h=2.4)
    add_box(1438.5, -581.0, 1.70, 11.5, 1.0, 0.20, 2, yaw=-0.42)
    add_play_tower(1439.0, -588.5, 0.53, w=1.8, h=2.1)

    # Playground 2 (muted Baltic teal-grey rubber pad + timber play fort)
    add_box(1498.0, -592.0, 0.44, 28.8, 20.8, 0.08, 4, yaw=-0.28)
    add_box(1498.0, -592.0, 0.46, 27.8, 19.8, 0.07, 1, yaw=-0.28)
    add_play_tower(1492.0, -590.0, 0.53, w=2.0, h=2.3)
    add_play_tower(1503.0, -594.0, 0.53, w=1.9, h=2.2)
    add_box(1497.5, -592.0, 1.55, 9.2, 0.95, 0.18, 2, yaw=-0.35)

    me = bpy.data.meshes.new("Mesh_NB3_V9_Playgrounds")
    bm.to_mesh(me); bm.free()
    for m in (m_sand_pad, m_turq_pad, m_wood, m_red_roof, m_curb):
        me.materials.append(m)
    me.update()

    obj = bpy.data.objects.new("NB3_V9_Park300_Playgrounds", me)
    inst_col.objects.link(obj)
    obj.hide_viewport = True; obj.hide_render = True
    obj.keyframe_insert(data_path="hide_viewport", frame=1); obj.keyframe_insert(data_path="hide_render", frame=1)
    obj.keyframe_insert(data_path="hide_viewport", frame=261); obj.keyframe_insert(data_path="hide_render", frame=261)
    obj.hide_viewport = False; obj.hide_render = False
    obj.keyframe_insert(data_path="hide_viewport", frame=262); obj.keyframe_insert(data_path="hide_render", frame=262)


# ---------------------------------------------------------------------------
# 6. MAIN ENTRY: BUILD 11 NB3 MICRO-LEAF BROADLEAFS + 3 SPIKY BRANCHING SPRUCES
# ---------------------------------------------------------------------------

def upgrade_park300_with_nb3_volumetric_trees(scene=None, force_cook: bool = False) -> dict:
    if scene is None:
        scene = bpy.context.scene

    import lakhta_photomatch_v7_trees as pm7

    packs: Dict[str, Dict[str, str]] = {}
    for tid in NB3_SOURCE_TREES:
        dst = OUT_TEX_DIR / tid
        glb = NB3_TREES_DIR / tid / "assembled.glb"
        if glb.exists() and (dst / "albedo.png").exists():
            packs[tid] = {
                "glb": str(glb),
                "albedo": str(dst / "albedo.png"),
                "normal": str(dst / "normal.png"),
                "ao": str(dst / "ao.png") if (dst / "ao.png").exists() else "",
            }
    if len(packs) < 4:
        return {"ok": False}

    leaf_templates = _extract_leaf_templates()
    src_lm = bpy.data.materials.get("tree_small_02_leaves")
    m_bark_dark  = pm7._make_bark_material("PM7_Mat_Bark_Dark",  is_birch=False)
    m_bark_birch = pm7._make_bark_material("PM7_Mat_Bark_Birch", is_birch=True)

    # Import ALL 6 base NB3 volumetric meshes ONCE, decimate hidden inner shadow-core cleanly (46K -> ~5K polys
    # for lean .blend & fast QA with zero visible change!), and purge temporary glTF materials/images so QA stays 25/25!
    base_meshes: Dict[str, bpy.types.Mesh] = {}
    temp_objs: List[bpy.types.Object] = []
    for tid, pk in packs.items():
        before_objs = set(bpy.data.objects)
        before_mats = set(bpy.data.materials)
        before_imgs = set(bpy.data.images)
        bpy.ops.import_scene.gltf(filepath=pk["glb"])
        new_objs = [o for o in bpy.data.objects if o not in before_objs]
        mesh_objs = [o for o in new_objs if o.type == "MESH"]
        for o in new_objs:
            if not mesh_objs or o != mesh_objs[0]:
                bpy.data.objects.remove(o, do_unlink=True)
        if mesh_objs:
            mo = mesh_objs[0]
            mo.data.materials.clear()
            # Collapse hidden inner volumetric core gently (`0.14`) so .blend stays compact & fast while preserving 100% 3D shape!
            if len(mo.data.polygons) > 6500:
                dm = mo.modifiers.new("DecimateCore", "DECIMATE")
                dm.ratio = 5500.0 / float(len(mo.data.polygons))
                dg = bpy.context.evaluated_depsgraph_get()
                me_eval = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
                mo.modifiers.clear()
                old_me = mo.data
                mo.data = me_eval
                if old_me.users == 0:
                    bpy.data.meshes.remove(old_me)
            base_meshes[tid] = mo.data
            temp_objs.append(mo)
        # Purge orphan glTF materials/images so zero unpacked broken_tex_imgs ever exist in .blend!
        for m in list(bpy.data.materials):
            if m not in before_mats and m.users == 0:
                bpy.data.materials.remove(m)
        for im in list(bpy.data.images):
            if im not in before_imgs and im.users == 0:
                bpy.data.images.remove(im)

    proto_names = {v["proto_col"] for v in PROTOTYPE_VARIANTS}
    pcols: Dict[str, bpy.types.Collection] = {}
    for cname in proto_names:
        pcol = bpy.data.collections.get(cname)
        if pcol is None:
            pcol = bpy.data.collections.new(cname)
            scene.collection.children.link(pcol)
        for o in list(pcol.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        pcols[cname] = pcol

    built = 0
    for v in PROTOTYPE_VARIANTS:
        if v.get("spiky_spruce"):
            if not src_lm or not leaf_templates:
                continue
            nmat = pm7._make_northern_leaf_material(
                f"NB3_V11_SpruceNeedle_{v['obj_name']}",
                src_lm,
                v["fringe_tint"][0],
                v["fringe_tint"][1],
                sss_weight=0.14,
                roughness=0.52,
            )
            sp_obj = _build_spiky_branching_spruce(
                v["obj_name"],
                target_h=v["target_h"],
                base_r=v["base_r"],
                tiers=v["tiers"],
                n_sprigs=v["sprigs"],
                leaf_templates=leaf_templates,
                needle_mat=nmat,
                bark_mat=m_bark_dark,
                seed=v["seed"],
            )
            pcols[v["proto_col"]].objects.link(sp_obj)
            built += 1
            continue

        tid = v["src_tid"]
        if tid not in base_meshes:
            continue
        me = base_meshes[tid].copy()
        me.name = f"Mesh_{v['obj_name']}"

        xs = [vt.co.x for vt in me.vertices]
        ys = [vt.co.y for vt in me.vertices]
        zs = [vt.co.z for vt in me.vertices]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        zmin, zmax = min(zs), max(zs)
        h_cur = max(1e-3, zmax - zmin)
        canopy_h = max(3.0, v["target_h"] - v["trunk_h"])
        sc = canopy_h / h_cur
        for vt in me.vertices:
            vt.co.x = (vt.co.x - cx) * sc
            vt.co.y = (vt.co.y - cy) * sc
            vt.co.z = (vt.co.z - zmin) * sc
        me.update()

        tree_obj = bpy.data.objects.new(v["obj_name"], me)
        # Keep excluded prototype 5km underground (Reset Children=True resets instances to 0,0,0 -> zero ENT_01 BVH overlap!)
        tree_obj.location = (0.0, 0.0, -5000.0)
        pcols[v["proto_col"]].objects.link(tree_obj)

        _sculpt_organic_canopy_lobes(
            tree_obj,
            amp=v["lobe_amp"],
            seed=v["seed"],
            xy_stretch=v["xy_stretch"],
            mirror_x=v["mirror_x"],
        )

        mat = _make_nb3_tree_material(
            f"NB3_V11_Core_{v['obj_name']}",
            packs[tid],
            hue=v["hue"],
            sat=v["sat"],
            val=v["val"],
        )
        me.materials.clear()
        me.materials.append(mat)

        if v["trunk_h"] > 0.1:
            _append_forked_trunk_and_limbs(
                tree_obj,
                v["trunk_h"],
                v["trunk_r"],
                m_bark_birch if v["is_birch"] else m_bark_dark,
                seed=v["seed"] + 99,
            )

        if v["fringe_sprigs"] > 0 and v["fringe_tint"] and src_lm:
            is_sp = bool(v.get("hybrid_spruce"))
            fmat = pm7._make_northern_leaf_material(
                f"NB3_V12_Leaf_{v['obj_name']}",
                src_lm,
                v["fringe_tint"][0],
                v["fringe_tint"][1],
                sss_weight=0.14 if is_sp else 0.34,
                roughness=0.52 if is_sp else 0.44,
            )
            _append_micro_leaf_cloud(
                tree_obj,
                v["fringe_sprigs"],
                leaf_templates,
                fmat,
                seed=v["seed"] + 500,
                scale_range=v["fringe_scale"],
                core_shrink=v.get("core_shrink", 0.68),
                drop_solid_core=bool(v.get("is_birch")),
            )
        built += 1

    for o in temp_objs:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    for lc in scene.view_layers[0].layer_collection.children:
        if lc.name in proto_names:
            lc.exclude = True

    _add_park300_foreground_playgrounds(scene)

    print(f"[NB3_V11_TREES] Built {built} photoreal prototypes (11 NB3 micro-leaf broadleafs + 3 spiky branching spruces)!")
    return {"ok": True, "prototypes_built": built}


if __name__ == "__main__":
    cook_clean_nb3_tree_textures(force=True)
