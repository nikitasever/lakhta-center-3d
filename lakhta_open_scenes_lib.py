"""
Open-Scenes x Nano Banana 3 Library for Blender 5.3+ (Lakhta Center Environment Suite).

Direct engineering port and adaptation of https://github.com/egeozin/open-scenes:
  1. Kinematic-safe geometric imperfections (`ProtectedZone`, `CornerDing`, `ImperfectionConfig`,
     `apply_sheet_metal_imperfection`, `apply_conduit_imperfection`, `apply_hardware_wear`,
     `apply_stone_weathering`, `apply_asset_imperfections`).
  2. Distance-invariant 3D `bmesh` edge-wear & cavity vertex attribute baker (`bake_bmesh_wear_and_cavity`)
     plus continuous world-meter box UVs (zero wrap-smear seams).
  3. Nano Banana 3 deterministic decoders (`decode_nb3_normals`, `decode_nb3_metric_depth`),
     Macro-Anchored Reoriented Normal Mapping (`fuse_macro_with_nb3_normals`), and automated
     2K PBR material pack derivation (`derive_pbr_pack_from_nb3`) from NB3 delit albedo + normal/depth sheets.
  4. Dielectric-safe Open-Scenes PBR shader wiring (`apply_open_scenes_pbr_shader`) preventing
     the "Dark Conductor Fallacy" (painted/powder-coated metals stay dielectric M=0.02..0.10,
     revealing bare metal M=0.92 strictly on convex 3D bmesh edges via `OS_Wear_Cavity`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
import os
import random
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import numpy as np

try:
    from PIL import Image, ImageFilter
except ImportError:
    Image = None
    ImageFilter = None

try:
    import bpy
    import bmesh
    from mathutils import Vector, Matrix, Euler, noise
    HAS_BPY = True
except ImportError:
    HAS_BPY = False


# =============================================================================
# PART 1: NANO BANANA 3 DECODERS & MACRO-ANCHORED RNM NORMAL FUSION
# (Adapted directly from egeozin/open-scenes harness/lib/nano_banana_3.py)
# =============================================================================

DEPTH_STOPS_M = np.array(
    [0.0, 0.38, 0.80, 1.28, 1.83, 2.47, 3.23, 4.14, 5.28, 6.73, 8.71, 11.6, 16.5, 27.4, 50.0, 120.0],
    dtype=np.float32,
)
DEPTH_STOPS_RGB = np.array(
    [
        [0, 0, 0],
        [128, 0, 0],
        [255, 0, 0],
        [255, 128, 0],
        [255, 255, 0],
        [128, 255, 0],
        [0, 255, 0],
        [0, 255, 128],
        [0, 255, 255],
        [0, 128, 255],
        [0, 0, 255],
        [128, 0, 255],
        [255, 0, 255],
        [255, 105, 210],
        [255, 195, 235],
        [255, 255, 255],
    ],
    dtype=np.float32,
) / 255.0

NORMALS_PROMPT_BASE = (
    "Generate a camera-space 3D surface normal map aligned 1:1 with every "
    "pixel of this image (+x right, +y up, +z toward viewer; "
    "R = (1 - nx)/2 * 255, G = (1 + ny)/2 * 255, B = (1 + nz)/2 * 255): "
    "camera-facing (+Z) is light blue (128, 128, 255), left-facing (-X) is "
    "pinkish red (255, 128, 128), right-facing (+X) is teal (0, 128, 128), "
    "upward-facing (+Y) is light green (128, 255, 128), downward-facing (-Y) "
    "is purple (128, 0, 128), tilted up+camera is pale cyan (128, 218, 218), "
    "tilted left+camera is orchid pink (218, 128, 218), and tilted "
    "right+camera is medium blue (37, 128, 218), blending smoothly across "
    "curves while stripping away all lighting, shadows, and textures."
)

DEPTH_PROMPT_BASE = (
    "Produce a metric depth map of this image using a continuous rainbow "
    "gradient: black at 0m, dark red at 0.38m, red at 0.80m, orange at 1.28m, "
    "yellow at 1.83m, yellow-green at 2.47m, green at 3.23m, aquamarine at "
    "4.14m, cyan at 5.28m, sky blue at 6.73m, blue at 8.71m, violet at 11.6m, "
    "magenta at 16.5m, pink at 27.4m, pale pink at 50m, and white at infinity. "
    "Blend depth smoothly without original colors, textures, or shadows."
)


def _norm3(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)


def _box_blur_3(arr: np.ndarray, radius: int) -> np.ndarray:
    """Fast separable Gaussian/box blur (cv2 when present, pure numpy fallback)."""
    if radius <= 0:
        return arr.copy()
    try:
        import cv2
        k = radius * 2 + 1
        return cv2.GaussianBlur(arr, (k, k), radius * 0.5)
    except Exception:
        out = arr.copy()
        for _ in range(2):
            pad = np.pad(out, ((0, 0), (radius, radius), (0, 0)), mode="edge")
            cs = np.cumsum(pad, axis=1)
            out = (cs[:, 2 * radius:, :] - np.pad(cs[:, :-2 * radius, :], ((0, 0), (1, 0), (0, 0)))[:, :-1, :]) / (2 * radius)
            pad = np.pad(out, ((radius, radius), (0, 0), (0, 0)), mode="edge")
            cs = np.cumsum(pad, axis=0)
            out = (cs[2 * radius:, :, :] - np.pad(cs[:-2 * radius, :, :], ((1, 0), (0, 0), (0, 0)))[:-1, :, :]) / (2 * radius)
        return out


def _rotate_vec_between(
    u_from: np.ndarray,
    u_to: np.ndarray,
    v: np.ndarray,
    gain: float = 1.0,
    max_ang: float = 0.58,
) -> np.ndarray:
    """Rotate vector field v by the smoothly bounded shortest-arc rotation u_from -> u_to."""
    dot = np.clip(np.sum(u_from * u_to, axis=-1, keepdims=True), -1.0, 1.0)
    axis = np.cross(u_from, u_to)
    sin_a = np.linalg.norm(axis, axis=-1, keepdims=True)
    raw_ang = np.arctan2(sin_a, dot) * gain
    ang = max_ang * np.tanh(raw_ang / max(max_ang, 1e-4))
    k = axis / np.maximum(sin_a, 1e-6)
    c = np.cos(ang)
    s = np.sin(ang)
    k_dot_v = np.sum(k * v, axis=-1, keepdims=True)
    rot = v * c + np.cross(k, v) * s + k * k_dot_v * (1.0 - c)
    return _norm3(np.where(sin_a > 1e-5, rot, v))


def decode_nb3_normals(
    nb3_img,
    target_wh: Optional[Tuple[int, int]] = None,
    *,
    R_c2w: Optional[np.ndarray] = None,
    opengl_cam: bool = True,
    standard_tangent: bool = False,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Decode Nano Banana 3 normal PNG into unit vectors and valid mask.
    When `standard_tangent=False` (open-scenes NB3 camera-space contract):
      R = (1 - nx)/2 => nx = 1 - 2*R; G = (1 + ny)/2 => ny = 2*G - 1; B = (1 + nz)/2 => nz = 2*B - 1.
    When `standard_tangent=True` (OpenGL tangent-space normal map):
      nx = 2*R - 1; ny = 2*G - 1; nz = 2*B - 1.
    """
    if isinstance(nb3_img, (str, Path)):
        im = Image.open(nb3_img).convert("RGB")
    elif Image is not None and isinstance(nb3_img, Image.Image):
        im = nb3_img.convert("RGB")
    else:
        im = Image.fromarray(nb3_img).convert("RGB")
    if target_wh is not None and im.size != target_wh:
        im = im.resize(target_wh, Image.LANCZOS)
    rgb = np.asarray(im, dtype=np.float32) / 255.0
    valid = rgb.max(axis=-1) > 0.03
    nx = (2.0 * rgb[..., 0] - 1.0) if standard_tangent else (1.0 - 2.0 * rgb[..., 0])
    ny = 2.0 * rgb[..., 1] - 1.0
    nz = 2.0 * rgb[..., 2] - 1.0
    if R_c2w is not None:
        n_cam = _norm3(np.stack([nx, ny if opengl_cam else -ny, -nz], axis=-1))
        n_out = _norm3(np.einsum("ij,hwj->hwi", np.asarray(R_c2w, dtype=np.float32), n_cam))
    else:
        n_out = _norm3(np.stack([nx, ny, nz], axis=-1))
    return n_out.astype(np.float32), valid


