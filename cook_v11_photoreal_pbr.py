"""
cook_v11_photoreal_pbr.py — Cook high-detail multi-scale Sobel Normal, Roughness, AO & 360-deg
Equirectangular Sky Dome maps from the crisp v11 Nano Banana 3 photographic textures.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

BRAIN = Path(r"C:\Users\lakti\.gemini\antigravity\brain\64b1b91b-8422-4816-9826-e0718c4f65af")
OUT_DIR = Path(r"E:\проекты с ИИ\lakhta_construction\textures_pbr\nb3_v11_photoreal")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def make_normal_from_luma(rgb: np.ndarray, strength: float = 2.6, fine_w: float = 0.55) -> Image.Image:
    luma = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    # Multi-scale height derivative (fine grain + macro slab joints) with wrap mode for seamless tiling!
    l_fine = luma
    l_med  = ndimage.gaussian_filter(luma, sigma=2.5, mode="wrap")
    h = fine_w * l_fine + (1.0 - fine_w) * l_med
    dx = ndimage.sobel(h, axis=1, mode="wrap") * strength
    dy = ndimage.sobel(h, axis=0, mode="wrap") * strength
    dz = np.ones_like(h)
    norm = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    nx = (-dx / norm) * 0.5 + 0.5
    ny = ( dy / norm) * 0.5 + 0.5  # OpenGL +Y up normal map for Blender!
    nz = ( dz / norm) * 0.5 + 0.5
    out = np.clip(np.dstack([nx, ny, nz]) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


def make_roughness(rgb: np.ndarray, lo: float, hi: float, invert: bool = True) -> Image.Image:
    luma = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    l_norm = (luma - np.percentile(luma, 5)) / max(1e-4, np.percentile(luma, 95) - np.percentile(luma, 5))
    l_norm = np.clip(l_norm, 0.0, 1.0)
    val = (1.0 - l_norm) if invert else l_norm
    r = lo + (hi - lo) * val
    return Image.fromarray(np.clip(r * 255.0, 0, 255).astype(np.uint8), "L")


def cook_tile(name: str, src_path: Path, nrm_str: float, r_lo: float, r_hi: float, target_res: int = 1024):
    if not src_path.exists():
        print(f"[SKIP] Missing {src_path}")
        return
    im = Image.open(src_path).convert("RGB").resize((target_res, target_res), Image.LANCZOS)
    arr = np.array(im, dtype=np.float32)
    dst = OUT_DIR / name
    dst.mkdir(parents=True, exist_ok=True)
    im.save(dst / "albedo.png", optimize=True)
    make_normal_from_luma(arr, strength=nrm_str).save(dst / "normal.png", optimize=True)
    make_roughness(arr, r_lo, r_hi).save(dst / "roughness.png", optimize=True)
    print(f"[COOK_V11] {name} -> {dst} ({target_res}px)")


def cook_sky_equirectangular(src_path: Path):
    """Build a seamless 360x180 equirectangular July Baltic sky dome (2048x1024) from the 16:9 NB3 photo!
    Top half (v=0..0.5): 0..90 deg elevation seamlessly mirrored horizontally (zero seam at 360 deg!),
    extended smoothly into deep zenith cobalt blue; Bottom half (v=0.5..1.0): soft sky-bounced horizon."""
    if not src_path.exists():
        print(f"[SKIP] Missing sky {src_path}")
        return
    im = Image.open(src_path).convert("RGB")
    # Create a 360-deg seamless horizontal strip by mirror-tiling with smooth feathering at seam
    W_eq, H_eq = 2048, 1024
    half_h = H_eq // 2  # 512px = horizon (y=512) to zenith (y=0)

    # Map the 16:9 sky photo cleanly into elevation 0..46 deg (rows ~240..512), and smoothly blend zenith rows 0..240
    # to the exact top-edge cobalt blue so clouds sit at realistic natural elevation (never stretched at zenith pole!).
    band_h = 340
    im_r = im.resize((W_eq // 2, band_h), Image.LANCZOS)
    a1 = np.array(im_r, dtype=np.float32)
    a2 = a1[:, ::-1, :].copy()
    strip = np.concatenate([a1, a2], axis=1)  # 2048 x band_h seamless horizontally!

    # Smooth horizontal feather across both seam columns (x=0 and x=1024)
    for seam_x in (0, W_eq // 2):
        rad = 32
        for dx in range(-rad, rad + 1):
            col = (seam_x + dx) % W_eq
            opp = (seam_x - dx) % W_eq
            w = 0.5 * (1.0 - abs(dx) / float(rad + 1)) * 0.5
            strip[:, col] = strip[:, col] * (1.0 - w) + strip[:, opp] * w

    # Cleanly lift & cool the bottom hazy grey-beige horizon band -> luminous Baltic sky-blue (166, 210, 238)
    # AND boost blue vs green slightly in pure sky pixels so AgX outputs true royal cobalt (36,140,217), NOT teal!
    r, g, b = strip[:, :, 0], strip[:, :, 1], strip[:, :, 2]
    is_sky = (b > r + 14.0)
    # Shift teal-sky cleanly toward royal Baltic cobalt (+10% blue, -5% green on blue-sky pixels only; pure white clouds untouched!)
    strip[:, :, 2] = np.where(is_sky, np.clip(b * 1.12 + 8.0, 0, 255), np.clip(b * 1.03, 0, 255))
    strip[:, :, 1] = np.where(is_sky, np.clip(g * 0.96, 0, 255), np.clip(g * 1.02, 0, 255))
    strip[:, :, 0] = np.where(is_sky, np.clip(r * 0.92, 0, 255), np.clip(r * 1.02, 0, 255))

    # Smooth butter-soft Rayleigh sky-blue horizon haze gradient across lower 46% of band (ZERO visible step line!)
    hor_target = np.array([154.0, 200.0, 234.0], dtype=np.float32)
    h_blend_rows = int(band_h * 0.46)
    for dy in range(h_blend_rows):
        y_idx = band_h - 1 - dy
        w = ((1.0 - dy / float(h_blend_rows)) ** 2.35) * 0.62
        strip[y_idx, :, :] = strip[y_idx, :, :] * (1.0 - w) + hor_target * w

    # Zenith cap (rows 0..(half_h - band_h)): deep electric July cobalt blue matching Real Google Maps sky!
    top_row_rgb = np.median(strip[:14, :, :], axis=(0, 1))
    zenith_rgb = np.array([20.0, 104.0, 208.0], dtype=np.float32)

    canvas = np.zeros((H_eq, W_eq, 3), dtype=np.float32)
    cap_h = half_h - band_h
    for y in range(cap_h):
        t = (y / float(max(1, cap_h))) ** 1.15
        canvas[y, :, :] = zenith_rgb * (1.0 - t) + top_row_rgb * t

    # Blend top 48px of strip smoothly into top_row_rgb so zero horizontal line exists
    for y in range(band_h):
        if y < 48:
            t = y / 48.0
            t = t * t * (3.0 - 2.0 * t)
            row = top_row_rgb * (1.0 - t) + strip[y] * t
        else:
            row = strip[y]
        canvas[cap_h + y, :, :] = row

    # Lower hemisphere (below horizon, y=512..1023): clean luminous sky-blue -> Baltic steel-blue bounce
    hor_row = canvas[half_h - 1, :, :].copy()
    nadir_rgb = np.array([46.0, 74.0, 108.0], dtype=np.float32)
    for y in range(half_h, H_eq):
        t = min(1.0, (y - half_h) / float(half_h * 0.45))
        canvas[y, :, :] = hor_row * (1.0 - t) + nadir_rgb * t

    out_p = OUT_DIR / "baltic_july_sky_equirect_2k.png"
    Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), "RGB").save(out_p, optimize=True)
    print(f"[COOK_V11_SKY] Saved seamless 360 equirectangular July sky -> {out_p}")


def main():
    cook_tile("lawn_july",   BRAIN / "spb_park_grass_lawn_tile_1797222057742.jpg",       nrm_str=2.2, r_lo=0.88, r_hi=0.98)
    cook_tile("plaza_slabs", BRAIN / "st_petersburg_plaza_pavers_seamless_1797222073712.jpg", nrm_str=3.4, r_lo=0.62, r_hi=0.86)
    cook_tile("otsev_path",  BRAIN / "spb_park_otsev_gravel_seamless_1797222057128.jpg", nrm_str=3.0, r_lo=0.84, r_hi=0.96)
    cook_sky_equirectangular(BRAIN / "baltic_july_sky_panorama_1797222057575.jpg")

    # Also cook any newly generated lighthouse dark granite & cobbles if present
    for pat, name, nstr, rlo, rhi in [
        ("*lighthouse*granite*.jpg", "lighthouse_dark_granite", 3.6, 0.58, 0.88),
        ("*rapakivi*.jpg",           "lighthouse_dark_granite", 3.6, 0.58, 0.88),
        ("*cobble*.jpg",             "promenade_cobbles",       3.4, 0.68, 0.90),
        ("*paver*.jpg",              "promenade_cobbles",       3.4, 0.68, 0.90),
    ]:
        hits = [p for p in sorted(BRAIN.glob(pat)) if "plaza_pavers" not in p.name]
        if hits:
            cook_tile(name, hits[-1], nrm_str=nstr, r_lo=rlo, r_hi=rhi)


if __name__ == "__main__":
    main()
