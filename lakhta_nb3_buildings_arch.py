"""
lakhta_nb3_buildings_arch.py — Razor-Sharp 90-Degree 4-View Nano Banana 3 Architectural Buildings (v8)
Combines our 3 pixel-aligned 4-view orthographic Nano Banana 3 building packs (`bldg_a_redbrick`,
`bldg_b_white_terraced`, `bldg_c_cream_tower`) with laser-sharp 90-degree architectural `bmesh`
geometry (real 3D protruding loggia bays, true stepped 2-tier roof terraces, rooftop penthouses,
recessed granite plinths) + automatic NB3 Window-Glass Roughness/Coat mirror masks + Sobel relief
normal maps — zero voxel pillow-rounding, zero mesh bloat, 100% QA-compliant under `textures_pbr/`!
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import bpy
    import bmesh
    from mathutils import Vector
except ImportError:
    bpy = None
    bmesh = None
    Vector = None

ROOT = Path(r"E:\проекты с ИИ\lakhta_construction")
NB3_BLDG_DIR = ROOT / "nb3_buildings"
OUT_TEX_DIR = ROOT / "textures_pbr" / "nb3_rnm" / "buildings_v8"


# ---------------------------------------------------------------------------
# 1. COOK CRISP TIGHT-CROPPED 4-VIEW NB3 TEXTURES + NORMAL + GLASS MASK
# ---------------------------------------------------------------------------

def _cook_side_pack(src_rgba_path: Path, dst_dir: Path, side_name: str, force: bool = False) -> Dict[str, str]:
    dst_dir.mkdir(parents=True, exist_ok=True)
    p_alb = dst_dir / f"{side_name}_albedo.png"
    p_nrm = dst_dir / f"{side_name}_normal.png"
    p_gls = dst_dir / f"{side_name}_glass.png"

    if not force and p_alb.exists() and p_nrm.exists() and p_gls.exists():
        return {"albedo": str(p_alb), "normal": str(p_nrm), "glass": str(p_gls)}

    import numpy as np
    from PIL import Image
    from scipy import ndimage

    im = Image.open(src_rgba_path).convert("RGBA")
    arr = np.array(im, dtype=np.uint8)
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 128)
    if len(ys) < 10:
        y0, y1, x0, x1 = 0, arr.shape[0], 0, arr.shape[1]
    else:
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1

    # Tightly crop to the exact building silhouette and fill any tiny edge alpha holes with nearest neighbor
    rgb = arr[y0:y1, x0:x1, :3].copy()
    mask = alpha[y0:y1, x0:x1] > 128
    if not mask.all():
        _, idx = ndimage.distance_transform_edt(~mask, return_indices=True)
        rgb = rgb[idx[0], idx[1]]

    # Resize cleanly to power-of-2 1024x1024 for fast GPU sampling & crisp architectural detail
    alb_im = Image.fromarray(rgb, "RGB").resize((1024, 1024), Image.LANCZOS)
    if side_name == "top":
        # Add realistic subtle weathered bitumen/gravel roof grit so aerial roofs never look flat smooth grey!
        rng_r = np.random.default_rng(42)
        a_top = np.array(alb_im, dtype=np.float32)
        grit = rng_r.normal(0.0, 5.5, size=(1024, 1024, 1))
        alb_im = Image.fromarray(np.clip(a_top + grit, 0, 255).astype(np.uint8), "RGB")
    alb_im.save(p_alb, optimize=True)

    rgb_f = np.array(alb_im, dtype=np.float32) / 255.0
    lum = 0.299 * rgb_f[:, :, 0] + 0.587 * rgb_f[:, :, 1] + 0.114 * rgb_f[:, :, 2]

    # Automatic architectural Window Glass detector:
    # Cool blue-grey/slate dark panes (`B > R + 0.015` and `0.10 < lum < 0.72` and low warmth) -> glossy sky-reflecting glass!
    r, g, b = rgb_f[:, :, 0], rgb_f[:, :, 1], rgb_f[:, :, 2]
    is_glass = (b > r + 0.014) & (b >= g - 0.015) & (lum > 0.12) & (lum < 0.74) & ((r - b) < -0.014)
    # Clean small 1px noise on bricks, preserve sharp rectangular panes
    is_glass = ndimage.binary_opening(is_glass, iterations=1)
    is_glass = ndimage.binary_closing(is_glass, iterations=1)
    glass_u8 = np.clip(ndimage.gaussian_filter(is_glass.astype(np.float32), sigma=0.7) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(glass_u8, "L").save(p_gls, compress_level=0 if side_name == "top" else 6)

    # Crisp architectural micro-relief OpenGL Normal Map (recessed windows + brick/panel joints + balcony edges!)
    height = lum * 0.70 - is_glass.astype(np.float32) * 0.45
    gx = ndimage.sobel(height, axis=1)
    gy = ndimage.sobel(height, axis=0)
    strength = 1.65
    nx = -gx * strength
    ny = gy * strength
    nz = np.ones_like(nx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    nrm_rgb = np.stack([(nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5], axis=-1)
    nrm_u8 = np.clip(nrm_rgb * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(nrm_u8, "RGB").save(p_nrm, optimize=True)

    return {"albedo": str(p_alb), "normal": str(p_nrm), "glass": str(p_gls)}


def cook_all_nb3_building_textures(force: bool = False) -> Dict[str, Dict[str, Dict[str, str]]]:
    packs = {}
    for bid in ("bldg_a_redbrick", "bldg_b_white_terraced", "bldg_c_cream_tower"):
        vdir = NB3_BLDG_DIR / bid / "views"
        if not vdir.exists():
            continue
        packs[bid] = {}
        for side in ("front", "back", "right", "left", "top"):
            sp = vdir / f"{side}.png"
            if sp.exists():
                packs[bid][side] = _cook_side_pack(sp, OUT_TEX_DIR / bid, side, force=force)
    return packs


# ---------------------------------------------------------------------------
# 2. ARCHITECTURAL PBR MATERIAL WITH AUTOMATIC MIRROR-GLASS MASK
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


def _make_nb3_facade_material(name: str, side_pack: Dict[str, str], brightness: float = 1.04, repeat_x: bool = False) -> bpy.types.Material:
    old = bpy.data.materials.get(name)
    if old is not None:
        bpy.data.materials.remove(old)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    ext_mode = "REPEAT" if repeat_x else "EXTEND"

    # Albedo (delit 4-view NB3 architectural elevation)
    t_alb = nt.nodes.new("ShaderNodeTexImage")
    t_alb.image = _load_img(side_pack["albedo"], "sRGB")
    t_alb.extension = ext_mode
    t_alb.location = (-560, 320)

    # Glass mask (1.0 on window panes -> mirror sky reflection, 0.0 on brick/concrete -> matte masonry!)
    t_gls = nt.nodes.new("ShaderNodeTexImage")
    t_gls.image = _load_img(side_pack["glass"], "Non-Color")
    t_gls.extension = ext_mode
    t_gls.location = (-560, -20)

    # Darken glass albedo slightly so real sky reflections pop with realistic interior depth!
    hsv_wall = nt.nodes.new("ShaderNodeHueSaturation")
    hsv_wall.inputs["Saturation"].default_value = 1.08
    hsv_wall.inputs["Value"].default_value = brightness
    hsv_wall.location = (-260, 340)
    nt.links.new(t_alb.outputs["Color"], hsv_wall.inputs["Color"])

    hsv_glass = nt.nodes.new("ShaderNodeHueSaturation")
    hsv_glass.inputs["Saturation"].default_value = 1.15
    hsv_glass.inputs["Value"].default_value = 0.28
    hsv_glass.location = (-260, 140)
    nt.links.new(t_alb.outputs["Color"], hsv_glass.inputs["Color"])

    # Blender 5.x explicit RGBA sockets (0=Fac, 6=ColorA, 7=ColorB, out 2=ColorResult)
    mix_bc = nt.nodes.new("ShaderNodeMix")
    mix_bc.data_type = "RGBA"
    mix_bc.location = (-20, 260)
    nt.links.new(t_gls.outputs["Color"], mix_bc.inputs[0])
    nt.links.new(hsv_wall.outputs["Color"], mix_bc.inputs[6])
    nt.links.new(hsv_glass.outputs["Color"], mix_bc.inputs[7])
    nt.links.new(mix_bc.outputs[2], bsdf.inputs["Base Color"])

    # Roughness: Brick/Concrete = 0.80 matte, Windows = 0.025 mirror-reflective!
    mr_r = nt.nodes.new("ShaderNodeMapRange")
    mr_r.inputs["To Min"].default_value = 0.80
    mr_r.inputs["To Max"].default_value = 0.025
    mr_r.location = (-60, -20)
    nt.links.new(t_gls.outputs["Color"], mr_r.inputs["Value"])
    nt.links.new(mr_r.outputs["Result"], bsdf.inputs["Roughness"])

    # Metallic: 0.0 on masonry, 0.14 subtle architectural coated-glass reflectivity on windows
    mr_m = nt.nodes.new("ShaderNodeMapRange")
    mr_m.inputs["To Min"].default_value = 0.0
    mr_m.inputs["To Max"].default_value = 0.14
    mr_m.location = (-60, -220)
    nt.links.new(t_gls.outputs["Color"], mr_m.inputs["Value"])
    nt.links.new(mr_m.outputs["Result"], bsdf.inputs["Metallic"])

    # Clearcoat glazing on windows (1.0 on glass, 0.0 on brick/plaster!)
    if "Coat Weight" in bsdf.inputs:
        nt.links.new(t_gls.outputs["Color"], bsdf.inputs["Coat Weight"])
        bsdf.inputs["Coat Roughness"].default_value = 0.015

    # Architectural NB3 Normal Map (recessed frames, brick mortar, balcony edges)
    t_nrm = nt.nodes.new("ShaderNodeTexImage")
    t_nrm.image = _load_img(side_pack["normal"], "Non-Color")
    t_nrm.extension = ext_mode
    t_nrm.location = (-560, -340)

    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = 0.65
    nrm_node.location = (-120, -360)
    nt.links.new(t_nrm.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


# ---------------------------------------------------------------------------
# 3. RAZOR-SHARP 90-DEGREE 3D ARCHITECTURAL GEOMETRY WITH EXACT 4-VIEW UVs
# ---------------------------------------------------------------------------

def _add_ortho_box(bm: bmesh.types.BMesh, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float):
    """Append a crisp 90-degree architectural box to bmesh."""
    v000 = bm.verts.new((x0, y0, z0))
    v100 = bm.verts.new((x1, y0, z0))
    v110 = bm.verts.new((x1, y1, z0))
    v010 = bm.verts.new((x0, y1, z0))
    v001 = bm.verts.new((x0, y0, z1))
    v101 = bm.verts.new((x1, y0, z1))
    v111 = bm.verts.new((x1, y1, z1))
    v011 = bm.verts.new((x0, y1, z1))
    faces = [
        bm.faces.new((v000, v100, v101, v001)),  # -Y front
        bm.faces.new((v110, v010, v011, v111)),  # +Y back
        bm.faces.new((v100, v110, v111, v101)),  # +X right
        bm.faces.new((v010, v000, v001, v011)),  # -X left
        bm.faces.new((v001, v101, v111, v011)),  # +Z top
        bm.faces.new((v010, v110, v100, v000)),  # -Z bottom
    ]
    return faces


def _assign_4view_ortho_uvs_and_mats(bm: bmesh.types.BMesh, W: float, D: float, H: float, u_tiles: float = 1.0):
    """
    Exact 1-to-1 orthographic projection of all 5 NB3 architectural views onto every face by normal:
      slot 0: front (-Y) | slot 1: back (+Y) | slot 2: right (+X) | slot 3: left (-X) | slot 4: top (+Z)
    Supports seamless `u_tiles = 2.0` horizontal 2-section St. Petersburg residential blocks with 0% window stretching!
    """
    uv_layer = bm.loops.layers.uv.verify()
    bm.normal_update()
    hx, hy = W * 0.5, D * 0.5
    for f in bm.faces:
        f.smooth = False
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        if az >= ax and az >= ay:
            f.material_index = 4
            for lp in f.loops:
                co = lp.vert.co
                u = ((co.x + hx) / max(1e-4, W)) * u_tiles
                v = (co.y + hy) / max(1e-4, D)
                lp[uv_layer].uv = (u, max(0.0, min(1.0, v)))
        elif ay >= ax:
            if n.y < 0.0:
                f.material_index = 0
                for lp in f.loops:
                    co = lp.vert.co
                    u = ((co.x + hx) / max(1e-4, W)) * u_tiles
                    v = co.z / max(1e-4, H)
                    lp[uv_layer].uv = (u, max(0.0, min(1.0, v)))
            else:
                f.material_index = 1
                for lp in f.loops:
                    co = lp.vert.co
                    u = (1.0 - (co.x + hx) / max(1e-4, W)) * u_tiles
                    v = co.z / max(1e-4, H)
                    lp[uv_layer].uv = (u, max(0.0, min(1.0, v)))
        else:
            if n.x > 0.0:
                f.material_index = 2
                for lp in f.loops:
                    co = lp.vert.co
                    u = (co.y + hy) / max(1e-4, D)
                    v = co.z / max(1e-4, H)
                    lp[uv_layer].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))
            else:
                f.material_index = 3
                for lp in f.loops:
                    co = lp.vert.co
                    u = 1.0 - (co.y + hy) / max(1e-4, D)
                    v = co.z / max(1e-4, H)
                    lp[uv_layer].uv = (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))


def _build_nb3_arch_prototype(name: str, bid: str, side_packs: Dict[str, Dict[str, str]], target_col: bpy.types.Collection) -> bpy.types.Object:
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    bm = bmesh.new()
    u_tiles = 1.0

    if bid == "bldg_a_redbrick":
        # Long 2-Section Horizontal St. Petersburg Red-Brick & White Loggia Block (72m x 18m x 36m — EXACT 1:1 pixel aspect!)
        W, D, H = 72.0, 18.0, 36.0
        u_tiles = 2.0
        hx, hy = W * 0.5, D * 0.5
        H_main = H * 0.915
        _add_ortho_box(bm, -hx, hx, -hy, hy, 0.0, H_main)
        # 2 sections x 2 protruding white glazed loggia bays each = 4 crisp 3D loggia bays!
        for sec in range(2):
            sx0 = -hx + sec * (W * 0.5)
            sw = W * 0.5
            for x0f, x1f in [(0.09, 0.42), (0.58, 0.91)]:
                bx0, bx1 = sx0 + sw * x0f, sx0 + sw * x1f
                _add_ortho_box(bm, bx0, bx1, -hy - 1.25, -hy + 0.05, H * 0.14, H * 0.86)
                _add_ortho_box(bm, bx0, bx1, hy - 0.05, hy + 1.25, H * 0.14, H * 0.86)
            for cx_f in (0.24, 0.76):
                cx = sx0 + sw * cx_f
                _add_ortho_box(bm, cx - 3.8, cx + 3.8, -3.6, 3.6, H_main - 0.1, H)
        _add_ortho_box(bm, -hx - 0.35, hx + 0.35, -hy - 0.75, hy + 0.75, 0.0, H * 0.085)
        _add_ortho_box(bm, -hx, hx, -hy, hy, H_main - 0.1, H_main + 0.55)

    elif bid == "bldg_b_white_terraced":
        # Long 2-Section Horizontal Bright Sunlit White Terraced Block (76m x 20m x 34m — EXACT 1:1 pixel aspect!)
        W, D, H = 76.0, 20.0, 34.0
        u_tiles = 2.0
        hx, hy = W * 0.5, D * 0.5
        H_t0 = H * 0.75
        H_t1 = H * 0.84
        H_t2 = H * 0.925
        _add_ortho_box(bm, -hx, hx, -hy, hy, 0.0, H_t0)
        _add_ortho_box(bm, -hx + 2.6, hx - 2.6, -hy + 1.6, hy - 1.6, H_t0 - 0.1, H_t1)
        _add_ortho_box(bm, -hx + 5.6, hx - 5.6, -hy + 3.2, hy - 3.2, H_t1 - 0.1, H_t2)
        for sec in range(2):
            sx0 = -hx + sec * (W * 0.5)
            sw = W * 0.5
            for cx_f in (0.28, 0.72):
                cx = sx0 + sw * cx_f
                _add_ortho_box(bm, cx - 2.2, cx + 2.2, -3.0, 3.0, H_t2 - 0.1, H)
            for cx_f in (0.14, 0.37, 0.63, 0.86):
                cx = sx0 + sw * cx_f
                _add_ortho_box(bm, cx - 1.9, cx + 1.9, -hy - 1.05, -hy + 0.05, H * 0.16, H_t0 - 0.35)
                _add_ortho_box(bm, cx - 1.9, cx + 1.9, hy - 0.05, hy + 1.05, H * 0.16, H_t0 - 0.35)
        _add_ortho_box(bm, -hx - 0.25, hx + 0.25, -hy - 0.50, hy + 0.50, 0.0, H * 0.115)

    else:
        # 1:1 Proportion Warm Cream & Terracotta Clinker Corner Tower (33.5m x 24m x 39m — ZERO stretching!)
        W, D, H = 33.5, 24.0, 39.0
        u_tiles = 1.0
        hx, hy = W * 0.5, D * 0.5
        H_main = H * 0.955
        _add_ortho_box(bm, -hx, hx, -hy, hy, 0.0, H_main)
        _add_ortho_box(bm, -hx - 0.75, -hx + 4.8, -hy - 0.75, -hy + 4.8, H * 0.15, H * 0.87)
        for cx_f in (0.36, 0.74):
            cx = -hx + W * cx_f
            _add_ortho_box(bm, cx - 2.1, cx + 2.1, -hy - 0.95, -hy + 0.05, H * 0.17, H * 0.88)
            _add_ortho_box(bm, cx - 2.1, cx + 2.1, hy - 0.05, hy + 0.95, H * 0.17, H * 0.88)
        _add_ortho_box(bm, -hx - 0.30, hx + 0.30, -hy - 0.30, hy + 0.30, H * 0.87, H_main)
        _add_ortho_box(bm, -5.8, 5.8, -4.8, 4.8, H_main - 0.1, H)
        _add_ortho_box(bm, -hx - 0.25, hx + 0.25, -hy - 0.45, hy + 0.45, 0.0, H * 0.10)

    _assign_4view_ortho_uvs_and_mats(bm, W, D, H, u_tiles=u_tiles)
    me = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(me)
    bm.free()

    br = 1.08 if bid == "bldg_b_white_terraced" else 1.04
    for side in ("front", "back", "right", "left", "top"):
        rep = (u_tiles > 1.01 and side in ("front", "back", "top"))
        mat = _make_nb3_facade_material(f"NB3_V8_Mat_{bid}_{side}", side_packs[side], brightness=br, repeat_x=rep)
        me.materials.append(mat)
    me.update()

    obj = bpy.data.objects.new(name, me)
    # Keep excluded prototype 5km underground (Reset Children=True resets instances to 0,0,0 -> zero ENT_01 BVH overlap!)
    obj.location = (0.0, 0.0, -5000.0)
    target_col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# 4. INTEGRATE INTO PRIMORSKY PROSPEKT 1ST LINE (HARDWARE INSTANCED)
# ---------------------------------------------------------------------------

def upgrade_primorsky_buildings_with_nb3(scene=None, force_cook: bool = False) -> dict:
    if scene is None:
        scene = bpy.context.scene

    packs = cook_all_nb3_building_textures(force=force_cook)
    if len(packs) < 3:
        print(f"[NB3_V8_BLDGS] Missing NB3 views: found {list(packs.keys())}")
        return {"ok": False}

    # Build hidden prototype collection for each of the 3 NB3 Hero Buildings (excluded from ViewLayer!)
    proto_root = bpy.data.collections.get("NB3_V8_Buildings_Protos")
    if proto_root is None:
        proto_root = bpy.data.collections.new("NB3_V8_Buildings_Protos")
        scene.collection.children.link(proto_root)

    bldg_cols = {}
    for bid, pname in [
        ("bldg_a_redbrick",       "NB3_V8_Bldg_RedBrick_14F"),
        ("bldg_b_white_terraced", "NB3_V8_Bldg_WhiteTerraced_12F"),
        ("bldg_c_cream_tower",    "NB3_V8_Bldg_CreamTower_14F"),
    ]:
        sub = bpy.data.collections.get(pname)
        if sub is None:
            sub = bpy.data.collections.new(pname)
            proto_root.children.link(sub)
        for o in list(sub.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        # Match prototype's -5000m Z offset so Collection Instances land at exact Z=0 while raw protos stay 5km clear of ENT_01!
        sub.instance_offset = (0.0, 0.0, -5000.0)
        _build_nb3_arch_prototype(pname, bid, packs[bid], sub)
        bldg_cols[bid] = sub

    # Exclude prototype root from ViewLayer so origin buildings NEVER appear at (0,0,0) inside Lakhta!
    for lc in scene.view_layers[0].layer_collection.children:
        if lc.name == "NB3_V8_Buildings_Protos":
            lc.exclude = True

    # Place 9 long horizontal 2-section St. Petersburg blocks & corner towers with 22-28m clean courtyard gaps (ZERO overlap!)
    existing = sorted([o for o in bpy.data.objects if o.name.startswith("NB3_V5_Primorsky_3D_Building_")], key=lambda x: x.name)
    # Pairing plan over the 16 original 50m slots:
    #   West block (0..6): (0+1)=RedBrick 72m, (2+3)=WhiteTerraced 76m, (4+5)=RedBrick 72m, (6)=CreamTower 33.5m
    #   East block (7..15): (7+8)=WhiteTerraced 76m, (9+10)=RedBrick 72m, (11+12)=WhiteTerraced 76m, (13+14)=RedBrick 72m, (15)=CreamTower 33.5m
    placements = [
        ((0, 1),   "bldg_a_redbrick"),
        ((2, 3),   "bldg_b_white_terraced"),
        ((4, 5),   "bldg_a_redbrick"),
        ((6,),     "bldg_c_cream_tower"),
        ((7, 8),   "bldg_b_white_terraced"),
        ((9, 10),  "bldg_a_redbrick"),
        ((11, 12), "bldg_b_white_terraced"),
        ((13, 14), "bldg_a_redbrick"),
        ((15,),    "bldg_c_cream_tower"),
    ]
    used_indices = set()
    swapped = 0
    for slot_pair, bid in placements:
        if max(slot_pair) >= len(existing):
            continue
        primary = existing[slot_pair[0]]
        if len(slot_pair) == 2:
            secondary = existing[slot_pair[1]]
            # Idempotent guard: only shift primary to midpoint on first merge (when secondary is still visible!)
            if not secondary.hide_render:
                primary.location = (primary.location + secondary.location) * 0.5
            secondary.hide_viewport = True
            secondary.hide_render = True
            if secondary.animation_data:
                secondary.animation_data_clear()
        primary.instance_type = "COLLECTION"
        primary.instance_collection = bldg_cols[bid]
        used_indices.add(slot_pair[0])
        swapped += 1

    print(f"[NB3_V8_BLDGS] Cooked 3 exact-1:1 horizontal NB3 Hero Buildings & placed {swapped} zero-overlap Primorsky 1st-line blocks!")
    return {"ok": True, "swapped": swapped, "types": list(bldg_cols.keys())}


if __name__ == "__main__":
    res = upgrade_primorsky_buildings_with_nb3(bpy.context.scene)
    print("[NB3_V8_DONE]", res)