def fuse_macro_with_nb3_normals(
    macro_n: np.ndarray,
    nb3_n: np.ndarray,
    *,
    valid_mask: Optional[np.ndarray] = None,
    detail_sigma_px: float = 14.0,
    detail_gain: float = 1.0,
    meso_blend: float = 0.0,
    auto_flip_x: bool = True,
    camera_space_z_floor: Optional[float] = 0.25,
) -> np.ndarray:
    """
    Macro-Anchored Reoriented Normal Mapping (RNM) fusion from egeozin/open-scenes.
    Preserves 100% of macro plane orientation from `macro_n` (Blender geometry / flat tangent +Z),
    while transferring Nano Banana 3's true 3D micro/meso normal relief (`rot(nb3_lowpass -> nb3_n)`).
    """
    m = _norm3(macro_n.astype(np.float32))
    n = _norm3(nb3_n.astype(np.float32))

    if auto_flip_x:
        r_chk = max(12, int(round(detail_sigma_px * 3.0)))
        m_sm = _norm3(_box_blur_3(m, r_chk))
        n_sm = _norm3(_box_blur_3(n, r_chk))
        n_flip = n.copy()
        n_flip[..., 0] = -n_flip[..., 0]
        nf_sm = _norm3(_box_blur_3(n_flip, r_chk))
        dot_orig = np.sum(m_sm * n_sm, axis=-1)
        dot_flip = np.sum(m_sm * nf_sm, axis=-1)
        is_side_wall = np.abs(m_sm[..., 0]) > 0.45
        use_flip = (is_side_wall & (dot_flip > dot_orig + 0.45))[..., None]
        n = np.where(use_flip, n_flip, n)

    try:
        import cv2
        d = max(5, int(round(detail_sigma_px * 2)) | 1)
        n_u8 = np.clip((n * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
        nb_u8 = cv2.bilateralFilter(n_u8, d=min(d, 25), sigmaColor=36, sigmaSpace=detail_sigma_px)
        n_base = _norm3(nb_u8.astype(np.float32) / 255.0 * 2.0 - 1.0)
    except Exception:
        n_base = _norm3(_box_blur_3(n, max(4, int(round(detail_sigma_px)))))

    jump_cos = np.sum(n_base * n, axis=-1, keepdims=True)
    edge_gate = np.clip((jump_cos - 0.55) / 0.30, 0.0, 1.0)
    fused = _rotate_vec_between(n_base, n, m, gain=detail_gain * edge_gate)

    if meso_blend > 0.0:
        agree = np.clip((np.sum(m * n, axis=-1, keepdims=True) - 0.62) / 0.30, 0.0, 1.0)
        fused = _norm3(fused * (1.0 - meso_blend * agree) + n * (meso_blend * agree))

    if camera_space_z_floor is not None:
        fused[..., 2] = np.maximum(fused[..., 2], float(camera_space_z_floor))
        fused = _norm3(fused)

    if valid_mask is not None:
        vm = valid_mask.astype(bool)[..., None]
        fused = np.where(vm, fused, m)
    return fused.astype(np.float32)


def decode_nb3_metric_depth(
    depth_img,
    target_wh: Optional[Tuple[int, int]] = None,
) -> np.ndarray:
    """Invert the official 16-stop Nano Banana 3 rainbow colormap into float32 metric depth (meters)."""
    if isinstance(depth_img, (str, Path)):
        im = Image.open(depth_img).convert("RGB")
    elif Image is not None and isinstance(depth_img, Image.Image):
        im = depth_img.convert("RGB")
    else:
        im = Image.fromarray(depth_img).convert("RGB")
    if target_wh is not None and im.size != target_wh:
        im = im.resize(target_wh, Image.BILINEAR)
    rgb = np.asarray(im, dtype=np.float32) / 255.0
    H, W, _ = rgb.shape
    flat = rgb.reshape(-1, 3)

    best_d2 = np.full(flat.shape[0], np.inf, dtype=np.float32)
    best_m = np.full(flat.shape[0], 50.0, dtype=np.float32)
    log_stops = np.log(np.maximum(DEPTH_STOPS_M, 0.05))
    for i in range(len(DEPTH_STOPS_RGB) - 1):
        c0 = DEPTH_STOPS_RGB[i]
        c1 = DEPTH_STOPS_RGB[i + 1]
        seg = c1 - c0
        seg2 = float(np.dot(seg, seg)) + 1e-8
        t = np.clip(np.sum((flat - c0) * seg, axis=-1) / seg2, 0.0, 1.0)
        proj = c0 + t[:, None] * seg
        d2 = np.sum((flat - proj) ** 2, axis=-1)
        better = d2 < best_d2
        if np.any(better):
            best_d2[better] = d2[better]
            if i == 0:
                best_m[better] = t[better] * DEPTH_STOPS_M[1]
            else:
                best_m[better] = np.exp(log_stops[i] * (1.0 - t[better]) + log_stops[i + 1] * t[better])
    return best_m.reshape(H, W)


def make_seamless_tile(arr: np.ndarray, blend_frac: float = 0.14) -> np.ndarray:
    """Mirror-offset crossfade synthesis guaranteeing zero tiling seams in Blender Cycles."""
    h, w = arr.shape[:2]
    rolled = np.roll(np.roll(arr, h // 2, axis=0), w // 2, axis=1)
    by = max(8, int(h * blend_frac))
    bx = max(8, int(w * blend_frac))
    wy = np.ones(h, dtype=np.float32)
    wx = np.ones(w, dtype=np.float32)
    ty = np.linspace(0.0, 1.0, by, dtype=np.float32)
    tx = np.linspace(0.0, 1.0, bx, dtype=np.float32)
    sy = ty * ty * (3.0 - 2.0 * ty)
    sx = tx * tx * (3.0 - 2.0 * tx)
    wy[:by] = sy
    wy[-by:] = sy[::-1]
    wx[:bx] = sx
    wx[-bx:] = sx[::-1]
    mask = (wy[:, None] * wx[None, :])
    if arr.ndim == 3:
        mask = mask[..., None]
    return arr * mask + rolled * (1.0 - mask)


def derive_pbr_pack_from_nb3(
    albedo_path: Path,
    out_dir: Path,
    *,
    nb3_normals_path: Optional[Path] = None,
    nb3_depth_path: Optional[Path] = None,
    crop_box: Optional[Tuple[float, float, float, float]] = None,
    target_size: int = 1024,
    seamless: bool = True,
    rough_range: Tuple[float, float] = (0.45, 0.85),
    detail_gain: float = 1.15,
    normal_strength: float = 1.25,
) -> dict:
    """
    Build a production-grade Blender OpenGL PBR set from Nano Banana 3 outputs:
      - `albedo.png` (high-pass delit so zero baked shadows contaminate Cycles relighting)
      - `normal_rnm.png` (OpenGL +Y tangent-space normal fused via Macro-Anchored RNM!)
      - `roughness.png` (physically calibrated within `rough_range`, driven by micro-cavity & luminance)
      - `height.png` (normalized float displacement map, plus optional `depth_m.npy`)
    """
    if Image is None:
        raise RuntimeError("Pillow (PIL) is required for derive_pbr_pack_from_nb3")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    im_a = Image.open(albedo_path).convert("RGB")
    if crop_box is not None:
        w, h = im_a.size
        x0, y0, x1, y1 = crop_box
        im_a = im_a.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    if target_size:
        im_a = im_a.resize((target_size, target_size), Image.LANCZOS)

    alb = np.asarray(im_a, dtype=np.float32) / 255.0
    # Delight: equalize very low-frequency illumination gradient while keeping 100% local color & pores
    low = _box_blur_3(alb, max(16, target_size // 14))
    low_lum = np.mean(low, axis=-1, keepdims=True)
    med_lum = float(np.median(low_lum))
    gain = np.clip(med_lum / np.maximum(low_lum, 0.08), 0.78, 1.28)
    alb_delit = np.clip(alb * (0.45 + 0.55 * gain), 0.0, 1.0)
    if seamless:
        alb_delit = make_seamless_tile(alb_delit)

    lum = 0.2126 * alb_delit[..., 0] + 0.7152 * alb_delit[..., 1] + 0.0722 * alb_delit[..., 2]

    # Height map: prefer NB3 metric depth when supplied, else multi-scale frequency-balanced luminance height
    depth_npy_path = None
    if nb3_depth_path is not None and Path(nb3_depth_path).exists():
        im_d = Image.open(nb3_depth_path).convert("RGB")
        if crop_box is not None:
            w, h = im_d.size
            x0, y0, x1, y1 = crop_box
            im_d = im_d.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
        d_m = decode_nb3_metric_depth(im_d, target_wh=(target_size, target_size))
        depth_npy_path = out_dir / "depth_m.npy"
        np.save(depth_npy_path, d_m)
        lo, hi = float(np.percentile(d_m, 2)), float(np.percentile(d_m, 98))
        # Closer depth = higher surface elevation
        height = 1.0 - np.clip((d_m - lo) / max(hi - lo, 1e-4), 0.0, 1.0)
    else:
        lum_blur = _box_blur_3(lum[..., None], max(10, target_size // 24))[..., 0]
        height = np.clip(0.5 + (lum - lum_blur) * 2.2 + (lum - float(np.mean(lum))) * 0.55, 0.0, 1.0)
    if seamless:
        height = make_seamless_tile(height)

    # Normal map: Macro-Anchored RNM fusion with NB3 geometric normals if provided, else Sobel height-to-normal
    flat_macro = np.zeros((target_size, target_size, 3), dtype=np.float32)
    flat_macro[..., 2] = 1.0

    # High-frequency photometric micro-normal from height
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    # OpenGL tangent space (+X right, +Y up -> -gy since image row grows downward)
    n_micro = _norm3(np.stack([-gx * 4.5 * normal_strength, gy * 4.5 * normal_strength, np.ones_like(gx)], axis=-1))

    if nb3_normals_path is not None and Path(nb3_normals_path).exists():
        im_n = Image.open(nb3_normals_path).convert("RGB")
        if crop_box is not None:
            w, h = im_n.size
            x0, y0, x1, y1 = crop_box
            im_n = im_n.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
        nb3_n, nb3_valid = decode_nb3_normals(im_n, target_wh=(target_size, target_size), standard_tangent=False)
        if seamless:
            nb3_n = _norm3(make_seamless_tile(nb3_n))
        # Fuse NB3 meso/micro relief onto flat macro plane, then compose fine micro detail
        fused_nb3 = fuse_macro_with_nb3_normals(
            flat_macro,
            nb3_n,
            valid_mask=nb3_valid,
            detail_sigma_px=14.0,
            detail_gain=detail_gain,
            meso_blend=0.30,
            auto_flip_x=False,
            camera_space_z_floor=0.35,
        )
        # Reoriented Normal Blending (Whiteout / RNM) with micro pore relief
        fused_final = _norm3(
            np.stack(
                [
                    fused_nb3[..., 0] + n_micro[..., 0] * 0.42,
                    fused_nb3[..., 1] + n_micro[..., 1] * 0.42,
                    np.maximum(fused_nb3[..., 2] * n_micro[..., 2], 0.35),
                ],
                axis=-1,
            )
        )
    else:
        fused_final = n_micro

    # OpenGL tangent-space PNG encoding: R=(nx+1)/2, G=(ny+1)/2, B=(nz+1)/2
    nrm_u8 = np.clip((fused_final * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)

    # Calibrated physical roughness: darker cavities/mortar are rougher, high facets slightly smoother
    r_lo, r_hi = rough_range
    h_norm = np.clip((height - np.percentile(height, 5)) / max(np.percentile(height, 95) - np.percentile(height, 5), 1e-4), 0.0, 1.0)
    rough = np.clip(r_hi - (r_hi - r_lo) * h_norm, r_lo, r_hi)

    p_alb = out_dir / "albedo.png"
    p_nrm = out_dir / "normal_rnm.png"
    p_rgh = out_dir / "roughness.png"
    p_hgt = out_dir / "height.png"

    Image.fromarray(np.clip(alb_delit * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(p_alb, optimize=True)
    Image.fromarray(nrm_u8, mode="RGB").save(p_nrm, optimize=True)
    Image.fromarray(np.clip(rough * 255.0, 0, 255).astype(np.uint8), mode="L").save(p_rgh, optimize=True)
    Image.fromarray(np.clip(height * 255.0, 0, 255).astype(np.uint8), mode="L").save(p_hgt, optimize=True)

    return {
        "albedo": str(p_alb),
        "normal": str(p_nrm),
        "roughness": str(p_rgh),
        "height": str(p_hgt),
        "depth_npy": str(depth_npy_path) if depth_npy_path else None,
        "used_nb3_normals": bool(nb3_normals_path and Path(nb3_normals_path).exists()),
    }


# =============================================================================
# PART 2: KINEMATIC-SAFE GEOMETRIC IMPERFECTIONS (geo_imperfections.py PORT)
# =============================================================================

@dataclass
class ProtectedZone:
    """Volume where geometric displacement smoothly fades to 0.000 mm."""
    kind: str  # "sphere" | "cylinder" | "aabb"
    p0: Tuple[float, float, float]
    p1: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    radius: float = 0.02
    fade: float = 0.015

    @classmethod
    def sphere(cls, center, radius, fade=0.015):
        return cls("sphere", tuple(center), radius=radius, fade=fade)

    @classmethod
    def cylinder(cls, p0, p1, radius, fade=0.015):
        return cls("cylinder", tuple(p0), tuple(p1), radius=radius, fade=fade)

    @classmethod
    def aabb(cls, bmin, bmax, fade=0.012):
        return cls("aabb", tuple(bmin), tuple(bmax), fade=fade)

    def allow_weight(self, co) -> float:
        if self.kind == "sphere":
            d = (co - Vector(self.p0)).length - self.radius
        elif self.kind == "cylinder":
            a, b = Vector(self.p0), Vector(self.p1)
            ab = b - a
            ab2 = ab.length_squared
            t = 0.0 if ab2 < 1e-12 else max(0.0, min(1.0, (co - a).dot(ab) / ab2))
            closest = a + ab * t
            d = (co - closest).length - self.radius
        elif self.kind == "aabb":
            bmin, bmax = Vector(self.p0), Vector(self.p1)
            dx = max(bmin.x - co.x, 0.0, co.x - bmax.x)
            dy = max(bmin.y - co.y, 0.0, co.y - bmax.y)
            dz = max(bmin.z - co.z, 0.0, co.z - bmax.z)
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
        else:
            return 1.0
        if d <= 0.0:
            return 0.0
        if self.fade <= 1e-6 or d >= self.fade:
            return 1.0
        u = d / self.fade
        return u * u * (3.0 - 2.0 * u)


@dataclass
class CornerDing:
    """Localized mechanical impact dent with slight volume-preserving rim bulge."""
    center: Tuple[float, float, float]
    direction: Tuple[float, float, float]
    radius_m: float = 0.032
    depth_m: float = 0.0024
    rim_bulge: float = 0.16


@dataclass
class ImperfectionConfig:
    seed: int = 42
    strength: float = 1.0
    max_edge_m: float = 0.12            # tuned for architectural/urban props (override smaller for closeups)
    bow_amp_m: float = 0.0024           # thermal/mounting oil-canning bow
    edge_wave_amp_m: float = 0.0014     # thin sheet hem ripple
    micro_dent_amp_m: float = 0.0007    # handling dings
    conduit_bend_amp_m: float = 0.0042  # subtle pipe/pole installation drift
    hardware_wear_amp_m: float = 0.0004 # cast/rolled metal pitting & wrench nicks
    stone_chip_amp_m: float = 0.0038    # St. Petersburg granite freeze-thaw & edge chipping
    n_auto_dings: int = 5
    explicit_dings: List[CornerDing] = field(default_factory=list)


def asymmetric_gravity_gaps(base_gap_m: float, rng: random.Random, strength: float = 1.0) -> Tuple[float, float]:
    if strength <= 0.0:
        return base_gap_m, base_gap_m
    bias = rng.uniform(0.55, 0.78) * min(1.3, strength)
    gap_bot = max(0.00018, base_gap_m * (1.0 - bias))
    gap_top = base_gap_m * (1.0 + bias * 1.15) + rng.uniform(0.0, 0.00035) * strength
    return gap_bot, gap_top


def random_fastener_yaw(rng: random.Random) -> float:
    return rng.uniform(0.0, 2.0 * math.pi)


if HAS_BPY:
    def _combined_mask(co: Vector, zones: Sequence[ProtectedZone]) -> float:
        w = 1.0
        for z in zones:
            w *= z.allow_weight(co)
            if w <= 1e-6:
                return 0.0
        return w

    def _subdivide_long_edges(bm: bmesh.types.BMesh, max_edge_m: float, max_passes: int = 2):
        if max_edge_m <= 0.0:
            return
        for _ in range(max_passes):
            if len(bm.verts) > 12000:
                break
            long_edges = [e for e in bm.edges if e.calc_length() > max_edge_m]
            if not long_edges:
                break
            bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=1, use_grid_fill=True, smooth=0.0)

    def _sample_auto_dings(objs, zones: Sequence[ProtectedZone], n_dings: int, rng: random.Random, strength: float) -> List[CornerDing]:
        candidates = []
        for obj in objs:
            me = obj.data
            mw = obj.matrix_world
            mw3 = mw.to_3x3()
            for v in me.vertices:
                co = mw @ v.co
                if _combined_mask(co, zones) > 0.85:
                    candidates.append((co, (mw3 @ v.normal).normalized()))
        if not candidates or n_dings <= 0:
            return []
        rng.shuffle(candidates)
        dings = []
        min_sep = 0.09
        for co, nrm in candidates:
            if all((co - Vector(d.center)).length > min_sep for d in dings):
                dings.append(
                    CornerDing(
                        center=tuple(co),
                        direction=tuple(-nrm),
                        radius_m=rng.uniform(0.028, 0.055),
                        depth_m=rng.uniform(0.0014, 0.0030) * strength,
                        rim_bulge=rng.uniform(0.10, 0.20),
                    )
                )
                if len(dings) >= n_dings:
                    break
        return dings

    def _eval_ding(co: Vector, d: CornerDing) -> Vector:
        dist = (co - Vector(d.center)).length
        if dist >= d.radius_m * 1.65:
            return Vector((0.0, 0.0, 0.0))
        r = dist / max(d.radius_m, 1e-5)
        core = math.exp(-2.2 * r * r)
        rim = -d.rim_bulge * math.exp(-4.5 * (r - 1.05) ** 2)
        return Vector(d.direction) * (d.depth_m * (core + rim))

    def apply_sheet_metal_imperfection(
        obj: bpy.types.Object,
        protected_zones: Sequence[ProtectedZone],
        dings: Sequence[CornerDing],
        cfg: ImperfectionConfig,
        seed_offset: Vector,
    ) -> dict:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        _subdivide_long_edges(bm, cfg.max_edge_m, max_passes=2)
        bm.verts.ensure_lookup_table()
        bm.normal_update()

        mw = obj.matrix_world
        mw_inv = mw.inverted()
        mw3 = mw.to_3x3()
        disps = []
        locked = 0
        s = cfg.strength

        for v in bm.verts:
            wco = mw @ v.co
            w = _combined_mask(wco, protected_zones)
            if w <= 1e-5:
                locked += 1
                continue
            wnrm = (mw3 @ v.normal).normalized()
            p_low = wco * 2.4 + seed_offset
            bow = noise.noise_vector(p_low) * (cfg.bow_amp_m * s)
            p_med = wco * 9.5 + seed_offset * 1.7
            wave_scalar = noise.noise(p_med) * (cfg.edge_wave_amp_m * s)
            p_fine = wco * 24.0 + seed_offset * 2.3
            fine_scalar = noise.noise(p_fine) * (cfg.micro_dent_amp_m * s)

            delta = (
                bow
                + Vector((
                    noise.noise(p_med + Vector((1.3, 0.0, 0.0))),
                    noise.noise(p_med + Vector((0.0, 2.7, 0.0))),
                    noise.noise(p_med + Vector((0.0, 0.0, 4.1))),
                )) * (cfg.edge_wave_amp_m * s * 0.72)
                + wnrm * (fine_scalar * 0.65 + wave_scalar * 0.35)
            )
            for d in dings:
                delta += _eval_ding(wco, d)
            delta *= w
            v.co = mw_inv @ (wco + delta)
            disps.append(delta.length * 1000.0)

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        disps.sort()
        n = len(disps)
        return {
            "object": obj.name,
            "verts_total": n + locked,
            "verts_locked": locked,
            "max_disp_mm": round(disps[-1], 3) if n else 0.0,
        }

    def apply_conduit_imperfection(
        obj: bpy.types.Object,
        protected_zones: Sequence[ProtectedZone],
        cfg: ImperfectionConfig,
        seed_offset: Vector,
    ) -> dict:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        disps = []
        locked = 0
        s = cfg.strength
        for v in bm.verts:
            wco = mw @ v.co
            w = _combined_mask(wco, protected_zones)
            if w <= 1e-5:
                locked += 1
                continue
            p = wco * 1.4 + seed_offset * 3.1
            delta = noise.noise_vector(p) * (cfg.conduit_bend_amp_m * s) * w
            v.co = mw_inv @ (wco + delta)
            disps.append(delta.length * 1000.0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        disps.sort()
        n = len(disps)
        return {
            "object": obj.name,
            "verts_total": n + locked,
            "verts_locked": locked,
            "max_disp_mm": round(disps[-1], 3) if n else 0.0,
        }

    def apply_hardware_wear(
        obj: bpy.types.Object,
        protected_zones: Sequence[ProtectedZone],
        cfg: ImperfectionConfig,
        seed_offset: Vector,
    ) -> dict:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        bm.normal_update()
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        mw3 = mw.to_3x3()
        disps = []
        locked = 0
        amp = cfg.hardware_wear_amp_m * cfg.strength
        for v in bm.verts:
            wco = mw @ v.co
            w = _combined_mask(wco, protected_zones)
            if w <= 1e-5:
                locked += 1
                continue
            wnrm = (mw3 @ v.normal).normalized()
            n1 = noise.noise(wco * 65.0 + seed_offset * 4.1)
            n2 = noise.noise(wco * 180.0 + seed_offset * 5.7)
            nick = -1.5 * max(0.0, n1 - 0.35)
            delta = wnrm * ((0.55 * n1 + 0.30 * n2 + nick) * amp * w)
            v.co = mw_inv @ (wco + delta)
            disps.append(delta.length * 1000.0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        disps.sort()
        n = len(disps)
        return {
            "object": obj.name,
            "verts_total": n + locked,
            "verts_locked": locked,
            "max_disp_mm": round(disps[-1], 3) if n else 0.0,
        }

    def apply_stone_weathering(
        obj: bpy.types.Object,
        protected_zones: Sequence[ProtectedZone],
        cfg: ImperfectionConfig,
        seed_offset: Vector,
    ) -> dict:
        """St. Petersburg Baltic granite freeze-thaw chipping & dressed-stone edge micro-undulation."""
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        bm.normal_update()
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        mw3 = mw.to_3x3()
        disps = []
        locked = 0
        amp = cfg.stone_chip_amp_m * cfg.strength
        for v in bm.verts:
            wco = mw @ v.co
            w = _combined_mask(wco, protected_zones)
            if w <= 1e-5:
                locked += 1
                continue
            wnrm = (mw3 @ v.normal).normalized()
            # Stronger freeze-thaw chipping on convex stone arrises
            edge_exp = 0.35
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    ang = e.calc_face_angle_signed(0.0)
                    if ang > 0.25:
                        edge_exp = max(edge_exp, min(1.0, ang / 1.2))
            n1 = noise.noise(wco * 4.5 + seed_offset * 1.9)
            n2 = noise.noise(wco * 19.0 + seed_offset * 3.3)
            chip = -1.3 * max(0.0, n2 - 0.30) * edge_exp
            delta = wnrm * ((0.45 * n1 + 0.30 * n2 + chip) * amp * w)
            v.co = mw_inv @ (wco + delta)
            disps.append(delta.length * 1000.0)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        disps.sort()
        n = len(disps)
        return {
            "object": obj.name,
            "verts_total": n + locked,
            "verts_locked": locked,
            "max_disp_mm": round(disps[-1], 3) if n else 0.0,
        }

    def apply_asset_imperfections(
        sheet_objs: Sequence[bpy.types.Object] = (),
        conduit_objs: Sequence[bpy.types.Object] = (),
        hardware_objs: Sequence[bpy.types.Object] = (),
        stone_objs: Sequence[bpy.types.Object] = (),
        protected_zones: Sequence[ProtectedZone] = (),
        cfg: Optional[ImperfectionConfig] = None,
    ) -> dict:
        if cfg is None:
            cfg = ImperfectionConfig()
        if cfg.strength <= 0.0:
            return {"enabled": False}
        rng = random.Random(cfg.seed)
        seed_offset = Vector((rng.uniform(-50, 50), rng.uniform(-50, 50), rng.uniform(-50, 50)))
        dings = list(cfg.explicit_dings) + _sample_auto_dings(sheet_objs, protected_zones, cfg.n_auto_dings, rng, cfg.strength)
        reports = []
        for o in sheet_objs:
            reports.append(apply_sheet_metal_imperfection(o, protected_zones, dings, cfg, seed_offset))
        for o in conduit_objs:
            reports.append(apply_conduit_imperfection(o, protected_zones, cfg, seed_offset))
        for o in hardware_objs:
            reports.append(apply_hardware_wear(o, protected_zones, cfg, seed_offset))
        for o in stone_objs:
            reports.append(apply_stone_weathering(o, protected_zones, cfg, seed_offset))
        return {"enabled": True, "seed": cfg.seed, "dings": len(dings), "objects": reports}

    # =========================================================================
    # PART 3: 3D BMESH EDGE WEAR / CAVITY BAKER & CONTINUOUS WORLD-METER UVs
    # (Direct port of build_scene02a_carrier_blender.py `v_wear` + `v_cav`)
    # =========================================================================

    def bake_bmesh_wear_and_cavity(
        obj: bpy.types.Object,
        uv_scale: float = 0.5,
        attr_name: str = "OS_Wear_Cavity",
        preserve_existing_uv: bool = False,
    ) -> dict:
        """
        Compute true 3D bmesh geometric convex edge curvature (`v_wear`) and concave
        cavity occlusion (`v_cav`) directly from dihedral face angles, baking them into
        vertex color attribute `OS_Wear_Cavity` (R=wear, G=cavity, B=z_grad, A=1.0),
        and assign seamless continuous world-meter box UVs (never modulo-wrapped!).
        """
        me = obj.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bm.normal_update()

        z_vals = [v.co.z for v in bm.verts]
        z_min = min(z_vals) if z_vals else 0.0
        z_span = max((max(z_vals) - z_min) if z_vals else 1.0, 1e-4)

        v_wear = {}
        v_cav = {}
        for v in bm.verts:
            max_conv = 0.0
            max_conc = 0.0
            for e in v.link_edges:
                if len(e.link_faces) == 2:
                    ang = e.calc_face_angle_signed(0.0)
                    if ang > 0.14:
                        max_conv = max(max_conv, ang)
                    elif ang < -0.14:
                        max_conc = max(max_conc, -ang)
            v_wear[v.index] = float(max(0.0, min(1.0, (max_conv - 0.18) / 1.05)))
            v_cav[v.index] = float(max(0.0, min(1.0, (max_conc - 0.18) / 1.15)))

        # Continuous world-meter box UV (zero modulo wrap smears!)
        uv_layer = bm.loops.layers.uv.verify()
        if not preserve_existing_uv:
            for f in bm.faces:
                fn = f.normal
                ax, ay, az = abs(fn.x), abs(fn.y), abs(fn.z)
                for loop in f.loops:
                    p = loop.vert.co
                    if az >= ax and az >= ay:
                        u, v_coord = p.x * uv_scale, p.y * uv_scale
                    elif ax >= ay:
                        u, v_coord = p.y * uv_scale, p.z * uv_scale
                    else:
                        u, v_coord = p.x * uv_scale, p.z * uv_scale
                    loop[uv_layer].uv = (u, v_coord)

        color_layer = bm.loops.layers.color.get(attr_name) or bm.loops.layers.color.new(attr_name)
        for f in bm.faces:
            for loop in f.loops:
                vi = loop.vert.index
                zg = max(0.0, min(1.0, (loop.vert.co.z - z_min) / z_span))
                loop[color_layer] = (v_wear.get(vi, 0.0), v_cav.get(vi, 0.0), zg, 1.0)

        bm.to_mesh(me)
        bm.free()
        me.update()
        mean_w = sum(v_wear.values()) / max(len(v_wear), 1)
        return {"object": obj.name, "verts": len(me.vertices), "mean_wear": round(mean_w, 3)}

    # =========================================================================
    # PART 4: OPEN-SCENES DIELECTRIC-SAFE PBR + RNM SHADER BUILDER
    # (Implements wiki/materials.md: zero Dark Conductor Fallacy + 3D edge wear)
    # =========================================================================

    def _load_img_cached(path: str, colorspace: str = "sRGB"):
        p = str(Path(path).resolve())
        for img in bpy.data.images:
            try:
                if Path(bpy.path.abspath(img.filepath)).resolve() == Path(p):
                    img.colorspace_settings.name = colorspace
                    return img
            except Exception:
                continue
        img = bpy.data.images.load(p, check_existing=True)
        try:
            img.colorspace_settings.name = colorspace
        except Exception:
            pass
        return img

    def build_open_scenes_material(
        name: str,
        *,
        base_color: Tuple[float, float, float] = (0.14, 0.16, 0.18),
        edge_wear_color: Tuple[float, float, float] = (0.58, 0.60, 0.63),
        cavity_color: Tuple[float, float, float] = (0.04, 0.045, 0.042),
        metallic: float = 0.06,          # Dielectric painted/powder-coated default (NO Dark Conductor Fallacy!)
        edge_metallic: float = 0.88,     # Bare metal revealed ONLY on convex 3D bmesh edges!
        roughness: float = 0.48,
        edge_roughness: float = 0.24,
        cavity_roughness: float = 0.84,
        wear_strength: float = 0.36,
        cavity_strength: float = 0.42,
        coat_weight: float = 0.08,
        pbr_pack: Optional[dict] = None,
        uv_scale: float = 1.0,
        normal_strength: float = 0.85,
        bump_strength: float = 0.12,
        noise_scale: float = 18.0,
        transmission: float = 0.0,
        ior: float = 1.48,
        emission_color: Optional[Tuple[float, float, float]] = None,
        emission_strength: float = 0.0,
    ) -> bpy.types.Material:
        """
        Create or rebuild a physically calibrated Open-Scenes Cycles material:
          - Reads `OS_Wear_Cavity` baked bmesh attribute (R=convex edge wear, G=concave cavity dirt, B=height)
          - Wires optional NB3 Macro-Anchored RNM PBR maps (`albedo`, `normal_rnm`, `roughness`, `height`)
          - Guarantees dielectric-safe metallic behavior and micro-roughness breakup.
        """
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        nodes = nt.nodes
        links = nt.links

        out = nodes.new("ShaderNodeOutputMaterial")
        out.location = (900, 0)
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (560, 0)
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        # Texture coordinates
        tex_coord = nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-920, 0)
        mapping = nodes.new("ShaderNodeMapping")
        mapping.location = (-720, 0)
        mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
        links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

        # Baked 3D bmesh edge wear & cavity attribute
        attr = nodes.new("ShaderNodeAttribute")
        attr.location = (-720, -340)
        attr.attribute_name = "OS_Wear_Cavity"
        sep = nodes.new("ShaderNodeSeparateColor")
        sep.location = (-500, -340)
        links.new(attr.outputs["Color"], sep.inputs["Color"])

        # Micro noise breakup so edge wear & roughness never look uniform
        n_micro = nodes.new("ShaderNodeTexNoise")
        n_micro.location = (-500, -560)
        n_micro.inputs["Scale"].default_value = noise_scale
        n_micro.inputs["Detail"].default_value = 8.0
        n_micro.inputs["Roughness"].default_value = 0.62
        links.new(tex_coord.outputs["Object"], n_micro.inputs["Vector"])

        # Modulated edge wear factor: wear * wear_strength * noise(0.65..1.35)
        wear_mul = nodes.new("ShaderNodeMath")
        wear_mul.operation = "MULTIPLY"
        wear_mul.location = (-260, -300)
        links.new(sep.outputs["Red"], wear_mul.inputs[0])
        wear_mul.inputs[1].default_value = wear_strength

        n_map = nodes.new("ShaderNodeMapRange")
        n_map.location = (-260, -520)
        n_map.inputs["From Min"].default_value = 0.25
        n_map.inputs["From Max"].default_value = 0.78
        n_map.inputs["To Min"].default_value = 0.55
        n_map.inputs["To Max"].default_value = 1.35
        links.new(n_micro.outputs["Fac"], n_map.inputs["Value"])

        wear_fac = nodes.new("ShaderNodeMath")
        wear_fac.operation = "MULTIPLY"
        wear_fac.use_clamp = True
        wear_fac.location = (-60, -340)
        links.new(wear_mul.outputs["Value"], wear_fac.inputs[0])
        links.new(n_map.outputs["Result"], wear_fac.inputs[1])

        # Cavity dirt factor
        cav_fac = nodes.new("ShaderNodeMath")
        cav_fac.operation = "MULTIPLY"
        cav_fac.use_clamp = True
        cav_fac.location = (-60, -500)
        links.new(sep.outputs["Green"], cav_fac.inputs[0])
        cav_fac.inputs[1].default_value = cavity_strength

        # Base color source (NB3 delit albedo when provided, else calibrated solid + micro variation)
        if pbr_pack and pbr_pack.get("albedo") and Path(pbr_pack["albedo"]).exists():
            t_alb = nodes.new("ShaderNodeTexImage")
            t_alb.location = (-440, 260)
            t_alb.image = _load_img_cached(pbr_pack["albedo"], "sRGB")
            links.new(mapping.outputs["Vector"], t_alb.inputs["Vector"])
            # Subtle tint multiply toward target architectural palette (keeps NB3 texture crisp!)
            c_tint = nodes.new("ShaderNodeMix")
            c_tint.data_type = "RGBA"
            c_tint.blend_type = "MULTIPLY"
            c_tint.location = (-120, 240)
            c_tint.inputs["Factor"].default_value = 0.22
            c_tint.inputs["B"].default_value = (*base_color, 1.0)
            links.new(t_alb.outputs["Color"], c_tint.inputs["A"])
            base_col_sock = c_tint.outputs["Result"]
        else:
            c_var = nodes.new("ShaderNodeMix")
            c_var.data_type = "RGBA"
            c_var.location = (-120, 240)
            c_var.inputs["A"].default_value = (base_color[0] * 0.90, base_color[1] * 0.90, base_color[2] * 0.90, 1.0)
            c_var.inputs["B"].default_value = (min(1.0, base_color[0] * 1.10), min(1.0, base_color[1] * 1.10), min(1.0, base_color[2] * 1.10), 1.0)
            links.new(n_micro.outputs["Fac"], c_var.inputs["Factor"])
            base_col_sock = c_var.outputs["Result"]

        # Blend cavity grime then convex edge wear
        mix_cav = nodes.new("ShaderNodeMix")
        mix_cav.data_type = "RGBA"
        mix_cav.location = (120, 220)
        mix_cav.inputs["B"].default_value = (*cavity_color, 1.0)
        links.new(cav_fac.outputs["Value"], mix_cav.inputs["Factor"])
        links.new(base_col_sock, mix_cav.inputs["A"])

        mix_wear = nodes.new("ShaderNodeMix")
        mix_wear.data_type = "RGBA"
        mix_wear.location = (320, 220)
        mix_wear.inputs["B"].default_value = (*edge_wear_color, 1.0)
        links.new(wear_fac.outputs["Value"], mix_wear.inputs["Factor"])
        links.new(mix_cav.outputs["Result"], mix_wear.inputs["A"])
        links.new(mix_wear.outputs["Result"], bsdf.inputs["Base Color"])

        # Metallic: base metallic (dielectric for painted metal!) -> bare metal ONLY on worn edges
        m_mix = nodes.new("ShaderNodeMapRange")
        m_mix.location = (320, 20)
        m_mix.inputs["From Min"].default_value = 0.0
        m_mix.inputs["From Max"].default_value = 1.0
        m_mix.inputs["To Min"].default_value = metallic
        m_mix.inputs["To Max"].default_value = edge_metallic
        links.new(wear_fac.outputs["Value"], m_mix.inputs["Value"])
        links.new(m_mix.outputs["Result"], bsdf.inputs["Metallic"])

        # Roughness: NB3 PBR roughness or micro-modulated base roughness, polished on worn bevels, matte in cavities
        if pbr_pack and pbr_pack.get("roughness") and Path(pbr_pack["roughness"]).exists():
            t_rgh = nodes.new("ShaderNodeTexImage")
            t_rgh.location = (-440, -20)
            t_rgh.image = _load_img_cached(pbr_pack["roughness"], "Non-Color")
            links.new(mapping.outputs["Vector"], t_rgh.inputs["Vector"])
            r_base_sock = t_rgh.outputs["Color"]
        else:
            r_map = nodes.new("ShaderNodeMapRange")
            r_map.location = (-120, -20)
            r_map.inputs["From Min"].default_value = 0.25
            r_map.inputs["From Max"].default_value = 0.78
            r_map.inputs["To Min"].default_value = max(0.04, roughness - 0.10)
            r_map.inputs["To Max"].default_value = min(0.96, roughness + 0.12)
            links.new(n_micro.outputs["Fac"], r_map.inputs["Value"])
            r_base_sock = r_map.outputs["Result"]

        r_cav = nodes.new("ShaderNodeMix")
        r_cav.data_type = "FLOAT"
        r_cav.location = (120, -100)
        r_cav.inputs["B"].default_value = cavity_roughness
        links.new(cav_fac.outputs["Value"], r_cav.inputs["Factor"])
        links.new(r_base_sock, r_cav.inputs["A"])

        r_wear = nodes.new("ShaderNodeMix")
        r_wear.data_type = "FLOAT"
        r_wear.location = (320, -140)
        r_wear.inputs["B"].default_value = edge_roughness
        links.new(wear_fac.outputs["Value"], r_wear.inputs["Factor"])
        links.new(r_cav.outputs["Result"], r_wear.inputs["A"])
        links.new(r_wear.outputs["Result"], bsdf.inputs["Roughness"])

        # Normal: NB3 Macro-Anchored RNM normal map when provided, else subtle procedural micro-bump
        if pbr_pack and pbr_pack.get("normal") and Path(pbr_pack["normal"]).exists():
            t_nrm = nodes.new("ShaderNodeTexImage")
            t_nrm.location = (-440, -760)
            t_nrm.image = _load_img_cached(pbr_pack["normal"], "Non-Color")
            links.new(mapping.outputs["Vector"], t_nrm.inputs["Vector"])
            nrm_node = nodes.new("ShaderNodeNormalMap")
            nrm_node.location = (260, -480)
            nrm_node.inputs["Strength"].default_value = normal_strength
            links.new(t_nrm.outputs["Color"], nrm_node.inputs["Color"])
            links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])
        elif bump_strength > 0.0:
            bump = nodes.new("ShaderNodeBump")
            bump.location = (260, -480)
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.008
            links.new(n_micro.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat_weight
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = ior
        if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = transmission
        if emission_color is not None and emission_strength > 0.0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength

        return mat
