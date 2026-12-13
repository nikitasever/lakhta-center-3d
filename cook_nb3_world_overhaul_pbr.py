"""
Open-Scenes x Nano Banana 3 World Overhaul PBR Cooker (`v5.0.0` — 100% Native 4K NB3 Edition).

Processes ALL 7 user-generated 4K Nano Banana 3 sheets in `nb3_environment_refs/`
(`nb3_12` through `nb3_18`) via Macro-Anchored RNM normal fusion (`derive_pbr_pack_from_nb3`)
into seamless 1024x1024 / 2048x2048 OpenGL (+Y) PBR packs in `textures_pbr/nb3_rnm/`:

  1. `baltic_sky`            <- `nb3_12_baltic_summer_sky_dome.jpeg`
                                (360x180 seamless equirectangular upper-hemisphere sky dome +
                                 reflected marine horizon lower hemisphere for Blender World!)
  2. `baltic_water`          <- `nb3_13_baltic_water_ripples_albedo.jpeg` + `nb3_14_baltic_water_ripples_normals.jpeg`
  3. `baltic_meadow_grass`   <- `nb3_15` + `nb3_16` TL quadrant (Baltic meadow w/ clover + 1:1 blade normals)
  4. `baltic_birch_bark`     <- `nb3_15` + `nb3_16` TR quadrant (White birch bark + 1:1 peeling normals)
  5. `baltic_pine_bark`      <- `nb3_15` + `nb3_16` BL quadrant (Scots pine bark + 1:1 fissure normals)
  6. `baltic_leaf_canopy`    <- `nb3_15` + `nb3_16` BR quadrant (Maple/birch summer leaves + 1:1 vein normals)
  7. `spb_terracotta_paver`  <- `nb3_17` + `nb3_18` TL quadrant (St. Petersburg terracotta sidewalk pavers)
  8. `spb_park_gravel_otsev` <- `nb3_17` + `nb3_18` TR quadrant (Park 300 crushed granite gravel "отсев")
  9. `spb_dark_granite_curb` <- `nb3_17` + `nb3_18` BL quadrant (Bush-hammered dark Baltic granite masonry)
 10. `spb_wet_shore_sand`    <- `nb3_17` + `nb3_18` BR quadrant (Wet Baltic shoreline sand w/ pebbles & shells)

Preserves all 8 earlier NB3 RNM packs (`promenade_granite`, `baltic_sand`, `rapakivi_granite`,
`spb_asphalt`, `primorsky_white_loggia`, `primorsky_red_brick`, `primorsky_beige_panel`,
`primorsky_granite_base`) — total **18 100%-Native Nano Banana 3 RNM PBR Packs**!
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from lakhta_open_scenes_lib import derive_pbr_pack_from_nb3

REF_DIR = ROOT / "nb3_environment_refs"
OUT_ROOT = ROOT / "textures_pbr" / "nb3_rnm"
MANIFEST_PATH = OUT_ROOT / "nb3_pbr_manifest.json"


def _find_ref(stem: str) -> Optional[Path]:
    for ext in (".png", ".jpeg", ".jpg"):
        p = REF_DIR / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def cook_nb3_equirectangular_sky(sky_path: Path, out_dir: Path, width: int = 3072) -> dict:
    """
    Build a seamless 2:1 equirectangular sky dome (`width x width//2`) from the 4K NB3
    `nb3_12_baltic_summer_sky_dome` upper-hemisphere panorama:
      - Seamless horizontal 360-deg wrap crossfade at left/right meridian (zero vertical seam!)
      - Upper half (0..H/2): full NB3 summer azure zenith -> wispy cirrus -> sunlit cumulus -> luminous horizon
      - Lower half (H/2..H): smooth vertically mirrored & softened marine mist reflection so water/glass never see black!
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    height = width // 2
    half_h = height // 2

    im = Image.open(sky_path).convert("RGB").resize((width, half_h), Image.LANCZOS)
    top = np.asarray(im, dtype=np.float32) / 255.0

    # Seamless horizontal 360-degree crossfade across wrap boundary (width * 0.08)
    bw = max(32, int(width * 0.08))
    rolled = np.roll(top, width // 2, axis=1)
    t = np.linspace(0.0, 1.0, bw, dtype=np.float32)
    s = t * t * (3.0 - 2.0 * t)
    wx = np.ones(width, dtype=np.float32)
    wx[:bw] = s
    wx[-bw:] = s[::-1]
    top_seamless = top * wx[None, :, None] + rolled * (1.0 - wx[None, :, None])

    # Lower hemisphere: horizon color softly grading into deep Baltic marine blue at nadir
    horizon_row = np.mean(top_seamless[-8:, :, :], axis=0, keepdims=True)  # (1, W, 3)
    y_grad = np.linspace(0.0, 1.0, half_h, dtype=np.float32)[:, None, None]
    nadir_col = np.array([[[0.22, 0.34, 0.48]]], dtype=np.float32)
    # Soft mirrored cloud glow right near horizon fading smoothly to marine blue
    mirrored = top_seamless[::-1, :, :]
    bot = (horizon_row * (1.0 - 0.55 * y_grad) + nadir_col * (0.55 * y_grad)) * 0.72 + mirrored * 0.28 * (1.0 - y_grad)

    full = np.concatenate([top_seamless, np.clip(bot, 0.0, 1.0)], axis=0)
    out_path = out_dir / "nb3_baltic_sky_equirect.png"
    Image.fromarray(np.clip(full * 255.0, 0, 255).astype(np.uint8), "RGB").save(out_path, optimize=True)
    return {
        "equirect": str(out_path),
        "source": str(sky_path),
        "width": width,
        "height": height,
    }


def main():
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    mf = json.loads(MANIFEST_PATH.read_text(encoding="utf-8")) if MANIFEST_PATH.exists() else {}

    # 1. Native 4K NB3 Baltic Summer Sky Dome
    p_sky = _find_ref("nb3_12_baltic_summer_sky_dome")
    if p_sky:
        mf["baltic_sky"] = cook_nb3_equirectangular_sky(p_sky, OUT_ROOT / "baltic_sky", width=3072)
        print(f"[COOK_NB3_V5] baltic_sky (native 4K NB3 equirect 3072x1536) OK -> {mf['baltic_sky']['equirect']}")

    # 2. Native 4K NB3 Baltic Water Ripples (Albedo + 1:1 NB3 Camera-Space Normals -> RNM!)
    p_wa = _find_ref("nb3_13_baltic_water_ripples_albedo")
    p_wn = _find_ref("nb3_14_baltic_water_ripples_normals")
    if p_wa and p_wn:
        mf["baltic_water"] = derive_pbr_pack_from_nb3(
            p_wa, OUT_ROOT / "baltic_water",
            nb3_normals_path=p_wn,
            crop_box=None, target_size=1024, seamless=True,
            rough_range=(0.016, 0.062), detail_gain=1.22, normal_strength=1.10,
        )
        print("[COOK_NB3_V5] baltic_water (native 4K NB3 albedo + 1:1 normals RNM) OK")

    # 3. Native 4K NB3 Vegetation 2x2 Quad (Grass, Birch Bark, Pine Bark, Maple/Birch Leaves + 1:1 NB3 Normals!)
    p_fa = _find_ref("nb3_15_baltic_foliage_bark_pbr")
    p_fn = _find_ref("nb3_16_baltic_foliage_bark_normals")
    if p_fa and p_fn:
        veg_quads = [
            ("baltic_meadow_grass", (0.01, 0.01, 0.49, 0.49), (0.68, 0.92), 1.28, 1.35),
            ("baltic_birch_bark",   (0.51, 0.01, 0.99, 0.49), (0.62, 0.90), 1.32, 1.40),
            ("baltic_pine_bark",    (0.01, 0.51, 0.49, 0.99), (0.68, 0.94), 1.38, 1.45),
            ("baltic_leaf_canopy",  (0.51, 0.51, 0.99, 0.99), (0.42, 0.72), 1.20, 1.25),
        ]
        for name, box, r_rng, dg, ns in veg_quads:
            mf[name] = derive_pbr_pack_from_nb3(
                p_fa, OUT_ROOT / name,
                nb3_normals_path=p_fn,
                crop_box=box, target_size=1024, seamless=True,
                rough_range=r_rng, detail_gain=dg, normal_strength=ns,
            )
            print(f"[COOK_NB3_V5] {name:24s} (native 4K NB3 1:1 normals RNM) OK")

    # 4. Native 4K NB3 Urban & Coastal Ground 2x2 Quad (Terracotta Paver, Gravel Otsev, Dark Granite Curb, Wet Shore Sand!)
    p_ua = _find_ref("nb3_17_spb_urban_surfaces_pbr")
    p_un = _find_ref("nb3_18_spb_urban_surfaces_normals")
    if p_ua and p_un:
        urb_quads = [
            ("spb_terracotta_paver",  (0.01, 0.01, 0.49, 0.49), (0.58, 0.86), 1.25, 1.30),
            ("spb_park_gravel_otsev", (0.51, 0.01, 0.99, 0.49), (0.74, 0.95), 1.35, 1.40),
            ("spb_dark_granite_curb", (0.01, 0.51, 0.49, 0.99), (0.52, 0.86), 1.38, 1.45),
            ("spb_wet_shore_sand",    (0.51, 0.51, 0.99, 0.99), (0.24, 0.68), 1.30, 1.35),
        ]
        for name, box, r_rng, dg, ns in urb_quads:
            mf[name] = derive_pbr_pack_from_nb3(
                p_ua, OUT_ROOT / name,
                nb3_normals_path=p_un,
                crop_box=box, target_size=1024, seamless=True,
                rough_range=r_rng, detail_gain=dg, normal_strength=ns,
            )
            print(f"[COOK_NB3_V5] {name:24s} (native 4K NB3 1:1 normals RNM) OK")

    MANIFEST_PATH.write_text(json.dumps(mf, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[COOK_NB3_V5] Manifest saved -> {MANIFEST_PATH} ({len(mf)} total 100%-Native NB3 RNM packs!)")


if __name__ == "__main__":
    main()
