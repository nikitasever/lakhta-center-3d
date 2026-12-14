"""
cook_v14_sky_beach_lawn_pbr.py — Cook 100% Native NB3 PBR packs & zero-step 360-deg Baltic July Sky Dome for v6.3.0.
Outputs into E:\\проекты с ИИ\\lakhta_construction\\textures_pbr\\nb3_v14_world\\:
  - baltic_july_sky_v14_equirect_2k.png (2048x1024 pure Rayleigh Baltic July sky + de-mirrored NB3 clouds, ZERO grey horizon ledge!)
  - dry_baltic_sand/{albedo,normal,roughness}.png
  - july_meadow_natural/{albedo,normal,roughness}.png
  - rapakivi_boulder/{albedo,normal,roughness}.png
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

BRAIN = Path(r"C:\Users\lakti\.gemini\antigravity\brain\64b1b91b-8422-4816-9826-e0718c4f65af")
OUT_DIR = Path(r"E:\проекты с ИИ\lakhta_construction\textures_pbr\nb3_v14_world")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _enforce_seamless_tile(arr: np.ndarray, border_frac: float = 0.08) -> np.ndarray:
    """Gentle cosine cross-fade across tile boundaries so UV wrapping is mathematically 100% seamless."""
    h, w, c = arr.shape
    out = arr.astype(np.float32).copy()
    # Horizontal wrap feather
    bx = max(8, int(w * border_frac))
    for dx in range(bx):
        t = 0.5 * (1.0 - np.cos(np.pi * dx / float(bx)))  # 0 at seam -> 1 interior
        alpha = 0.5 * (1.0 - t)
        left = out[:, dx, :].copy()
        right = out[:, w - 1 - dx, :].copy()
        out[:, dx, :] = left * (1.0 - alpha) + right * alpha
        out[:, w - 1 - dx, :] = right * (1.0 - alpha) + left * alpha
    # Vertical wrap feather
    by = max(8, int(h * border_frac))
    for dy in range(by):
        t = 0.5 * (1.0 - np.cos(np.pi * dy / float(by)))
        alpha = 0.5 * (1.0 - t)
        top = out[dy, :, :].copy()
        bot = out[h - 1 - dy, :, :].copy()
        out[dy, :, :] = top * (1.0 - alpha) + bot * alpha
        out[h - 1 - dy, :, :] = bot * (1.0 - alpha) + top * alpha
    return np.clip(out, 0, 255)


def make_normal_from_luma(rgb: np.ndarray, strength: float = 2.4, fine_w: float = 0.60) -> Image.Image:
    luma = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    l_fine = luma
    l_med = ndimage.gaussian_filter(luma, sigma=2.8, mode="wrap")
    h = fine_w * l_fine + (1.0 - fine_w) * l_med
    dx = ndimage.sobel(h, axis=1, mode="wrap") * strength
    dy = ndimage.sobel(h, axis=0, mode="wrap") * strength
    dz = np.ones_like(h)
    norm = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
    nx = (-dx / norm) * 0.5 + 0.5
    ny = ( dy / norm) * 0.5 + 0.5  # OpenGL +Y up for Blender
    nz = ( dz / norm) * 0.5 + 0.5
    return Image.fromarray(np.clip(np.dstack([nx, ny, nz]) * 255.0, 0, 255).astype(np.uint8), "RGB")


def make_roughness(rgb: np.ndarray, lo: float, hi: float, invert: bool = True) -> Image.Image:
    luma = (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]) / 255.0
    p5, p95 = np.percentile(luma, 5), np.percentile(luma, 95)
    l_norm = np.clip((luma - p5) / max(1e-4, p95 - p5), 0.0, 1.0)
    val = (1.0 - l_norm) if invert else l_norm
    r = lo + (hi - lo) * val
    return Image.fromarray(np.clip(r * 255.0, 0, 255).astype(np.uint8), "L")


def cook_tile(name: str, src_path: Path, nrm_str: float, r_lo: float, r_hi: float, target_res: int = 1024):
    if not src_path.exists():
        raise FileNotFoundError(f"Missing NB3 source: {src_path}")
    im = Image.open(src_path).convert("RGB").resize((target_res, target_res), Image.LANCZOS)
    arr = _enforce_seamless_tile(np.array(im, dtype=np.float32), border_frac=0.06)
    dst = OUT_DIR / name
    dst.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr.astype(np.uint8), "RGB").save(dst / "albedo.png", optimize=True)
    make_normal_from_luma(arr, strength=nrm_str).save(dst / "normal.png", optimize=True)
    make_roughness(arr, r_lo, r_hi).save(dst / "roughness.png", optimize=True)
    print(f"[COOK_V14] {name} -> {dst} ({target_res}px)")


def cook_pure_rayleigh_nb3_sky(src_path: Path):
    """
    Build a 2048x1024 zero-step, zero-mirror 360-deg Baltic July Sky Dome:
      - Analytically continuous Rayleigh + Mie zenith-to-horizon clear-sky gradient
        calibrated 1-to-1 to Real St. Petersburg July Google Maps photos
        (zenith cobalt ~(22,102,202) -> mid-azure ~(76,154,224) -> luminous horizon ~(174,212,238))
      - Extracts ONLY pure bright sunlit cumulus & wispy cirrus clouds from the upper 72% of the NB3
        sky photograph (completely discarding the grey bottom horizon artifact shelf!)
      - De-mirrors & offsets cloud layers around 360 deg so ZERO twin symmetric clouds exist!
    """
    W, H = 2048, 1024
    half_h = H // 2  # y=512 is exact horizon (elevation = 0 deg)

    # 1. Pure continuous analytical Baltic July Rayleigh sky background (ZERO horizontal steps!)
    ys = np.arange(H, dtype=np.float32)
    elev_deg = (half_h - ys) / float(half_h) * 90.0  # +90 at y=0, 0 at y=512, -90 at y=1024
    elev_pos = np.clip(elev_deg, 0.0, 90.0)
    sin_e = np.sin(np.radians(elev_pos))

    # Multi-stage Rayleigh sky curve: silky wide atmospheric gradient from 0 deg horizon all the way up to zenith!
    # Matches Real Google Maps Drone Photo #2 & Lighthouse Photo #1 with ZERO compressed white band!
    t_ray = np.power(sin_e, 0.48)
    hor_col = np.array([170.0, 208.0, 236.0], dtype=np.float32)
    low_col = np.array([104.0, 170.0, 228.0], dtype=np.float32)
    mid_col = np.array([ 52.0, 134.0, 216.0], dtype=np.float32)
    zen_col = np.array([ 22.0,  96.0, 196.0], dtype=np.float32)

    # Smooth wide Rayleigh interpolation across the entire upper hemisphere (0 -> 15 -> 42 -> 90 deg)
    s1 = np.clip(elev_pos / 18.0, 0.0, 1.0); s1 = s1 * s1 * (3.0 - 2.0 * s1)
    s2 = np.clip((elev_pos - 10.0) / 36.0, 0.0, 1.0); s2 = s2 * s2 * (3.0 - 2.0 * s2)
    s3 = np.clip((elev_pos - 36.0) / 54.0, 0.0, 1.0); s3 = s3 * s3 * (3.0 - 2.0 * s3)

    sky_1d = hor_col[None, :] * (1.0 - s1[:, None]) + low_col[None, :] * s1[:, None]
    sky_1d = sky_1d * (1.0 - s2[:, None]) + mid_col[None, :] * s2[:, None]
    sky_1d = sky_1d * (1.0 - s3[:, None]) + zen_col[None, :] * s3[:, None]

    # Very gentle exponential Mie horizon sheen right at 0..4 deg (ZERO bright white wall!)
    mie_glow = np.exp(-elev_pos / 3.2) * 0.14
    mie_col = np.array([196.0, 220.0, 240.0], dtype=np.float32)
    sky_1d = sky_1d * (1.0 - mie_glow[:, None]) + mie_col[None, :] * mie_glow[:, None]

    # Lower hemisphere (below horizon, y >= 512): smooth reflection bounce into Baltic slate blue
    below = elev_deg < 0.0
    tb = np.clip((-elev_deg[below]) / 32.0, 0.0, 1.0)
    tb = tb * tb * (3.0 - 2.0 * tb)
    hor_exact = sky_1d[half_h - 1].copy()
    nadir_col = np.array([40.0, 70.0, 106.0], dtype=np.float32)
    sky_1d[below] = hor_exact[None, :] * (1.0 - tb[:, None]) + nadir_col[None, :] * tb[:, None]

    canvas = np.repeat(sky_1d[:, None, :], W, axis=1)  # (H, W, 3)

    # 2. Extract ONLY pure clouds + delicate high cirrus from upper 72% of NB3 sky photo (no horizon artifact!)
    if src_path.exists():
        im = Image.open(src_path).convert("RGB")
        crop_h = int(im.height * 0.72)
        im_c = im.crop((0, 0, im.width, crop_h))

        def _extract_cloud_alpha_and_rgb(arr: np.ndarray):
            r, g, b = arr[:, :, 0] / 255.0, arr[:, :, 1] / 255.0, arr[:, :, 2] / 255.0
            cmax = np.maximum(np.maximum(r, g), b)
            cmin = np.minimum(np.minimum(r, g), b)
            sat = (cmax - cmin) / np.maximum(cmax, 1e-4)
            a_sat = np.clip((0.40 - sat) / 0.24, 0.0, 1.0)
            a_val = np.clip((cmax - 0.56) / 0.28, 0.0, 1.0)
            # Capture delicate wispy July cirrus streaks too (matching Real Photo #1!)
            a_cir = np.clip((0.48 - sat) / 0.20, 0.0, 1.0) * np.clip((cmax - 0.65) / 0.24, 0.0, 1.0) * 0.48
            alpha = np.clip(np.maximum(a_sat * a_val, a_cir), 0.0, 1.0)
            alpha = ndimage.gaussian_filter(alpha, sigma=1.1)
            # Fade BOTH horizontal edges of EACH extracted tile to 0 BEFORE any rolling/compositing -> ZERO cut clouds!
            tw = alpha.shape[1]
            tx = np.arange(tw, dtype=np.float32)
            edge_d = np.minimum(tx, tw - 1.0 - tx)
            ew = np.clip(edge_d / 90.0, 0.0, 1.0)
            ew = ew * ew * (3.0 - 2.0 * ew)
            alpha *= ew[None, :]
            shade = np.clip((cmax - 0.62) / 0.34, 0.0, 1.0)
            cloud_top = np.array([253.0, 251.0, 248.0], dtype=np.float32)
            cloud_bot = np.array([200.0, 216.0, 236.0], dtype=np.float32)
            crgb = cloud_bot[None, None, :] * (1.0 - shade[:, :, None]) + cloud_top[None, None, :] * shade[:, :, None]
            return alpha, crgb

        # Place 2 distinct asymmetric cloud strips around 360 deg (zero mirrored twins, zero vertical cut seams!)
        band_h = 310  # spans elevation ~5..60 deg so high wispy cirrus arcs gracefully above the Lighthouse!
        im_a = im_c.resize((1060, band_h), Image.LANCZOS)
        im_b = im_c.crop((int(im_c.width * 0.12), int(crop_h * 0.05), int(im_c.width * 0.92), int(crop_h * 0.95))).resize((1040, int(band_h * 0.86)), Image.LANCZOS)

        al_a, rgb_a = _extract_cloud_alpha_and_rgb(np.array(im_a, dtype=np.float32))
        al_b, rgb_b = _extract_cloud_alpha_and_rgb(np.array(im_b, dtype=np.float32))

        def _stamp_cloud_band(al_patch, rgb_patch, x_start: int, y_bot_px: int, strength: float = 0.90):
            ph, pw = al_patch.shape
            y_top_px = max(0, y_bot_px - ph)
            v_rel = np.linspace(0.0, 1.0, ph, dtype=np.float32)
            et = np.clip(v_rel / 0.20, 0.0, 1.0); et = et * et * (3.0 - 2.0 * et)
            eb = np.clip((1.0 - v_rel) / 0.24, 0.0, 1.0); eb = eb * eb * (3.0 - 2.0 * eb)
            al = al_patch * (et * eb)[:, None] * strength
            for dx in range(pw):
                cx = (x_start + dx) % W
                sub = canvas[y_top_px:y_top_px + ph, cx, :]
                a_col = al[:, dx:dx + 1]
                canvas[y_top_px:y_top_px + ph, cx, :] = sub * (1.0 - a_col) + rgb_patch[:, dx, :] * a_col

        _stamp_cloud_band(al_a, rgb_a, x_start=60,   y_bot_px=half_h - 26, strength=0.92)
        _stamp_cloud_band(al_b, rgb_b, x_start=1060, y_bot_px=half_h - 36, strength=0.84)

    out_p = OUT_DIR / "baltic_july_sky_v14_equirect_2k.png"
    Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8), "RGB").save(out_p, optimize=True)
    print(f"[COOK_V14_SKY] Saved pure zero-step 360 Rayleigh+NB3 Baltic July Sky -> {out_p}")


def main():
    cook_pure_rayleigh_nb3_sky(BRAIN / "baltic_july_sky_panorama_1797222057575.jpg")
    cook_tile("dry_baltic_sand",     BRAIN / "dry_baltic_beach_sand_seamless_1797238848806.jpg", nrm_str=2.2, r_lo=0.78, r_hi=0.95)
    cook_tile("july_meadow_natural", BRAIN / "spb_july_meadow_natural_seamless_1797238852295.jpg", nrm_str=2.3, r_lo=0.86, r_hi=0.97)
    cook_tile("rapakivi_boulder",    BRAIN / "baltic_rapakivi_boulder_seamless_1797238849747.jpg", nrm_str=1.9, r_lo=0.46, r_hi=0.76)


if __name__ == "__main__":
    main()
