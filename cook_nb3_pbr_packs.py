"""
Nano Banana 3 -> Open-Scenes Macro-Anchored RNM 2K/1K PBR Pack Cooker.

Takes the Nano Banana 3 delit orthographic sheets + 1:1 NB3 camera-space normal maps
+ 1:1 NB3 16-stop metric depth maps in `nb3_environment_refs/` and deterministically
cooks production-ready Blender OpenGL PBR packs in `textures_nb3_pbr/`:
  - Ground / Coastal surfaces (from 2x2 quad sheet + 1:1 NB3 normals + 1:1 NB3 metric depth):
      1. promenade_granite   (TL quadrant)
      2. baltic_sand         (TR quadrant)
      3. rapakivi_granite    (BL quadrant)
      4. spb_asphalt         (BR quadrant)
  - Primorsky Prospekt architectural facades (from 4-bay elevation sheet + 1:1 NB3 normals):
      5. primorsky_white_loggia  (bay 1)
      6. primorsky_red_brick     (bay 2)
      7. primorsky_beige_panel   (bay 3)
      8. primorsky_granite_base  (bay 4)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from lakhta_open_scenes_lib import derive_pbr_pack_from_nb3

REF_DIR = ROOT / "nb3_environment_refs"
OUT_ROOT = ROOT / "textures_pbr" / "nb3_rnm"


def cook_all_packs() -> dict:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    manifest = {}

    ground_alb = REF_DIR / "nb3_09_baltic_ground_pbr_albedo.jpg"
    ground_nrm = REF_DIR / "nb3_10_baltic_ground_normals.jpg"
    ground_dep = REF_DIR / "nb3_11_baltic_ground_depth.jpg"

    if ground_alb.exists():
        # Slight 1% inner margin avoids any seam bleed between quadrants
        quad_specs = [
            ("promenade_granite", (0.01, 0.01, 0.49, 0.49), (0.48, 0.78), 1.15, 1.10),
            ("baltic_sand",       (0.51, 0.01, 0.99, 0.49), (0.76, 0.95), 1.25, 1.30),
            ("rapakivi_granite",  (0.01, 0.51, 0.49, 0.99), (0.56, 0.88), 1.30, 1.45),
            ("spb_asphalt",       (0.51, 0.51, 0.99, 0.99), (0.62, 0.90), 1.15, 1.20),
        ]
        for name, box, r_rng, d_gain, n_str in quad_specs:
            pack = derive_pbr_pack_from_nb3(
                ground_alb,
                OUT_ROOT / name,
                nb3_normals_path=ground_nrm if ground_nrm.exists() else None,
                nb3_depth_path=ground_dep if ground_dep.exists() else None,
                crop_box=box,
                target_size=1024,
                seamless=True,
                rough_range=r_rng,
                detail_gain=d_gain,
                normal_strength=n_str,
            )
            manifest[name] = pack
            print(f"[COOK] {name:24s} | nb3_nrm={pack['used_nb3_normals']} | depth_npy={bool(pack['depth_npy'])}")

    fac_alb = REF_DIR / "nb3_01_primorsky_facades_sheet.jpg"
    fac_nrm = REF_DIR / "nb3_02_primorsky_facades_normals.jpg"
    if fac_alb.exists():
        # Exact tight crops of the 4 orthographic elevation bays from nb3_01_primorsky_facades_sheet.jpg
        facade_specs = [
            ("primorsky_white_loggia", (0.042, 0.165, 0.246, 0.835), (0.42, 0.80), 1.20, 1.25),
            ("primorsky_red_brick",    (0.278, 0.165, 0.484, 0.835), (0.55, 0.88), 1.30, 1.35),
            ("primorsky_beige_panel",  (0.516, 0.165, 0.720, 0.835), (0.48, 0.84), 1.20, 1.25),
            ("primorsky_granite_base", (0.752, 0.390, 0.956, 0.835), (0.28, 0.65), 1.20, 1.25),
        ]
        for name, box, r_rng, d_gain, n_str in facade_specs:
            pack = derive_pbr_pack_from_nb3(
                fac_alb,
                OUT_ROOT / name,
                nb3_normals_path=fac_nrm if fac_nrm.exists() else None,
                nb3_depth_path=None,
                crop_box=box,
                target_size=1024,
                seamless=False,  # Architectural bays tile cleanly across full height/width without mid-window fade!
                rough_range=r_rng,
                detail_gain=d_gain,
                normal_strength=n_str,
            )
            manifest[name] = pack
            print(f"[COOK] {name:24s} | nb3_nrm={pack['used_nb3_normals']} | depth_npy=False")

    manifest_path = OUT_ROOT / "nb3_pbr_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[COOK] Saved manifest -> {manifest_path} ({len(manifest)} PBR packs)")
    return manifest


if __name__ == "__main__":
    cook_all_packs()
