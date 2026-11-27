"""
Generates compact, high-detail geospatial & RGBA-masked WebP ortho data for the
standalone single-HTML Lakhta Center 3D procedural generator.
Outputs: standalone_builder/src/data/site_data.js
"""

import base64
import io
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "3dgs_данные")
SAT_DIR = os.path.join(DATA_DIR, "01_спутник_и_рельеф")
OSM_FILE = os.path.join(DATA_DIR, "02_openstreetmap_3d", "lakhta_osm_scene_meters.json")
OUT_FILE = os.path.join(ROOT, "standalone_builder", "src", "data", "site_data.js")

PENINSULA_POLY = [
    (-437.0, -173.0), (-432.0, -140.0), (-361.0, -129.0), (-195.0, -130.0),
    (-25.0, -131.5), (60.5, -131.5), (114.0, -149.0), (176.9, -167.8),
    (207.9, -140.2), (206.3, -125.0), (215.4, 67.0), (235.5, 129.4),
    (246.1, 143.3), (195.0, 195.0), (140.0, 185.0), (52.7, 172.2),
    (-35.0, 192.0), (-230.0, 208.0), (-437.0, 218.0),
]


def encode_webp_data_uri(img: Image.Image, max_size: int, quality: int, rgba: bool = False) -> tuple[str, int]:
    im = img.convert("RGBA" if rgba else "RGB")
    if max(im.size) > max_size:
        im = im.resize((max_size, max_size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="WEBP", quality=quality, method=6)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/webp;base64,{b64}", len(buf.getvalue())


def build_composite_peninsula_ortho() -> tuple[str, int, dict]:
    georef = json.load(open(os.path.join(SAT_DIR, "ortho_georef.json"), encoding="utf-8"))
    z18_meta = next(o for o in georef["orthos"] if o["zoom"] == 18)
    z19_meta = next(o for o in georef["orthos"] if o["zoom"] == 19)

    im18 = Image.open(os.path.join(SAT_DIR, z18_meta["file"])).convert("RGB")
    im19 = Image.open(os.path.join(SAT_DIR, z19_meta["file"])).convert("RGB")

    size = 1536
    im18 = im18.resize((size, size), Image.Resampling.LANCZOS)
    b18 = z18_meta["blender_bounds_m"]
    b19 = z19_meta["blender_bounds_m"]

    u0 = (b19["x_min"] - b18["x_min"]) / (b18["x_max"] - b18["x_min"])
    u1 = (b19["x_max"] - b18["x_min"]) / (b18["x_max"] - b18["x_min"])
    v0 = (b18["y_max"] - b19["y_max"]) / (b18["y_max"] - b18["y_min"])
    v1 = (b18["y_max"] - b19["y_min"]) / (b18["y_max"] - b18["y_min"])

    px0, py0 = int(round(u0 * size)), int(round(v0 * size))
    px1, py1 = int(round(u1 * size)), int(round(v1 * size))
    im19_r = im19.resize((max(1, px1 - px0), max(1, py1 - py0)), Image.Resampling.LANCZOS)
    im18.paste(im19_r, (px0, py0))

    uri, nbytes = encode_webp_data_uri(im18, 1280, 82, rgba=False)
    return uri, nbytes, b18


def build_macro_ortho_rgba_and_dem() -> tuple[str, int, dict, list]:
    """
    Creates an RGBA 1536px WebP for ortho16 where water (Gulf of Finland, Lakhtinsky Razliv,
    and hero peninsula south of Y=185) is smoothly alpha-masked to 0 so the animated GLSL water
    renders with pixel-accurate coastline and zero sawtooth polygon triangles!
    """
    georef = json.load(open(os.path.join(SAT_DIR, "ortho_georef.json"), encoding="utf-8"))
    z16_meta = next(o for o in georef["orthos"] if o["zoom"] == 16)
    b16 = z16_meta["blender_bounds_m"]
    dem = georef["dem"]
    db = dem["blender_bounds_m"]

    sz = 1536
    im16 = Image.open(os.path.join(SAT_DIR, z16_meta["file"])).convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS)
    rgb = np.array(im16, dtype=np.float32)

    im_dem = Image.open(os.path.join(SAT_DIR, dem["heightmap_16bit_file"])).resize((sz, sz), Image.Resampling.BILINEAR)
    dem_arr = np.array(im_dem, dtype=np.float32)
    if dem_arr.ndim == 3:
        dem_arr = dem_arr[:, :, 0]
    dem_elev = dem["elev_min_m"] + (dem_arr / 65535.0) * (dem["elev_max_m"] - dem["elev_min_m"])

    # World coordinate grids for ortho16 pixels
    xs = np.linspace(b16["x_min"], b16["x_max"], sz, dtype=np.float32)[None, :]
    ys = np.linspace(b16["y_max"], b16["y_min"], sz, dtype=np.float32)[:, None]

    # Sample DEM at exact (xs, ys)
    u_dem = np.clip((xs - db["x_min"]) / (db["x_max"] - db["x_min"]), 0.0, 1.0)
    v_dem = np.clip((db["y_max"] - ys) / (db["y_max"] - db["y_min"]), 0.0, 1.0)
    px_d = np.clip((u_dem * (sz - 1)).astype(np.int32), 0, sz - 1)
    py_d = np.clip((v_dem * (sz - 1)).astype(np.int32), 0, sz - 1)
    elev_16 = dem_elev[py_d, px_d]

    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    # Gulf / Razliv water is dark neutral/cool blue-grey; land is brighter or greener
    is_water_rgb = (r < 54) & (g < 60) & (b < 64) & ((g - r) < 14)
    # Keep Park 300-letiya & Primorsky coastal shore intact; mask open south Gulf water (y < -370, x < 1450)
    open_south_gulf = ((ys < -165.0) & (xs < 380.0)) | ((ys < -370.0) & (xs < 1450.0))
    south_west_gulf = (ys < 130.0) & (xs < 260.0)
    is_land = (~is_water_rgb) & (~open_south_gulf) & (~south_west_gulf)
    # Also force open water when elevation <= 0.05m and not Park 300-letiya / Primorsky shore
    in_park300 = (xs >= 380) & (xs <= 1550) & (ys >= -365) & (ys <= 300)
    is_land = is_land & ((elev_16 > 0.08) | in_park300 | (ys > 240))

    alpha_img = Image.fromarray((is_land.astype(np.uint8) * 255), mode="L")
    # Punch hero peninsula polygon out of ortho16 alpha so PENINSULA_POLY granite/ortho sits cleanly on top
    draw = ImageDraw.Draw(alpha_img)
    pen_px = [
        (
            (px - b16["x_min"]) / (b16["x_max"] - b16["x_min"]) * (sz - 1),
            (b16["y_max"] - py) / (b16["y_max"] - b16["y_min"]) * (sz - 1),
        )
        for px, py in PENINSULA_POLY
    ]
    draw.polygon(pen_px, fill=0)
    alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(radius=1.2))

    rgba = np.dstack([rgb.astype(np.uint8), np.array(alpha_img)])
    uri, nbytes = encode_webp_data_uri(Image.fromarray(rgba, mode="RGBA"), sz, 82, rgba=True)

    # 96x96 smooth land elevation grid (kept >= 0.05m everywhere so no triangles dive under water)
    gn = 96
    e_small = Image.fromarray(np.clip(elev_16 * 0.55, 0.05, 22.0).astype(np.float32)).resize((gn, gn), Image.Resampling.BILINEAR)
    dem_dm = np.round(np.array(e_small) * 10.0).astype(int).flatten().tolist()
    return uri, nbytes, b16, dem_dm


