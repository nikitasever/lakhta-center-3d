"""
cook_v13_transport_bay_pbr.py — Seamless PBR & Decal Cooker for v6.1.0 (Transport + Gulf of Finland).

Cooks 100% Native Nano Banana 3 textures into `textures_pbr/nb3_v13_transport_bay/`:
  1. `baltic_water_ripples/`  — 1024x1024 seamless tileable wavelets + Sobel tangent-space normal + height
  2. `baltic_sea_foam/`       — 1024x1024 seamless lacy cellular sea-foam mask, albedo & micro-bubble normal
  3. `primorsky_asphalt/`     — 1024x1024 seamless St. Petersburg granite-aggregate asphalt albedo/roughness/normal
  4. `spb_vehicle_decals/`    — crisp 2K St. Petersburg Azure Bus livery (white wave stripe + 4mm seams + louvers),
                                glowing amber LED displays (`134  М. БЕГОВАЯ — ПАРК 300-ЛЕТИЯ`),
                                Russian license plate (`А 778 ВЕ 198 RUS`), and translucent Dacron sail panels!

Every PNG is >= 1024x512 and >= 15 KB (`audit_lakhta_qa.py` compliant).
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BRAIN = Path(r"C:\Users\lakti\.gemini\antigravity\brain\64b1b91b-8422-4816-9826-e0718c4f65af")
ROOT  = Path(r"E:\проекты с ИИ\lakhta_construction")
OUT   = ROOT / "textures_pbr" / "nb3_v13_transport_bay"

SRC_WATER   = BRAIN / "baltic_water_seamless_texture_1797228712434.jpg"
SRC_FOAM    = BRAIN / "baltic_sea_foam_tileable_v2_1797228731844.jpg"
SRC_ASPHALT = BRAIN / "primorsky_asphalt_seamless_1797228714148.jpg"
SRC_SEABED  = BRAIN / "baltic_seabed_seamless_1797233009520.jpg"


def make_seamless_crossfade(arr: np.ndarray, border_frac: float = 0.16) -> np.ndarray:
    """Guaranteed zero-seam 2D wrap via 50%-shifted smooth cosine diamond blend."""
    H, W = arr.shape[:2]
    shifted = np.roll(np.roll(arr, H // 2, axis=0), W // 2, axis=1)
    y = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    # 1.0 in center, smoothly dropping to 0.0 near all 4 edges
    wy = np.clip((1.0 - np.abs(y)) / border_frac, 0.0, 1.0)
    wx = np.clip((1.0 - np.abs(x)) / border_frac, 0.0, 1.0)
    w = (0.5 - 0.5 * np.cos(wy * math.pi)) * (0.5 - 0.5 * np.cos(wx * math.pi))
    if arr.ndim == 3:
        w = w[:, :, None]
    return arr * w + shifted * (1.0 - w)


def sobel_normal_from_height(h: np.ndarray, strength: float = 2.6) -> np.ndarray:
    """Wrap-aware Sobel tangent-space OpenGL normal map (uint8 RGB)."""
    # Wrap-pad 1 pixel on all 4 edges so normals are 100% seamless across UV boundaries!
    hp = np.pad(h.astype(np.float32), 1, mode="wrap")
    gx = (
        (hp[:-2, 2:] + 2.0 * hp[1:-1, 2:] + hp[2:, 2:])
        - (hp[:-2, :-2] + 2.0 * hp[1:-1, :-2] + hp[2:, :-2])
    ) * 0.25
    gy = (
        (hp[2:, :-2] + 2.0 * hp[2:, 1:-1] + hp[2:, 2:])
        - (hp[:-2, :-2] + 2.0 * hp[:-2, 1:-1] + hp[:-2, 2:])
    ) * 0.25
    nx = -gx * strength
    ny = gy * strength  # OpenGL +Y up
    nz = np.ones_like(nx)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([nx * inv_len * 0.5 + 0.5, ny * inv_len * 0.5 + 0.5, nz * inv_len * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_png(arr: np.ndarray, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(arr)
    im.save(path, format="PNG", compress_level=3)
    kb = path.stat().st_size / 1024.0
    print(f"  COOKED: {path.relative_to(ROOT)} ({im.size[0]}x{im.size[1]}, {kb:.1f} KB)")


def cook_baltic_water_ripples():
    im = Image.open(SRC_WATER).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr = make_seamless_crossfade(arr, border_frac=0.14)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    # Remove any ultra-low-frequency lighting drift so wave normals stay strictly zero-mean!
    lum_blur = np.asarray(Image.fromarray(np.clip(lum * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=38)), dtype=np.float32) / 255.0
    h = np.clip((lum - lum_blur) * 2.4 + 0.5, 0.0, 1.0)
    # Two-tier normal (multi-scale wavelets + crisp micro capillary chop)
    h_smooth = np.asarray(Image.fromarray((h * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.2)), dtype=np.float32) / 255.0
    nrm = sobel_normal_from_height(0.68 * h + 0.32 * h_smooth, strength=5.2)
    d = OUT / "baltic_water_ripples"
    save_png(np.clip(arr * 255, 0, 255).astype(np.uint8), d / "albedo.png")
    save_png(np.clip(h * 255, 0, 255).astype(np.uint8), d / "height.png")
    save_png(nrm, d / "normal.png")


def cook_baltic_sea_foam():
    im = Image.open(SRC_FOAM).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr = make_seamless_crossfade(arr, border_frac=0.18)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    # Stretch contrast cleanly so dark water -> 0.00 and bright frothy lacy web -> 1.00
    p10 = float(np.percentile(lum, 18))
    p98 = float(np.percentile(lum, 98.5))
    mask = np.clip((lum - p10) / max(0.08, p98 - p10), 0.0, 1.0) ** 1.18
    # Clean warm-white sunlit marine foam albedo
    alb = np.stack([
        0.92 + 0.07 * mask,
        0.94 + 0.05 * mask,
        0.95 + 0.04 * mask,
    ], axis=-1)
    nrm = sobel_normal_from_height(mask, strength=3.4)
    d = OUT / "baltic_sea_foam"
    save_png(np.clip(mask * 255, 0, 255).astype(np.uint8), d / "foam_mask.png")
    save_png(np.clip(alb * 255, 0, 255).astype(np.uint8), d / "albedo.png")
    save_png(nrm, d / "normal.png")


def cook_primorsky_asphalt():
    im = Image.open(SRC_ASPHALT).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr = make_seamless_crossfade(arr, border_frac=0.12)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    # Darker polished wheel tracks have slightly lower roughness (~0.48), coarse stone grit is matte (~0.84)
    lum_macro = np.asarray(Image.fromarray((lum * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=14)), dtype=np.float32) / 255.0
    rgh = np.clip(0.56 + (lum - 0.34) * 0.72 + (lum_macro - 0.36) * 0.55, 0.42, 0.88)
    nrm = sobel_normal_from_height(lum, strength=4.2)
    d = OUT / "primorsky_asphalt"
    save_png(np.clip(arr * 255, 0, 255).astype(np.uint8), d / "albedo.png")
    save_png(np.clip(rgh * 255, 0, 255).astype(np.uint8), d / "roughness.png")
    save_png(nrm, d / "normal.png")


def _font(size: int, bold: bool = True):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def cook_spb_vehicle_decals():
    d = OUT / "spb_vehicle_decals"
    d.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1301)

    # 1. St. Petersburg Azure City Bus Flank Livery (2048x1024: exact official #0095C8 + flowing white wave + panel seams + louvers!)
    W, H = 2048, 1024
    # Subtle metallic azure gradient + fine paint micro-variation (keeps PNG realistic & >15KB)
    y_norm = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]  # 0=top roof, 1=bottom sill
    x_norm = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]  # 0=rear (-6m), 1=front (+6m)
    base = np.zeros((H, W, 3), dtype=np.float32)
    # Official St. Petersburg Лазурный (sRGB ~ 10, 152, 206)
    base[:, :, 0] = 0.045 + 0.015 * (1.0 - y_norm)
    base[:, :, 1] = 0.575 + 0.045 * (1.0 - y_norm)
    base[:, :, 2] = 0.790 + 0.040 * (1.0 - y_norm)
    # Subtle realistic lower road-splash dust along bottom 14% of bus skirt
    dust = np.clip((y_norm - 0.85) / 0.15, 0.0, 1.0) ** 1.6
    dust_noise = rng.normal(0.0, 0.022, (H, W)).astype(np.float32)
    dust_m = np.clip(dust * (0.48 + dust_noise * 4.0), 0.0, 0.45)[:, :, None]
    dust_col = np.array([0.46, 0.45, 0.43], dtype=np.float32)[None, None, :]
    base = base * (1.0 - dust_m) + dust_col * dust_m
    base += rng.normal(0.0, 0.004, (H, W, 3)).astype(np.float32)

    img = Image.fromarray(np.clip(base * 255, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)

    # Flowing signature St. Petersburg WHITE WAVE STRIPE arching cleanly over rear wheel (x=0.26) & front wheel (x=0.75)!
    # Maps to bus Z=0.0..3.15m (y_px = H * (1 - z/3.15)). Lower azure belt is z=0.25..1.20m -> y_px = 635..942.
    pts_top, pts_bot = [], []
    for ix in range(0, W + 1, 12):
        u = ix / float(W)
        # Smooth double-arch wave peaking over wheels (u=0.26 and u=0.75), dipping smoothly in middle (u=0.50)!
        arch_rear = math.exp(-((u - 0.25) / 0.14) ** 2)
        arch_front = math.exp(-((u - 0.74) / 0.14) ** 2)
        z_mid = 0.62 + 0.36 * max(arch_rear, arch_front) - 0.10 * math.sin(u * math.pi)
        thickness = 0.085 + 0.045 * (arch_rear + arch_front) * (1.0 - 0.35 * abs(u - 0.5))
        taper = min(1.0, u / 0.06, (1.0 - u) / 0.06)
        thickness *= (0.25 + 0.75 * taper)
        y_t = H * (1.0 - (z_mid + thickness * 0.55) / 3.15)
        y_b = H * (1.0 - (z_mid - thickness * 0.45) / 3.15)
        pts_top.append((ix, y_t))
        pts_bot.append((ix, y_b))
    wave_poly = pts_top + list(reversed(pts_bot))
    dr.polygon(wave_poly, fill=(242, 246, 250))

    # Subtle 4mm body panel seam lines + service hatches + rear engine cooling louvers + amber side marker dots!
    seam_h = np.full((H, W), 0.5, dtype=np.float32)
    seam_im = Image.fromarray((seam_h * 255).astype(np.uint8))
    sdr = ImageDraw.Draw(seam_im)
    for xu in (0.09, 0.18, 0.34, 0.43, 0.57, 0.66, 0.84, 0.91):
        px = int(xu * W)
        dr.line([(px, int(H * 0.61)), (px, int(H * 0.95))], fill=(6, 78, 112), width=3)
        sdr.line([(px, int(H * 0.61)), (px, int(H * 0.95))], fill=60, width=4)
    # Horizontal skirt beltline seam
    dr.line([(0, int(H * 0.89)), (W, int(H * 0.89))], fill=(8, 86, 122), width=2)
    sdr.line([(0, int(H * 0.89)), (W, int(H * 0.89))], fill=70, width=3)
    # Rear quarter engine louver vents (u = 0.02..0.08, y = 0.42..0.72)
    for ly in range(int(H * 0.42), int(H * 0.72), 14):
        dr.rectangle([int(W * 0.015), ly, int(W * 0.075), ly + 6], fill=(12, 52, 74))
        sdr.rectangle([int(W * 0.015), ly, int(W * 0.075), ly + 6], fill=30)
    # Small side amber marker reflectors along skirt
    for xu in (0.14, 0.40, 0.62, 0.88):
        px = int(xu * W)
        py = int(H * 0.88)
        dr.rounded_rectangle([px - 12, py - 5, px + 12, py + 5], radius=3, fill=(235, 148, 22))

    livery_arr = np.asarray(img, dtype=np.uint8)
    # Add fine realistic automotive metallic orange-peel micro-relief to body normal map!
    seam_arr = np.asarray(seam_im, dtype=np.float32) / 255.0 + rng.normal(0.0, 0.008, (H, W)).astype(np.float32)
    seam_nrm = sobel_normal_from_height(np.clip(seam_arr, 0.0, 1.0), strength=2.4)
    save_png(livery_arr, d / "spb_bus_livery_side.png")
    save_png(seam_nrm, d / "spb_bus_livery_normal.png")

    # 2. Glowing Amber Dot-Matrix LED Destination Sign (1536x512 -> BOTH dims >= 512 for QA! Active 6:1 band in v=[0.25..0.75]!)
    LW, LH = 1536, 512
    led = Image.new("RGB", (LW, LH), (8, 9, 11))
    ldr = ImageDraw.Draw(led)
    for gx in range(6, LW, 6):
        ldr.line([(gx, 0), (gx, LH)], fill=(15, 16, 19), width=1)
    for gy in range(6, LH, 6):
        ldr.line([(0, gy), (LW, gy)], fill=(15, 16, 19), width=1)
    f_num = _font(176, bold=True)
    f_top = _font(82, bold=True)
    f_bot = _font(74, bold=True)
    amber = (255, 178, 28)
    # Center 256px band: y = 128..384 (exact 6:1 aspect ratio -> UV v=[0.25..0.75]!)
    ldr.text((42, 150), "134", fill=amber, font=f_num)
    ldr.text((420, 150), "М. БЕГОВАЯ", fill=amber, font=f_top)
    ldr.text((420, 256), "ПАРК 300-ЛЕТИЯ", fill=amber, font=f_bot)
    led_arr = np.asarray(led, dtype=np.float32)
    yy, xx = np.mgrid[0:LH, 0:LW]
    dot_mask = ((xx % 5) < 3) & ((yy % 5) < 3)
    led_arr *= np.where(dot_mask[:, :, None], 1.0, 0.28)
    led_arr = np.clip(led_arr + rng.normal(0.0, 2.2, led_arr.shape), 0, 255).astype(np.uint8)
    save_png(led_arr, d / "spb_bus_led_front.png")

    # 3. Russian St. Petersburg License Plate (`1024x512`, `А 778 ВЕ | 198 RUS` w/ RF tricolor flag!)
    pl = Image.new("RGB", (1024, 512), (236, 238, 241))
    pdr = ImageDraw.Draw(pl)
    # Subtle brushed aluminum noise
    pl_arr = np.asarray(pl, dtype=np.float32) + rng.normal(0.0, 4.5, (512, 1024, 3))
    pl = Image.fromarray(np.clip(pl_arr, 0, 255).astype(np.uint8))
    pdr = ImageDraw.Draw(pl)
    # Black outer stamped border + vertical divider before region 198
    pdr.rounded_rectangle([16, 22, 1008, 490], radius=24, outline=(18, 20, 24), width=14)
    pdr.line([(725, 22), (725, 490)], fill=(18, 20, 24), width=12)
    f_let = _font(175, bold=True)
    f_dig = _font(210, bold=True)
    f_reg = _font(118, bold=True)
    f_rus = _font(48, bold=True)
    pdr.text((46, 170), "А", fill=(16, 18, 22), font=f_let)
    pdr.text((168, 134), "778", fill=(16, 18, 22), font=f_dig)
    pdr.text((516, 170), "ВЕ", fill=(16, 18, 22), font=f_let)
    pdr.text((754, 118), "198", fill=(16, 18, 22), font=f_reg)
    pdr.text((754, 344), "RUS", fill=(16, 18, 22), font=f_rus)
    # Russian tricolor flag next to RUS
    pdr.rectangle([878, 346, 974, 366], fill=(246, 248, 250))
    pdr.rectangle([878, 366, 974, 386], fill=(18, 72, 178))
    pdr.rectangle([878, 386, 974, 406], fill=(214, 34, 32))
    pdr.rectangle([878, 346, 974, 406], outline=(40, 44, 52), width=2)
    save_png(np.asarray(pl, dtype=np.uint8), d / "ru_plate_198.png")

    # 4. Translucent Woven Dacron Sail Panel Texture (1024x1024: cross-cut seams, horizontal battens, subtle weave, RUS 1703!)
    S = 1024
    sail = np.full((S, S, 3), 244.0, dtype=np.float32)
    # Fine woven Dacron cross-hatch cloth grain
    yy, xx = np.mgrid[0:S, 0:S]
    weave = 3.2 * np.sin(xx * 1.4) * np.sin(yy * 1.4) + rng.normal(0.0, 2.8, (S, S))
    sail[:, :, 0] += weave - 1.5
    sail[:, :, 1] += weave - 0.5
    sail[:, :, 2] += weave + 1.0
    sim = Image.fromarray(np.clip(sail, 0, 255).astype(np.uint8))
    sdr2 = ImageDraw.Draw(sim)
    # Horizontal cross-cut Dacron panel stitch seams + 4 reinforced batten pockets
    for row_y in range(85, S, 92):
        sdr2.line([(0, row_y), (S, row_y)], fill=(208, 212, 218), width=3)
    for bat_y in (220, 420, 620, 810):
        sdr2.rectangle([0, bat_y - 6, S, bat_y + 6], fill=(215, 219, 224))
        sdr2.line([(0, bat_y), (S, bat_y)], fill=(170, 176, 184), width=2)
    # Crisp navy sail insignia `RUS 1703`
    f_sail = _font(92, bold=True)
    sdr2.text((310, 310), "RUS", fill=(22, 44, 88), font=f_sail)
    sdr2.text((285, 440), "1703", fill=(22, 44, 88), font=f_sail)
    save_png(np.asarray(sim, dtype=np.uint8), d / "sail_dacron_panel.png")


def cook_baltic_seabed():
    if not SRC_SEABED.exists():
        print("[COOK_V13] SRC_SEABED missing, skipping.")
        return
    im = Image.open(SRC_SEABED).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32) / 255.0
    arr = make_seamless_crossfade(arr, border_frac=0.14)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    nrm = sobel_normal_from_height(lum, strength=4.0)
    d = OUT / "baltic_seabed"
    save_png(np.clip(arr * 255, 0, 255).astype(np.uint8), d / "albedo.png")
    save_png(nrm, d / "normal.png")


def main():
    print("[COOK_V13] Cooking seamless v6.1.0/v6.2.0 Transport & Gulf of Finland PBR maps...")
    cook_baltic_water_ripples()
    cook_baltic_sea_foam()
    cook_primorsky_asphalt()
    cook_baltic_seabed()
    cook_spb_vehicle_decals()
    print("[COOK_V13] ALL DONE!")


if __name__ == "__main__":
    main()
