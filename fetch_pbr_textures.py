"""
fetch_pbr_textures.py — Reproducible CC0 Real Photo PBR Texture Downloader (Poly Haven API)
Downloads compact 2K JPG (Color + Normal GL + Roughness) sets into `textures_pbr/<set_name>/`
so the entire Stage-1 real-texture library takes only ~40-55 MB on disk (0 licensing restrictions, CC0).
"""
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "textures_pbr")

# 14 curated CC0 Poly Haven real-world PBR texture sets (Stage 1: Ground, Roads, Granite, Sand, Grass, Roofs & Facades)
STAGE1_SETS = {
    "asphalt_road": "asphalt_02",
    "granite_light": "granite_tile_02",
    "granite_dark": "granite_tile_04",
    "granite_rapakivi": "red_sandstone_tiles",
    "beach_sand": "coast_sand_01",
    "park_grass": "leafy_grass",
    "urban_ground": "gravel_concrete_03",
    "concrete_raw": "brushed_concrete_03",
    "roof_gravel": "gravel_floor_02",
    "roof_metal_green": "corrugated_iron_02",
    "roof_metal_terra": "corrugated_iron_03",
    "timber_deck": "brown_planks_05",
    "brick_facade": "brick_wall_005",
    "plaster_facade": "painted_plaster_wall",
}

# 17 curated CC0 Poly Haven real-world PBR texture sets (Stage 2: Metals, Marble, Terrazzo, Woods, Precast, Boulders, Pavers, Bark, Fabric & Turf)
STAGE2_SETS = {
    "brushed_metal": "metal_plate",
    "ribbed_metal": "box_profile_metal_sheet",
    "marble_white": "marble_01",
    "slate_dark": "slate_floor_02",
    "terrazzo_tile": "terrazzo_tiles",
    "oak_veneer": "oak_veneer_01",
    "walnut_veneer": "american_walnut_veneer",
    "precast_concrete": "precast_concrete_wall",
    "granite_boulder": "coast_land_rocks_01",
    "railway_ballast": "gravel_floor_03",
    "paver_brick": "red_brick_pavers",
    "paver_stone": "interlocking_concrete_pavers",
    "birch_bark": "bark_platanus",
    "pine_bark": "pine_bark",
    "velvet_fabric": "velour_velvet",
    "stadium_turf": "grass_ground",
    "forest_ground": "forest_ground_04",
    "foliage_leaves": "forest_leaves_03",
}

ALL_SETS = {**STAGE1_SETS, **STAGE2_SETS}

UA = {"User-Agent": "LakhtaCenter3D-PBR-Fetcher/2.1"}


def _pick_url(files_json, map_keys, res_pref=("2k", "1k")):
    for mk in map_keys:
        node = files_json.get(mk)
        if not isinstance(node, dict):
            continue
        for res in res_pref:
            rnode = node.get(res)
            if not isinstance(rnode, dict):
                continue
            for fmt in ("jpg", "png"):
                fnode = rnode.get(fmt)
                if isinstance(fnode, dict) and fnode.get("url"):
                    return fnode["url"], fmt
    return None, None


def _download_file(url, dst_path):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = resp.read()
    with open(dst_path, "wb") as f:
        f.write(data)
    return len(data)


def fetch_one_set(local_name, ph_id):
    set_dir = os.path.join(OUT_DIR, local_name)
    os.makedirs(set_dir, exist_ok=True)
    req = urllib.request.Request(f"https://api.polyhaven.com/files/{ph_id}", headers=UA)
    files_json = json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))

    targets = (
        ("color", ("Diffuse", "col", "Albedo", "BaseColor")),
        ("normal", ("nor_gl", "Normal", "nor_dx")),
        ("roughness", ("Rough", "rough_ao", "arm")),
    )
    total_bytes = 0
    results = {}
    for ch_name, keys in targets:
        # Skip if already downloaded
        existing = [os.path.join(set_dir, f"{ch_name}.{e}") for e in ("jpg", "png") if os.path.isfile(os.path.join(set_dir, f"{ch_name}.{e}")) and os.path.getsize(os.path.join(set_dir, f"{ch_name}.{e}")) > 10000]
        if existing:
            sz = os.path.getsize(existing[0])
            total_bytes += sz
            results[ch_name] = (os.path.basename(existing[0]), sz, "cached")
            continue
        url, fmt = _pick_url(files_json, keys)
        if not url:
            results[ch_name] = ("MISSING", 0, "miss")
            continue
        dst = os.path.join(set_dir, f"{ch_name}.{fmt}")
        sz = _download_file(url, dst)
        total_bytes += sz
        results[ch_name] = (f"{ch_name}.{fmt}", sz, "ok")
    return local_name, ph_id, total_bytes, results


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    grand_total = 0
    missing = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_one_set, k, v) for k, v in ALL_SETS.items()]
        for fut in as_completed(futs):
            local_name, ph_id, sz, res = fut.result()
            grand_total += sz
            summary = ", ".join(f"{k}={v[0]}({v[1]//1024}KB)" for k, v in res.items())
            print(f"[PBR] {local_name:18s} ({ph_id:28s}): {summary}")
            for k, v in res.items():
                if v[2] == "miss":
                    missing.append((local_name, ph_id, k))
    print(f"[PBR] TOTAL LIBRARY: {grand_total / (1024 * 1024):.2f} MB across {len(ALL_SETS)} sets | missing={missing}")
    if missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