def quantize_osm_data() -> dict:
    d = json.load(open(OSM_FILE, encoding="utf-8"))
    b_list = []
    for b in d.get("buildings", []):
        pts = b.get("outer_xy") or []
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        if abs(cx) > 4200 or abs(cy) > 4200:
            continue
        if -560 <= cx <= 270 and -220 <= cy <= 230:
            continue
        if cy < -450 and cx < 1300:
            continue

        best_len = 0.0
        best_ang = 0.0
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            l2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
            if l2 > best_len:
                best_len = l2
                best_ang = math.atan2(y1 - y0, x1 - x0)

        ca, sa = math.cos(-best_ang), math.sin(-best_ang)
        rxs = [(p[0] - cx) * ca - (p[1] - cy) * sa for p in pts]
        rys = [(p[0] - cx) * sa + (p[1] - cy) * ca for p in pts]
        w = max(rxs) - min(rxs)
        dep = max(rys) - min(rys)
        if w * dep < 36.0:
            continue

        h = float(b.get("height_m") or ((b.get("levels") or 2) * 3.2) or 9.0)
        if cx < -100 and cy > 230 and cx > -2400 and cy < 2200 and h > 13.0:
            h = 9.5
        kind = str(b.get("kind") or "").lower()
        if "apartments" in kind or h >= 22.0:
            kc = 1
        elif "commercial" in kind or "office" in kind or "retail" in kind:
            kc = 2
        else:
            kc = 0

        mid_rx = 0.5 * (max(rxs) + min(rxs))
        mid_ry = 0.5 * (max(rys) + min(rys))
        rcx = cx + mid_rx * math.cos(best_ang) - mid_ry * math.sin(best_ang)
        rcy = cy + mid_rx * math.sin(best_ang) + mid_ry * math.cos(best_ang)

        b_list.append([
            round(rcx, 1),
            round(rcy, 1),
            round(w, 1),
            round(dep, 1),
            round(math.degrees(best_ang), 1),
            round(h, 1),
            kc,
        ])

    b_list.sort(key=lambda x: -(x[2] * x[3] * x[5]))
    b_list = b_list[:1400]

    roads = []
    for r in d.get("roads_bridges", []):
        hw = str(r.get("highway") or "")
        if hw not in ("motorway", "motorway_link", "trunk", "trunk_link", "primary", "secondary"):
            continue
        pts = r.get("pts_xy") or []
        if len(pts) < 2:
            continue
        clipped = [[round(p[0], 1), round(p[1], 1)] for p in pts if abs(p[0]) <= 3600 and abs(p[1]) <= 3600]
        if len(clipped) < 2:
            continue
        if len(clipped) > 24:
            step = max(1, len(clipped) // 20)
            clipped = clipped[::step] + ([clipped[-1]] if clipped[-1] != clipped[::step][-1] else [])
        w_m = 26.0 if "motorway" in hw else (18.0 if "trunk" in hw else (13.0 if "primary" in hw else 9.0))
        is_bridge = 1 if r.get("bridge") else 0
        layer = int(r.get("layer") or 0)
        roads.append([round(w_m, 1), is_bridge, layer, clipped])

    return {"buildings": b_list, "roads": roads}


def main():
    os.makedirs(os.path.dirname(OUT_FILE), exist_ok=True)
    uri18, sz18, b18 = build_composite_peninsula_ortho()
    uri16, sz16, b16, dem_vals = build_macro_ortho_rgba_and_dem()
    osm = quantize_osm_data()

    payload = {
        "ortho18": {"uri": uri18, "bounds": b18},
        "ortho16": {"uri": uri16, "bounds": b16},
        "dem": {"grid": 96, "elev_dm": dem_vals, "bounds": b16},
        "osm": osm,
    }

    js_text = "// Auto-generated compact geospatial data (OSM + RGBA coastline ortho16 + DEM)\n"
    js_text += "export const SITE_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n"

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(js_text)

    print(f"Wrote {OUT_FILE}: {len(js_text)/1024:.1f} KB")
    print(f"  ortho18 WebP: {sz18/1024:.1f} KB | ortho16 RGBA WebP: {sz16/1024:.1f} KB")
    print(f"  OSM buildings: {len(osm['buildings'])} | roads: {len(osm['roads'])} | DEM pts: {len(dem_vals)}")


if __name__ == "__main__":
    main()
