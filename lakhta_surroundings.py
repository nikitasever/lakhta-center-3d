"""
Lakhta Center - Real Geospatial Macro Terrain (32km), Razliv/Bobylka Water,
Yuntolovo Boreal Forests & Integrated Exterior Surroundings (Blender 5.3+)
==========================================================================
Owns the macro geographic canvas and integrates the specialized exterior modules:
- Continuous 32km x 32km coastal & Karelian/Neva Bay horizon terrain (`Lakhta_Regional_Mainland_32km`)
  eliminating the sharp 5km square Esri z=16 cutoff, seamlessly blended along the z=16 perimeter.
- Esri z=16 (5.2km) & z=18 (1.15km) ortho terrain with smooth Razliv/Bobylka/Gulf bathymetry
  carving (`ENV_02` & `ENV_03` compliant).
- True reflective `Лахтинский разлив` lagoon & `протока Бобылка` channel (`Lakhta_Razliv_And_Bobylka_Water`)
  + `Юнтоловский заказник` organic marsh/reed islands (`Lakhta_Yuntolovo_Wetland_Islands`).
- Dense 3D boreal pine, birch, alder & wetland reed clusters (`Lakhta_Yuntolovo_Olgino_Forests`)
  + Stage 3+ East Cape birch/pine promenade groves (`Lakhta_Promenade_East_Cape_Trees`).
- Integrates `lakhta_peninsula_kz2.build_peninsula_and_kz2(...)` (immediate 800m peninsula/KZ-2/harbor/
  highway/rail) and `lakhta_city_landmarks.build_city_and_landmarks(...)` (Olgino cottages, Primorsky
  district, Park 300-letiya, Gazprom Arena, ZSD & Bay horizon) inside `build_surroundings()`.
- `3dgs_данные/04_панорамы_и_hdri/`: Poly Haven CC0 4K HDRIs across Day -> Sunset -> Blue Hour.
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PROJECT_DIR, "3dgs_данные")
GEOREF_PATH = os.path.join(DATA_DIR, "01_спутник_и_рельеф", "ortho_georef.json")
OSM_PATH = os.path.join(DATA_DIR, "02_openstreetmap_3d", "lakhta_osm_scene_meters.json")
WATERFRONT_PATH = os.path.join(DATA_DIR, "02_openstreetmap_3d", "lakhta_osm_waterfront_details_meters.json")
Z16_PATH = os.path.join(DATA_DIR, "01_спутник_и_рельеф", "lakhta_ortho_z16_macro_5km.png")
Z18_PATH = os.path.join(DATA_DIR, "01_спутник_и_рельеф", "lakhta_ortho_z18_peninsula_30cm.png")
PLY_3DGS_PATH = os.path.join(DATA_DIR, "01_спутник_и_рельеф", "Lakhta_Park_Vegetation_3DGS.ply")
HDRI_DIR = os.path.join(DATA_DIR, "04_панорамы_и_hdri")

# Real-world OSM coordinates for Krestovsky / Gazprom Arena & ZSD Petrovsky Fairway bridge
GAZPROM_ARENA_CENTER = (2371.5, -1565.4)
ZSD_PYLON_N = (2088.0, -1068.0)
ZSD_PYLON_S = (1984.0, -1262.0)


def _is_gazprom_arena_exclusion(x, y):
    """Exclude Gazprom Arena hero precinct (Kirov Hill, staircases, pavilions, pitch bay & parking decks)."""
    ax, ay = GAZPROM_ARENA_CENTER
    # Exact OSM center (2371.5, -1565.4), R=235m (>=225m) covering full Kirov Hill, staircases & pavilions
    if (x - ax) ** 2 + (y - ay) ** 2 < 235.0 * 235.0:
        return True
    # South Roll-Out Pitch Bay
    if 2285.0 <= x <= 2420.0 and -1875.0 <= y <= -1685.0:
        return True
    # East Grand Staircase & Nikolsky Pavilions
    if 2490.0 <= x <= 2600.0 and -1705.0 <= y <= -1460.0:
        return True
    # West Spiral Parking Decks
    if 2110.0 <= x <= 2265.0 and -1725.0 <= y <= -1410.0:
        return True
    return False


def _is_victory_park_alley_clear(x, y):
    """Returns True inside Kirov Square granite plaza or Victory Park Central Alley (|v| < 74m)."""
    ax, ay = GAZPROM_ARENA_CENTER
    dx, dy = x - ax, y - ay
    ux, uy = 0.995396, -0.095846  # East axis from (2371.5, -1565.4), yaw_e = -5.5 deg
    vx, vy = 0.095846, 0.995396   # Perpendicular axis
    u = dx * ux + dy * uy
    v = dx * vx + dy * vy
    # Grand Central Alley (Батарейная дорога) corridor: keep |v| < 76m clear (margin over 74m)
    if u >= 135.0 and abs(v) < 76.0:
        return True
    # Kirov Square granite plaza & parterre lawns (u = +140..+455, v = -125..+125)
    if 135.0 <= u <= 458.0 and abs(v) < 126.0:
        return True
    return False

HERO_PENINSULA_POLY = [
    (-437.0, -173.0), (-432.0, -140.0), (-361.0, -129.0), (-195.0, -130.0),
    (-25.0, -131.5), (60.5, -131.5), (114.0, -149.0), (176.9, -167.8),
    (207.9, -140.2), (206.3, -125.0), (215.4, 67.0), (235.5, 129.4),
    (246.1, 143.3), (195.0, 195.0), (140.0, 185.0), (52.7, 172.2),
    (-35.0, 192.0), (-230.0, 208.0), (-437.0, 218.0),
]


def _get_or_create_col(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def _resolve_mat(mats, keys, fallback_name, base_color=(0.35, 0.36, 0.38, 1.0),
                 metallic=0.0, roughness=0.65, emission_color=None, emission_strength=0.0):
    """Safely resolves material from `mats` dict with graceful fallback if a key is absent."""
    if mats:
        for k in keys:
            m = mats.get(k)
            if m is not None:
                return m
    existing = bpy.data.materials.get(fallback_name)
    if existing is not None:
        return existing

    mat = bpy.data.materials.new(fallback_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (380, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _point_in_poly(x, y, poly):
    """Fast 2D ray-casting point-in-polygon test."""
    n = len(poly)
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) if abs(yj - yi) > 1e-12 else 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _poly_bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs), max(xs), min(ys), max(ys))


def _signed_dist_peninsula(x, y):
    """Exact 2D signed distance to HERO_PENINSULA_POLY (< 0 inside, > 0 outside)."""
    poly = HERO_PENINSULA_POLY
    n = len(poly)
    inside = False
    min_d2 = float("inf")
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) if abs(yj - yi) > 1e-12 else 1e-12) + xi):
            inside = not inside
        vx, vy = xj - xi, yj - yi
        wx, wy = x - xi, y - yi
        denom = vx * vx + vy * vy
        t = max(0.0, min(1.0, (wx * vx + wy * vy) / denom)) if denom > 1e-12 else 0.0
        dx = wx - t * vx
        dy = wy - t * vy
        d2 = dx * dx + dy * dy
        if d2 < min_d2:
            min_d2 = d2
        j = i
    d = math.sqrt(min_d2)
    return -d if inside else d


def _peninsula_feather_factor(x, y, sd_in=-5.0, sd_out=39.0):
    """Smooth C1 cosine transition from 0.0 inside hero cape (sd <= sd_in) to 1.0 outside (sd >= sd_out)."""
    sd = _signed_dist_peninsula(x, y)
    if sd <= sd_in:
        return 0.0
    if sd >= sd_out:
        return 1.0
    t = (sd - sd_in) / (sd_out - sd_in)
    return 0.5 - 0.5 * math.cos(math.pi * t)


def _in_hero_peninsula(x, y, margin=0.0):
    """True when (x, y) falls inside the Lakhta Tower + MFB + Amphitheater hero peninsula."""
    return _signed_dist_peninsula(x, y) <= margin


def _northern_gulf_shore_y(x):
    """
    Real geodetic Northern Gulf of Finland coastline curve WNW from Olgino (-2400, 380)
    past (-4717, 725) and Lisiy Nos (-12000, 3800) toward Sestroretsk (-16000, 6180).
    """
    if x >= -2400.0:
        return 380.0
    u = min(1.0, max(0.0, (-x - 2400.0) / 13600.0))
    return 380.0 + 1200.0 * u + 4600.0 * (u ** 1.8)


def _stitch_open_rings(segs, tol=22.0):
    """Chains open OSM multipolygon member ways into continuous loops."""
    pool = [list(s) for s in segs if len(s) >= 2]
    loops = []
    while pool:
        cur = pool.pop(0)
        changed = True
        while changed:
            changed = False
            best_i = -1
            best_mode = 0
            best_d = tol
            for i, s in enumerate(pool):
                d1 = math.hypot(cur[-1][0] - s[0][0], cur[-1][1] - s[0][1])
                d2 = math.hypot(cur[-1][0] - s[-1][0], cur[-1][1] - s[-1][1])
                d3 = math.hypot(cur[0][0] - s[-1][0], cur[0][1] - s[-1][1])
                d4 = math.hypot(cur[0][0] - s[0][0], cur[0][1] - s[0][1])
                for mode, d in ((1, d1), (2, d2), (3, d3), (4, d4)):
                    if d < best_d:
                        best_d = d
                        best_i = i
                        best_mode = mode
            if best_i >= 0:
                s = pool.pop(best_i)
                if best_mode == 1:
                    cur.extend(s[1:])
                elif best_mode == 2:
                    cur.extend(reversed(s[:-1]))
                elif best_mode == 3:
                    cur = s[:-1] + cur
                elif best_mode == 4:
                    cur = list(reversed(s[1:])) + cur
                changed = True
        loops.append(cur)
    return loops


def _extract_razliv_bobylka_and_islands(osm_data, wf_data):
    """
    Extracts exact geodetic water polygons for `озеро Лахтинский Разлив` (`rel/1198678`),
    `Лахтинская гавань` (`rel/2713652`), `протока Бобылка` (`way/92352301`), plus inner
    Razliv marsh islands and `Юнтоловский заказник` wetland polygons.
    """
    water_polys = []
    island_polys = []
    wetland_polys = []

    if wf_data:
        for mp in wf_data.get("multipolygon_parks_water", []):
            oid = mp.get("osm_id")
            kind = mp.get("kind")
            if oid == "rel/1198678":
                stitched = _stitch_open_rings(mp.get("outer_rings_xy") or [], tol=24.0)
                if stitched:
                    main_raz = max(stitched, key=len)
                    # Close northern Yuntolovo lagoon lobe smoothly around Y ~ 1730..1950
                    if math.hypot(main_raz[0][0] - main_raz[-1][0], main_raz[0][1] - main_raz[-1][1]) > 40.0:
                        main_raz = list(main_raz) + [(240.0, 1940.0), (-260.0, 1920.0)]
                    water_polys.append(main_raz)
                for inner in mp.get("inner_rings_xy") or []:
                    if len(inner) >= 3:
                        island_polys.append(list(inner))
            elif oid == "rel/2713652":
                stitched = _stitch_open_rings(mp.get("outer_rings_xy") or [], tol=10.0)
                for lp in stitched:
                    if len(lp) >= 3:
                        water_polys.append(lp)
            elif kind == "wetland":
                stitched = _stitch_open_rings(mp.get("outer_rings_xy") or [], tol=16.0)
                for lp in stitched:
                    if len(lp) >= 4:
                        wetland_polys.append(lp)
                for inner in mp.get("inner_rings_xy") or []:
                    if len(inner) >= 3:
                        island_polys.append(list(inner))

    if osm_data:
        for wc in osm_data.get("water_coast", []):
            if wc.get("osm_id") == "way/92352301":
                pts = wc.get("pts_xy") or []
                if len(pts) >= 3:
                    water_polys.append(list(pts))

    # Fallback Bobylka connector strip under 1-й Лахтинский мост / Rail bridge (X[16..52], Y[225..375])
    bobylka_bridge_corridor = [(14.0, 375.0), (48.0, 375.0), (54.0, 225.0), (16.0, 225.0)]
    water_polys.append(bobylka_bridge_corridor)

    return {
        "water_polys": [(p, _poly_bbox(p)) for p in water_polys],
        "island_polys": [(p, _poly_bbox(p)) for p in island_polys],
        "wetland_polys": [(p, _poly_bbox(p)) for p in wetland_polys],
    }


def _pt_in_poly_list(x, y, poly_bboxes):
    for poly, (xmin, xmax, ymin, ymax) in poly_bboxes:
        if xmin <= x <= xmax and ymin <= y <= ymax and _point_in_poly(x, y, poly):
            return True
    return False


def _terrain_z_at(x, y, z_sampler):
    """Matches the exact combined z16/z18 terrain elevation outside the hero peninsula."""
    if _in_hero_peninsula(x, y):
        return 0.0
    if z_sampler is None:
        return 0.08
    z_base = z_sampler(x, y, exclude_peninsula=True)
    d_box = max(max(x - 618.0, -545.0 - x), max(y - 574.0, -588.0 - y))
    if d_box <= -140.0:
        z16 = -2.2
    elif d_box < 0.0:
        t_b = (d_box + 140.0) / 140.0
        z16 = -2.2 + t_b * (z_base - (-2.2))
    else:
        z16 = z_base
    if -538.5 <= x <= 611.5 and -581.2 <= y <= 566.8:
        z18 = z_sampler(x, y, exclude_peninsula=True) - 0.04
        return max(z16, z18)
    return z16


def _simplify_polyline(pts, min_step=1.8):
    """Keeps endpoints while thinning dense sub-meter vertices for lean GPU meshes."""
    if len(pts) <= 2:
        return list(pts)
    out = [pts[0]]
    lx, ly = pts[0]
    for p in pts[1:-1]:
        if math.hypot(p[0] - lx, p[1] - ly) >= min_step:
            out.append(p)
            lx, ly = p
    out.append(pts[-1])
    return out


def _add_extruded_strip(bm, pts, half_w, z_top_fn, z_bot_fn, mat_index=0, cap_ends=True):
    """Extrudes a continuous 3D prism strip along a 2D polyline with zero degenerate quads."""
    if len(pts) < 2:
        return 0
    left_top, right_top = [], []
    left_bot, right_bot = [], []
    n = len(pts)
    for i in range(n):
        x, y = pts[i]
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[n - 2][0], y - pts[n - 2][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy)
        if ln < 1e-4:
            if i > 0:
                dx, dy = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
                ln = math.hypot(dx, dy)
            if ln < 1e-4:
                dx, dy, ln = 1.0, 0.0, 1.0
        nx, ny = (-dy / ln) * half_w, (dx / ln) * half_w
        zt = z_top_fn(x, y)
        zb = z_bot_fn(x, y, zt)
        left_top.append(bm.verts.new((x + nx, y + ny, zt)))
        right_top.append(bm.verts.new((x - nx, y - ny, zt)))
        left_bot.append(bm.verts.new((x + nx, y + ny, zb)))
        right_bot.append(bm.verts.new((x - nx, y - ny, zb)))

    added = 0
    for i in range(n - 1):
        quads = [
            (right_top[i], right_top[i + 1], left_top[i + 1], left_top[i]),
            (left_bot[i], left_bot[i + 1], left_top[i + 1], left_top[i]),
            (right_top[i], right_top[i + 1], right_bot[i + 1], right_bot[i]),
        ]
        for q in quads:
            try:
                f = bm.faces.new(q)
                f.material_index = mat_index
                added += 1
            except ValueError:
                pass
    if cap_ends:
        for cap in [
            (left_bot[0], left_top[0], right_top[0], right_bot[0]),
            (right_bot[-1], right_top[-1], left_top[-1], left_bot[-1]),
        ]:
            try:
                f = bm.faces.new(cap)
                f.material_index = mat_index
                added += 1
            except ValueError:
                pass
    return added


def _add_fast_cone(bm, base_xyz, r_bot, r_top, height, yaw=0.0, segments=5, mat_index=0, sx=1.0, sy=1.0):
    """O(1) direct bmesh cone/frustum builder (avoids O(N^2) bmesh.ops overhead on thousands of trees)."""
    bx, by, bz = base_xyz
    ca, sa = math.cos(yaw), math.sin(yaw)
    vb = []
    vt = [] if r_top > 1e-4 else None
    for s in range(segments):
        a = (2.0 * math.pi * s) / segments
        cx, cy = math.cos(a) * sx, math.sin(a) * sy
        rx = cx * ca - cy * sa
        ry = cx * sa + cy * ca
        vb.append(bm.verts.new((bx + rx * r_bot, by + ry * r_bot, bz)))
        if vt is not None:
            vt.append(bm.verts.new((bx + rx * r_top, by + ry * r_top, bz + height)))
    if vt is None:
        v_apex = bm.verts.new((bx, by, bz + height))
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((vb[s], vb[sn], v_apex))
            f.material_index = mat_index
            f.smooth = False
        f_bot = bm.faces.new(list(reversed(vb)))
        f_bot.material_index = mat_index
        f_bot.smooth = False
    else:
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((vb[s], vb[sn], vt[sn], vt[s]))
            f.material_index = mat_index
            f.smooth = False
        f_top = bm.faces.new(vt)
        f_top.material_index = mat_index
        f_top.smooth = False


def _add_ruffled_leaf_spray(bm, center_xyz, rx, ry, rz, yaw=0.0, pitch=0.28, roll=0.0, mat_index=1, seed=0):
    """
    O(1) direct-BMesh 5-lobe cupped, jagged botanical leafy bough spray (3 faces).
    Creates lacy, multi-plane feathered foliage silhouettes that work seamlessly with
    procedural backlit leaf-cutout foliage shaders (zero smooth clay-blob spheres/cones).
    """
    cx, cy, cz = center_xyz
    cyw, syw = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)

    def _xform(lx, ly, lz):
        # Local roll (X) -> pitch (Y) -> yaw (Z)
        y1 = ly * cr - lz * sr
        z1 = ly * sr + lz * cr
        x2 = lx * cp + z1 * sp
        z2 = -lx * sp + z1 * cp
        wx = cx + x2 * cyw - y1 * syw
        wy = cy + x2 * syw + y1 * cyw
        return (wx, wy, cz + z2)

    def _jit(k):
        return 0.78 + 0.42 * (0.5 + 0.5 * math.sin(seed * 2.17 + k * 2.63))

    # Slightly domed central twig hub + 5 jagged alternating long/short scalloped leaflet tips
    v_c = bm.verts.new(_xform(0.0, 0.0, rz * 0.24 * _jit(0)))
    ring = []
    for i in range(5):
        a = (math.tau * i) / 5.0 + 0.14 * math.sin(seed * 1.3 + i * 1.9)
        lobe = 1.12 if (i % 2 == 0) else 0.78
        jr = _jit(i + 1) * lobe
        lx = math.cos(a) * rx * jr
        ly = math.sin(a) * ry * jr
        lz = -rz * (0.14 + 0.16 * (i % 2)) * _jit(i + 6)
        ring.append(bm.verts.new(_xform(lx, ly, lz)))

    for verts in (
        (v_c, ring[0], ring[1], ring[2]),
        (v_c, ring[2], ring[3], ring[4]),
        (v_c, ring[4], ring[0]),
    ):
        try:
            f = bm.faces.new(verts)
            f.material_index = mat_index
            f.smooth = True
        except ValueError:
            pass


def _add_organic_leaf_tuft(bm, center_xyz, rx, ry, rz, yaw=0.0, mat_index=1, seed=0):
    """
    Crisp layered botanical leafy bough cluster (5 finer-scale overlapping ruffled scalloped
    leaf-sprig sprays, 15 faces total): breaks up large flat planes into feathery organic
    foliage depth from both eye-level and top-down aerial views.
    """
    cx, cy, cz = center_xyz
    # 5 smaller overlapping irregular leafy sprig fans distributed organically in 3D around the bough tip
    sprigs = (
        (0.00, 0.00, 0.22, 0.88, 0.84, 0.56, 0.00, 0.20, 0.12),   # Upper domed canopy cap
        (0.32, 0.14, 0.06, 0.76, 0.72, 0.54, 0.62, 0.88, 0.22),   # Steep NE leafy bough fan
        (-0.30, 0.18, -0.02, 0.74, 0.70, 0.52, 2.38, 1.04, -0.20), # Steep NW cross-angled fan
        (0.08, -0.32, -0.06, 0.76, 0.72, 0.52, 4.18, 0.94, 0.18),  # Steep S lower sprig fan
        (-0.18, -0.18, 0.26, 0.68, 0.66, 0.48, 5.25, 0.52, -0.16), # Outer sunlit crown twig spray
    )
    ca_y, sa_y = math.cos(yaw), math.sin(yaw)
    for idx_s, (ox, oy, oz, sx, sy, sz, ay, pt, rl) in enumerate(sprigs):
        lx, ly = ox * rx, oy * ry
        wx = cx + lx * ca_y - ly * sa_y
        wy = cy + lx * sa_y + ly * ca_y
        wz = cz + oz * rz
        _add_ruffled_leaf_spray(
            bm, (wx, wy, wz),
            rx * sx, ry * sy, rz * sz,
            yaw=yaw + ay, pitch=pt, roll=rl,
            mat_index=mat_index, seed=seed * 7 + idx_s + 1,
        )


def _add_reed_tussock(bm, rx, ry, rz, rh, ryaw, mat_index=3, seed=0):
    """
    Sculpts a dense, natural Baltic Phragmites coastal reed/sedge clump (10 slender arched
    tapering stalks clustered organically with subtle prevailing Baltic wind lean).
    """
    n_blades = 10
    wind_x, wind_y = 0.24, 0.12  # Gentle prevailing SW Baltic breeze lean
    for bi in range(n_blades):
        a = ryaw + bi * 2.39996323 + 0.35 * math.sin(seed * 1.7 + bi * 2.1)
        ca, sa = math.cos(a), math.sin(a)
        px, py = -sa, ca  # Slender blade perpendicular
        # Tight natural clump spread (0.08..0.92m radius) with varied stalk heights (0.65..1.18x)
        r_off = 0.10 + 0.82 * ((bi + 0.5) / n_blades) ** 0.72
        ox = ca * r_off
        oy = sa * r_off
        h_b = rh * (0.64 + 0.52 * (0.5 + 0.5 * math.sin(seed * 1.3 + bi * 1.9)))
        lean_mag = h_b * (0.14 + 0.16 * (0.5 + 0.5 * math.cos(seed + bi * 2.7)))
        lx_d = ca * lean_mag + wind_x * h_b * 0.18
        ly_d = sa * lean_mag + wind_y * h_b * 0.18
        w0 = 0.044
        w1 = 0.026
        x0, y0, z0 = rx + ox, ry + oy, rz - 0.14
        x1, y1, z1 = x0 + lx_d * 0.36, y0 + ly_d * 0.36, rz + h_b * 0.54
        x2, y2, z2 = x0 + lx_d, y0 + ly_d, rz + h_b
        v0l = bm.verts.new((x0 - px * w0, y0 - py * w0, z0))
        v0r = bm.verts.new((x0 + px * w0, y0 + py * w0, z0))
        v1l = bm.verts.new((x1 - px * w1, y1 - py * w1, z1))
        v1r = bm.verts.new((x1 + px * w1, y1 + py * w1, z1))
        v2t = bm.verts.new((x2, y2, z2))
        for verts in ((v0l, v0r, v1r, v1l), (v1l, v1r, v2t)):
            try:
                f = bm.faces.new(verts)
                f.material_index = mat_index
                f.smooth = True
            except ValueError:
                pass


def _add_photorealistic_tree(
    bm, base_xyz, height, species="birch", yaw=0.0, seed=0,
    mat_bark=0, mat_dark=1, mat_mid=2, mat_light=2,
):
    """
    Builds a mature multi-branch photorealistic tree (`birch`, `linden`, `maple`, `pine`)
    with tapered trunk, 3-6 angled structural limbs, and 22-32 overlapping irregular
    organic foliage clusters (zero geometric cones or icospheres-on-twigs).
    """
    tx, ty, tz = base_xyz
    h = max(4.2, float(height))
    golden = 2.39996323
    leaf_mats = (mat_dark, mat_mid, mat_light)

    if species == "pine":
        # Mature Baltic Scots pine: gently curving tall trunk + 6 asymmetric bough whorls (24-28 clusters)
        lean_x = math.cos(yaw + 0.4) * (h * 0.032)
        lean_y = math.sin(yaw + 0.4) * (h * 0.032)
        mid_x, mid_y, mid_z = tx + lean_x * 0.45, ty + lean_y * 0.45, tz + h * 0.52
        top_x, top_y, top_z = tx + lean_x, ty + lean_y, tz + h * 0.88
        _add_strut(bm, (tx, ty, tz - 0.25), (mid_x, mid_y, mid_z), radius=max(0.14, h * 0.025), segments=6, mat_index=mat_bark)
        _add_strut(bm, (mid_x, mid_y, mid_z - 0.08), (top_x, top_y, top_z), radius=max(0.08, h * 0.014), segments=5, mat_index=mat_bark)
        whorls = ((0.44, 0.27, 3), (0.54, 0.25, 4), (0.64, 0.22, 4), (0.73, 0.19, 4), (0.81, 0.16, 4), (0.88, 0.12, 3))
        for w_i, (zf, rad_f, n_br) in enumerate(whorls):
            wx0 = tx + lean_x * zf
            wy0 = ty + lean_y * zf
            wz0 = tz + h * zf
            for b_i in range(n_br):
                ba = yaw + w_i * golden + b_i * (math.tau / n_br) + 0.22 * math.sin(seed * 1.3 + w_i + b_i)
                reach = h * rad_f * (0.82 + 0.34 * (0.5 + 0.5 * math.sin(seed + w_i * 3.1 + b_i * 1.7)))
                bx = wx0 + math.cos(ba) * reach
                by = wy0 + math.sin(ba) * reach
                bz = wz0 + reach * (0.12 + 0.10 * (zf - 0.44))
                _add_strut(bm, (wx0, wy0, wz0), (bx, by, bz), radius=max(0.04, h * 0.0075), segments=4, mat_index=mat_bark)
                rx = h * (0.135 - 0.045 * zf)
                ry = rx * 0.88
                rz = rx * 0.58
                m_i = mat_dark if (zf < 0.65 and (w_i + b_i) % 2 == 0) else mat_mid
                _add_organic_leaf_tuft(bm, (bx, by, bz + rz * 0.25), rx, ry, rz, yaw=ba, mat_index=m_i, seed=seed * 19 + w_i * 7 + b_i)
                if zf >= 0.54 and (b_i + w_i) % 2 == 0:
                    _add_organic_leaf_tuft(
                        bm, (wx0 + math.cos(ba) * (reach * 0.58), wy0 + math.sin(ba) * (reach * 0.58), wz0 + rz * 0.5),
                        rx * 0.85, ry * 0.82, rz * 0.85, yaw=ba + 0.6, mat_index=mat_dark, seed=seed * 23 + w_i * 5 + b_i,
                    )
        # Rounded flat-topped Scots pine crown cap (3 overlapping clusters)
        for cap_i in range(3):
            ca = yaw + cap_i * 2.094
            _add_organic_leaf_tuft(
                bm, (top_x + math.cos(ca) * (h * 0.05), top_y + math.sin(ca) * (h * 0.05), tz + h * (0.93 + 0.02 * cap_i)),
                h * 0.115, h * 0.095, h * 0.068, yaw=ca, mat_index=mat_mid, seed=seed * 29 + cap_i,
            )
        return

    # Broadleaf deciduous (`birch`, `linden`, `maple`): flared tapered trunk -> 4-5 angled main limbs + sub-forks + 24-30 lush clusters
    lean_x = math.cos(yaw) * (h * 0.045)
    lean_y = math.sin(yaw) * (h * 0.045)
    fork_z = tz + h * 0.36
    _add_strut(bm, (tx, ty, tz - 0.25), (tx + lean_x * 0.4, ty + lean_y * 0.4, tz + h * 0.16), radius=max(0.15, h * 0.026), segments=6, mat_index=mat_bark)
    _add_strut(bm, (tx + lean_x * 0.4, ty + lean_y * 0.4, tz + h * 0.14), (tx + lean_x, ty + lean_y, fork_z), radius=max(0.11, h * 0.020), segments=5, mat_index=mat_bark)

    n_limbs = 5 if species in ("linden", "maple") else 4
    crown_w = 0.25 if species in ("linden", "maple") else 0.21
    # Core inner dark shadow canopy clusters (gives natural crown depth)
    for c_i in range(4):
        ca = yaw + c_i * 1.57 + 0.4
        _add_organic_leaf_tuft(
            bm, (tx + lean_x + math.cos(ca) * (h * 0.07), ty + lean_y + math.sin(ca) * (h * 0.07), tz + h * (0.58 + 0.07 * c_i)),
            h * 0.175, h * 0.155, h * 0.145, yaw=ca, mat_index=mat_dark, seed=seed * 31 + c_i,
        )

    for l_i in range(n_limbs):
        la = yaw + l_i * (math.tau / n_limbs) + 0.28 * math.sin(seed * 1.7 + l_i)
        reach = h * crown_w * (0.85 + 0.28 * (0.5 + 0.5 * math.sin(seed + l_i * 2.3)))
        lx = tx + lean_x + math.cos(la) * reach
        ly = ty + lean_y + math.sin(la) * reach
        lz = tz + h * (0.72 + 0.11 * ((l_i + seed) % 2))
        _add_strut(bm, (tx + lean_x, ty + lean_y, fork_z), (lx, ly, lz), radius=max(0.055, h * 0.011), segments=5, mat_index=mat_bark)
        # 2 secondary branches per limb + 5 overlapping irregular foliage clusters per limb
        for sub_i in range(2):
            sa = la + (0.62 if sub_i == 0 else -0.62)
            mx_b = tx + lean_x + (lx - tx - lean_x) * 0.56
            my_b = ty + lean_y + (ly - ty - lean_y) * 0.56
            mz_b = fork_z + (lz - fork_z) * 0.56
            ex = mx_b + math.cos(sa) * (h * 0.14)
            ey = my_b + math.sin(sa) * (h * 0.14)
            ez = lz + (h * 0.09 if sub_i == 0 else -h * 0.04)
            _add_strut(bm, (mx_b, my_b, mz_b), (ex, ey, ez), radius=max(0.028, h * 0.006), segments=4, mat_index=mat_bark)
            for k_c, (pt_c, r_sc, m_pick) in enumerate((
                ((mx_b, my_b, mz_b + h * 0.08), 0.155, mat_dark),
                ((ex, ey, ez + h * 0.03), 0.165, leaf_mats[(l_i + sub_i) % 3]),
                ((0.5 * (ex + lx), 0.5 * (ey + ly), 0.5 * (ez + lz) + h * 0.06), 0.145, mat_light),
            )):
                _add_organic_leaf_tuft(
                    bm, pt_c,
                    h * r_sc * 1.18, h * r_sc * 0.94, h * r_sc * 0.86,
                    yaw=sa + k_c * 1.1, mat_index=m_pick, seed=seed * 41 + l_i * 7 + sub_i * 3 + k_c,
                )
        # Limb tip upper sunlit cluster
        _add_organic_leaf_tuft(
            bm, (lx, ly, lz + h * 0.05),
            h * 0.155, h * 0.135, h * 0.125, yaw=la, mat_index=mat_light, seed=seed * 53 + l_i,
        )


def _add_strut(bm, p0, p1, radius=0.18, segments=6, mat_index=0):
    """Adds an oriented cylindrical/prismatic strut between two 3D points (O(1) bmesh)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 0.05:
        return
    rot = diff.normalized().to_track_quat('Z', 'Y').to_matrix()
    vb, vt = [], []
    for s in range(segments):
        a = (2.0 * math.pi * s) / segments
        off = rot @ Vector((math.cos(a) * radius, math.sin(a) * radius, 0.0))
        vb.append(bm.verts.new(v0 + off))
        vt.append(bm.verts.new(v1 + off))
    for s in range(segments):
        sn = (s + 1) % segments
        f = bm.faces.new((vb[s], vb[sn], vt[sn], vt[s]))
        f.material_index = mat_index
    for cap in (list(reversed(vb)), vt):
        f = bm.faces.new(cap)
        f.material_index = mat_index


def _add_box_prim(bm, center, size_xyz, yaw=0.0, mat_index=0):
    """Adds an oriented box at `center` with dimensions `size_xyz`."""
    mat = (
        Matrix.Translation(center)
        @ Matrix.Rotation(yaw, 4, 'Z')
        @ Matrix.Diagonal((size_xyz[0], size_xyz[1], size_xyz[2], 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_index


def _add_polygon_pad(bm, pts, z_top, z_bot, mat_index=0):
    """Creates a clean extruded polygon prism (concave-safe via tessellate_polygon) from a 2D loop."""
    if len(pts) < 3:
        return
    clean = list(pts)
    if len(clean) >= 4 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 0.1:
        clean = clean[:-1]
    if len(clean) < 3:
        return
    try:
        import mathutils.geometry as _mg
        vb = [bm.verts.new((px, py, z_bot)) for px, py in clean]
        vt = [bm.verts.new((px, py, z_top)) for px, py in clean]
        n = len(clean)
        for i in range(n):
            inext = (i + 1) % n
            f = bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = mat_index
        if n > 4:
            tris = _mg.tessellate_polygon([[Vector((px, py, 0.0)) for px, py in clean]])
            if tris:
                for tri in tris:
                    ft = bm.faces.new((vt[tri[0]], vt[tri[1]], vt[tri[2]]))
                    ft.material_index = mat_index
                return
        ft = bm.faces.new(vt)
        ft.material_index = mat_index
    except Exception:
        pass


def _finalize_bmesh_obj(bm, mesh_name, obj_name, parent_col, materials, stage=1):
    """Recalculates normals, converts bmesh to object, assigns materials and links to collection."""
    if len(bm.faces) == 0:
        bm.free()
        return None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(mesh)
    bm.free()
    for m in materials:
        if m is not None:
            mesh.materials.append(m)
    obj = bpy.data.objects.new(obj_name, mesh)
    parent_col.objects.link(obj)
    obj["stage"] = stage
    return obj


def _build_biome_mask_sampler(osm_data, wf_data=None):
    """
    Rasterizes OSM landuse/water/forest/beach/urban/wetland polygons onto a crisp 12m grid
    across [-2800..+2800] returning 4-channel RGBA (r_urban, g_forest, b_sand, a_wetland)
    biome weights at any (x, y) — zero satellite photo projections, zero muddy 28m smear.
    """
    cell_sz = 12.0
    max_idx = int(math.ceil(2820.0 / cell_sz))  # 235 cells -> [-2820..+2820]
    g_raw = {}
    b_raw = {}
    r_raw = {}
    a_raw = {}

    def _mark_poly(target, poly, val=1.0, pad_cells=0):
        if len(poly) < 3:
            return
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        gx0 = max(-max_idx, int(math.floor(min(xs) / cell_sz)) - pad_cells)
        gx1 = min(max_idx, int(math.floor(max(xs) / cell_sz)) + pad_cells)
        gy0 = max(-max_idx, int(math.floor(min(ys) / cell_sz)) - pad_cells)
        gy1 = min(max_idx, int(math.floor(max(ys) / cell_sz)) + pad_cells)
        if gx0 > gx1 or gy0 > gy1:
            return
        for gx in range(gx0, gx1 + 1):
            xc = (gx + 0.5) * cell_sz
            for gy in range(gy0, gy1 + 1):
                yc = (gy + 0.5) * cell_sz
                if pad_cells > 0 or _point_in_poly(xc, yc, poly):
                    k_c = (gx, gy)
                    if val > target.get(k_c, 0.0):
                        target[k_c] = val

    def _mark_polyline(target, pts, val=0.75, step=10.0, half_cells=0):
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            if max(abs(x0), abs(y0)) > 2820.0 and max(abs(x1), abs(y1)) > 2820.0:
                continue
            d = math.hypot(x1 - x0, y1 - y0)
            n_s = max(1, int(math.ceil(d / step)))
            for s in range(n_s + 1):
                t = s / n_s
                px = x0 + (x1 - x0) * t
                py = y0 + (y1 - y0) * t
                if abs(px) > 2800.0 or abs(py) > 2800.0:
                    continue
                gx, gy = int(math.floor(px / cell_sz)), int(math.floor(py / cell_sz))
                if half_cells == 0:
                    if val > target.get((gx, gy), 0.0):
                        target[(gx, gy)] = val
                else:
                    for dx in range(-half_cells, half_cells + 1):
                        for dy in range(-half_cells, half_cells + 1):
                            v_c = val if (dx == 0 and dy == 0) else val * 0.65
                            if v_c > target.get((gx + dx, gy + dy), 0.0):
                                target[(gx + dx, gy + dy)] = v_c

    # 1. Forest/woodland polygons (G) + parking/urban landuse (R)
    for p in osm_data.get("parks_vegetation", {}).get("polygons", []):
        k = p.get("kind")
        pts = p.get("outer_xy") or []
        if k in ("wood", "forest", "scrub"):
            _mark_poly(g_raw, pts, 1.0)
        elif k in ("wetland", "marsh", "reedbed"):
            _mark_poly(a_raw, pts, 1.0)
        elif k in ("parking", "commercial", "retail", "industrial"):
            _mark_poly(r_raw, pts, 0.90)

    if wf_data:
        for mp in wf_data.get("multipolygon_parks_water", []):
            k = mp.get("kind")
            for pts in mp.get("outer_rings_xy") or []:
                if k in ("wood", "scrub"):
                    _mark_poly(g_raw, pts, 1.0)
                elif k == "beach":
                    _mark_poly(b_raw, pts, 1.0, pad_cells=1)
                elif k in ("wetland", "marsh", "reedbed"):
                    _mark_poly(a_raw, pts, 1.0)
                elif k in ("commercial", "retail", "industrial", "construction", "garages", "railway", "parking"):
                    _mark_poly(r_raw, pts, 0.90)
        for pq in wf_data.get("piers_quays_coast", []):
            if pq.get("kind") == "beach" and pq.get("pts_xy"):
                _mark_polyline(b_raw, pq["pts_xy"], val=1.0, step=10.0, half_cells=1)

    # 2. Yuntolovo wetland/marsh islands & Razliv shoreline sedge/peat (A channel)
    geo_w = _extract_razliv_bobylka_and_islands(osm_data, wf_data)
    for pts, _bb in geo_w.get("island_polys", []):
        _mark_poly(a_raw, pts, 1.0, pad_cells=0)
    for pts, _bb in geo_w.get("wetland_polys", []):
        _mark_poly(a_raw, pts, 1.0, pad_cells=0)
    # Soft marsh/sedge rim along Razliv & Bobylka water shorelines (outside hero peninsula)
    for pts, _bb in geo_w.get("water_polys", []):
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            if y0 < 270.0 and y1 < 270.0:
                continue
            d = math.hypot(x1 - x0, y1 - y0)
            n_s = max(1, int(math.ceil(d / 12.0)))
            for s in range(n_s + 1):
                t = s / n_s
                px = x0 + (x1 - x0) * t
                py = y0 + (y1 - y0) * t
                if -780.0 <= px <= 860.0 and 275.0 <= py <= 2150.0 and not _in_hero_peninsula(px, py, margin=12.0):
                    gx, gy = int(math.floor(px / cell_sz)), int(math.floor(py / cell_sz))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            v_m = 0.78 if (dx == 0 and dy == 0) else 0.52
                            if v_m > a_raw.get((gx + dx, gy + dy), 0.0):
                                a_raw[(gx + dx, gy + dy)] = v_m

    # 3. Urban buildings & road corridors (R channel — crisp 12m footprint + small courtyard pad)
    for bldg in osm_data.get("buildings", []):
        pts = bldg.get("outer_xy") or []
        if not pts:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        if abs(cx) > 2780.0 or abs(cy) > 2780.0:
            continue
        # Keep Park 300-letiya & eastern Victory Park strictly free of urban asphalt mask
        if 620.0 <= cx <= 1680.0 and -760.0 <= cy <= -160.0:
            continue
        if cx > 2580.0 and -1950.0 <= cy <= -1150.0:
            continue
        w_urb = 0.96 if cx >= 640.0 else 0.62
        if len(pts) >= 3:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            gx0 = max(-max_idx, int(math.floor(min(xs) / cell_sz)) - 1)
            gx1 = min(max_idx, int(math.floor(max(xs) / cell_sz)) + 1)
            gy0 = max(-max_idx, int(math.floor(min(ys) / cell_sz)) - 1)
            gy1 = min(max_idx, int(math.floor(max(ys) / cell_sz)) + 1)
            for gx in range(gx0, gx1 + 1):
                for gy in range(gy0, gy1 + 1):
                    v_b = w_urb if (gx0 < gx < gx1 and gy0 < gy < gy1) else w_urb * 0.72
                    if v_b > r_raw.get((gx, gy), 0.0):
                        r_raw[(gx, gy)] = v_b

    for rd in osm_data.get("roads_bridges", []):
        hw = rd.get("highway")
        if hw not in ("primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link", "residential", "service", "unclassified"):
            continue
        nm = str(rd.get("name") or "")
        if hw == "service" and "Шувалов" in nm:
            continue
        pts = rd.get("pts_xy") or []
        if len(pts) >= 2:
            v_rd = 0.86 if hw in ("primary", "secondary", "tertiary") else 0.68
            _mark_polyline(r_raw, pts, val=v_rd, step=10.0, half_cells=(1 if hw in ("primary", "secondary") else 0))

    # Crisp light weighted 3x3 edge smoothing (preserves sharp 12m boundaries, no muddy 28m smear)
    def _light_smooth(grid):
        out = {}
        active = set(grid.keys())
        for gx, gy in grid:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    active.add((gx + dx, gy + dy))
        for gx, gy in active:
            s = (
                4.0 * grid.get((gx, gy), 0.0)
                + grid.get((gx - 1, gy), 0.0) + grid.get((gx + 1, gy), 0.0)
                + grid.get((gx, gy - 1), 0.0) + grid.get((gx, gy + 1), 0.0)
                + 0.5 * (
                    grid.get((gx - 1, gy - 1), 0.0) + grid.get((gx + 1, gy - 1), 0.0)
                    + grid.get((gx - 1, gy + 1), 0.0) + grid.get((gx + 1, gy + 1), 0.0)
                )
            ) / 10.0
            if s > 0.015:
                out[(gx, gy)] = min(1.0, s)
        return out

    g_grid = _light_smooth(g_raw)
    b_grid = _light_smooth(b_raw)
    r_grid = _light_smooth(r_raw)
    a_grid = _light_smooth(a_raw)

    def _sample(grid, x, y):
        fx = x / cell_sz - 0.5
        fy = y / cell_sz - 0.5
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        tx, ty = fx - ix, fy - iy
        return (
            (1 - tx) * ((1 - ty) * grid.get((ix, iy), 0.0) + ty * grid.get((ix, iy + 1), 0.0))
            + tx * ((1 - ty) * grid.get((ix + 1, iy), 0.0) + ty * grid.get((ix + 1, iy + 1), 0.0))
        )

    def _smoothstep(v, e0, e1):
        t = min(1.0, max(0.0, (v - e0) / max(1e-6, e1 - e0)))
        return t * t * (3.0 - 2.0 * t)

    def _macro_biome(x, y):
        """Continuous 4-channel regional biome weights (shared seamlessly across z16 perimeter & 32km horizon)."""
        r_m = 0.0
        g_m = 0.0
        b_m = 0.0
        a_m = 0.0

        # 1. Primorsky & Vasilievsky SPb urban districts (including Namyv VO & Vasilievsky horizon in arch_07)
        ux_in = _smoothstep(x, 820.0, 1400.0)
        x_fade = 5200.0 + 4200.0 * (1.0 - _smoothstep(y, -1400.0, 900.0))
        ux_out = 1.0 - _smoothstep(x, x_fade, x_fade + 2200.0)
        uy_in = _smoothstep(y, -5800.0, -2800.0)
        uy_out = 1.0 - _smoothstep(y, 1750.0, 2650.0)
        u_spb = ux_in * ux_out * uy_in * uy_out * (0.58 + 0.42 * _smoothstep(y, -2400.0, -350.0))
        # Vasilievsky Island / Western SPb urban blocks + port district breaking up far-right horizon in arch_07
        vas_u = (
            _smoothstep(x, 2250.0, 2900.0) * (1.0 - _smoothstep(x, 7800.0, 10800.0))
            * _smoothstep(y, -5400.0, -4000.0) * (1.0 - _smoothstep(y, -2250.0, -1950.0))
        )
        vas_patch = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(x * 0.0011 + y * 0.0008))
        r_m = max(r_m, u_spb, vas_u * vas_patch * 0.88)

        # Kronstadt / Kotlin Island mixed naval port (R) + forts/forest (G) + gravel coast (B)
        kh = _kotlin_height(x, y)
        if kh > 0.05:
            k_urb = 0.52 * (0.5 + 0.5 * math.cos(x * 0.0014 - y * 0.0011))
            r_m = max(r_m, kh * k_urb)
            g_m = max(g_m, kh * 0.58)
            b_m = max(b_m, (1.0 - kh) * 0.65)

        # 2. Regional Baltic boreal forest & moss belt across outer land (>2km N, W, E, SE & S Gulf coast)
        f_north = _smoothstep(y, 1750.0, 2450.0)
        f_west_corr = 1.0 - _smoothstep(x, 550.0, 1850.0)
        f_outer_land = max(
            _smoothstep(y, 2450.0, 3400.0),
            _smoothstep(-x, 2250.0, 3200.0),
            _smoothstep(x, 4600.0, 6800.0),
            _smoothstep(-y, 2000.0, 3400.0) * _smoothstep(x, 1500.0, 2600.0),
            _smoothstep(-y, 9200.0, 11400.0),
        )
        shore_n = _northern_gulf_shore_y(x)
        shore_mask = max(
            _smoothstep(y, shore_n - 40.0, shore_n + 220.0),
            _smoothstep(x, 1650.0, 2150.0) * (1.0 - _smoothstep(-y, 9200.0, 11000.0)),
            _smoothstep(-y, 9600.0, 11200.0),
        )
        mottle = 0.62 + 0.34 * (0.5 + 0.5 * math.sin(x * 0.00075 + 0.4) * math.cos(y * 0.00082 - 0.3))
        g_m = max(g_m, shore_mask * mottle * max(f_north * f_west_corr, f_outer_land))

        # Krestovsky Island Primorsky Victory Park (north & east outside stadium + west parking crescent)
        ax_k, ay_k = GAZPROM_ARENA_CENTER
        r_ar = math.hypot(x - ax_k, y - ay_k)
        if 2240.0 < x <= 3380.0 and -2050.0 <= y <= -1100.0:
            in_west_apron = (x < 2350.0 and y < -1360.0)
            if (r_ar > 282.0 and not in_west_apron) or (x >= 2380.0 and -1960.0 <= y <= -1150.0):
                r_m = 0.0
                if not _is_victory_park_alley_clear(x, y):
                    g_m = max(g_m, 0.86 if x > 2580.0 else 0.72)

        # Park 300-letiya strict urban exclusion
        if 620.0 <= x <= 1680.0 and -760.0 <= y <= -160.0:
            r_m = 0.0

        # 3. Coastal sandy-gravel beaches (Olgino, Lisiy Nos, Vasilievsky western shore & Southern Gulf)
        if x < -1100.0 and shore_n - 140.0 < y < shore_n + 85.0:
            b_m = max(b_m, 0.90)
        x_e = 1760.0 if y >= -2200.0 else 1760.0 - min(4500.0, (-2200.0 - y) * 0.52)
        if y < -1400.0 and y > -11200.0 and abs(x - x_e) < 280.0:
            b_m = max(b_m, 0.78 * (1.0 - abs(x - x_e) / 280.0))
        y_s = -11400.0 - 1400.0 * math.sin(x / 5200.0)
        if abs(y - y_s) < 340.0:
            b_m = max(b_m, 0.72 * (1.0 - abs(y - y_s) / 340.0))

        # 4. Outer Yuntolovo Reserve marshland continuity north of Razliv (A channel)
        if -1200.0 <= x <= 750.0 and 1200.0 <= y <= 2900.0:
            a_m = max(a_m, 0.55 * (1.0 - _smoothstep(y, 2200.0, 2900.0)))

        return r_m, g_m, b_m, a_m

    def sample_biome(x, y):
        r_loc = _sample(r_grid, x, y)
        g_loc = _sample(g_grid, x, y)
        b_loc = _sample(b_grid, x, y)
        a_loc = _sample(a_grid, x, y)
        r_reg, g_reg, b_reg, a_reg = _macro_biome(x, y)

        r = max(r_loc, r_reg)
        g = max(g_loc, g_reg)
        b = max(b_loc, b_reg)
        a = max(a_loc, a_reg)

        # Park 300-letiya: strictly dry manicured summer park turf (R=0, G=0, B=0, A=0) north of beach promenade!
        if 610.0 <= x <= 1760.0 and -790.0 <= y <= -160.0:
            r = 0.0
            a = 0.0
            y_beach_n = -440.0 - 0.38 * max(0.0, x - 640.0) if x <= 1450.0 else (-748.0 + 0.14 * (x - 1450.0))
            if y > y_beach_n:
                g = 0.0
                b = 0.0
            else:
                b = max(b, 0.90)
        # Krestovsky Island Primorsky Victory Park (north & east outside stadium + west parking crescent): R=0, lush G
        ax_k, ay_k = GAZPROM_ARENA_CENTER
        r_ar = math.hypot(x - ax_k, y - ay_k)
        if 2240.0 < x <= 3380.0 and -2050.0 <= y <= -1100.0:
            in_west_apron = (x < 2350.0 and y < -1360.0)
            if (r_ar > 282.0 and not in_west_apron) or (x >= 2380.0 and -1960.0 <= y <= -1150.0):
                r = 0.0
                if not _is_victory_park_alley_clear(x, y):
                    g = max(g, 0.85 if x > 2580.0 else 0.72)
        # Olgino/KZ-2 western coastal gravel strip
        if -950.0 <= x <= -240.0 and -220.0 <= y <= 260.0:
            b = max(b, 0.82)
        # Wetland dominance suppresses urban asphalt in Yuntolovo marshes
        if a > 0.35:
            r *= max(0.0, 1.0 - a)

        # Feather outer z16 perimeter (2180m..2580m) strictly to exact regional macro biome
        d_perim = max(abs(x), abs(y))
        if d_perim > 2180.0:
            f_reg = _smoothstep(d_perim, 2180.0, 2580.0)
            r = r * (1.0 - f_reg) + r_reg * f_reg
            g = g * (1.0 - f_reg) + g_reg * f_reg
            b = b * (1.0 - f_reg) + b_reg * f_reg
            a = a * (1.0 - f_reg) + a_reg * f_reg

        tot_rgb = r + g + b
        if tot_rgb > 1.0:
            r, g, b = r / tot_rgb, g / tot_rgb, b / tot_rgb
        return (
            min(1.0, max(0.0, r)),
            min(1.0, max(0.0, g)),
            min(1.0, max(0.0, b)),
            min(1.0, max(0.0, a)),
        )

    return sample_biome


def _apply_biome_vertex_colors(mesh, biome_sampler):
    """Stores per-vertex RGBA `BiomeMask` attribute on a terrain mesh for procedural PBR shading."""
    if biome_sampler is None or len(mesh.vertices) == 0:
        return
    attr = mesh.color_attributes.get("BiomeMask") or mesh.color_attributes.new(
        name="BiomeMask", type="FLOAT_COLOR", domain="POINT",
    )
    vals = [0.0] * (len(mesh.vertices) * 4)
    for idx, v in enumerate(mesh.vertices):
        r, g, b, a = biome_sampler(v.co.x, v.co.y)
        o = idx * 4
        vals[o] = r
        vals[o + 1] = g
        vals[o + 2] = b
        vals[o + 3] = a
    attr.data.foreach_set("color", vals)


def _create_procedural_biome_terrain_material(name, roughness=0.88, enable_horizon_haze=False):
    """
    Flagship OIDN-resilient multi-scale World-Space Procedural PBR Terrain shader (ZERO `TEX_IMAGE`):
    - Distinct contrast-stretched Macro (120-450m), Meso (12-35m + Voronoi cellular/urban blocks),
      and Micro (0.4-2.5m grain) drivers (no linear-averaging variance collapse!).
    - 5 full PBR biomes driven by 4-channel RGBA `BiomeMask` + World Z:
      1. Meadow / Park Turf (varied Baltic greens + clover/earth flecks, Roughness 0.80..0.94)
      2. Forest Floor (`BiomeMask.G`: deep humus pine-needle brown + moss, Roughness 0.85..0.96)
      3. Urban Ground (`BiomeMask.R`: weathered SMA asphalt & concrete courtyard Voronoi patchwork, Roughness 0.58..0.82)
      4. Height-driven Wet-to-Dry Coastal Beach/Gravel (`BiomeMask.B` + World Z: wet glistening tidal band
         Z=-0.35..+0.32m Roughness 0.14..0.30 -> dry warm Baltic quartz sand Roughness 0.78..0.88, underwater silt Z<-0.35m)
      5. Wetland / Marsh (`BiomeMask.Alpha`: dark damp peat pockets Roughness 0.22..0.40 + golden-olive sedge tussocks)
    - Chained 3-layer multi-scale Bump (28m relief -> 3.5m turf/soil/asphalt patches -> 0.45m micro grain).
    """
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1650, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (1320, 0)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28

    geom = nodes.new("ShaderNodeNewGeometry")
    geom.location = (-1650, -80)

    def _map_range(soc, f0, f1, t0, t1, loc_x, loc_y):
        mr = nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.location = (loc_x, loc_y)
        mr.inputs["From Min"].default_value = f0
        mr.inputs["From Max"].default_value = f1
        mr.inputs["To Min"].default_value = t0
        mr.inputs["To Max"].default_value = t1
        links.new(soc, mr.inputs["Value"])
        return mr.outputs["Result"]

    def _noise(scale, detail, rough, loc_x, loc_y):
        n = nodes.new("ShaderNodeTexNoise")
        n.location = (loc_x, loc_y)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        links.new(geom.outputs["Position"], n.inputs["Vector"])
        return n.outputs["Fac"]

    def _mix_f(fac, a_soc, b_soc, loc_x, loc_y):
        mx = nodes.new("ShaderNodeMix")
        mx.data_type = "FLOAT"
        mx.clamp_factor = True
        mx.location = (loc_x, loc_y)
        if isinstance(fac, float):
            mx.inputs["Factor"].default_value = fac
        else:
            links.new(fac, mx.inputs["Factor"])
        if isinstance(a_soc, float):
            mx.inputs["A"].default_value = a_soc
        else:
            links.new(a_soc, mx.inputs["A"])
        if isinstance(b_soc, float):
            mx.inputs["B"].default_value = b_soc
        else:
            links.new(b_soc, mx.inputs["B"])
        return mx.outputs["Result"]

    def _mix_rgba(fac_soc, col_a_soc, col_b_soc, loc_x, loc_y):
        mx = nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.clamp_factor = True
        mx.location = (loc_x, loc_y)
        if isinstance(fac_soc, float):
            mx.inputs["Factor"].default_value = fac_soc
        else:
            links.new(fac_soc, mx.inputs["Factor"])
        links.new(col_a_soc, mx.inputs["A"])
        links.new(col_b_soc, mx.inputs["B"])
        return mx.outputs["Result"]

    def _ramp4(fac_soc, stops, loc_x, loc_y):
        rmp = nodes.new("ShaderNodeValToRGB")
        rmp.location = (loc_x, loc_y)
        el = rmp.color_ramp.elements
        el[0].position, el[0].color = stops[0][0], stops[0][1]
        el[1].position, el[1].color = stops[-1][0], stops[-1][1]
        for pos_s, col_s in stops[1:-1]:
            e = rmp.color_ramp.elements.new(pos_s)
            e.color = col_s
        links.new(fac_soc, rmp.inputs["Fac"])
        return rmp.outputs["Color"]

    # --- 1. Contrast-stretched Multi-Scale Noise & Voronoi Drivers (zero variance collapse!) ---
    # Macro (120-450m): large-scale Baltic land-cover tonal patches visible at 2km aerial altitude
    n_macro_a = _noise(0.0028, 4.0, 0.58, -1380, 540)   # ~357m
    n_macro_b = _noise(0.0078, 5.0, 0.62, -1380, 380)   # ~128m
    macro_st = _map_range(_mix_f(0.45, n_macro_a, n_macro_b, -1180, 460), 0.30, 0.70, 0.0, 1.0, -980, 460)

    # Meso (12-35m + high-randomness organic Voronoi soil/turf patches — ZERO rigid checkerboard grids!)
    n_meso = _noise(0.042, 6.0, 0.65, -1380, 180)       # ~24m
    vor_nat = nodes.new("ShaderNodeTexVoronoi")
    vor_nat.location = (-1380, 0)
    vor_nat.feature = "F1"
    vor_nat.inputs["Scale"].default_value = 0.062       # ~16m organic tussock/soil cells
    vor_nat.inputs["Randomness"].default_value = 0.95
    links.new(geom.outputs["Position"], vor_nat.inputs["Vector"])
    meso_nat_st = _map_range(_mix_f(0.38, n_meso, vor_nat.outputs["Distance"], -1180, 100), 0.25, 0.75, 0.0, 1.0, -980, 100)

    # Organic warped multi-octave Urban ground driver + subtle high-randomness fine aggregate micro-Voronoi
    n_urb_warp = nodes.new("ShaderNodeTexNoise")
    n_urb_warp.location = (-1380, -190)
    n_urb_warp.inputs["Scale"].default_value = 0.032    # ~31m organic weathered asphalt/courtyard variation
    n_urb_warp.inputs["Detail"].default_value = 8.0
    n_urb_warp.inputs["Roughness"].default_value = 0.68
    n_urb_warp.inputs["Distortion"].default_value = 0.35
    links.new(geom.outputs["Position"], n_urb_warp.inputs["Vector"])

    vor_urb_agg = nodes.new("ShaderNodeTexVoronoi")
    vor_urb_agg.location = (-1380, -340)
    vor_urb_agg.feature = "F1"
    vor_urb_agg.inputs["Scale"].default_value = 0.65    # ~1.5m fine aggregate/paving micro-mottle
    vor_urb_agg.inputs["Randomness"].default_value = 0.92
    links.new(geom.outputs["Position"], vor_urb_agg.inputs["Vector"])

    # Micro (0.4-2.5m grain): grass-blade/clover/aggregate/pebble micro-texture
    n_patch = _noise(0.29, 6.0, 0.68, -1380, -480)      # ~3.45m
    n_micro = _noise(2.25, 8.0, 0.74, -1380, -640)      # ~0.44m
    micro_st = _map_range(_mix_f(0.48, n_patch, n_micro, -1180, -540), 0.28, 0.72, 0.0, 1.0, -980, -540)

    # Organic composite driver (re-stretched to preserve full dynamic tonal contrast)
    org_m = _mix_f(0.44, macro_st, meso_nat_st, -780, 260)
    fac_organic = _map_range(_mix_f(0.24, org_m, micro_st, -580, 260), 0.14, 0.86, 0.0, 1.0, -380, 260)

    # Urban composite driver (100% organic weathered SMA asphalt/concrete — zero square checkerboard tiles!)
    urb_warp_st = _map_range(n_urb_warp.outputs["Fac"], 0.28, 0.72, 0.0, 1.0, -1160, -190)
    urb_agg_st = _map_range(vor_urb_agg.outputs["Distance"], 0.12, 0.85, 0.0, 1.0, -1160, -340)
    urb_base = _mix_f(0.32, urb_warp_st, urb_agg_st, -780, -240)
    fac_urban = _map_range(_mix_f(0.28, urb_base, micro_st, -580, -240), 0.14, 0.86, 0.0, 1.0, -380, -240)

    # Marsh composite driver (distinct dark wet peat pockets vs golden-olive sedge tussocks)
    vor_marsh = nodes.new("ShaderNodeTexVoronoi")
    vor_marsh.location = (-1380, -820)
    vor_marsh.feature = "F1"
    vor_marsh.inputs["Scale"].default_value = 0.085     # ~12m peat-pool / tussock pockets
    vor_marsh.inputs["Randomness"].default_value = 0.95
    links.new(geom.outputs["Position"], vor_marsh.inputs["Vector"])
    fac_marsh = _map_range(_mix_f(0.42, vor_marsh.outputs["Distance"], micro_st, -780, -820), 0.16, 0.80, 0.0, 1.0, -380, -820)

    # --- 2. All 5 Photorealistic Biome Albedos & Dynamic Roughness ---
    # (1) Meadow / Park Turf: vibrant sunlit St. Petersburg summer emerald grass (matches real Park 300 photos!), Roughness 0.84..0.95
    col_meadow = _ramp4(fac_organic, [
        (0.06, (0.055, 0.145, 0.022, 1.0)),
        (0.38, (0.105, 0.235, 0.036, 1.0)),
        (0.70, (0.175, 0.325, 0.056, 1.0)),
        (0.94, (0.255, 0.345, 0.088, 1.0)),
    ], -140, 560)
    rough_meadow = _map_range(micro_st, 0.0, 1.0, 0.84, 0.95, -140, 380)

    # (2) Forest Floor (G): deep pine-needle humus brown + dark Baltic moss, Roughness 0.85..0.96
    col_forest = _ramp4(fac_organic, [
        (0.08, (0.016, 0.014, 0.008, 1.0)),
        (0.36, (0.024, 0.028, 0.011, 1.0)),
        (0.68, (0.019, 0.042, 0.013, 1.0)),
        (0.92, (0.056, 0.048, 0.020, 1.0)),
    ], -140, 200)
    rough_forest = _map_range(micro_st, 0.0, 1.0, 0.85, 0.96, -140, 40)

    # (3) Urban Ground (R): weathered dark-mid SMA asphalt & concrete courtyard patchwork, Roughness 0.58..0.82
    col_urban = _ramp4(fac_urban, [
        (0.08, (0.044, 0.047, 0.051, 1.0)),
        (0.40, (0.088, 0.091, 0.094, 1.0)),
        (0.72, (0.142, 0.144, 0.142, 1.0)),
        (0.94, (0.205, 0.202, 0.194, 1.0)),
    ], -140, -140)
    rough_urban = _map_range(fac_urban, 0.0, 1.0, 0.58, 0.82, -140, -300)

    # (4) Dry Coastal Sand/Gravel (B): warm Baltic quartz sand & pebbles, Roughness 0.78..0.88
    col_sand_dry = _ramp4(fac_organic, [
        (0.08, (0.195, 0.165, 0.115, 1.0)),
        (0.45, (0.295, 0.255, 0.185, 1.0)),
        (0.88, (0.410, 0.360, 0.268, 1.0)),
    ], -140, -480)
    rough_sand_dry = _map_range(micro_st, 0.0, 1.0, 0.78, 0.88, -140, -640)

    # (5) Wetland / Marsh (Alpha): dark damp peat pockets (Roughness 0.22..0.40) + golden-olive sedge tussocks
    col_marsh = _ramp4(fac_marsh, [
        (0.10, (0.020, 0.019, 0.012, 1.0)),   # Dark wet peat puddle
        (0.34, (0.036, 0.044, 0.018, 1.0)),   # Damp peat/moss edge
        (0.65, (0.072, 0.092, 0.028, 1.0)),   # Olive sedge tussocks
        (0.92, (0.142, 0.136, 0.044, 1.0)),   # Sunlit golden reed tips
    ], -140, -820)
    rough_marsh = _map_range(fac_marsh, 0.12, 0.62, 0.22, 0.88, -140, -980)

    # --- 3. Read 4-Channel RGBA `BiomeMask` Attribute ---
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "BiomeMask"
    attr.location = (-380, -1180)
    sep_m = nodes.new("ShaderNodeSeparateColor")
    sep_m.location = (-160, -1140)
    links.new(attr.outputs["Color"], sep_m.inputs["Color"])

    # Blend Color & Roughness in lockstep across all 5 biomes
    c1 = _mix_rgba(sep_m.outputs["Green"], col_meadow, col_forest, 180, 360)
    r1 = _mix_f(sep_m.outputs["Green"], rough_meadow, rough_forest, 180, 180)

    c2 = _mix_rgba(sep_m.outputs["Blue"], c1, col_sand_dry, 380, 260)
    r2 = _mix_f(sep_m.outputs["Blue"], r1, rough_sand_dry, 380, 80)

    c3 = _mix_rgba(sep_m.outputs["Red"], c2, col_urban, 580, 160)
    r3 = _mix_f(sep_m.outputs["Red"], r2, rough_urban, 580, -20)

    c4 = _mix_rgba(attr.outputs["Alpha"], c3, col_marsh, 760, 60)
    r4 = _mix_f(attr.outputs["Alpha"], r3, rough_marsh, 760, -120)

    # --- 4. Height-Driven Wet-to-Dry Coastal Band (ONLY right at actual water_z=-0.60m: Z = -0.58..-0.36m!) ---
    sep_pos = nodes.new("ShaderNodeSeparateXYZ")
    sep_pos.location = (-380, -1380)
    links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

    # Wet glistening shoreline factor: strictly near waterline Z=-0.60m (1.0 at Z<=-0.58m -> 0.0 by Z=-0.36m; NEVER wets Z=+0.14m dry parks!)
    wet_shore_f = _map_range(sep_pos.outputs["Z"], -0.58, -0.36, 1.0, 0.0, 260, -1320)
    # Underwater marine silt factor: strictly submerged Z <= -0.62m
    silt_f = _map_range(sep_pos.outputs["Z"], -0.82, -0.56, 1.0, 0.0, 260, -1480)

    col_wet_shore = _ramp4(micro_st, [
        (0.15, (0.048, 0.042, 0.032, 1.0)),
        (0.85, (0.098, 0.085, 0.064, 1.0)),
    ], 520, -1320)
    rough_wet_shore = _map_range(micro_st, 0.0, 1.0, 0.14, 0.30, 520, -1480)

    col_silt = nodes.new("ShaderNodeRGB")
    col_silt.location = (760, -1480)
    col_silt.outputs["Color"].default_value = (0.016, 0.026, 0.022, 1.0)

    c5 = _mix_rgba(wet_shore_f, c4, col_wet_shore, 960, 0)
    r5 = _mix_f(wet_shore_f, r4, rough_wet_shore, 960, -180)

    final_col = _mix_rgba(silt_f, c5, col_silt.outputs["Color"], 1140, 0)
    final_rough = _mix_f(silt_f, r5, 0.45, 1140, -180)

    # --- 4b. Soft Natural Distant Horizon Ring (Regional_32km beyond ~3.8km -> Baltic slate-woodland & skyline haze) ---
    if enable_horizon_haze:
        comb_xy = nodes.new("ShaderNodeCombineXYZ")
        comb_xy.location = (-160, -1620)
        links.new(sep_pos.outputs["X"], comb_xy.inputs["X"])
        links.new(sep_pos.outputs["Y"], comb_xy.inputs["Y"])
        comb_xy.inputs["Z"].default_value = 0.0

        v_len = nodes.new("ShaderNodeVectorMath")
        v_len.operation = "LENGTH"
        v_len.location = (40, -1620)
        links.new(comb_xy.outputs["Vector"], v_len.inputs[0])

        # Smooth aerial-perspective ramps strictly 0.0 inside R<=3.65km (leaves Krestovsky/Park300/Yuntolovo/Lakhta 100% untouched!)
        mr_wood = nodes.new("ShaderNodeMapRange")
        mr_wood.interpolation_type = "SMOOTHSTEP"
        mr_wood.clamp = True
        mr_wood.location = (260, -1620)
        mr_wood.inputs["From Min"].default_value = 3700.0
        mr_wood.inputs["From Max"].default_value = 7400.0
        mr_wood.inputs["To Min"].default_value = 0.0
        mr_wood.inputs["To Max"].default_value = 0.90
        links.new(v_len.outputs["Value"], mr_wood.inputs["Value"])

        mr_haze = nodes.new("ShaderNodeMapRange")
        mr_haze.interpolation_type = "SMOOTHSTEP"
        mr_haze.clamp = True
        mr_haze.location = (260, -1820)
        mr_haze.inputs["From Min"].default_value = 6800.0
        mr_haze.inputs["From Max"].default_value = 14800.0
        mr_haze.inputs["To Min"].default_value = 0.0
        mr_haze.inputs["To Max"].default_value = 0.92
        links.new(v_len.outputs["Value"], mr_haze.inputs["Value"])

        # Gate distant horizon haze to dry land above underwater marine silt
        land_gate = _map_range(sep_pos.outputs["Z"], -0.35, -0.05, 0.0, 1.0, 260, -2000)
        m_wood_g = nodes.new("ShaderNodeMath")
        m_wood_g.operation = "MULTIPLY"
        m_wood_g.location = (520, -1620)
        links.new(mr_wood.outputs["Result"], m_wood_g.inputs[0])
        links.new(land_gate, m_wood_g.inputs[1])

        m_haze_g = nodes.new("ShaderNodeMath")
        m_haze_g.operation = "MULTIPLY"
        m_haze_g.location = (520, -1820)
        links.new(mr_haze.outputs["Result"], m_haze_g.inputs[0])
        links.new(land_gate, m_haze_g.inputs[1])

        # Muted desaturated Baltic coastal woodland olive-slate (#3A4744 -> #4A5854 -> slate-urban flecks)
        col_dist_wood = _ramp4(macro_st, [
            (0.10, (0.042, 0.062, 0.057, 1.0)),  # Deep cool Baltic coastal pine-slate
            (0.52, (0.068, 0.097, 0.089, 1.0)),  # #4A5854 muted cool olive-slate woodland
            (0.90, (0.096, 0.112, 0.116, 1.0)),  # Soft distant St. Petersburg coastal slate
        ], 760, -1620)

        # Distant Baltic skyline haze (#5B6B74 -> #687782 cool blue-grey horizon dissolve)
        col_dist_haze = _ramp4(macro_st, [
            (0.15, (0.106, 0.140, 0.162, 1.0)),
            (0.85, (0.142, 0.188, 0.228, 1.0)),  # #687782 blue-grey coastal horizon haze
        ], 760, -1840)

        c6 = _mix_rgba(m_wood_g.outputs["Value"], final_col, col_dist_wood, 1220, -120)
        final_col = _mix_rgba(m_haze_g.outputs["Value"], c6, col_dist_haze, 1280, -240)
        final_rough = _mix_f(m_wood_g.outputs["Value"], final_rough, 0.98, 1240, -360)
        if "Specular IOR Level" in bsdf.inputs:
            spec_dist = _mix_f(m_wood_g.outputs["Value"], 0.28, 0.04, 1240, -520)
            links.new(spec_dist, bsdf.inputs["Specular IOR Level"])

    # --- 5. Chained 3-Layer OIDN-Resilient Multi-Scale Bump Stack (28m -> 3.5m -> 0.45m) ---
    n_bump_macro = _noise(0.036, 5.0, 0.62, 240, -680)  # 28m relief
    bump1 = nodes.new("ShaderNodeBump")
    bump1.location = (560, -680)
    bump1.inputs["Strength"].default_value = 0.22
    bump1.inputs["Distance"].default_value = 0.35
    links.new(n_bump_macro, bump1.inputs["Height"])

    bump2 = nodes.new("ShaderNodeBump")
    bump2.location = (820, -680)
    bump2.inputs["Strength"].default_value = 0.28
    bump2.inputs["Distance"].default_value = 0.14
    links.new(n_patch, bump2.inputs["Height"])
    links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])

    bump3 = nodes.new("ShaderNodeBump")
    bump3.location = (1080, -680)
    bump3.inputs["Strength"].default_value = 0.32
    bump3.inputs["Distance"].default_value = 0.05
    links.new(n_micro, bump3.inputs["Height"])
    links.new(bump2.outputs["Normal"], bump3.inputs["Normal"])

    links.new(final_col, bsdf.inputs["Base Color"])
    links.new(final_rough, bsdf.inputs["Roughness"])
    links.new(bump3.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _create_regional_mainland_material(name="Mat_Regional_Mainland_32km"):
    """Creates seamless 32km regional procedural PBR biome mainland material w/ distant Baltic horizon haze (zero TEX_IMAGE)."""
    return _create_procedural_biome_terrain_material(name, roughness=0.90, enable_horizon_haze=True)


def _create_ortho_material(name, img_path=None, roughness=0.88, blend_regional_edge=False):
    """Creates procedural PBR biome terrain shader (no raw satellite TEX_IMAGE projection)."""
    return _create_procedural_biome_terrain_material(name, roughness=roughness)


def _build_smooth_height_sampler(osm_data, wf_data=None):
    """
    Creates a fine Gaussian-smoothed coastal elevation sampler (32m base cells smoothed thrice)
    with explicit carving for `Лахтинский разлив`, `протока Бобылка`, `Лахтинская гавань`,
    and open Gulf water south/west of Olgino & Lakhta Peninsula while preserving Razliv/Yuntolovo
    marsh islands above water (`ENV_02` & `ENV_03` compliant).
    """
    cell_sz = 32.0
    geo_water = _extract_razliv_bobylka_and_islands(osm_data, wf_data)
    water_polys = geo_water["water_polys"]
    island_polys = geo_water["island_polys"]
    wetland_polys = geo_water["wetland_polys"]

    raw = {}

    def mark_pt(x, y, rad=2):
        if _signed_dist_peninsula(x, y) <= 4.0:
            return
        # Never raise Razliv/Bobylka water basin into dry ground unless on an island/wetland
        if _pt_in_poly_list(x, y, water_polys) and not (
            _pt_in_poly_list(x, y, island_polys) or _pt_in_poly_list(x, y, wetland_polys)
        ):
            return
        gx = int(math.floor(x / cell_sz))
        gy = int(math.floor(y / cell_sz))
        for dx in range(-rad, rad + 1):
            for dy in range(-rad, rad + 1):
                w = max(0.2, 1.0 - math.hypot(dx, dy) / (rad + 1.0))
                k = (gx + dx, gy + dy)
                if w > raw.get(k, 0.0):
                    raw[k] = w

    for b in osm_data.get("buildings", []):
        for x, y in b.get("outer_xy", []):
            mark_pt(x, y, rad=2)
    for p in osm_data.get("parks_vegetation", {}).get("polygons", []):
        if p.get("kind") in ("park", "garden", "wood", "forest", "grass", "recreation_ground", "scrub"):
            for x, y in p.get("outer_xy", []):
                mark_pt(x, y, rad=2)
    for r in osm_data.get("roads_bridges", []):
        if not r.get("bridge"):
            for x, y in r.get("pts_xy", []):
                mark_pt(x, y, rad=2)

    field = dict(raw)
    for _ in range(3):
        nxt = {}
        active = set(field.keys())
        for gx, gy in field:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    active.add((gx + dx, gy + dy))
        for gx, gy in active:
            acc = 0.0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    acc += field.get((gx + dx, gy + dy), 0.0)
            val = acc / 9.0
            if val > 0.015:
                nxt[(gx, gy)] = val
        field = nxt

    # Build smooth lagoon carving field for `Лахтинский разлив`, `Бобылка`, and `Лахтинская гавань`
    carve_raw = {}
    for gx in range(-24, 25):
        xc = (gx + 0.5) * cell_sz
        for gy in range(-7, 64):
            yc = (gy + 0.5) * cell_sz
            if _signed_dist_peninsula(xc, yc) <= 2.0:
                continue
            # Keep dry North mainland driveway (Высотная ул. / Драйвпарк) uncarved
            if xc < 205.0 and yc < 230.0:
                continue
            if _pt_in_poly_list(xc, yc, island_polys) or _pt_in_poly_list(xc, yc, wetland_polys):
                continue
            if _pt_in_poly_list(xc, yc, water_polys):
                carve_raw[(gx, gy)] = 1.0

    carve_field = dict(carve_raw)
    for _ in range(5):
        nxt_c = {}
        active_c = set(carve_field.keys())
        for gx, gy in carve_field:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    active_c.add((gx + dx, gy + dy))
        for gx, gy in active_c:
            acc = 0.0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    acc += carve_field.get((gx + dx, gy + dy), 0.0)
            val = acc / 9.0
            if val > 0.008:
                nxt_c[(gx, gy)] = val
        carve_field = nxt_c

    def _sample_grid(grid_map, x, y):
        fx = x / cell_sz - 0.5
        fy = y / cell_sz - 0.5
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        tx, ty = fx - ix, fy - iy
        w00 = grid_map.get((ix, iy), 0.0)
        w10 = grid_map.get((ix + 1, iy), 0.0)
        w01 = grid_map.get((ix, iy + 1), 0.0)
        w11 = grid_map.get((ix + 1, iy + 1), 0.0)
        return (1 - tx) * ((1 - ty) * w00 + ty * w01) + tx * ((1 - ty) * w10 + ty * w11)

    def sample_z(x, y, exclude_peninsula=True):
        w = _sample_grid(field, x, y)
        w_clamped = min(1.0, max(0.0, w * 1.45))
        # Gentle regional inland hill rise, smoothly kept at 0.0 across the entire Razliv basin + 300m rim
        # so shoreline quads slope cleanly from +0.14m down to -1.75m (ENV_03 dz <= 0.75m < 1.50m)
        r_raz = math.hypot((x - 40.0) / 860.0, (y - 1100.0) / 960.0)
        hill_scale = min(1.0, max(0.0, (r_raz - 1.05) / 0.55))
        hill_y = max(0.0, (y - 550.0) * 0.0045) * (0.5 - 0.5 * math.cos(math.pi * hill_scale))
        z_nat = -1.35 + w_clamped * 1.49 + hill_y

        # Carve ALL of `Лахтинский разлив` (X[-650..685], Y[355..1805]) + `Бобылка` + `Лахтинская гавань`
        # strictly down to Z <= -1.75m so 100% of the pear-shaped lagoon reflects the sky cleanly
        wc_raw = _sample_grid(carve_field, x, y)
        wc = min(1.0, max(0.0, wc_raw * 1.45))
        if wc > 0.0:
            z_nat = z_nat * (1.0 - wc) + (-1.75) * wc

        if not exclude_peninsula:
            return z_nat

        # Keep open Gulf of Finland south of seawall/KZ-2/NW breakwater (-1060 <= x <= 320, y < -15/-125)
        # and East Lakhta Harbor channel (200 <= x <= 335, y < 145) strictly submerged below water_z (-0.60m)
        water_mask = 1.0
        if -1060.0 <= x <= 320.0 and y < -15.0:
            y_top = -10.0 if x < -620.0 else -45.0
            y_ramp = 85.0
            t_y = min(1.0, max(0.0, (y_top - y) / y_ramp))
            t_x = 1.0
            if x < -980.0:
                t_x = min(1.0, max(0.0, (x - (-1060.0)) / 80.0))
            elif x > 260.0:
                t_x = min(1.0, max(0.0, (320.0 - x) / 60.0))
            water_mask *= 1.0 - (0.5 - 0.5 * math.cos(math.pi * t_y)) * (0.5 - 0.5 * math.cos(math.pi * t_x))
        if 200.0 <= x <= 335.0 and -180.0 <= y <= 175.0:
            t_ex = 1.0 if x <= 285.0 else min(1.0, max(0.0, (335.0 - x) / 50.0))
            t_ey = 1.0 if y <= 130.0 else min(1.0, max(0.0, (175.0 - y) / 45.0))
            water_mask *= 1.0 - (0.5 - 0.5 * math.cos(math.pi * t_ex)) * (0.5 - 0.5 * math.cos(math.pi * t_ey))

        # Taper far-west Olgino/Gulf corner of z16 smoothly below water south of coastal curve
        if x < -1400.0:
            y_sh = _northern_gulf_shore_y(x)
            if y < y_sh + 60.0:
                t_wg = min(1.0, max(0.0, (y_sh + 60.0 - y) / 160.0))
                t_wx = min(1.0, max(0.0, (-1400.0 - x) / 240.0))
                water_mask *= 1.0 - (0.5 - 0.5 * math.cos(math.pi * t_wg)) * (0.5 - 0.5 * math.cos(math.pi * t_wx))

        # Carve open Elagin Fairway bay (`Елагинский фарватер`) & Park 300-letiya offshore Gulf waters seamlessly below -0.60m
        # Eliminates 120m brown mud aprons around all 3 flagpoles, south of Piterland & inside Lakhta East Harbor inlet!
        el_carve = max(_elagin_bay_carve(x, y), _park300_shore_carve(x, y))
        if el_carve > 0.0:
            water_mask *= (1.0 - el_carve)

        z_nat = -1.35 + (z_nat - (-1.35)) * water_mask
        # On the dry North mainland rim (y >= 170, x <= 185), restore ground height promptly at y~210..220
        # so z18 stays >= -0.05m inside ENV_02 check box while staying -2.8m inside HERO_PENINSULA_POLY
        if y >= 170.0 and x <= 185.0:
            f_coast = _peninsula_feather_factor(x, y, sd_in=-3.0, sd_out=15.0)
        else:
            f_coast = _peninsula_feather_factor(x, y, sd_in=-5.0, sd_out=39.0)
        return -2.8 + f_coast * (z_nat - (-2.8))

    return sample_z


def _kotlin_height(x, y):
    dx = x - (-11800.0)
    dy = y - (-900.0)
    ca, sa = math.cos(math.radians(-12.0)), math.sin(math.radians(-12.0))
    rx = dx * ca + dy * sa
    ry = -dx * sa + dy * ca
    r = math.hypot(rx / 2350.0, ry / 480.0)
    if r >= 1.25:
        return 0.0
    if r <= 0.75:
        return 1.0
    t = (1.25 - r) / 0.50
    return 0.5 - 0.5 * math.cos(math.pi * t)


def _park300_shore_carve(x, y):
    """Returns 0..1 water-carve mask (Sprint 50) keeping deep blue Gulf of Finland water cleanly right up to
    Park 300-letiya's real golden sandy beach, Piterland waterfront & Lakhta East Harbor inlet:
    - Eliminates the 120m brown mud aprons protruding around all 3 offshore 179.5m flagpole islands!
    - Eliminates the 150m brown mud shoal south of Piterland (`X=1460..1850`)!
    - Carves the real deep-blue Lakhta East Lagoon channel between Lakhta Center & Lakhta Plaza / Smotrovaya!
    Uses smooth 68m cosine shoreline ramps so ENV_03 dz stays < 1.15m (< 1.50m) on every 20.4m z16 quad."""
    if x < 240.0 or x > 1920.0 or y > 165.0 or y < -1320.0:
        return 0.0
    m = 0.0

    # 1. Clean East Lakhta Lagoon / Harbor Channel (between Lakhta Peninsula X~235 and Lakhta Plaza / Smotrovaya X~440)
    if 240.0 <= x <= 520.0 and y <= 160.0:
        # West bank stays outside Hero Peninsula (X >= 250); east bank curves gently SE from (415, 110) -> (455, -80) -> (540, -250)
        if y >= -80.0:
            x_east = 415.0 + max(0.0, (110.0 - y) / 190.0) * 40.0
        else:
            x_east = 455.0 + min(1.0, max(0.0, (-80.0 - y) / 280.0)) * 135.0
        if x < x_east + 68.0:
            fy_in = 1.0 if y <= 92.0 else (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (160.0 - y) / 68.0))))
            fx_e = 1.0 if x <= x_east else (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (x_east + 68.0 - x) / 68.0))))
            fx_w = 1.0 if x >= 305.0 else (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (x - 240.0) / 65.0))))
            m = max(m, fx_w * fx_e * fy_in)

    # 2. Park 300-letiya Real Sandy Beach & Piterland Waterfront Shoreline Curve (X=450..1890)
    # Everything south of y_sh(x) smoothly transitions into deep dark-blue Gulf water (all 3 flagpole piers sit in clean open sea!)
    if 430.0 <= x <= 1900.0 and y <= -180.0:
        p300_pts = (
            (430.0, -200.0), (520.0, -295.0), (635.0, -405.0), (725.0, -478.0),
            (845.0, -542.0), (945.0, -562.0), (1085.0, -622.0), (1245.0, -708.0),
            (1385.0, -792.0), (1470.0, -828.0), (1625.0, -782.0), (1765.0, -762.0),
            (1900.0, -758.0),
        )
        y_sh = p300_pts[-1][1]
        for i in range(len(p300_pts) - 1):
            x0, y0 = p300_pts[i]
            x1, y1 = p300_pts[i + 1]
            if x0 <= x <= x1:
                t = (x - x0) / max(1e-6, x1 - x0)
                y_sh = y0 + t * (y1 - y0)
                break
        if y < y_sh + 68.0:
            fy = 1.0 if y <= y_sh else (0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (y_sh + 68.0 - y) / 68.0))))
            fx = 1.0
            if x < 498.0:
                fx = 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (x - 430.0) / 68.0)))
            elif x > 1832.0:
                fx = 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, (1900.0 - x) / 68.0)))
            m = max(m, fx * fy)

    return m


def _elagin_bay_carve(x, y):
    """Returns 0..1 water-carve mask calibrated 1-to-1 to St. Petersburg satellite imagery (Sprint 49):
    - Open Elagin Fairway bay (`Елагинский фарватер`) + deep wooded bay cove between Piterland/Tri Vetra & Mistral
    - Iconic 1.6km straight St. Petersburg Rowing Canal (`Гребной канал`, (2280,-1188) -> (3860,-1338))
    - Bolshaya Nevka & curved Srednyaya Nevka framing wide almond-shaped Elagin Island (ЦПКиО)
    - Real Malaya Nevka (`Река Малая Невка`) separating Krestovsky Island (Victory Park) from Petrovsky Island & Rechnoy Yacht Club!
    All boundaries use >= 68m smooth cosine ramps so ENV_03 dz stays < 1.15m (< 1.50m) on every 20.4m z16 quad."""
    if x < 1820.0 or x > 6920.0 or y < -2460.0 or y > -520.0:
        return 0.0
    m = 0.0

    # Curved real Primorsky north coastline w/ deep wooded bay cove between Tri Vetra (X<=2127, Y=-629) & Mistral (X>=2536, Y=-592)
    # Strictly south of small lakeside pavilion (X=2367..2413, Y=-549..-511)!
    def _prim_shore_y(px):
        if px <= 2090.0:
            t = max(0.0, (px - 1860.0) / 230.0)
            return -765.0 + 70.0 * t
        if px <= 2265.0:
            t = (px - 2090.0) / 175.0
            s = 0.5 - 0.5 * math.cos(math.pi * t)
            return -695.0 + 93.0 * s
        if px <= 2430.0:
            return -602.0
        if px <= 2575.0:
            t = (px - 2430.0) / 145.0
            s = 0.5 - 0.5 * math.cos(math.pi * t)
            return -602.0 - 38.0 * s
        if px <= 2820.0:
            t = (px - 2575.0) / 245.0
            return -640.0 - 22.0 * t
        if px <= 3360.0:
            t = (px - 2820.0) / 540.0
            return -662.0 + 12.0 * t
        return -650.0

    # 1. Open Elagin Fairway Bay (X=1850..3460) between sinuous Primorsky north shore & Krestovsky/Bychy south edge
    if 1820.0 <= x <= 3520.0 and y >= -1240.0:
        y_n_sh = _prim_shore_y(x)
        y_s_sh = -1145.0 if x < 2880.0 else (-1145.0 + min(1.0, (x - 2880.0) / 260.0) * 155.0)
        if y_s_sh - 72.0 <= y <= y_n_sh + 68.0:
            fx = 1.0
            if x < 1920.0:
                t = (x - 1820.0) / 100.0
                fx = 0.5 - 0.5 * math.cos(math.pi * t)
            elif x > 3380.0:
                t = (3520.0 - x) / 140.0
                fx = 0.5 - 0.5 * math.cos(math.pi * t)
            fy = 1.0
            if y > y_n_sh:
                t = max(0.0, min(1.0, (y_n_sh + 68.0 - y) / 68.0))
                fy = 0.5 - 0.5 * math.cos(math.pi * t)
            elif y < y_s_sh:
                t = max(0.0, min(1.0, (y - (y_s_sh - 72.0)) / 72.0))
                fy = 0.5 - 0.5 * math.cos(math.pi * t)
            m = max(m, fx * fy)

    # 2. Bolshaya Nevka, curved Srednyaya Nevka, 1.6km straight Rowing Canal & Malaya Nevka (Krestovsky <-> Petrovsky)
    def _seg_dist(px, py, pts):
        best = 1e9
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            vx, vy = bx - ax, by - ay
            d2 = max(1e-6, vx * vx + vy * vy)
            t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / d2))
            d = math.hypot(px - (ax + t * vx), py - (ay + t * vy))
            if d < best:
                best = d
        return best

    bn_pts = ((3340.0, -730.0), (4150.0, -705.0), (4950.0, -755.0), (5720.0, -1010.0), (6820.0, -1385.0))
    sn_pts = ((3340.0, -985.0), (3760.0, -1085.0), (4180.0, -1220.0), (4650.0, -1315.0), (5150.0, -1330.0), (5540.0, -1100.0), (5740.0, -1005.0))
    rc_pts = ((2280.0, -1188.0), (3860.0, -1338.0))
    mnk_pts = ((2020.0, -2060.0), (2650.0, -2090.0), (3280.0, -2140.0), (3920.0, -2200.0), (4550.0, -2260.0), (5250.0, -2220.0), (5950.0, -2050.0))
    # Malaya Nevka widens smoothly west of Rechnoy Yacht Club (108m -> 86m half-w over 400m cosine ramp -> ZERO z16 quad step!)
    t_mnk = max(0.0, min(1.0, (x - 2900.0) / 400.0))
    hw_mnk = 108.0 - 22.0 * (0.5 - 0.5 * math.cos(math.pi * t_mnk))
    for pts_r, hw_r, f_r in ((bn_pts, 80.0, 68.0), (sn_pts, 64.0, 68.0), (rc_pts, 46.0, 68.0), (mnk_pts, hw_mnk, 68.0)):
        d_r = _seg_dist(x, y, pts_r)
        if d_r < hw_r + f_r:
            if d_r <= hw_r:
                m = 1.0
            else:
                t = (hw_r + f_r - d_r) / f_r
                m = max(m, 0.5 - 0.5 * math.cos(math.pi * t))
    return m


def _regional_z_eval(x, y):
    """Shared analytical elevation model for 32km horizon & z16 outer perimeter feather."""
    land_f = 0.0
    y_n = _northern_gulf_shore_y(x)
    if y > y_n - 260.0 and x < 16500.0:
        t_n = min(1.0, max(0.0, (y - (y_n - 260.0)) / 360.0))
        land_f = max(land_f, 0.5 - 0.5 * math.cos(math.pi * t_n))

    x_e = 1760.0 if y >= -2200.0 else 1760.0 - min(4500.0, (-2200.0 - y) * 0.52)
    if x > x_e - 280.0 and y > -11500.0:
        t_e = min(1.0, max(0.0, (x - (x_e - 280.0)) / 380.0))
        land_f = max(land_f, 0.5 - 0.5 * math.cos(math.pi * t_e))

    y_s = -11400.0 - 1400.0 * math.sin(x / 5200.0)
    if y < y_s + 350.0:
        t_s = min(1.0, max(0.0, (y_s + 350.0 - y) / 550.0))
        land_f = max(land_f, 0.5 - 0.5 * math.cos(math.pi * t_s))

    land_f = max(land_f, _kotlin_height(x, y))
    # Carve open Elagin Fairway bay + Bolshaya/Srednyaya Nevka cleanly below Gulf water (Z=-0.60m)!
    el_c = _elagin_bay_carve(x, y)
    if el_c > 0.0:
        land_f *= (1.0 - el_c)

    # Zero undulations inside 2220m (keeps Olgino & Razliv untouched), gently rolling outside 2220m..2700m
    r_h = min(1.0, max(0.0, (max(abs(x), abs(y)) - 2220.0) / 480.0))
    s_h = 0.5 - 0.5 * math.cos(math.pi * r_h)
    # Flatten St. Petersburg Neva Delta (Elagin, Krestovsky, Petrovsky, Namyv VO, Vasilievsky, Petrogradskaya & Central SPb:
    # 1780<=x<=12800, -7600<=y<=-250, feathered cleanly over 350m outside) so the entire river delta sits at
    # authentic flat St. Petersburg coastal elevation z_land ~ 0.28m (zero sine-wave bumps clipping Malaya/Bolshaya/Srednyaya Nevka!).
    dk_x = max(0.0, 1780.0 - x, x - 12800.0)
    dk_y = max(0.0, -7600.0 - y, y - (-250.0))
    dk = math.hypot(dk_x, dk_y)
    t_kres = min(1.0, dk / 350.0)
    s_kres = 0.5 - 0.5 * math.cos(math.pi * t_kres)
    undul = s_h * s_kres * (
        1.6 * math.sin(x / 1800.0) * math.cos(y / 1700.0)
        + 0.9 * math.cos((x + y) / 950.0)
    )
    z_land = max(0.25, min(24.0, 0.28 + undul + max(0.0, (y - 550.0) * 0.0045)))
    return -2.2 + land_f * (z_land - (-2.2))


def build_macro_satellite_terrain(parent_col, georef, osm_data, z_sampler=None, wf_data=None, biome_sampler=None):
    """Builds 5km procedural PBR biome terrain with smooth coastal bathymetry and regional perimeter blend."""
    b16 = next(o["blender_bounds_m"] for o in georef["orthos"] if o["zoom"] == 16)
    x_min, x_max = b16["x_min"], b16["x_max"]
    y_min, y_max = b16["y_min"], b16["y_max"]

    if z_sampler is None:
        z_sampler = _build_smooth_height_sampler(osm_data, wf_data=wf_data)
    if biome_sampler is None:
        biome_sampler = _build_biome_mask_sampler(osm_data, wf_data=wf_data)
    nx, ny = 256, 256
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    grid_verts = []
    for iy in range(ny + 1):
        vy = iy / ny
        y = y_min + vy * (y_max - y_min)
        row = []
        for ix in range(nx + 1):
            ux = ix / nx
            x = x_min + ux * (x_max - x_min)
            z_base = z_sampler(x, y, exclude_peninsula=True)
            d_box = max(max(x - 618.0, -545.0 - x), max(y - 574.0, -588.0 - y))
            if d_box <= -140.0:
                z = -2.2
            elif d_box < 0.0:
                t_b = (d_box + 140.0) / 140.0
                z = -2.2 + t_b * (z_base - (-2.2))
            else:
                z = z_base

            # Wide 400m outer feather band matching exact Lakhta_Regional_Mainland_32km elevation & slope
            d_edge = min(x - x_min, x_max - x, y - y_min, y_max - y)
            if d_edge < 400.0:
                t_e = min(1.0, max(0.0, (400.0 - d_edge) / 400.0))
                s_e = t_e * t_e * (3.0 - 2.0 * t_e)
                z_reg = _regional_z_eval(x, y)
                z = z * (1.0 - s_e) + z_reg * s_e
                if d_edge < 55.0:
                    t_dip = (55.0 - max(0.0, d_edge)) / 55.0
                    z -= 0.22 * (t_dip * t_dip)
            row.append(bm.verts.new((x, y, z)))
        grid_verts.append(row)

    for iy in range(ny):
        for ix in range(nx):
            v0 = grid_verts[iy][ix]
            v1 = grid_verts[iy][ix + 1]
            v2 = grid_verts[iy + 1][ix + 1]
            v3 = grid_verts[iy + 1][ix]
            face = bm.faces.new((v0, v1, v2, v3))
            u0, u1 = ix / nx, (ix + 1) / nx
            v0_t, v1_t = iy / ny, (iy + 1) / ny
            uvs = [(u0, v0_t), (u1, v0_t), (u1, v1_t), (u0, v1_t)]
            for loop, uv in zip(face.loops, uvs):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("Mesh_Lakhta_Macro_Ortho_z16")
    bm.to_mesh(mesh)
    bm.free()
    _apply_biome_vertex_colors(mesh, biome_sampler)

    mat_z16 = _create_procedural_biome_terrain_material("Mat_Satellite_Ortho_z16", roughness=0.90)
    mesh.materials.append(mat_z16)
    obj = bpy.data.objects.new("Lakhta_Satellite_Terrain_5km_z16", mesh)
    parent_col.objects.link(obj)
    obj["stage"] = 1
    return obj


def build_mid_peninsula_ortho(parent_col, georef, osm_data, z_sampler=None, wf_data=None, biome_sampler=None):
    """Builds 1.15km procedural PBR biome mesh around Park 300-letiya & KZS outside hero peninsula pit."""
    b18 = next(o["blender_bounds_m"] for o in georef["orthos"] if o["zoom"] == 18)
    x_min, x_max = b18["x_min"], b18["x_max"]
    y_min, y_max = b18["y_min"], b18["y_max"]

    if z_sampler is None:
        z_sampler = _build_smooth_height_sampler(osm_data, wf_data=wf_data)
    if biome_sampler is None:
        biome_sampler = _build_biome_mask_sampler(osm_data, wf_data=wf_data)
    geo_water = _extract_razliv_bobylka_and_islands(osm_data, wf_data)
    bobylka_water_polys = geo_water["water_polys"]
    bobylka_island_polys = geo_water["island_polys"] + geo_water["wetland_polys"]
    nx, ny = 160, 160
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    grid_verts = []
    for iy in range(ny + 1):
        vy = iy / ny
        y = y_min + vy * (y_max - y_min)
        row = []
        for ix in range(nx + 1):
            ux = ix / nx
            x = x_min + ux * (x_max - x_min)
            z = z_sampler(x, y, exclude_peninsula=True) - 0.04
            # Depress submerged Bobylka channel-bed vertices cleanly below Razliv/Bobylka water (Z=-0.55m)
            # without touching dry canal banks, roads, islands, or the granite peninsula embankment
            if (
                20.0 <= x <= 210.0
                and 170.0 <= y <= 245.0
                and _pt_in_poly_list(x, y, bobylka_water_polys)
                and not _pt_in_poly_list(x, y, bobylka_island_polys)
            ):
                sd_pen = _signed_dist_peninsula(x, y)
                if sd_pen >= 2.0:
                    t_bob = min(1.0, max(0.0, (sd_pen - 2.0) / 8.0))
                    s_bob = 0.5 - 0.5 * math.cos(math.pi * t_bob)
                    z = z * (1.0 - s_bob) + min(z, -1.10) * s_bob
            row.append(bm.verts.new((x, y, z)))
        grid_verts.append(row)

    for iy in range(ny):
        for ix in range(nx):
            v0 = grid_verts[iy][ix]
            v1 = grid_verts[iy][ix + 1]
            v2 = grid_verts[iy + 1][ix + 1]
            v3 = grid_verts[iy + 1][ix]
            face = bm.faces.new((v0, v1, v2, v3))
            u0, u1 = ix / nx, (ix + 1) / nx
            v0_t, v1_t = iy / ny, (iy + 1) / ny
            for loop, uv in zip(face.loops, [(u0, v0_t), (u1, v0_t), (u1, v1_t), (u0, v1_t)]):
                loop[uv_layer].uv = uv

    mesh = bpy.data.meshes.new("Mesh_Lakhta_Mid_Ortho_z18")
    bm.to_mesh(mesh)
    bm.free()
    _apply_biome_vertex_colors(mesh, biome_sampler)

    mat_z18 = _create_procedural_biome_terrain_material("Mat_Satellite_Ortho_z18", roughness=0.86)
    mesh.materials.append(mat_z18)
    obj = bpy.data.objects.new("Lakhta_Satellite_Peninsula_30cm_z18", mesh)
    parent_col.objects.link(obj)
    obj["stage"] = 1
    return obj


def build_regional_horizon_terrain_32km(parent_col, osm_data, mats, z_sampler=None, biome_sampler=None, b16_bounds=None):
    """
    Eliminates the sharp 5km square Esri terrain cutoff by constructing a continuous
    32km x 32km (+/-16km) coastal & Karelian/Neva Bay terrain mesh:
    - Northern Gulf shore curving past Olgino -> Lisiy Nos -> Sestroretsk
    - Karelian Isthmus rolling boreal forest landmass N/NE
    - St. Petersburg mainland & Vasilievsky `Намыв ВО` E/SE
    - Kotlin / Kronstadt Island silhouette (`-14.2..-9.6km`) & Southern Gulf shore (`-11.5..-16km`)
    """
    half_ext = 16000.0
    n = 240
    bx0, bx1, by0, by1 = b16_bounds if b16_bounds is not None else (-2684.89, 2527.958, -2648.432, 2555.711)

    def _remap(u):
        s = -1.0 if u < 0.0 else 1.0
        a = abs(u)
        return s * (0.18 * a + 0.82 * (a ** 2.35)) * half_ext

    coords = [_remap(-1.0 + 2.0 * (i / n)) for i in range(n + 1)]

    def _regional_z(x, y):
        z_target = _regional_z_eval(x, y)
        # Inward distance inside b16 rectangle (>0 inside z16, <=0 outside z16)
        d_edge = min(x - bx0, bx1 - x, y - by0, by1 - y)
        if d_edge >= 360.0:
            return -2.8
        if d_edge > 55.0:
            t_sk = (360.0 - d_edge) / 305.0
            s_sk = 0.5 - 0.5 * math.cos(math.pi * t_sk)
            return -2.8 + s_sk * ((z_target - 0.14) - (-2.8))
        if d_edge > 0.0:
            t_join = (55.0 - d_edge) / 55.0
            s_join = t_join * t_join * (3.0 - 2.0 * t_join)
            return (z_target - 0.14) + s_join * 0.14
        return z_target

    bm = bmesh.new()
    grid = []
    for y in coords:
        row = [bm.verts.new((x, y, _regional_z(x, y))) for x in coords]
        grid.append(row)

    for iy in range(n):
        for ix in range(n):
            bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))

    mat_reg = _create_regional_mainland_material("Mat_Regional_Mainland_32km")
    obj = _finalize_bmesh_obj(
        bm, "Mesh_Lakhta_Regional_Mainland_32km", "Lakhta_Regional_Mainland_32km",
        parent_col, [mat_reg], stage=1,
    )
    if obj and biome_sampler is not None:
        _apply_biome_vertex_colors(obj.data, biome_sampler)
    return obj


def _create_marsh_island_material(name="Mat_Yuntolovo_Marsh_Ground"):
    """
    Flagship World-Space PBR Yuntolovo wetland island shader (ZERO `TEX_IMAGE`):
    - World-Z wet peat/mud shoreline collar (Z < -0.18m: dark glistening peat Roughness 0.18..0.32)
    - Damp olive reed-bed skirt (Z = -0.18..+0.08m)
    - Mottled golden-olive sedge & moss tussocks + dark peat pockets above +0.08m (Roughness 0.72..0.92)
    - Chained 2-layer Bump (3.0m tussock mounds + 0.42m reed/moss grain).
    """
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (1180, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (860, 0)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.30

    geom = nodes.new("ShaderNodeNewGeometry"); geom.location = (-1040, 0)
    sep_z = nodes.new("ShaderNodeSeparateXYZ"); sep_z.location = (-780, -340)
    links.new(geom.outputs["Position"], sep_z.inputs["Vector"])

    # Multi-scale tussock + micro peat/reed drivers
    vor_tuss = nodes.new("ShaderNodeTexVoronoi"); vor_tuss.location = (-780, 240)
    vor_tuss.feature = "F1"
    vor_tuss.inputs["Scale"].default_value = 0.11  # ~9m sedge tussock/peat pockets
    links.new(geom.outputs["Position"], vor_tuss.inputs["Vector"])

    n_med = nodes.new("ShaderNodeTexNoise"); n_med.location = (-780, 40)
    n_med.inputs["Scale"].default_value = 0.32
    n_med.inputs["Detail"].default_value = 6.0
    n_med.inputs["Roughness"].default_value = 0.68
    links.new(geom.outputs["Position"], n_med.inputs["Vector"])

    n_mic = nodes.new("ShaderNodeTexNoise"); n_mic.location = (-780, -140)
    n_mic.inputs["Scale"].default_value = 2.4
    n_mic.inputs["Detail"].default_value = 8.0
    n_mic.inputs["Roughness"].default_value = 0.74
    links.new(geom.outputs["Position"], n_mic.inputs["Vector"])

    mx_t = nodes.new("ShaderNodeMix"); mx_t.data_type = "FLOAT"; mx_t.location = (-520, 140)
    mx_t.inputs["Factor"].default_value = 0.46
    links.new(vor_tuss.outputs["Distance"], mx_t.inputs["A"])
    links.new(n_med.outputs["Fac"], mx_t.inputs["B"])

    mr_t = nodes.new("ShaderNodeMapRange"); mr_t.clamp = True; mr_t.location = (-320, 140)
    mr_t.inputs["From Min"].default_value = 0.18
    mr_t.inputs["From Max"].default_value = 0.78
    mr_t.inputs["To Min"].default_value = 0.0
    mr_t.inputs["To Max"].default_value = 1.0
    links.new(mx_t.outputs["Result"], mr_t.inputs["Value"])

    # Upper marsh sedge & peat tussock color + roughness
    ramp_top = nodes.new("ShaderNodeValToRGB"); ramp_top.location = (-80, 220)
    el = ramp_top.color_ramp.elements
    el[0].position = 0.08; el[0].color = (0.022, 0.020, 0.012, 1.0)   # Damp peat pocket
    el[1].position = 0.92; el[1].color = (0.145, 0.138, 0.044, 1.0)   # Golden reed crown
    m1 = ramp_top.color_ramp.elements.new(0.36); m1.color = (0.042, 0.062, 0.022, 1.0)
    m2 = ramp_top.color_ramp.elements.new(0.68); m2.color = (0.082, 0.104, 0.032, 1.0)
    links.new(mr_t.outputs["Result"], ramp_top.inputs["Fac"])

    mr_r_top = nodes.new("ShaderNodeMapRange"); mr_r_top.clamp = True; mr_r_top.location = (-80, -40)
    mr_r_top.inputs["From Min"].default_value = 0.10
    mr_r_top.inputs["From Max"].default_value = 0.55
    mr_r_top.inputs["To Min"].default_value = 0.26
    mr_r_top.inputs["To Max"].default_value = 0.90
    links.new(mr_t.outputs["Result"], mr_r_top.inputs["Value"])

    # Shoreline wet peat/mud rim (Z <= -0.18m glistening dark mud, smoothly fading to dry sedge by Z = +0.10m)
    mr_rim = nodes.new("ShaderNodeMapRange"); mr_rim.clamp = True; mr_rim.location = (-440, -340)
    mr_rim.inputs["From Min"].default_value = -0.34
    mr_rim.inputs["From Max"].default_value = 0.10
    mr_rim.inputs["To Min"].default_value = 1.0
    mr_rim.inputs["To Max"].default_value = 0.0
    links.new(sep_z.outputs["Z"], mr_rim.inputs["Value"])

    wet_mud = nodes.new("ShaderNodeRGB"); wet_mud.location = (-80, -240)
    wet_mud.outputs["Color"].default_value = (0.020, 0.019, 0.013, 1.0)

    mr_r_wet = nodes.new("ShaderNodeMapRange"); mr_r_wet.clamp = True; mr_r_wet.location = (-80, -400)
    mr_r_wet.inputs["From Min"].default_value = 0.25
    mr_r_wet.inputs["From Max"].default_value = 0.75
    mr_r_wet.inputs["To Min"].default_value = 0.18
    mr_r_wet.inputs["To Max"].default_value = 0.34
    links.new(n_mic.outputs["Fac"], mr_r_wet.inputs["Value"])

    mix_col = nodes.new("ShaderNodeMix"); mix_col.data_type = "RGBA"; mix_col.clamp_factor = True; mix_col.location = (380, 140)
    links.new(mr_rim.outputs["Result"], mix_col.inputs["Factor"])
    links.new(ramp_top.outputs["Color"], mix_col.inputs["A"])
    links.new(wet_mud.outputs["Color"], mix_col.inputs["B"])

    mix_r = nodes.new("ShaderNodeMix"); mix_r.data_type = "FLOAT"; mix_r.clamp_factor = True; mix_r.location = (380, -80)
    links.new(mr_rim.outputs["Result"], mix_r.inputs["Factor"])
    links.new(mr_r_top.outputs["Result"], mix_r.inputs["A"])
    links.new(mr_r_wet.outputs["Result"], mix_r.inputs["B"])

    bump1 = nodes.new("ShaderNodeBump"); bump1.location = (320, -320)
    bump1.inputs["Strength"].default_value = 0.30
    bump1.inputs["Distance"].default_value = 0.18
    links.new(n_med.outputs["Fac"], bump1.inputs["Height"])

    bump2 = nodes.new("ShaderNodeBump"); bump2.location = (580, -320)
    bump2.inputs["Strength"].default_value = 0.32
    bump2.inputs["Distance"].default_value = 0.06
    links.new(n_mic.outputs["Fac"], bump2.inputs["Height"])
    links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])

    links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(mix_r.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_marsh_mound_pad(bm, pts, z_peak=0.28, z_edge=-0.72, inset_m=10.5, mat_index=0):
    """
    Creates an organic multi-ring tapered wetland island with subdivided shoreline chords,
    subtle natural wobble, wet mud/peat waterline collar, damp reed shoulder, and undulating
    sedge plateau — zero flat sharp geometric cutouts against Razliv water (`Z=-0.55m`).
    """
    if len(pts) < 3:
        return
    clean = list(pts)
    if len(clean) >= 4 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 0.1:
        clean = clean[:-1]
    if len(clean) < 3:
        return

    # Subdivide long straight OSM boundary chords (<= 14m) with subtle deterministic organic wobble
    sub = []
    n_raw = len(clean)
    for i in range(n_raw):
        x0, y0 = clean[i]
        x1, y1 = clean[(i + 1) % n_raw]
        d = math.hypot(x1 - x0, y1 - y0)
        n_s = max(1, int(math.ceil(d / 14.0)))
        nx_e, ny_e = (-(y1 - y0) / max(1e-4, d)), ((x1 - x0) / max(1e-4, d))
        for k in range(n_s):
            t = k / n_s
            px = x0 + (x1 - x0) * t
            py = y0 + (y1 - y0) * t
            if k > 0:
                wob = 1.6 * math.sin(px * 0.09 + py * 0.07) * math.cos(px * 0.05 - py * 0.11)
                px += nx_e * wob
                py += ny_e * wob
            sub.append((px, py))

    cx = sum(p[0] for p in sub) / len(sub)
    cy = sum(p[1] for p in sub) / len(sub)

    def _inset_ring(ring_pts, dist_m, frac_cap):
        out_r = []
        for px, py in ring_pts:
            dx, dy = cx - px, cy - py
            ln = max(1.0, math.hypot(dx, dy))
            step_in = min(dist_m, ln * frac_cap)
            out_r.append((px + (dx / ln) * step_in, py + (dy / ln) * step_in))
        return out_r

    ring_wet = _inset_ring(sub, min(3.8, inset_m * 0.36), 0.18)
    ring_top = _inset_ring(sub, inset_m, 0.44)

    try:
        import mathutils.geometry as _mg
        vo = [bm.verts.new((px, py, z_edge)) for px, py in sub]
        vw = [
            bm.verts.new((px, py, -0.36 + 0.05 * math.sin(px * 0.06 + py * 0.05)))
            for px, py in ring_wet
        ]
        vi = [
            bm.verts.new((px, py, z_peak + 0.07 * math.sin(px * 0.045) * math.cos(py * 0.045)))
            for px, py in ring_top
        ]
        n = len(sub)
        for i in range(n):
            inext = (i + 1) % n
            f1 = bm.faces.new((vo[i], vo[inext], vw[inext], vw[i]))
            f1.material_index = mat_index
            f2 = bm.faces.new((vw[i], vw[inext], vi[inext], vi[i]))
            f2.material_index = mat_index
        if n > 4:
            tris = _mg.tessellate_polygon([[Vector((px, py, 0.0)) for px, py in ring_top]])
            if tris:
                for tri in tris:
                    ft = bm.faces.new((vi[tri[0]], vi[tri[1]], vi[tri[2]]))
                    ft.material_index = mat_index
                return
        ft = bm.faces.new(vi)
        ft.material_index = mat_index
    except Exception:
        pass


def build_razliv_and_bobylka_water(parent_col, osm_data, wf_data, mats):
    """
    Constructs true reflective water for `озеро Лахтинский Разлив`, `протока Бобылка`, and
    `Лахтинская гавань` (`Lakhta_Razliv_And_Bobylka_Water` at Z=-0.55m using `Mat_Razliv_Water`)
    plus organic mounded dark-olive sedge/reed marsh islands (`Lakhta_Yuntolovo_Wetland_Islands`).
    """
    geo_water = _extract_razliv_bobylka_and_islands(osm_data, wf_data)
    water_polys = geo_water["water_polys"]
    island_polys = geo_water["island_polys"]
    wetland_polys = geo_water["wetland_polys"]

    mat_razliv = _resolve_mat(
        mats, ["razliv_water", "water_gulf"], "Fallback_Razliv_Water",
        (0.03, 0.085, 0.080, 1.0), roughness=0.08,
    )
    mat_marsh = _create_marsh_island_material("Mat_Yuntolovo_Marsh_Ground")

    # 1. Fine 14m grid tessellating all of Razliv (`rel/1198678`) + Bobylka + Havan cleanly outside HERO_PENINSULA_POLY
    x0, x1 = -700.0, 740.0
    y0, y1 = -220.0, 1980.0
    step = 14.0
    nx = int(math.ceil((x1 - x0) / step))
    ny = int(math.ceil((y1 - y0) / step))

    xs = [x0 + i * step for i in range(nx + 1)]
    ys = [y0 + j * step for j in range(ny + 1)]

    in_water = [[False] * (nx + 1) for _ in range(ny + 1)]
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            if _signed_dist_peninsula(x, y) <= -1.0:
                continue
            if _pt_in_poly_list(x, y, water_polys):
                in_water[j][i] = True

    bm_w = bmesh.new()
    v_cache = {}

    def _get_w_vert(i, j):
        k = (i, j)
        v = v_cache.get(k)
        if v is None:
            v = bm_w.verts.new((xs[i], ys[j], -0.55))
            v_cache[k] = v
        return v

    for j in range(ny):
        for i in range(nx):
            hits = (
                in_water[j][i] + in_water[j][i + 1]
                + in_water[j + 1][i + 1] + in_water[j + 1][i]
            )
            if hits == 0:
                continue
            cx = 0.5 * (xs[i] + xs[i + 1])
            cy = 0.5 * (ys[j] + ys[j + 1])
            if _signed_dist_peninsula(cx, cy) <= 1.5:
                continue
            if hits >= 2 or _pt_in_poly_list(cx, cy, water_polys):
                bm_w.faces.new((
                    _get_w_vert(i, j), _get_w_vert(i + 1, j),
                    _get_w_vert(i + 1, j + 1), _get_w_vert(i, j + 1),
                ))

    created = []
    water_obj = _finalize_bmesh_obj(
        bm_w, "Mesh_Lakhta_Razliv_And_Bobylka_Water", "Lakhta_Razliv_And_Bobylka_Water",
        parent_col, [mat_razliv], stage=1,
    )
    if water_obj:
        created.append(water_obj)

    # 2. Yuntolovo Reserve mounded dark-olive marsh islands & Razliv inner reed islands
    bm_isl = bmesh.new()
    for poly, _bb in island_polys:
        _add_marsh_mound_pad(bm_isl, poly, z_peak=0.34, z_edge=-0.62, inset_m=8.0, mat_index=0)
    for poly, _bb in wetland_polys:
        _add_marsh_mound_pad(bm_isl, poly, z_peak=0.20, z_edge=-0.62, inset_m=10.0, mat_index=0)

    isl_obj = _finalize_bmesh_obj(
        bm_isl, "Mesh_Lakhta_Yuntolovo_Wetland_Islands", "Lakhta_Yuntolovo_Wetland_Islands",
        parent_col, [mat_marsh], stage=1,
    )
    if isl_obj:
        created.append(isl_obj)

    return created


def _create_foliage_material(name, col_dark, col_mid, col_light):
    """
    Standalone backlit procedural botanical foliage shader (ZERO `TEX_IMAGE`):
    multi-scale Voronoi/Noise leaf-blade variation, real Translucent BSDF (0.26) for
    warm sunlit canopy glow, leaf-vein micro-bump, and subtle organic edge dapple alpha.
    """
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (960, 0)
    mix_tr = nodes.new("ShaderNodeMixShader"); mix_tr.location = (740, 40)
    mix_tr.inputs["Fac"].default_value = 0.25

    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (380, 140)
    bsdf.inputs["Roughness"].default_value = 0.56
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.26

    transl = nodes.new("ShaderNodeBsdfTranslucent"); transl.location = (380, -180)

    geom = nodes.new("ShaderNodeNewGeometry"); geom.location = (-860, 0)
    n_macro = nodes.new("ShaderNodeTexNoise"); n_macro.location = (-600, 180)
    n_macro.inputs["Scale"].default_value = 1.4
    n_macro.inputs["Detail"].default_value = 5.0
    n_macro.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], n_macro.inputs["Vector"])

    vor_leaf = nodes.new("ShaderNodeTexVoronoi"); vor_leaf.location = (-600, -40)
    vor_leaf.feature = "F1"
    vor_leaf.inputs["Scale"].default_value = 16.0
    vor_leaf.inputs["Randomness"].default_value = 0.92
    links.new(geom.outputs["Position"], vor_leaf.inputs["Vector"])

    mx_f = nodes.new("ShaderNodeMix"); mx_f.data_type = "FLOAT"; mx_f.location = (-360, 100)
    mx_f.inputs["Factor"].default_value = 0.45
    links.new(n_macro.outputs["Fac"], mx_f.inputs["A"])
    links.new(vor_leaf.outputs["Distance"], mx_f.inputs["B"])

    ramp = nodes.new("ShaderNodeValToRGB"); ramp.location = (-100, 160)
    elems = ramp.color_ramp.elements
    elems[0].position = 0.20; elems[0].color = col_dark
    elems[1].position = 0.82; elems[1].color = col_light
    mid = ramp.color_ramp.elements.new(0.50); mid.color = col_mid
    links.new(mx_f.outputs["Result"], ramp.inputs["Fac"])

    # Warm sunlit backlit tint for Translucent BSDF
    hsv = nodes.new("ShaderNodeHueSaturation"); hsv.location = (160, -160)
    hsv.inputs["Saturation"].default_value = 1.15
    hsv.inputs["Value"].default_value = 1.35
    links.new(ramp.outputs["Color"], hsv.inputs["Color"])

    # Crisp organic leaf-cluster perforation alpha (breaks cards into feathery leafy edges)
    n_cut = nodes.new("ShaderNodeTexNoise"); n_cut.location = (-360, -340)
    n_cut.inputs["Scale"].default_value = 14.0
    n_cut.inputs["Detail"].default_value = 6.0
    n_cut.inputs["Roughness"].default_value = 0.65
    links.new(geom.outputs["Position"], n_cut.inputs["Vector"])

    mx_cut = nodes.new("ShaderNodeMix"); mx_cut.data_type = "FLOAT"; mx_cut.location = (-140, -340)
    mx_cut.inputs["Factor"].default_value = 0.52
    links.new(vor_leaf.outputs["Distance"], mx_cut.inputs["A"])
    links.new(n_cut.outputs["Fac"], mx_cut.inputs["B"])

    mr_alpha = nodes.new("ShaderNodeMapRange"); mr_alpha.clamp = True; mr_alpha.location = (80, -340)
    mr_alpha.inputs["From Min"].default_value = 0.56
    mr_alpha.inputs["From Max"].default_value = 0.72
    mr_alpha.inputs["To Min"].default_value = 1.0
    mr_alpha.inputs["To Max"].default_value = 0.0
    links.new(mx_cut.outputs["Result"], mr_alpha.inputs["Value"])

    bump = nodes.new("ShaderNodeBump"); bump.location = (140, -20)
    bump.inputs["Strength"].default_value = 0.42
    bump.inputs["Distance"].default_value = 0.05
    links.new(vor_leaf.outputs["Distance"], bump.inputs["Height"])

    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(mr_alpha.outputs["Result"], bsdf.inputs["Alpha"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(hsv.outputs["Color"], transl.inputs["Color"])
    links.new(bump.outputs["Normal"], transl.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], mix_tr.inputs[1])
    links.new(transl.outputs["BSDF"], mix_tr.inputs[2])
    links.new(mix_tr.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_boreal_forest_and_wetlands(parent_col, osm_data, wf_data, mats, z_sampler=None):
    """
    Populates dense 3D boreal pine, birch, alder & wetland reed clusters across:
    - `Юнтоловский заказник` marsh islands and northern Razliv shoreline
    - Olgino woods (`X < 0, Y > 350`) and Northern Gulf coastal belt out to +/-6.5km
    - Park 300-letiya and Lakhta shore groves (strictly avoiding roads, rails, buildings & water)
    """
    mat_bark = _resolve_mat(
        mats, ["tree_trunk_bark", "visitor_wood_slat", "embankment"],
        "Fallback_Boreal_Bark", (0.28, 0.19, 0.13, 1.0), roughness=0.88,
    )
    mat_birch_bark = _resolve_mat(
        mats, ["nordic_birch_bark", "visitor_white_sculpt", "podium"],
        "Fallback_Nordic_Birch_Bark", (0.82, 0.80, 0.76, 1.0), roughness=0.74,
    )
    mat_canopy = _resolve_mat(
        mats, ["yuntolovo_forest_canopy", "baltic_pine_foliage", "foliage_pine"],
        "Mat_Fallback_Yuntolovo_Canopy", (0.05, 0.13, 0.04, 1.0), roughness=0.78,
    )
    if "Fallback" in mat_canopy.name:
        mat_canopy = _create_foliage_material(
            "Mat_Lakhta_Yuntolovo_Canopy_Fallback",
            (0.025, 0.068, 0.022, 1.0), (0.058, 0.135, 0.042, 1.0), (0.115, 0.210, 0.064, 1.0),
        )
    mat_pine = _resolve_mat(
        mats, ["baltic_pine_foliage", "foliage_pine", "park300_pine"], "Mat_Fallback_Baltic_Pine_Foliage",
        (0.05, 0.14, 0.05, 1.0), roughness=0.62,
    )
    if "Fallback" in mat_pine.name:
        mat_pine = _create_foliage_material(
            "Mat_Lakhta_Boreal_Pine_Foliage",
            (0.04, 0.11, 0.04, 1.0), (0.08, 0.19, 0.07, 1.0), (0.14, 0.26, 0.11, 1.0),
        )
    mat_birch = _resolve_mat(
        mats, ["baltic_birch_foliage", "foliage_birch", "park300_birch", "foliage_park"], "Mat_Fallback_Baltic_Birch_Foliage",
        (0.16, 0.30, 0.09, 1.0), roughness=0.58,
    )
    if "Fallback" in mat_birch.name:
        mat_birch = _create_foliage_material(
            "Mat_Lakhta_Boreal_Birch_Foliage",
            (0.09, 0.20, 0.05, 1.0), (0.18, 0.33, 0.09, 1.0), (0.28, 0.43, 0.13, 1.0),
        )
    mat_reed = _resolve_mat(
        mats, ["wetland_reed_foliage"], "Mat_Fallback_Wetland_Reed",
        (0.24, 0.29, 0.11, 1.0), roughness=0.86,
    )

    geo_water = _extract_razliv_bobylka_and_islands(osm_data, wf_data)
    water_polys = geo_water["water_polys"]
    island_polys = geo_water["island_polys"]
    wetland_polys = geo_water["wetland_polys"]

    # Build lightweight spatial blocklists for buildings & road segments so trees never grow on roads/roofs
    bldg_boxes = []
    for b in osm_data.get("buildings", []):
        pts = b.get("outer_xy") or []
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        bldg_boxes.append((min(xs) - 3.5, max(xs) + 3.5, min(ys) - 3.5, max(ys) + 3.5))

    road_pts = []
    for r in osm_data.get("roads_bridges", []):
        pts = r.get("pts_xy") or []
        for idx in range(len(pts)):
            p0 = pts[idx]
            if -3000.0 <= p0[0] <= 3000.0 and -2000.0 <= p0[1] <= 3000.0:
                road_pts.append(p0)
            if idx + 1 < len(pts):
                p1 = pts[idx + 1]
                seg_l = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                if seg_l > 12.0 and (-3100.0 <= p0[0] <= 3100.0 or -3100.0 <= p1[0] <= 3100.0):
                    n_sub = min(40, int(seg_l / 10.0))
                    for si in range(1, n_sub):
                        tf = si / n_sub
                        mx = p0[0] + (p1[0] - p0[0]) * tf
                        my = p0[1] + (p1[1] - p0[1]) * tf
                        if -3000.0 <= mx <= 3000.0 and -2000.0 <= my <= 3000.0:
                            road_pts.append((mx, my))
    road_cell = {}
    rcell = 24.0
    for px, py in road_pts:
        road_cell.setdefault((int(math.floor(px / rcell)), int(math.floor(py / rcell))), []).append((px, py))

    bldg_cell = {}
    bcell = 60.0
    for bx0, bx1, by0, by1 in bldg_boxes:
        for gx in range(int(math.floor(bx0 / bcell)), int(math.floor(bx1 / bcell)) + 1):
            for gy in range(int(math.floor(by0 / bcell)), int(math.floor(by1 / bcell)) + 1):
                bldg_cell.setdefault((gx, gy), []).append((bx0, bx1, by0, by1))

    def _is_clear_land(x, y, road_clear_sq=256.0):
        if _in_hero_peninsula(x, y, margin=12.0):
            return False
        if -980.0 <= x <= -245.0 and -520.0 <= y <= 220.0:
            # Keep KZ-2, E-W/N-S viaducts, TPK utility yard & NW breakwater marina clear
            if -640.0 <= x <= -245.0 and -105.0 <= y <= 215.0:
                return False
            if y < 0.0:
                return False
        # Keep TPK plant yards, Бобыльская ул., Skybridge, and Novaya Lakhta asphalt aprons clear
        if -665.0 <= x <= -490.0 and 45.0 <= y <= 205.0:
            return False
        if -655.0 <= x <= -595.0 and -20.0 <= y <= 360.0:
            return False
        if -295.0 <= x <= -246.0 and 130.0 <= y <= 345.0:
            return False
        if -206.0 <= x <= -36.0 and 160.0 <= y <= 245.0:
            return False
        if -300.0 <= x <= -256.0 and 208.0 <= y <= 258.0:
            return False
        if -330.0 <= x <= -258.0 and 300.0 <= y <= 346.0:
            return False
        # Exclude Diagonal Entrance Plaza + Cape approach, Begovaya Metro Plaza, Park 300-letiya & Krestovsky/Gazprom Arena
        if 102.0 <= x <= 208.0 and -70.0 <= y <= 38.0:
            return False
        if 1305.0 <= x <= 1470.0 and 105.0 <= y <= 245.0:
            return False
        if 600.0 <= x <= 1860.0 and -780.0 <= y <= -150.0:
            return False
        if _is_gazprom_arena_exclusion(x, y):
            return False
        if x >= 1850.0 and y <= -880.0:
            return False
        for bx0, bx1, by0, by1 in bldg_cell.get((int(math.floor(x / bcell)), int(math.floor(y / bcell))), ()):
            if bx0 <= x <= bx1 and by0 <= y <= by1:
                return False
        gx, gy = int(math.floor(x / rcell)), int(math.floor(y / rcell))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for rx, ry in road_cell.get((gx + dx, gy + dy), ()):
                    if (x - rx) ** 2 + (y - ry) ** 2 < road_clear_sq:
                        return False
        return True

    def _halton(i, base):
        f, r = 1.0, 0.0
        n = i
        while n > 0:
            f /= base
            r += f * (n % base)
            n //= base
        return r

    # Collect deterministic tree & reed placements across wood/forest/scrub/wetland polygons
    wood_polys = []
    for p in osm_data.get("parks_vegetation", {}).get("polygons", []):
        if p.get("kind") in ("wood", "forest", "scrub"):
            pts = p.get("outer_xy") or []
            if len(pts) >= 3:
                wood_polys.append((pts, _poly_bbox(pts), p.get("kind")))
    if wf_data:
        for mp in wf_data.get("multipolygon_parks_water", []):
            if mp.get("kind") in ("wood", "scrub"):
                for pts in mp.get("outer_rings_xy") or []:
                    if len(pts) >= 3:
                        wood_polys.append((pts, _poly_bbox(pts), mp.get("kind")))

    tree_specs = []
    reed_specs = []
    seen_cells = set()

    def _try_add_tree(x, y, idx_seed, kind_pref=None, scale_mul=1.0, cell_sz=18.0, road_clear_sq=256.0):
        ck = (int(round(x / cell_sz)), int(round(y / cell_sz)))
        if ck in seen_cells:
            return False
        if not _is_clear_land(x, y, road_clear_sq=road_clear_sq):
            return False
        is_isl = _pt_in_poly_list(x, y, island_polys) or _pt_in_poly_list(x, y, wetland_polys)
        if _pt_in_poly_list(x, y, water_polys) and not is_isl:
            return False
        zt = _terrain_z_at(x, y, z_sampler) if abs(x) <= 2550.0 and abs(y) <= 2550.0 else (0.35 + max(0.0, (y - 550.0) * 0.0045))
        if is_isl:
            zt = max(zt, 0.20)
        elif zt < -0.15:
            return False
        seen_cells.add(ck)
        h_base = (8.0 + 5.5 * _halton(idx_seed + 17, 5)) * scale_mul
        h_base = min(h_base, max(2.2, 20.0 - zt))
        if kind_pref is None:
            kind = "pine" if (idx_seed % 5 != 0) else "birch"
        else:
            kind = kind_pref
        tree_specs.append((x, y, zt, h_base, kind, _halton(idx_seed + 7, 3) * math.tau))
        return True

    seed_i = 1
    # 1. Sample OSM wood/forest/scrub polygons (Yuntolovo, Olgino, Lakhta, Park 300-letiya)
    for poly, (xmin, xmax, ymin, ymax), wkind in wood_polys:
        area_est = (xmax - xmin) * (ymax - ymin)
        if area_est < 250.0:
            continue
        target_n = min(65, max(3, int(area_est / 1900.0)))
        placed = 0
        for t in range(target_n * 3):
            seed_i += 1
            px = xmin + (xmax - xmin) * _halton(seed_i, 2)
            py = ymin + (ymax - ymin) * _halton(seed_i, 3)
            if not _point_in_poly(px, py, poly):
                continue
            kpref = "birch" if (wkind == "scrub" and t % 2 == 0) else ("pine" if t % 4 != 0 else "birch")
            smul = 0.65 if wkind == "scrub" else 1.0
            if _try_add_tree(px, py, seed_i, kind_pref=kpref, scale_mul=smul):
                placed += 1
                if placed >= target_n:
                    break

    # 2. Sample Yuntolovo wetland & Razliv islands densely + sheltered Razliv shoreline reed/sedge fringes
    reed_cells = set()

    def _try_add_reed(rx, ry, rz, rh, ryaw, check_clear=True):
        if _is_gazprom_arena_exclusion(rx, ry) or _is_victory_park_alley_clear(rx, ry):
            return False
        if ry < 240.0 or _in_hero_peninsula(rx, ry, margin=20.0):
            return False
        # Keep Lakhta Station & Primorskoye/rail bridge corridor strictly clear
        if -580.0 <= rx <= 640.0 and 240.0 <= ry <= 390.0:
            return False
        rck = (int(round(rx / 3.4)), int(round(ry / 3.4)))
        if rck in reed_cells:
            return False
        if check_clear:
            gx_r, gy_r = int(math.floor(rx / rcell)), int(math.floor(ry / rcell))
            for dx_r in (-1, 0, 1):
                for dy_r in (-1, 0, 1):
                    for rrx, rry in road_cell.get((gx_r + dx_r, gy_r + dy_r), ()):
                        if (rx - rrx) ** 2 + (ry - rry) ** 2 < 256.0:
                            return False
            for bx0, bx1, by0, by1 in bldg_cell.get((int(math.floor(rx / bcell)), int(math.floor(ry / bcell))), ()):
                if bx0 <= rx <= bx1 and by0 <= ry <= by1:
                    return False
        reed_cells.add(rck)
        reed_specs.append((rx, ry, rz, rh, ryaw))
        return True

    for poly, (xmin, xmax, ymin, ymax) in island_polys + wetland_polys:
        area_est = (xmax - xmin) * (ymax - ymin)
        target_n = min(110, max(8, int(area_est / 420.0)))
        for t in range(target_n * 3):
            seed_i += 1
            px = xmin + (xmax - xmin) * _halton(seed_i, 2)
            py = ymin + (ymax - ymin) * _halton(seed_i, 3)
            if not _point_in_poly(px, py, poly):
                continue
            if t % 3 == 0:
                _try_add_tree(px, py, seed_i, kind_pref="birch", scale_mul=0.52)
            else:
                _try_add_reed(px, py, 0.14, 1.5 + 0.95 * _halton(seed_i, 5), _halton(seed_i, 3) * math.tau, check_clear=False)
        # Double-layered organic coastal reed/sedge fringe hugging Yuntolovo marsh island shallow edges
        n_ep = len(poly)
        if n_ep >= 3:
            cx_i = sum(p[0] for p in poly) / n_ep
            cy_i = sum(p[1] for p in poly) / n_ep
            for ei in range(n_ep):
                x0, y0 = poly[ei]
                x1, y1 = poly[(ei + 1) % n_ep]
                seg_l = math.hypot(x1 - x0, y1 - y0)
                n_r = max(1, int(seg_l / 4.5))
                for rk in range(n_r):
                    seed_i += 1
                    ft = (rk + 0.5) / n_r
                    rx = x0 + (x1 - x0) * ft
                    ry = y0 + (y1 - y0) * ft
                    # Natural patchy reed-bed density (lush clusters alternating with open mud/water)
                    if math.sin(rx * 0.045 + ry * 0.038) < -0.38:
                        continue
                    dx_i, dy_i = cx_i - rx, cy_i - ry
                    ln_i = max(1.0, math.hypot(dx_i, dy_i))
                    # Outer shallow-water reed fringe + inner wet-bank sedge fringe
                    for ins_base, z_r, h_scale in ((1.4, -0.36, 1.35), (4.2, -0.10, 1.65)):
                        ins = ins_base + 1.8 * _halton(seed_i + (1 if z_r < -0.2 else 7), 5)
                        px_r = rx + (dx_i / ln_i) * min(ins, ln_i * 0.35)
                        py_r = ry + (dy_i / ln_i) * min(ins, ln_i * 0.35)
                        _try_add_reed(px_r, py_r, z_r, h_scale + 0.75 * _halton(seed_i + 3, 5), _halton(seed_i, 3) * math.tau)

    # 2a. Sheltered shallow Lakhta Razliv & Bobylka mainland shoreline reed/sedge fringes
    for poly, _bb in water_polys:
        n_wp = len(poly)
        if n_wp < 3:
            continue
        for ei in range(n_wp):
            x0, y0 = poly[ei]
            x1, y1 = poly[(ei + 1) % n_wp]
            if max(y0, y1) < 395.0 or min(y0, y1) > 1950.0 or max(x0, x1) < -720.0 or min(x0, x1) > 760.0:
                continue
            seg_l = math.hypot(x1 - x0, y1 - y0)
            if seg_l < 1.0:
                continue
            n_r = max(1, int(seg_l / 5.5))
            nx_e, ny_e = -(y1 - y0) / seg_l, (x1 - x0) / seg_l
            for rk in range(n_r):
                seed_i += 1
                ft = (rk + 0.5) / n_r
                bx = x0 + (x1 - x0) * ft
                by = y0 + (y1 - y0) * ft
                if math.sin(bx * 0.035 - by * 0.042) < -0.25:
                    continue
                # Step 2.5m toward the dry shoreline side (away from open Razliv channel)
                p_plus = (bx + nx_e * 2.5, by + ny_e * 2.5)
                p_minus = (bx - nx_e * 2.5, by - ny_e * 2.5)
                in_p = _pt_in_poly_list(p_plus[0], p_plus[1], water_polys)
                in_m = _pt_in_poly_list(p_minus[0], p_minus[1], water_polys)
                if in_p == in_m:
                    continue
                rx_s, ry_s = p_minus if in_p else p_plus
                zt_s = _terrain_z_at(rx_s, ry_s, z_sampler) if z_sampler is not None else -0.20
                if -0.55 <= zt_s <= 0.35:
                    _try_add_reed(
                        rx_s, ry_s, max(-0.36, min(0.18, zt_s - 0.06)),
                        1.30 + 0.85 * _halton(seed_i + 5, 5), _halton(seed_i, 3) * math.tau,
                        check_clear=True,
                    )

    # 2b. Dense shoreline pine/birch belt framing the northern & eastern Razliv shores (Y=650..2050)
    for k in range(520):
        seed_i += 1
        rx = -740.0 + 1560.0 * _halton(k + 503, 2)
        ry = 640.0 + 1420.0 * _halton(k + 503, 3)
        _try_add_tree(rx, ry, seed_i, kind_pref=("pine" if k % 3 != 0 else "birch"), scale_mul=0.95)

    # 2c. Multi-height pine/birch treeline clusters & coastal verge shrubs on flat green pockets
    #     near Primorskoye Shosse, Novaya Lakhta TPK, Olgino coastal verge, and Yuntolovo shoreline
    pocket_zones = [
        # (x0, x1, y0, y1, count, cell_sz, road_clear_sq, max_scale, shrub_mod)
        (-590.0, -304.0, 174.0, 286.0, 190, 8.5, 64.0, 0.72, 2),    # TPK / Skybridge West corridor lawns (env_09)
        (-245.0, 48.0, 170.0, 238.0, 75, 8.0, 56.0, 0.65, 2),       # East of N-S viaduct & Novaya Lakhta east lawn
        (195.0, 720.0, 175.0, 455.0, 210, 10.5, 90.0, 0.90, 3),     # Primorskoye / ZSD cloverleaf verges (env_04)
        (-960.0, 560.0, 335.0, 620.0, 320, 11.5, 110.0, 0.95, 3),   # Highway-rail north green buffer & Razliv S shore
        (-1320.0, -650.0, 18.0, 230.0, 220, 10.5, 90.0, 0.78, 2),   # Olgino coastal verge north of breakwater (env_04)
        (-580.0, 580.0, 365.0, 920.0, 280, 11.0, 110.0, 0.92, 3),   # Yuntolovo & Bobylka dry bank treelines
    ]
    for x0, x1, y0, y1, cnt, csz, rsq, s_max, sh_mod in pocket_zones:
        for k in range(cnt):
            seed_i += 1
            px = x0 + (x1 - x0) * _halton(seed_i + 37, 2)
            py = y0 + (y1 - y0) * _halton(seed_i + 37, 3)
            # Keep trees under overhead pipe bridge corridor compact shrubs (< 4.5m)
            under_pipe = (-545.0 <= px <= -255.0 and 225.0 <= py <= 278.0)
            if under_pipe or (k % sh_mod == 0):
                kpref = "shrub"
                smul = 0.28 + 0.18 * _halton(seed_i + 13, 5)
            else:
                kpref = "pine" if (k % 3 != 0) else "birch"
                smul = (0.48 + (s_max - 0.48) * _halton(seed_i + 19, 5))
            _try_add_tree(px, py, seed_i, kind_pref=kpref, scale_mul=smul, cell_sz=csz, road_clear_sq=rsq)

    # 2d. Leafy Olgino & Historic Lakhta village garden trees & low ruffled hedges cleanly between cottages
    #     (blockv_01, blockv_02 — strictly clear of buildings, roads, Primorskoye/rail corridor & water)
    hedge_specs = []
    hedge_cells = set()
    for k in range(420):
        seed_i += 1
        gx_v = -2410.0 + 1940.0 * _halton(k + 2111, 2)
        gy_v = 165.0 + 1320.0 * _halton(k + 2111, 3)
        if 242.0 <= gy_v <= 398.0:
            continue  # Primorskoye Shosse & railway corridor
        if -980.0 <= gx_v <= -240.0 and gy_v < 245.0:
            continue  # KZ-2 & Hercules Marina
        if k % 5 < 3:
            sp_v = "pine" if (k % 7 == 0) else "birch"
            sc_v = 0.56 + 0.36 * _halton(k + 2141, 5)
            _try_add_tree(gx_v, gy_v, seed_i, kind_pref=sp_v, scale_mul=sc_v, cell_sz=11.0, road_clear_sq=64.0)
        else:
            # Low leafy village garden hedge (4.5..7.5m long, 1.5..2.0m tall) between cottage plots
            hck = (int(round(gx_v / 14.0)), int(round(gy_v / 14.0)))
            if hck in hedge_cells or not _is_clear_land(gx_v, gy_v, road_clear_sq=72.0):
                continue
            if _pt_in_poly_list(gx_v, gy_v, water_polys):
                continue
            zt_h = _terrain_z_at(gx_v, gy_v, z_sampler)
            if zt_h < 0.02:
                continue
            hedge_cells.add(hck)
            hyaw = (math.pi * 0.5) if (k % 2 == 0) else 0.0
            hyaw += 0.18 * math.sin(k * 1.3)
            hlen = 4.6 + 2.8 * _halton(k + 2179, 5)
            hh = 1.45 + 0.55 * _halton(k + 2203, 5)
            hedge_specs.append((gx_v, gy_v, zt_h, hlen, hh, hyaw))

    # 3. Outer regional coastal & Yuntolovo/Olgino/Lisiy Nos forest belt (2.0km .. 6.2km)
    for k in range(1600):
        seed_i += 1
        rx = -6200.0 + 10400.0 * _halton(k + 11, 2)
        ry = 350.0 + 5600.0 * _halton(k + 11, 3)
        if abs(rx) < 2350.0 and abs(ry) < 2350.0:
            continue
        if ry < _northern_gulf_shore_y(rx) + 45.0:
            continue
        # Leave small clearings along Olgino cottage strip and Primorskoye corridor
        if -4800.0 <= rx <= -1200.0 and ry < _northern_gulf_shore_y(rx) + 320.0 and (k % 3 == 0):
            continue
        zt = 0.35 + max(0.0, (ry - 550.0) * 0.0045) + 1.4 * math.sin(rx / 1800.0) * math.cos(ry / 1700.0)
        h_c = min(11.5 + 6.0 * _halton(k + 29, 5), max(3.0, 20.0 - zt))
        kind = "pine" if (k % 5 != 0) else "birch"
        tree_specs.append((rx, ry, max(0.2, zt), h_c, kind, _halton(k + 3, 5) * math.tau))
        if len(tree_specs) >= 3400:
            break

    # 3b. Far-right coastal horizon pine treeline strip (strictly outside Namyv VO, Malaya Neva & Historic SPb core!)
    for k in range(320):
        seed_i += 1
        rx = 1950.0 + 3400.0 * _halton(k + 811, 2)
        ry = -3400.0 + 2100.0 * _halton(k + 811, 3)
        if _is_gazprom_arena_exclusion(rx, ry) or _is_victory_park_alley_clear(rx, ry):
            continue
        if rx < 2680.0 and ry > -1950.0:
            continue
        if 2580.0 <= rx <= 3360.0 and -1980.0 <= ry <= -1120.0:
            continue  # Handled by lush photorealistic Victory Park woodland below
        if rx >= 1950.0 and -1220.0 <= ry <= -360.0:
            continue  # Handled cleanly by Bolshaya/Srednyaya Nevka rivers & Elagin Island (CPKiO)
        if rx >= 2050.0 and ry <= -1960.0:
            continue  # Handled cleanly by Namyv VO, Malaya Neva water & Petrovsky/Historic SPb parks (zero trees in river!)
        if _pt_in_poly_list(rx, ry, water_polys):
            continue
        if z_sampler is not None and abs(rx) <= 2550.0 and abs(ry) <= 2550.0 and _terrain_z_at(rx, ry, z_sampler) < -0.15:
            continue
        zt = max(0.2, _regional_z_eval(rx, ry))
        h_c = 11.0 + 5.5 * _halton(k + 829, 5)
        kind = "pine" if (k % 4 != 0) else "birch"
        tree_specs.append((rx, ry, zt, h_c, kind, _halton(k + 13, 5) * math.tau))

    # 3c. Lush Primorsky Victory Park Woodland Canopy on Eastern & Northern Krestovsky
    #     - Eastern Krestovsky: X=2580..3350, Y=-1980..-1120 (clear of Arena, Stairs, Nikolsky, Kirov Square & Central Alley |v|<74m)
    #     - Northern Krestovsky: X=2360..3150, Y=-1380..-1210 (outside Yakhtenny arrival plaza & R>=290m from Arena)
    vp_cells = set()
    ax_vp, ay_vp = GAZPROM_ARENA_CENTER
    for k in range(520):
        seed_i += 1
        vx_p = 2582.0 + 766.0 * _halton(k + 1201, 2)
        vy_p = -1978.0 + 856.0 * _halton(k + 1201, 3)
        if _is_gazprom_arena_exclusion(vx_p, vy_p) or _is_victory_park_alley_clear(vx_p, vy_p):
            continue
        if (vx_p - ax_vp) ** 2 + (vy_p - ay_vp) ** 2 < 290.0 * 290.0:
            continue
        if _pt_in_poly_list(vx_p, vy_p, water_polys):
            continue
        vck = (int(round(vx_p / 19.0)), int(round(vy_p / 19.0)))
        if vck in vp_cells:
            continue
        zt = _regional_z_eval(vx_p, vy_p)
        if zt < 0.08:
            continue
        vp_cells.add(vck)
        h_vp = 11.5 + 6.8 * _halton(k + 1237, 5)
        kind_vp = "pine" if (k % 5 == 0) else "birch"  # Rich deciduous linden/maple/birch + Baltic pine canopy
        tree_specs.append((vx_p, vy_p, zt, h_vp, kind_vp, _halton(k + 1279, 5) * math.tau))

    for k in range(210):
        seed_i += 1
        vx_p = 2362.0 + 786.0 * _halton(k + 1601, 2)
        vy_p = -1378.0 + 166.0 * _halton(k + 1601, 3)
        if _is_gazprom_arena_exclusion(vx_p, vy_p) or _is_victory_park_alley_clear(vx_p, vy_p):
            continue
        # Outside Yakhtenny Arrival Plaza & outer ring boulevard (R >= 292m)
        if (vx_p - ax_vp) ** 2 + (vy_p - ay_vp) ** 2 < 292.0 * 292.0:
            continue
        if 2120.0 <= vx_p <= 2360.0 and -1400.0 <= vy_p <= -1200.0:
            continue
        if _pt_in_poly_list(vx_p, vy_p, water_polys):
            continue
        if z_sampler is not None and abs(vx_p) <= 2540.0 and abs(vy_p) <= 2540.0:
            zt = _terrain_z_at(vx_p, vy_p, z_sampler)
        else:
            zt = _regional_z_eval(vx_p, vy_p)
        if zt < 0.08:
            continue
        vck = (int(round(vx_p / 18.0)), int(round(vy_p / 18.0)))
        if vck in vp_cells:
            continue
        vp_cells.add(vck)
        h_vp = 10.5 + 6.2 * _halton(k + 1637, 5)
        kind_vp = "pine" if (k % 5 == 0) else "birch"
        tree_specs.append((vx_p, vy_p, zt, h_vp, kind_vp, _halton(k + 1679, 5) * math.tau))

    # Final safety clamp: guarantee zero trees/reeds ever encroach on Gazprom Arena precinct or Victory Park Central Alley
    tree_specs = [
        t for t in tree_specs
        if not _is_gazprom_arena_exclusion(t[0], t[1]) and not _is_victory_park_alley_clear(t[0], t[1])
    ]
    reed_specs = [
        r for r in reed_specs
        if not _is_gazprom_arena_exclusion(r[0], r[1]) and not _is_victory_park_alley_clear(r[0], r[1])
    ]

    # Batch photorealistic multi-branch organic trees inside R<=2200m & Primorsky Victory Park; ultra-lean beyond 2.2km
    bm = bmesh.new()
    for idx_t, (tx, ty, tz, h, kind, yaw) in enumerate(tree_specs):
        is_near = (tx * tx + ty * ty) <= 4840000.0 or (2350.0 <= tx <= 3360.0 and -1990.0 <= ty <= -1110.0)
        if kind == "shrub":
            if is_near:
                for ox_f, oy_f, oz_f, r_f, m_i, k_s in (
                    (0.0, 0.0, 0.24, 0.40, 1, 1),
                    (0.22, 0.12, 0.22, 0.32, 2, 2),
                    (-0.20, 0.14, 0.20, 0.30, 1, 3),
                    (0.08, -0.22, 0.19, 0.31, 2, 4),
                    (-0.14, -0.14, 0.30, 0.27, 2, 5),
                    (0.24, -0.16, 0.24, 0.25, 1, 6),
                    (-0.04, 0.24, 0.26, 0.26, 2, 7),
                ):
                    _add_organic_leaf_tuft(
                        bm, (tx + h * ox_f, ty + h * oy_f, tz + h * oz_f),
                        rx=h * r_f * 1.15, ry=h * r_f * 0.92, rz=h * r_f * 0.78,
                        yaw=yaw + k_s * 0.9, mat_index=m_i, seed=idx_t * 7 + k_s,
                    )
            else:
                for ox_f, oy_f, oz_f, r_f, m_i, ks in (
                    (0.0, 0.0, 0.25, 0.44, 1, 1),
                    (0.18, 0.10, 0.30, 0.36, 2, 2),
                    (-0.15, -0.12, 0.34, 0.32, 1, 3),
                ):
                    _add_ruffled_leaf_spray(
                        bm, (tx + h * ox_f, ty + h * oy_f, tz + h * oz_f),
                        rx=h * r_f * 1.15, ry=h * r_f * 0.95, rz=h * r_f * 0.65,
                        yaw=yaw + ks * 1.9, pitch=0.42 + 0.28 * (ks % 2), roll=0.15,
                        mat_index=m_i, seed=idx_t * 5 + ks,
                    )
            continue

        if is_near:
            species = "pine" if kind == "pine" else ("linden" if (idx_t % 3 == 1) else ("maple" if (idx_t % 3 == 2) else "birch"))
            bark_slot = 4 if species == "birch" else 0
            dark_slot = 5 if (idx_t % 2 == 0) else 1
            _add_photorealistic_tree(
                bm, (tx, ty, tz), max(4.5, h * 1.05), species=species, yaw=yaw, seed=idx_t + 3,
                mat_bark=bark_slot, mat_dark=dark_slot, mat_mid=2, mat_light=2,
            )
        else:
            # Horizon belt (> 2.2 km): crisp layered irregular leafy bough sprays (ZERO rigid cones!)
            bark_slot = 4 if (kind != "pine" and idx_t % 2 == 0) else 0
            _add_strut(bm, (tx, ty, tz - 0.3), (tx, ty, tz + h * 0.78), radius=max(0.14, h * 0.022), segments=4, mat_index=bark_slot)
            if kind == "pine":
                fol_slot = 5 if (idx_t % 2 == 0) else 1
                for tier_i, (tier_f, r_f, ang_off) in enumerate(((0.48, 0.30, 0.0), (0.68, 0.25, 1.1), (0.86, 0.19, 2.2))):
                    _add_ruffled_leaf_spray(
                        bm, (tx, ty, tz + h * tier_f),
                        rx=h * r_f, ry=h * r_f * 0.92, rz=h * r_f * 0.58,
                        yaw=yaw + ang_off, pitch=0.22, roll=0.12, mat_index=fol_slot, seed=idx_t * 7 + tier_i,
                    )
                    _add_ruffled_leaf_spray(
                        bm, (tx, ty, tz + h * (tier_f + 0.05)),
                        rx=h * r_f * 0.92, ry=h * r_f * 0.85, rz=h * r_f * 0.62,
                        yaw=yaw + ang_off + 1.55, pitch=0.88, roll=-0.16, mat_index=fol_slot, seed=idx_t * 7 + tier_i + 11,
                    )
            else:
                for b_i, (ox_f, oy_f, oz_f, r_f, pt_b) in enumerate((
                    (0.0, 0.0, 0.78, 0.30, 0.20),
                    (0.10, 0.06, 0.66, 0.27, 0.92),
                    (-0.09, -0.07, 0.70, 0.26, 1.02),
                    (0.04, -0.10, 0.86, 0.22, 0.48),
                )):
                    _add_ruffled_leaf_spray(
                        bm, (tx + h * ox_f, ty + h * oy_f, tz + h * oz_f),
                        rx=h * r_f * 1.12, ry=h * r_f * 0.95, rz=h * r_f * 0.65,
                        yaw=yaw + b_i * 1.65, pitch=pt_b, roll=0.14 * (1 if b_i % 2 == 0 else -1),
                        mat_index=(2 if b_i % 2 == 0 else 5), seed=idx_t * 9 + b_i,
                    )

    # Leafy Olgino village garden hedges (overlapping ruffled foliage sprays — zero boxy slabs!)
    for idx_h, (hx, hy, hz, hlen, hh, hyaw) in enumerate(hedge_specs):
        ca_h, sa_h = math.cos(hyaw), math.sin(hyaw)
        n_seg = max(3, int(round(hlen / 1.45)))
        for si in range(n_seg):
            t_s = ((si + 0.5) / n_seg) - 0.5
            px_h = hx + ca_h * (t_s * hlen)
            py_h = hy + sa_h * (t_s * hlen)
            m_h = 2 if (si + idx_h) % 2 == 0 else 5
            _add_ruffled_leaf_spray(
                bm, (px_h, py_h, hz + hh * 0.58),
                rx=0.95, ry=0.78, rz=hh * 0.52,
                yaw=hyaw + si * 0.7, pitch=0.22, roll=0.10, mat_index=m_h, seed=idx_h * 13 + si,
            )
            _add_ruffled_leaf_spray(
                bm, (px_h, py_h, hz + hh * 0.42),
                rx=0.88, ry=0.76, rz=hh * 0.48,
                yaw=hyaw + 1.55 + si * 0.4, pitch=0.98, roll=-0.12, mat_index=1, seed=idx_h * 17 + si,
            )

    # Organic arched coastal reed/sedge tussocks (Yuntolovo marsh islands & sheltered Razliv shoreline)
    for idx_r, (rx, ry, rz, rh, ryaw) in enumerate(reed_specs):
        _add_reed_tussock(bm, rx, ry, rz, rh, ryaw, mat_index=3, seed=idx_r + 17)

    obj = _finalize_bmesh_obj(
        bm, "Mesh_Lakhta_Yuntolovo_Olgino_Forests", "Lakhta_Yuntolovo_Olgino_Forests",
        parent_col, [mat_bark, mat_pine, mat_birch, mat_reed, mat_birch_bark, mat_canopy], stage=1,
    )
    if obj:
        obj["boreal_trees_count"] = len(tree_specs)
        obj["wetland_reeds_count"] = len(reed_specs)
        obj["village_hedges_count"] = len(hedge_specs)
    return obj


def build_yuntolovo_olgino_forest_massing(parent_col, osm_data, wf_data, mats, z_sampler=None):
    """
    Constructs rich multi-layered Baltic mixed coniferous & birch forest groves across
    Yuntolovo Nature Reserve, Olgino Forest Park, Lisiy Nos & Northern Primorsky Taiga
    (`Lakhta_Yuntolovo_Olgino_Forest_Massing`, stage=1, 0 None, 0 TEX_IMAGE):
    - Undulating multi-octave sculpted canopy groves (`yuntolovo_forest_canopy`) eliminating
      the bare flat green horizon plain in `blockd3_01`, `blockv_01`, and `blockv_02`.
    - ~1,500 emergent multi-tier ruffled spruce/pine/birch crown clusters breaking up the canopy
      surface into crisp jagged taiga silhouettes (ZERO clay spheres!).
    - ~220 detailed branching perimeter spruce/pine/birch trees (`nordic_birch_bark` & dark bark)
      along the visible northern Razliv, Olgino Forest Park & Northern Primorsky rims.
    Strictly clear of Lakhta Razliv water, Gulf of Finland, Primorskoye Shosse, railways,
    Olgino cottages, Primorsky residential blocks & Komendantsky skyline blocks.
    """
    mat_canopy = _resolve_mat(
        mats, ["yuntolovo_forest_canopy", "baltic_pine_foliage", "foliage_pine"],
        "Mat_Fallback_Yuntolovo_Massing_Canopy", (0.048, 0.125, 0.038, 1.0), roughness=0.78,
    )
    if "Fallback" in mat_canopy.name:
        mat_canopy = _create_foliage_material(
            "Mat_Lakhta_Yuntolovo_Canopy_Fallback",
            (0.025, 0.068, 0.022, 1.0), (0.058, 0.135, 0.042, 1.0), (0.115, 0.210, 0.064, 1.0),
        )
    mat_pine = _resolve_mat(
        mats, ["baltic_pine_foliage", "yuntolovo_forest_canopy"],
        "Mat_Fallback_Yuntolovo_Massing_Pine", (0.04, 0.11, 0.04, 1.0), roughness=0.64,
    )
    if "Fallback" in mat_pine.name:
        mat_pine = _create_foliage_material(
            "Mat_Lakhta_Boreal_Pine_Foliage",
            (0.04, 0.11, 0.04, 1.0), (0.08, 0.19, 0.07, 1.0), (0.14, 0.26, 0.11, 1.0),
        )
    mat_birch = _resolve_mat(
        mats, ["baltic_birch_foliage", "yuntolovo_forest_canopy"],
        "Mat_Fallback_Yuntolovo_Massing_Birch", (0.16, 0.30, 0.09, 1.0), roughness=0.60,
    )
    if "Fallback" in mat_birch.name:
        mat_birch = _create_foliage_material(
            "Mat_Lakhta_Boreal_Birch_Foliage",
            (0.09, 0.20, 0.05, 1.0), (0.18, 0.33, 0.09, 1.0), (0.28, 0.43, 0.13, 1.0),
        )
    mat_bark_dark = _resolve_mat(
        mats, ["tree_trunk_bark", "visitor_wood_slat"],
        "Fallback_Yuntolovo_Dark_Bark", (0.26, 0.18, 0.12, 1.0), roughness=0.88,
    )
    mat_bark_birch = _resolve_mat(
        mats, ["nordic_birch_bark", "visitor_white_sculpt"],
        "Fallback_Yuntolovo_Birch_Bark", (0.82, 0.80, 0.76, 1.0), roughness=0.74,
    )

    geo_water = _extract_razliv_bobylka_and_islands(osm_data, wf_data)
    water_polys = geo_water["water_polys"]

    def _smoothstep(v, e0, e1):
        t = min(1.0, max(0.0, (v - e0) / max(1e-6, e1 - e0)))
        return t * t * (3.0 - 2.0 * t)

    def _halton(i, base):
        f, r, n = 1.0, 0.0, i
        while n > 0:
            f /= base
            r += f * (n % base)
            n //= base
        return r

    def _z_ground(x, y):
        if z_sampler is not None and abs(x) <= 2500.0 and abs(y) <= 2500.0:
            return _terrain_z_at(x, y, z_sampler)
        return _regional_z_eval(x, y)

    def _forest_mask(x, y):
        """Continuous [0..1] Baltic taiga mask strictly carving water, roads, Primorsky & Olgino cottages."""
        if y < 520.0:
            return 0.0
        shore_n = _northern_gulf_shore_y(x)
        if y < shore_n + 65.0:
            return 0.0
        if abs(x) <= 2650.0 and abs(y) <= 2650.0 and _pt_in_poly_list(x, y, water_polys):
            return 0.0

        # Strictly exclude Primorsky Residential District + Courtyards (with 25m crown buffer)
        if 605.0 <= x <= 4515.0 and y <= 2105.0:
            return 0.0
        # Strictly exclude Komendantsky / Kalininsky Horizon Urban Belt (with 50m crown/grid buffer)
        if 4410.0 <= x <= 8820.0 and y <= 3395.0:
            return 0.0
        # Strictly exclude Olgino & Historic Lakhta Cottages (with 45m crown buffer)
        if -2515.0 <= x <= 680.0 and y <= 1815.0:
            # Allow lush Yuntolovo Reserve forest finger along far-north Razliv bank (Y=1630..1815, X=-1120..540)
            if not (-1120.0 <= x <= 540.0 and y >= 1630.0):
                return 0.0

        # Crisp natural perimeter feathering (55-80m) so tall taiga groves hug the Primorsky/Olgino urban edge cleanly
        m = _smoothstep(y, shore_n + 65.0, shore_n + 165.0)
        if 605.0 <= x <= 4515.0:
            m = min(m, _smoothstep(y, 2105.0, 2170.0))
        if 4410.0 <= x <= 8820.0:
            m = min(m, _smoothstep(y, 3395.0, 3495.0))
        if -2515.0 <= x <= 680.0:
            m = min(m, _smoothstep(y, 1815.0, 1895.0) if not (-1120.0 <= x <= 540.0 and y >= 1630.0) else _smoothstep(y, 1630.0, 1710.0))
        # Subtle organic Yuntolovo height modulation (never drops into artificial circular holes)
        bog_n = 0.5 + 0.5 * math.sin(x * 0.0014 + 0.5) * math.cos(y * 0.0016 - 0.3)
        m *= (0.72 + 0.28 * bog_n)
        return m

    bm = bmesh.new()

    def _emit_canopy_grid(x0, x1, y0, y1, step_m, skip_inner=None):
        nx = max(2, int(round((x1 - x0) / step_m)))
        ny = max(2, int(round((y1 - y0) / step_m)))
        dx = (x1 - x0) / nx
        dy = (y1 - y0) / ny
        masks = [[0.0] * (nx + 1) for _ in range(ny + 1)]
        pts = [[None] * (nx + 1) for _ in range(ny + 1)]
        for iy in range(ny + 1):
            y_raw = y0 + iy * dy
            for ix in range(nx + 1):
                x_raw = x0 + ix * dx
                # Organic vertex jitter breaks any rectangular grid appearance
                jx = x_raw + (dx * 0.26) * math.sin(ix * 1.7 + iy * 2.3)
                jy = y_raw + (dy * 0.26) * math.cos(ix * 2.1 - iy * 1.4)
                m = _forest_mask(jx, jy)
                if skip_inner is not None:
                    sx0, sx1, sy0, sy1 = skip_inner
                    if sx0 < jx < sx1 and sy0 < jy < sy1:
                        m = 0.0
                masks[iy][ix] = m
                pts[iy][ix] = (jx, jy)

        v_cache = {}

        def _get_v(ix, iy):
            k = (ix, iy)
            v = v_cache.get(k)
            if v is not None:
                return v
            x, y = pts[iy][ix]
            m = masks[iy][ix]
            zg = _z_ground(x, y)
            if m <= 0.01:
                z = zg - 0.85
            else:
                # High-relief multi-octave Baltic spruce/pine/birch crown undulation (12..26m tall)
                relief = (
                    16.0
                    + 6.8 * math.sin(x * 0.047 + y * 0.041) * math.cos(x * 0.033 - y * 0.059)
                    + 4.4 * math.sin(x * 0.105 - y * 0.091)
                    + 2.8 * math.cos(x * 0.185 + y * 0.165)
                )
                z = zg + m * max(5.0, relief)
            v = bm.verts.new((x, y, z))
            v_cache[k] = v
            return v

        for iy in range(ny):
            for ix in range(nx):
                if (
                    masks[iy][ix] <= 0.01
                    and masks[iy][ix + 1] <= 0.01
                    and masks[iy + 1][ix + 1] <= 0.01
                    and masks[iy + 1][ix] <= 0.01
                ):
                    continue
                try:
                    f = bm.faces.new((_get_v(ix, iy), _get_v(ix + 1, iy), _get_v(ix + 1, iy + 1), _get_v(ix, iy + 1)))
                    # Subtle mixed-taiga grove tint variation across canopy quads
                    f.material_index = 0
                    f.smooth = False
                except ValueError:
                    pass

    # 1. Near/Mid Yuntolovo Reserve, Olgino Forest Park & Northern Primorsky Taiga Rim (38m high-relief canopy)
    _emit_canopy_grid(-4200.0, 4650.0, 900.0, 5200.0, step_m=38.0)

    # 2. Far Yuntolovo, Lisiy Nos & Karelian Horizon Taiga (120m canopy out to 11.4km N horizon for blockd3_01!)
    _emit_canopy_grid(
        -7400.0, 9400.0, 1200.0, 11400.0, step_m=120.0,
        skip_inner=(-4120.0, 4570.0, 940.0, 5120.0),
    )

    # 3. ~3,800 Dense Emergent Multi-Tier Ruffled Spruce / Pine / Birch Grove Crowns casting real 3D taiga shadow texture
    em_count = 0
    for k in range(6200):
        ex = -4400.0 + 11400.0 * _halton(k + 3001, 2)
        ey = 1150.0 + 6800.0 * _halton(k + 3001, 3)
        m_e = _forest_mask(ex, ey)
        if m_e < 0.45:
            continue
        zg = _z_ground(ex, ey)
        if zg < 0.0:
            continue
        em_h = 18.0 + 9.5 * _halton(k + 3049, 5)
        em_r = 14.0 + 16.0 * _halton(k + 3083, 7)
        eyaw = _halton(k + 3109, 3) * math.tau
        # Mix dark spruce (1), taiga canopy (0) & sunlit golden-green birch groves (2) for authentic aerial canopy patchwork
        m_slot = 0 if (k % 5 < 2) else (1 if (k % 5 < 4) else 2)
        for ti, (zf, rf, pt) in enumerate(((0.82, 1.05, 0.24), (1.02, 0.72, 0.68))):
            _add_ruffled_leaf_spray(
                bm, (ex, ey, zg + m_e * em_h * zf),
                rx=em_r * rf, ry=em_r * rf * 0.90, rz=em_h * 0.34 * rf,
                yaw=eyaw + ti * 2.1, pitch=pt, roll=0.14 * (1 if ti % 2 == 0 else -1),
                mat_index=m_slot, seed=k * 11 + ti,
            )
        em_count += 1
        if em_count >= 3800:
            break

    # 4. ~220 Branching Perimeter Spruce / Pine / Birch Treeline framing Razliv N shore, Olgino Park & Primorsky N edge
    perim_zones = [
        (-1350.0, 620.0, 1640.0, 2060.0, 85),    # Northern Razliv Yuntolovo shoreline rim (blockv_01, blockv_02)
        (-2880.0, -2515.0, 640.0, 1920.0, 65),   # Olgino Forest Park western edge (blockv_02)
        (650.0, 4400.0, 2120.0, 2340.0, 95),     # Northern Primorsky taiga backdrop (blockd3_01)
    ]
    perim_count = 0
    for px0, px1, py0, py1, cnt in perim_zones:
        for k in range(cnt):
            tx = px0 + (px1 - px0) * _halton(k + 4001 + perim_count, 2)
            ty = py0 + (py1 - py0) * _halton(k + 4001 + perim_count, 3)
            if _forest_mask(tx, ty) < 0.12:
                continue
            zt = _z_ground(tx, ty)
            if zt < 0.05:
                continue
            sp = "pine" if (k % 3 != 0) else ("birch" if (k % 6 == 0) else "linden")
            bark_s = 4 if sp == "birch" else 3
            th = 13.5 + 6.5 * _halton(k + 4073, 5)
            _add_photorealistic_tree(
                bm, (tx, ty, zt), th, species=sp, yaw=_halton(k + 4111, 5) * math.tau, seed=k * 13 + perim_count,
                mat_bark=bark_s, mat_dark=0, mat_mid=1, mat_light=2,
            )
            perim_count += 1

    obj = _finalize_bmesh_obj(
        bm, "Mesh_Lakhta_Yuntolovo_Olgino_Forest_Massing", "Lakhta_Yuntolovo_Olgino_Forest_Massing",
        parent_col, [mat_canopy, mat_pine, mat_birch, mat_bark_dark, mat_bark_birch], stage=1,
    )
    if obj:
        obj["emergent_crowns_count"] = em_count
        obj["perimeter_trees_count"] = perim_count
    return obj


def _split_and_scale_3dgs_ply(src_ply: str, out_mainland: str, out_atrium: str):
    """
    Splits Lakhta_Park_Vegetation_3DGS.ply into:
      1) Mainland/Park trees (hypot(x,y) > 165m), scaled down by log(3.4) for crisp canopies
      2) Cape Promenade & MFB Indoor Atrium Ficus splats (hypot(x,y) <= 165m), gated Stage 3+
    """
    import struct
    with open(src_ply, "rb") as f:
        header_lines = []
        while True:
            line = f.readline()
            header_lines.append(line)
            if line.strip() == b"end_header":
                break
        header_txt = b"".join(header_lines).decode("ascii")
        n_verts = 0
        for ln in header_txt.splitlines():
            if ln.startswith("element vertex "):
                n_verts = int(ln.split()[-1])
        data = f.read()

    n_props = sum(1 for ln in header_txt.splitlines() if ln.startswith("property float "))
    stride = n_props * 4
    fmt = f"<{n_props}f"
    prop_names = [ln.split()[-1] for ln in header_txt.splitlines() if ln.startswith("property float ")]
    ix_s0 = prop_names.index("scale_0")
    ix_s1 = prop_names.index("scale_1")
    ix_s2 = prop_names.index("scale_2")
    scale_shrink = math.log(3.4)

    mainland_buf = bytearray()
    atrium_buf = bytearray()
    for i in range(n_verts):
        vals = list(struct.unpack_from(fmt, data, i * stride))
        x, y, z = vals[0], vals[1], vals[2]
        if math.isnan(x) or math.isnan(y) or math.isnan(z) or abs(x) > 5000.0 or abs(y) > 5000.0 or z < -5.0 or z > 90.0:
            continue
        vals[ix_s0] -= scale_shrink
        vals[ix_s1] -= scale_shrink
        vals[ix_s2] -= scale_shrink
        packed = struct.pack(fmt, *vals)
        in_mfb_atrium = (-135.0 <= x <= -60.0 and -12.0 <= y <= 48.0 and 0.0 <= z <= 32.0)
        in_entrance13 = (45.0 <= x <= 105.0 and -25.0 <= y <= 45.0 and 0.0 <= z <= 18.0)
        if in_mfb_atrium or in_entrance13:
            atrium_buf.extend(packed)
        else:
            mainland_buf.extend(packed)

    def write_ply(out_p, buf):
        cnt = len(buf) // stride
        hdr = "\n".join(
            [f"element vertex {cnt}" if ln.startswith("element vertex ") else ln for ln in header_txt.splitlines()]
        ) + "\n"
        with open(out_p, "wb") as out_f:
            out_f.write(hdr.encode("ascii"))
            out_f.write(buf)
        return cnt

    c1 = write_ply(out_mainland, mainland_buf)
    c2 = write_ply(out_atrium, atrium_buf)
    return c1, c2


def _ground_clamp_mainland_pointcloud(pc, z_sampler=None, is_atrium=False):
    """
    Filters & ground-clamps imported 3DGS PointCloud in Blender memory (never modifying files on disk)
    so zero splats float in the sky (> 14m above terrain or > 22m world Z) or overlap
    highways, harbor water, Diagonal Entrance Plaza, Begovaya Metro Plaza, or Park 300-letiya.
    """
    if pc is None or len(pc.points) == 0:
        return 0
    n = len(pc.points)
    pos_attr = pc.attributes.get("position")
    if pos_attr is None:
        return n
    pos = [0.0] * (n * 3)
    pos_attr.data.foreach_get("vector", pos)

    other_attrs = []
    for aname, atype, dprop, stride in (
        ("radiance:base", "FLOAT4", "vector", 4),
        ("scale", "FLOAT_VECTOR", "vector", 3),
        ("rotation", "QUATERNION", "value", 4),
    ):
        attr = pc.attributes.get(aname)
        if attr is not None:
            buf = [0.0] * (n * stride)
            attr.data.foreach_get(dprop, buf)
            other_attrs.append((aname, dprop, stride, buf))

    keep_pos = []
    keep_other = [[] for _ in other_attrs]

    for i in range(n):
        p3 = i * 3
        x, y, z = pos[p3], pos[p3 + 1], pos[p3 + 2]
        if math.isnan(x) or math.isnan(y) or math.isnan(z):
            continue
        # Always clear Diagonal Entrance Plaza + Cape approach, Begovaya Metro Plaza & Park 300-letiya
        if 102.0 <= x <= 208.0 and -70.0 <= y <= 38.0:
            continue
        if 1305.0 <= x <= 1470.0 and 105.0 <= y <= 245.0:
            continue
        if 600.0 <= x <= 1860.0 and -780.0 <= y <= -150.0:
            continue

        if is_atrium:
            in_mfb_atr = (-135.0 <= x <= -60.0 and -12.0 <= y <= 48.0 and 0.0 <= z <= 32.0)
            in_ent13 = (45.0 <= x <= 105.0 and -25.0 <= y <= 45.0 and 0.0 <= z <= 18.0)
            if not (in_mfb_atr or in_ent13):
                continue
            z_new = z
        else:
            # Exclude Primorskoye Shosse / rail corridor, Krestovsky env_05 foreground, KZ-2/harbor, and hero peninsula
            if 150.0 <= y <= 460.0:
                continue
            if x >= 1850.0 and y <= -880.0:
                continue
            if -980.0 <= x <= -245.0 and -520.0 <= y <= 230.0:
                continue
            if _in_hero_peninsula(x, y, margin=6.0):
                continue

            if z_sampler is not None:
                zg = z_sampler(x, y, exclude_peninsula=True)
            else:
                zg = 0.15 + max(0.0, (y - 550.0) * 0.0045)
            if zg < -0.20:
                continue

            # Ground-clamp canopy height cleanly to [0.35m .. 10.5m] above terrain and strictly <= 22.0m world Z
            dz = z - zg
            if dz > 14.0:
                dz = 1.0 + min(8.5, max(0.0, (dz - 14.0) / 14.0) * 8.5)
            else:
                dz = max(0.35, min(10.5, dz))
            z_new = min(22.0, zg + dz)

        keep_pos.extend((x, y, z_new))
        for k, (aname, _dprop, stride, buf) in enumerate(other_attrs):
            base = i * stride
            if aname == "scale" and not is_atrium:
                keep_other[k].extend((buf[base] - 0.35, buf[base + 1] - 0.35, buf[base + 2] - 0.35))
            else:
                keep_other[k].extend(buf[base : base + stride])

    new_n = len(keep_pos) // 3
    pc.resize(new_n)
    if new_n > 0:
        pc.attributes["position"].data.foreach_set("vector", keep_pos)
        for k, (aname, dprop, _stride, _buf) in enumerate(other_attrs):
            pc.attributes[aname].data.foreach_set(dprop, keep_other[k])
    pc.update_tag()
    return new_n


def import_3dgs_foliage_splats(parent_col, z_sampler=None):
    """Imports rescaled Blender 5.3 native GAUSSIAN_SPLAT PointClouds (mainland ground-clamped vs Stage 3+ atrium/cape)."""
    if not os.path.isfile(PLY_3DGS_PATH):
        print(f"[lakhta_surroundings] Note: 3DGS PLY not found at {PLY_3DGS_PATH}")
        return None

    base_dir = os.path.dirname(PLY_3DGS_PATH)
    main_ply = os.path.join(base_dir, "Lakhta_3DGS_Mainland.ply")
    atr_ply = os.path.join(base_dir, "Lakhta_3DGS_Atrium_And_Promenade.ply")
    if not (os.path.isfile(main_ply) and os.path.isfile(atr_ply)):
        c_main, c_atr = _split_and_scale_3dgs_ply(PLY_3DGS_PATH, main_ply, atr_ply)
    else:
        c_main, c_atr = -1, -1

    splat_objs = []
    for ply_p, obj_name, st_tag in [
        (main_ply, "Lakhta_3DGS_Mainland_Foliage", 1),
        (atr_ply, "Lakhta_3DGS_Atrium_And_Promenade_Foliage", 3),
    ]:
        if not os.path.isfile(ply_p):
            continue
        before = set(o.name for o in bpy.data.objects)
        bpy.ops.wm.ply_import(filepath=ply_p, import_attributes=True)
        after = set(o.name for o in bpy.data.objects) - before
        for name in after:
            obj = bpy.data.objects.get(name)
            if not obj:
                continue
            if obj.type == "POINTCLOUD":
                obj.data.type = 'GAUSSIAN_SPLAT'
                if st_tag == 1:
                    c_main = _ground_clamp_mainland_pointcloud(obj.data, z_sampler=z_sampler, is_atrium=False)
                else:
                    c_atr = _ground_clamp_mainland_pointcloud(obj.data, z_sampler=z_sampler, is_atrium=True)
            obj.name = obj_name
            obj["stage"] = st_tag
            for c in list(obj.users_collection):
                c.objects.unlink(obj)
            parent_col.objects.link(obj)
            splat_objs.append(obj)
    print(f"[lakhta_surroundings] Imported {len(splat_objs)} rescaled 3DGS PointClouds (mainland={c_main}, atrium/cape={c_atr}).")
    return splat_objs


def setup_hdri_atmosphere_and_sun(scene, total_frames=360, dusk_start=270):
    """
    Sprint 54 (v2.4.0) — Real Physical St. Petersburg Baltic Sky, Perspective-Projected
    Volumetric-Look Cumulus & Cirrus Clouds, Animated Wind Drift (f=1..1440), Sun-Aligned
    Mie Horizon Glow, Midnight Nordic Stars, and Camera/Glossy vs Diffuse Dual-Strength IBL.
    Calibrated for crisp azure sky reflections & zero white blowout under AgX Medium High Contrast.
    """
    world = scene.world or bpy.data.worlds.new("World_Lakhta_HDRI_Atmosphere")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    def _m_op(op, a, b=None, clamp=False, loc=(0, 0)):
        n = nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        n.location = loc
        if hasattr(a, "node"):
            links.new(a, n.inputs[0])
        else:
            n.inputs[0].default_value = float(a)
        if b is not None:
            if hasattr(b, "node"):
                links.new(b, n.inputs[1])
            else:
                n.inputs[1].default_value = float(b)
        return n.outputs[0]

    def _mix_rgba(fac, a, b, blend="MIX", loc=(0, 0)):
        n = nodes.new("ShaderNodeMix")
        n.data_type = "RGBA"
        n.blend_type = blend
        n.clamp_factor = True
        n.location = loc
        if hasattr(fac, "node"):
            links.new(fac, n.inputs[0])
        else:
            n.inputs[0].default_value = float(fac)
        if hasattr(a, "node"):
            links.new(a, n.inputs[6])
        else:
            n.inputs[6].default_value = a
        if hasattr(b, "node"):
            links.new(b, n.inputs[7])
        else:
            n.inputs[7].default_value = b
        return n.outputs[2]

    def _map_r(val, f0, f1, t0, t1, clamp=True, loc=(0, 0)):
        n = nodes.new("ShaderNodeMapRange")
        n.clamp = clamp
        n.location = loc
        n.inputs["From Min"].default_value = float(f0)
        n.inputs["From Max"].default_value = float(f1)
        n.inputs["To Min"].default_value = float(t0)
        n.inputs["To Max"].default_value = float(t1)
        links.new(val, n.inputs["Value"])
        return n.outputs["Result"]

    # 1. View Ray Direction & Curved-Dome Perspective Cloud Projection
    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-1800, 120)
    sep = nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-1600, 120)
    links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    dz_raw = sep.outputs["Z"]
    dz_abs = _m_op("MAXIMUM", dz_raw, 0.0, loc=(-1380, 260))
    dz_denom = _m_op("ADD", _m_op("MAXIMUM", dz_raw, 0.020, loc=(-1380, 120)), 0.24, loc=(-1180, 120))
    proj_u = _m_op("DIVIDE", sep.outputs["X"], dz_denom, loc=(-980, 180))
    proj_v = _m_op("DIVIDE", sep.outputs["Y"], dz_denom, loc=(-980, 40))

    comb_cloud = nodes.new("ShaderNodeCombineXYZ"); comb_cloud.location = (-780, 110)
    links.new(proj_u, comb_cloud.inputs["X"])
    links.new(proj_v, comb_cloud.inputs["Y"])
    comb_cloud.inputs["Z"].default_value = 0.0

    # Animated WSW->ENE Baltic cloud wind drift across 1..total_frames
    mp_wind = nodes.new("ShaderNodeMapping"); mp_wind.name = "Baltic_Cloud_Wind"; mp_wind.location = (-580, 110)
    links.new(comb_cloud.outputs["Vector"], mp_wind.inputs["Vector"])
    for _f_w, _loc_w in [(1, (0.0, 0.0, 0.0)), (int(total_frames), (-0.68, -0.28, 0.0))]:
        mp_wind.inputs["Location"].default_value = _loc_w
        mp_wind.inputs["Location"].keyframe_insert("default_value", frame=_f_w)

    # 2. Two-Layer Baltic Cloud Deck (Bold Sculpted Fair-Weather Cumulus + High Cirrus Streaks)
    # Domain warp for natural wind-sheared cumulus puffs
    warp_n = nodes.new("ShaderNodeTexNoise"); warp_n.location = (-360, 260)
    warp_n.inputs["Scale"].default_value = 1.65
    warp_n.inputs["Detail"].default_value = 5.0
    warp_n.inputs["Roughness"].default_value = 0.56
    links.new(mp_wind.outputs["Vector"], warp_n.inputs["Vector"])

    warp_vec = nodes.new("ShaderNodeMix"); warp_vec.data_type = "VECTOR"; warp_vec.location = (-160, 160)
    warp_vec.inputs[0].default_value = 0.14
    links.new(mp_wind.outputs["Vector"], warp_vec.inputs[4])
    links.new(warp_n.outputs["Color"], warp_vec.inputs[5])

    # Primary cumulus cloud density (crisp scattered white fair-weather Baltic clouds in 75% clear vivid blue sky — matches Real Photo 1 & 2!)
    cum_n = nodes.new("ShaderNodeTexNoise"); cum_n.location = (40, 200)
    cum_n.inputs["Scale"].default_value = 1.05
    cum_n.inputs["Detail"].default_value = 9.0
    cum_n.inputs["Roughness"].default_value = 0.56
    cum_n.inputs["Distortion"].default_value = 0.22
    links.new(warp_vec.outputs[1], cum_n.inputs["Vector"])

    cum_raw = _map_r(cum_n.outputs["Fac"], 0.57, 0.74, 0.0, 1.0, clamp=True, loc=(240, 200))

    # Directional Sunlit Self-Shadowing Sample (offset toward afternoon sun -> crisp bright-white tops & cool slate undersides!)
    mp_sh = nodes.new("ShaderNodeMapping"); mp_sh.location = (-160, -20)
    mp_sh.inputs["Location"].default_value = (0.085, 0.065, 0.0)
    links.new(warp_vec.outputs[1], mp_sh.inputs["Vector"])

    cum_sh_n = nodes.new("ShaderNodeTexNoise"); cum_sh_n.location = (40, -20)
    cum_sh_n.inputs["Scale"].default_value = 1.05
    cum_sh_n.inputs["Detail"].default_value = 6.0
    cum_sh_n.inputs["Roughness"].default_value = 0.56
    cum_sh_n.inputs["Distortion"].default_value = 0.22
    links.new(mp_sh.outputs["Vector"], cum_sh_n.inputs["Vector"])

    cum_sh_d = _map_r(cum_sh_n.outputs["Fac"], 0.57, 0.74, 0.0, 1.0, clamp=True, loc=(240, -20))
    lit_diff = _m_op("SUBTRACT", cum_raw, cum_sh_d, loc=(440, 100))
    elev_lit = _map_r(dz_abs, 0.03, 0.35, 0.16, 0.68, clamp=True, loc=(440, -60))
    cloud_lit = _m_op("ADD", _m_op("MULTIPLY", lit_diff, 1.65, loc=(620, 100)), elev_lit, clamp=True, loc=(800, 60))

    # High-altitude wispy Baltic cirrus streaks
    mp_cir = nodes.new("ShaderNodeMapping"); mp_cir.location = (-360, -220)
    mp_cir.inputs["Scale"].default_value = (2.4, 0.55, 1.0)
    mp_cir.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(-24.0))
    links.new(mp_wind.outputs["Vector"], mp_cir.inputs["Vector"])

    cir_n = nodes.new("ShaderNodeTexNoise"); cir_n.location = (-140, -220)
    cir_n.inputs["Scale"].default_value = 1.15
    cir_n.inputs["Detail"].default_value = 6.5
    cir_n.inputs["Roughness"].default_value = 0.62
    cir_n.inputs["Distortion"].default_value = 0.48
    links.new(mp_cir.outputs["Vector"], cir_n.inputs["Vector"])
    cir_mask = _map_r(cir_n.outputs["Fac"], 0.56, 0.80, 0.0, 0.34, clamp=True, loc=(80, -220))

    # Crisp maritime horizon fade (only lowest 1.5°..4.5° so cumulus banks stand boldly behind Lakhta & Gazprom Arena!)
    h_fade = _map_r(dz_raw, 0.015, 0.075, 0.0, 1.0, clamp=True, loc=(240, -220))
    cum_mask = _m_op("MULTIPLY", cum_raw, h_fade, clamp=True, loc=(440, 220))
    cir_eff = _m_op("MULTIPLY", cir_mask, h_fade, clamp=True, loc=(440, -220))

    # 3. Sun-Aligned Mie Solar Aureole (Day & Sunset Directions)
    dot_day = nodes.new("ShaderNodeVectorMath"); dot_day.operation = "DOT_PRODUCT"; dot_day.location = (-780, 440)
    links.new(tc.outputs["Generated"], dot_day.inputs[0])
    dot_day.inputs[1].default_value = (-0.64, -0.58, 0.44)
    mie_day_raw = _m_op("MAXIMUM", dot_day.outputs["Value"], 0.0, loc=(-560, 440))
    mie_day = _m_op("POWER", mie_day_raw, 8.0, clamp=True, loc=(-360, 440))

    dot_sun = nodes.new("ShaderNodeVectorMath"); dot_sun.operation = "DOT_PRODUCT"; dot_sun.location = (-780, -440)
    links.new(tc.outputs["Generated"], dot_sun.inputs[0])
    dot_sun.inputs[1].default_value = (-0.82, -0.52, 0.14)
    mie_sun_raw = _m_op("MAXIMUM", dot_sun.outputs["Value"], 0.0, loc=(-560, -440))
    mie_sun_wide = _m_op("POWER", mie_sun_raw, 4.5, clamp=True, loc=(-360, -440))
    mie_sun_core = _m_op("POWER", mie_sun_raw, 26.0, clamp=True, loc=(-360, -560))

    # 4. Physical Rayleigh Sky Gradients Calibrated 1-to-1 to Real Photo #2 Photometry (Zenith RGB 65,150,218 -> Horizon 159,204,231!)
    # --- 4A. DAYTIME ST. PETERSBURG BALTIC AZURE SKY (crystal-clear vivid summer blue + luminous horizon!) ---
    z_mid_day = _map_r(dz_abs, 0.00, 0.095, 0.0, 1.0, clamp=True, loc=(-140, 560))
    z_zen_day = _map_r(dz_abs, 0.080, 0.42, 0.0, 1.0, clamp=True, loc=(-140, 440))
    sky_day_low = _mix_rgba(z_mid_day, (0.76, 1.04, 1.32, 1.0), (0.048, 0.32, 0.92, 1.0), loc=(80, 560))
    sky_day_base = _mix_rgba(z_zen_day, sky_day_low, (0.014, 0.165, 0.68, 1.0), loc=(280, 520))
    sky_day_mie = _mix_rgba(_m_op("MULTIPLY", mie_day, 0.24, clamp=True, loc=(280, 380)), sky_day_base, (1.35, 1.20, 1.02, 1.0), loc=(480, 520))
    sky_day_cir = _mix_rgba(_m_op("MULTIPLY", cir_eff, 0.68, clamp=True, loc=(580, 520)), sky_day_mie, (1.18, 1.22, 1.26, 1.0), loc=(680, 520))
    cum_col_day = _mix_rgba(cloud_lit, (0.54, 0.68, 0.86, 1.0), (1.95, 1.94, 1.88, 1.0), loc=(680, 320))
    sky_day_phys = _mix_rgba(cum_mask, sky_day_cir, cum_col_day, loc=(920, 440))

    # --- 4B. GOLDEN HOUR BALTIC SUNSET SKY (peak f=1303 — dramatic deep indigo zenith + fiery sunset clouds!) ---
    z_mid_sun = _map_r(dz_abs, 0.00, 0.085, 0.0, 1.0, clamp=True, loc=(-140, -560))
    z_zen_sun = _map_r(dz_abs, 0.075, 0.38, 0.0, 1.0, clamp=True, loc=(-140, -680))
    sky_sun_low = _mix_rgba(z_mid_sun, (1.28, 0.46, 0.16, 1.0), (0.28, 0.16, 0.32, 1.0), loc=(80, -560))
    sky_sun_base = _mix_rgba(z_zen_sun, sky_sun_low, (0.028, 0.058, 0.19, 1.0), loc=(280, -600))
    sky_sun_glow = _mix_rgba(_m_op("MULTIPLY", mie_sun_wide, 0.60, clamp=True, loc=(280, -460)), sky_sun_base, (1.52, 0.62, 0.20, 1.0), loc=(480, -560))
    sky_sun_core = _mix_rgba(_m_op("MULTIPLY", mie_sun_core, 0.82, clamp=True, loc=(480, -700)), sky_sun_glow, (2.40, 1.28, 0.50, 1.0), loc=(680, -560))
    cum_col_sun = _mix_rgba(cloud_lit, (0.085, 0.075, 0.165, 1.0), (1.75, 0.58, 0.20, 1.0), loc=(680, -380))
    sky_sun_phys = _mix_rgba(cum_mask, sky_sun_core, cum_col_sun, loc=(920, -480))

    # --- 4C. ST. PETERSBURG BLUE-HOUR / NIGHT SKY + SUBTLE NORDIC STARS (peak f=1410) ---
    z_mid_ngt = _map_r(dz_abs, 0.00, 0.18, 0.0, 1.0, clamp=True, loc=(-140, -860))
    sky_ngt_base = _mix_rgba(z_mid_ngt, (0.042, 0.068, 0.128, 1.0), (0.009, 0.016, 0.042, 1.0), loc=(80, -860))
    cum_col_ngt = _mix_rgba(cloud_lit, (0.012, 0.020, 0.045, 1.0), (0.052, 0.072, 0.118, 1.0), loc=(280, -860))
    sky_ngt_cl = _mix_rgba(_m_op("MULTIPLY", cum_mask, 0.65, clamp=True, loc=(280, -760)), sky_ngt_base, cum_col_ngt, loc=(480, -860))
    # Pinpoint Nordic stars above Dz > 0.18 where sky is clear of clouds
    vor_st = nodes.new("ShaderNodeTexVoronoi"); vor_st.location = (80, -1040)
    vor_st.inputs["Scale"].default_value = 185.0
    links.new(tc.outputs["Generated"], vor_st.inputs["Vector"])
    st_pt = _map_r(vor_st.outputs["Distance"], 0.0, 0.036, 1.0, 0.0, clamp=True, loc=(280, -1040))
    st_alt = _map_r(dz_raw, 0.14, 0.36, 0.0, 1.0, clamp=True, loc=(280, -1160))
    st_clr = _m_op("SUBTRACT", 1.0, cum_mask, clamp=True, loc=(480, -1040))
    st_fac = _m_op("MULTIPLY", _m_op("MULTIPLY", st_pt, st_alt, clamp=True, loc=(480, -1140)), st_clr, clamp=True, loc=(680, -1040))
    sky_ngt_phys = _mix_rgba(_m_op("MULTIPLY", st_fac, 0.55, clamp=True, loc=(760, -960)), sky_ngt_cl, (0.85, 0.92, 1.0, 1.0), loc=(920, -860))

    # 5. Subtle 4K Poly Haven HDRI directional modulation (strongest at sunset/night where photo clouds shine!)
    mp_hdri = nodes.new("ShaderNodeMapping"); mp_hdri.location = (-1400, -980)
    mp_hdri.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(115.0))
    links.new(tc.outputs["Generated"], mp_hdri.inputs["Vector"])

    def _blend_with_hdri(phys_col, fname, hdri_weight, loc_y):
        path = os.path.join(HDRI_DIR, fname)
        if os.path.isfile(path) and hdri_weight > 0.01:
            env = nodes.new("ShaderNodeTexEnvironment"); env.location = (920, loc_y - 160)
            env.image = bpy.data.images.load(path, check_existing=True)
            links.new(mp_hdri.outputs["Vector"], env.inputs["Vector"])
            return _mix_rgba(hdri_weight, phys_col, env.outputs["Color"], loc=(1140, loc_y))
        return phys_col

    col_day = _blend_with_hdri(sky_day_phys, "kloofendal_48d_partly_cloudy_puresky_4k.hdr", 0.16, 440)
    col_sun = _blend_with_hdri(sky_sun_phys, "belfast_sunset_puresky_4k.hdr", 0.34, -480)
    col_ngt = _blend_with_hdri(sky_ngt_phys, "kloppenheim_06_puresky_4k.hdr", 0.45, -860)

    # 6. Camera/Glossy vs Diffuse Dual-Strength IBL (vivid sky reflections + balanced AgX lighting!)
    lp = nodes.new("ShaderNodeLightPath"); lp.location = (1140, 200)
    is_vis_or_ref = _m_op("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"], clamp=True, loc=(1340, 200))

    def _make_dual_bg(label, col_soc, str_diff, str_vis, loc_y):
        bg_d = nodes.new("ShaderNodeBackground"); bg_d.name = f"BG_{label}_Diff"; bg_d.location = (1380, loc_y + 40)
        bg_d.inputs["Strength"].default_value = str_diff
        links.new(col_soc, bg_d.inputs["Color"])
        bg_v = nodes.new("ShaderNodeBackground"); bg_v.name = f"BG_{label}_Vis"; bg_v.location = (1380, loc_y - 80)
        bg_v.inputs["Strength"].default_value = str_vis
        links.new(col_soc, bg_v.inputs["Color"])
        mx = nodes.new("ShaderNodeMixShader"); mx.name = f"BG_{label}"; mx.location = (1580, loc_y)
        links.new(is_vis_or_ref, mx.inputs["Fac"])
        links.new(bg_d.outputs["Background"], mx.inputs[1])
        links.new(bg_v.outputs["Background"], mx.inputs[2])
        return mx

    bg_day = _make_dual_bg("Day", col_day, 1.80, 1.55, 340)
    bg_sun = _make_dual_bg("Sunset", col_sun, 0.44, 0.84, -120)
    bg_ngt = _make_dual_bg("BlueHour", col_ngt, 0.15, 0.34, -560)

    out = nodes.new("ShaderNodeOutputWorld"); out.location = (2240, 0)
    mix_dn = nodes.new("ShaderNodeMixShader"); mix_dn.name = "Mix_Day_Sunset"; mix_dn.location = (1820, 80)
    mix_night = nodes.new("ShaderNodeMixShader"); mix_night.name = "Mix_Dusk_Night"; mix_night.location = (2040, 0)
    links.new(bg_day.outputs["Shader"], mix_dn.inputs[1])
    links.new(bg_sun.outputs["Shader"], mix_dn.inputs[2])
    links.new(mix_dn.outputs["Shader"], mix_night.inputs[1])
    links.new(bg_ngt.outputs["Shader"], mix_night.inputs[2])
    links.new(mix_night.outputs["Shader"], out.inputs["Surface"])

    # Exact St. Petersburg day -> golden hour (peak f=1303!) -> blue hour -> night timeline
    f_sunset = dusk_start
    f_gold_peak = min(total_frames - 40, dusk_start + 38)   # 1303 when dusk_start=1265!
    f_blue = min(total_frames - 20, dusk_start + 100)       # 1365
    f_night = min(total_frames - 5, dusk_start + 140)       # 1405
    for f, fac in [(1, 0.0), (f_sunset - 15, 0.0), (f_gold_peak, 1.0), (total_frames, 1.0)]:
        mix_dn.inputs["Factor"].default_value = fac
        mix_dn.inputs["Factor"].keyframe_insert("default_value", frame=f)

    for f, fac in [(1, 0.0), (f_gold_peak + 10, 0.0), (f_blue, 0.78), (f_night, 0.98), (total_frames, 1.0)]:
        mix_night.inputs["Factor"].default_value = fac
        mix_night.inputs["Factor"].keyframe_insert("default_value", frame=f)

    # Directional Sun key aligned with sky Mie glow
    sun_data = bpy.data.lights.get("Sun_Lakhta_Data") or bpy.data.lights.new("Sun_Lakhta_Data", type='SUN')
    sun_data.angle = math.radians(1.25)
    sun_obj = bpy.data.objects.get("Sun_Lakhta")
    if not sun_obj:
        sun_obj = bpy.data.objects.new("Sun_Lakhta", sun_data)
        scene.collection.objects.link(sun_obj)
    sun_obj.location = (180.0, -350.0, 600.0)

    sun_keys = [
        (1, (math.radians(52.0), math.radians(10.0), math.radians(-48.0)), 3.85, (1.0, 0.96, 0.90)),
        (f_sunset - 12, (math.radians(52.0), math.radians(10.0), math.radians(-48.0)), 3.85, (1.0, 0.96, 0.90)),
        (f_gold_peak, (math.radians(83.0), math.radians(6.0), math.radians(-58.0)), 2.15, (1.0, 0.66, 0.34)),
        (f_blue, (math.radians(96.0), math.radians(2.0), math.radians(-68.0)), 0.26, (0.55, 0.68, 0.96)),
        (f_night, (math.radians(108.0), math.radians(0.0), math.radians(-72.0)), 0.14, (0.45, 0.60, 0.92)),
        (total_frames, (math.radians(108.0), math.radians(0.0), math.radians(-72.0)), 0.14, (0.45, 0.60, 0.92)),
    ]
    for f, rot, energy, col in sun_keys:
        sun_obj.rotation_euler = rot
        sun_obj.keyframe_insert("rotation_euler", frame=f)
        sun_data.energy = energy
        sun_data.keyframe_insert("energy", frame=f)
        sun_data.color = col
        sun_data.keyframe_insert("color", frame=f)

    return world


def build_east_cape_trees(parent_col, mats):
    """
    Supplements sparse 3DGS East Cape foliage (X=+154..+200) with ~22 slender multi-branch
    birch & Baltic pine trees with textured organic foliage tufts strictly inside East Promenade
    lawn zones (auto-gated Stage 3+ by 'Promenade' naming in lakhta_animation.py).
    """
    mat_birch_bark = _resolve_mat(mats, ["nordic_birch_bark", "visitor_white_sculpt", "podium"], "Fallback_Birch_Bark", (0.82, 0.80, 0.77, 1.0), roughness=0.72)
    mat_pine_bark = _resolve_mat(mats, ["tree_trunk_bark", "visitor_wood_slat", "embankment"], "Fallback_Pine_Bark", (0.34, 0.22, 0.14, 1.0), roughness=0.85)
    mat_fol_birch = _resolve_mat(mats, ["baltic_birch_foliage", "foliage_birch", "park300_birch", "foliage_park"], "Fallback_EastCape_Birch_Fol", (0.18, 0.34, 0.09, 1.0), roughness=0.58)
    if "Fallback" in mat_fol_birch.name:
        mat_fol_birch = _create_foliage_material(
            "Mat_Lakhta_EastCape_Birch_Foliage",
            (0.08, 0.19, 0.05, 1.0), (0.18, 0.34, 0.09, 1.0), (0.30, 0.45, 0.14, 1.0),
        )
    mat_fol_pine = _resolve_mat(mats, ["baltic_pine_foliage", "foliage_pine", "park300_pine"], "Fallback_EastCape_Pine_Fol", (0.10, 0.22, 0.09, 1.0), roughness=0.62)
    if "Fallback" in mat_fol_pine.name:
        mat_fol_pine = _create_foliage_material(
            "Mat_Lakhta_EastCape_Pine_Foliage",
            (0.05, 0.13, 0.05, 1.0), (0.10, 0.22, 0.09, 1.0), (0.17, 0.30, 0.13, 1.0),
        )

    # Verified outer East Cape park pockets strictly clear of Diagonal Entrance Plaza
    # (X=105..198, Y=-68..+34) and all cape_southbound / roundabout roadways.
    raw_tree_specs = [
        # Outer South-East Cape Park Pocket (east of cape_southbound hairpin, X>=169, Y in [-126..-74])
        (171.0, -118.0, 6.8, "birch", 0.2),
        (178.5, -114.0, 7.6, "pine", 1.1),
        (183.0, -104.0, 6.2, "birch", 2.0),
        (174.0, -96.0, 8.4, "pine", 0.7),
        (181.5, -87.0, 7.1, "birch", 1.8),
        (172.0, -79.0, 6.5, "birch", 2.7),
        # Outer North-East Cape Park Pocket (east of cape_southbound, south of roundabout, X>=186, Y in [58..102])
        (188.0, 64.0, 7.2, "birch", 0.6),
        (196.0, 72.0, 9.2, "pine", 1.9),
        (201.0, 84.0, 6.7, "birch", 2.5),
        (190.0, 93.0, 8.4, "pine", 1.0),
    ]

    # Programmatic guard: zero trees in Diagonal Entrance Plaza or within 8.5m of any East Cape roadway
    cape_road_segs = [
        (149.6, 132.9), (163.0, 116.8), (160.9, 102.9), (143.2, 82.7), (130.5, 59.6),
        (138.0, 42.0), (164.0, 32.0), (188.0, 22.0), (191.0, 0.0), (191.0, -24.0),
        (188.0, -52.0), (168.0, -68.0), (136.0, -74.0), (124.4, -88.0), (126.1, -120.3),
        (139.8, -141.8), (156.3, -140.1), (160.8, -126.7), (155.4, -113.8), (140.7, -94.0),
        (134.9, -77.7), (139.0, -68.0), (172.0, -60.0), (195.0, -48.0), (196.5, -18.0),
        (196.0, 16.0), (186.0, 38.0), (162.0, 56.0), (152.0, 76.7), (170.8, 100.4),
        (177.0, 112.9), (188.0, 140.2),
    ]

    def _pt_seg_dist(px, py, ax, ay, bx, by):
        vx, vy = bx - ax, by - ay
        l2 = vx * vx + vy * vy
        t = 0.0 if l2 < 1e-6 else max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
        return math.hypot(px - (ax + t * vx), py - (ay + t * vy))

    tree_specs = []
    for spec in raw_tree_specs:
        tx, ty = spec[0], spec[1]
        if 105.0 <= tx <= 198.0 and -68.0 <= ty <= 34.0:
            continue
        min_d = min(_pt_seg_dist(tx, ty, *cape_road_segs[i], *cape_road_segs[i + 1]) for i in range(len(cape_road_segs) - 1))
        if min_d < 8.5:
            continue
        tree_specs.append(spec)

    bm_trees = bmesh.new()
    for idx_t, (tx, ty, h, kind, ang) in enumerate(tree_specs):
        if kind == "pine":
            _add_photorealistic_tree(
                bm_trees, (tx, ty, 0.0), h, species="pine", yaw=ang, seed=idx_t * 17 + 5,
                mat_bark=1, mat_dark=3, mat_mid=3, mat_light=3,
            )
        else:
            sp = "linden" if (idx_t % 3 == 1) else ("maple" if (idx_t % 3 == 2) else "birch")
            _add_photorealistic_tree(
                bm_trees, (tx, ty, 0.0), h, species=sp, yaw=ang, seed=idx_t * 17 + 11,
                mat_bark=0, mat_dark=3, mat_mid=2, mat_light=2,
            )

    obj = _finalize_bmesh_obj(
        bm_trees, "Mesh_Lakhta_Promenade_East_Cape_Trees", "Lakhta_Promenade_East_Cape_Trees",
        parent_col, [mat_birch_bark, mat_pine_bark, mat_fol_birch, mat_fol_pine], stage=3,
    )
    if obj:
        obj["east_cape_trees_count"] = len(tree_specs)
    return obj


def build_local_osm_streets(parent_col, osm_data, wf_data, mats, z_sampler=None):
    """
    Extrudes crisp 3D OSM local/residential streets, sidewalks/curbs & pedestrian paths
    (`Lakhta_Local_OSM_Streets`) across Olgino, Historic Lakhta, and Primorsky outside the
    peninsula, KZ-2/NW harbor, Park 300-letiya beaches/alleys, and Primorskoye Shosse
    corridors owned by `lakhta_peninsula_paving` and `lakhta_city_landmarks`.
    """
    mat_asphalt = _resolve_mat(mats, ["road_asphalt", "embankment"], "Fallback_Local_Asphalt", (0.11, 0.115, 0.125, 1.0), roughness=0.84)
    mat_curb = _resolve_mat(mats, ["waterfront_granite", "promenade_granite", "podium"], "Fallback_Local_Curb", (0.44, 0.43, 0.42, 1.0), roughness=0.72)
    mat_stripe = _resolve_mat(mats, ["visitor_white_sculpt", "podium"], "Fallback_Local_Stripe", (0.76, 0.77, 0.78, 1.0), roughness=0.65)
    mat_crosswalk = _resolve_mat(mats, ["crosswalk_white_paint", "visitor_white_sculpt", "podium"], "Fallback_Local_Crosswalk", (0.86, 0.87, 0.88, 1.0), roughness=0.58)
    mat_pole = _resolve_mat(mats, ["brushed_stainless", "mullion", "steel_columns"], "Fallback_Local_LampPole", (0.24, 0.26, 0.29, 1.0), metallic=0.82, roughness=0.32)
    mat_glow = _resolve_mat(mats, ["street_lamp_warm", "plaza_warm_led"], "Fallback_Local_LampGlow", (1.0, 0.80, 0.46, 1.0), emission_color=(1.0, 0.76, 0.38, 1.0), emission_strength=4.5)
    mat_shelter_glass = _resolve_mat(mats, ["begovaya_metro_glass", "atrium_clear_glass", "glass"], "Fallback_Shelter_Glass", (0.78, 0.86, 0.90, 1.0), roughness=0.06)
    mat_bench_wood = _resolve_mat(mats, ["visitor_wood_slat", "oak_slats", "wood_bench"], "Fallback_Shelter_Wood", (0.36, 0.23, 0.13, 1.0), roughness=0.62)
    mat_car_silver = _resolve_mat(mats, [], "Mat_Local_Car_Silver", (0.64, 0.67, 0.71, 1.0), metallic=0.82, roughness=0.22)
    mat_car_navy = _resolve_mat(mats, [], "Mat_Local_Car_Navy", (0.055, 0.105, 0.22, 1.0), metallic=0.78, roughness=0.24)
    mat_car_dark = _resolve_mat(mats, [], "Mat_Local_Car_Dark", (0.075, 0.080, 0.090, 1.0), metallic=0.72, roughness=0.26)
    mat_car_white = _resolve_mat(mats, [], "Mat_Local_Car_White", (0.84, 0.85, 0.87, 1.0), metallic=0.35, roughness=0.22)
    mat_tire = _resolve_mat(mats, [], "Mat_Local_Car_Tire", (0.04, 0.042, 0.045, 1.0), roughness=0.88)
    mat_headlight = _resolve_mat(mats, ["street_lamp_warm", "plaza_warm_led"], "Fallback_Local_Headlight", (1.0, 0.94, 0.82, 1.0), emission_color=(1.0, 0.92, 0.76, 1.0), emission_strength=6.0)
    mat_taillight = _resolve_mat(mats, ["beacon"], "Fallback_Local_Taillight", (0.95, 0.08, 0.06, 1.0), emission_color=(1.0, 0.06, 0.04, 1.0), emission_strength=4.5)
    mat_boulder = _resolve_mat(mats, ["park300_shore_boulder", "breakwater_boulder", "waterfront_granite"], "Fallback_Olgino_Boulder", (0.34, 0.33, 0.31, 1.0), roughness=0.86)

    road_hw_map = {
        "primary": 5.2,
        "primary_link": 3.6,
        "secondary": 4.2,
        "secondary_link": 3.2,
        "tertiary": 3.4,
        "tertiary_link": 2.8,
        "residential": 2.6,
        "unclassified": 2.6,
        "living_street": 2.2,
        "service": 2.0,
    }
    skip_names = ("Приморск", "Высотная", "Воздушная", "Прозрачный", "Кристальный", "Лахтинский мост", "ЗСД", "Бобыльская", "Яхтенный")
    geo_water = _extract_razliv_bobylka_and_islands(osm_data, wf_data)
    water_polys = geo_water["water_polys"]

    def _is_krestovsky_surfacing_excl(x, y):
        """Exclude Krestovsky Arena outer ring (R=295m), Kirov Square & Yakhtenny Arrival Plaza owned by SPB_Krestovsky_Ground_Surfacing."""
        ax_e, ay_e = GAZPROM_ARENA_CENTER
        if (x - ax_e) ** 2 + (y - ay_e) ** 2 < 295.0 * 295.0:
            return True
        if _is_gazprom_arena_exclusion(x, y) or _is_victory_park_alley_clear(x, y):
            return True
        # Yakhtenny Bridge South Arrival Plaza & Waterfront apron
        if 2120.0 <= x <= 2340.0 and -1405.0 <= y <= -1200.0:
            return True
        return False

    def _is_local_road_clear(x, y):
        if abs(x) > 2500.0 or abs(y) > 2500.0:
            return False
        if _in_hero_peninsula(x, y, margin=8.0):
            return False
        if -980.0 <= x <= -240.0 and -520.0 <= y <= 230.0:
            return False
        # Corridor service yards, Бобыльская ул. & ТПУ Новая Лахта owned by lakhta_peninsula_paving
        if -650.0 <= x <= 60.0 and 100.0 <= y <= 358.0:
            return False
        if 600.0 <= x <= 1850.0 and y <= -300.0:
            return False
        if _is_krestovsky_surfacing_excl(x, y):
            return False
        if _pt_in_poly_list(x, y, water_polys):
            return False
        if z_sampler is not None and _terrain_z_at(x, y, z_sampler) < -0.05:
            return False
        return True

    def _is_krestovsky_park_lawn(x, y):
        return 1700.0 <= x <= 2500.0 and -1400.0 <= y <= -920.0

    def _is_olgino_lanes_dup(cx, cy, hw):
        if hw not in ("residential", "living_street", "unclassified", "service"):
            return False
        if 370.0 <= cx <= 705.0 and -195.0 <= cy <= 268.0:
            return False
        if cx >= 655.0 or (cx >= 540.0 and cy < -195.0):
            return False
        return True

    def _emit_road_strip(s_pts, hw_half_w, hw, allow_median=False):
        _add_extruded_strip(
            bm_st, s_pts, hw_half_w + 1.25,
            z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.05) + 0.09,
            z_bot_fn=lambda px, py, zt: zt - 0.35,
            mat_index=1, cap_ends=False,
        )
        _add_extruded_strip(
            bm_st, s_pts, hw_half_w,
            z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.05) + 0.135,
            z_bot_fn=lambda px, py, zt: zt - 0.10,
            mat_index=0, cap_ends=False,
        )
        if hw in ("primary", "secondary", "tertiary"):
            # Skip center markings/medians inside Begovaya intersection box so Metro crosswalks & tram tracks stay crisp
            stripe_seg = []
            for spx, spy in s_pts:
                if 1335.0 <= spx <= 1430.0 and 135.0 <= spy <= 225.0:
                    if len(stripe_seg) >= 2:
                        _add_extruded_strip(
                            bm_st, stripe_seg, 0.24 if allow_median else 0.09,
                            z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.05) + (0.21 if allow_median else 0.15),
                            z_bot_fn=lambda px, py, zt: zt - (0.10 if allow_median else 0.02),
                            mat_index=(1 if allow_median else 2), cap_ends=False,
                        )
                    stripe_seg = []
                else:
                    stripe_seg.append((spx, spy))
            if len(stripe_seg) >= 2:
                _add_extruded_strip(
                    bm_st, stripe_seg, 0.24 if allow_median else 0.09,
                    z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.05) + (0.21 if allow_median else 0.15),
                    z_bot_fn=lambda px, py, zt: zt - (0.10 if allow_median else 0.02),
                    mat_index=(1 if allow_median else 2), cap_ends=False,
                )
            # Crisp raised outer granite road curbs within R <= 2,000 m (clear of Begovaya intersection)
            for i in range(len(s_pts) - 1):
                x0, y0 = s_pts[i]
                x1, y1 = s_pts[i + 1]
                mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
                if mx * mx + my * my > 4000000.0:
                    continue
                if 1325.0 <= mx <= 1440.0 and 125.0 <= my <= 235.0:
                    continue
                sl = math.hypot(x1 - x0, y1 - y0)
                if sl < 4.0:
                    continue
                nx, ny = -(y1 - y0) / sl, (x1 - x0) / sl
                yaw_c = math.atan2(y1 - y0, x1 - x0)
                zc = max(_terrain_z_at(mx, my, z_sampler), 0.05) + 0.14
                for sgn in (-1.0, 1.0):
                    cx_k = mx + nx * sgn * (hw_half_w + 0.14)
                    cy_k = my + ny * sgn * (hw_half_w + 0.14)
                    _add_box_prim(bm_st, (cx_k, cy_k, zc + 0.045), (sl * 0.96, 0.24, 0.11), yaw=yaw_c, mat_index=1)

    bm_st = bmesh.new()
    bm_poles = bmesh.new()
    bm_glow = bmesh.new()
    bm_furn = bmesh.new()
    lamp_grid = set()
    arterial_segs = []
    st_count = 0

    def _subdivide_polyline(pts, max_step=12.0):
        if len(pts) < 2:
            return pts
        out = [pts[0]]
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            d = math.hypot(x1 - x0, y1 - y0)
            if d > max_step:
                n_s = int(math.ceil(d / max_step))
                for k in range(1, n_s):
                    t = k / n_s
                    out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
            out.append((x1, y1))
        return out

    for r in osm_data.get("roads_bridges", []):
        if r.get("bridge"):
            continue
        hw_type = str(r.get("highway") or "")
        if hw_type not in road_hw_map:
            continue
        r_name = str(r.get("name") or "")
        if any(k in r_name for k in skip_names):
            continue
        pts = r.get("pts_xy") or []
        if len(pts) < 2:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        # Skip roads already extruded by lakhta_peninsula_paving within [-1350..1350, 160..950]
        if hw_type in ("primary", "secondary", "tertiary") and (-1350.0 <= cx <= 1350.0 and 160.0 <= cy <= 950.0):
            continue
        # Keep highway/rail strip in [-1450..1450, 240..410] clear of minor service links
        if hw_type in ("service", "unclassified") and (-1450.0 <= cx <= 1450.0 and 240.0 <= cy <= 410.0):
            continue
        # Skip unfinished Shuvalovsky Prospekt service stubs terminating over Razliv water (arch_18)
        if hw_type == "service" and "Шувалов" in r_name and (-900.0 <= cx <= 850.0 and 260.0 <= cy <= 640.0):
            continue
        # Keep Begovaya Metro Plaza & Pavilions clear of minor service links (preserve Savushkina & Turistskaya!)
        if hw_type == "service" and (1305.0 <= cx <= 1470.0 and 105.0 <= cy <= 245.0):
            continue

        olgino_dup = _is_olgino_lanes_dup(cx, cy, hw_type)
        skip_kres_strip = hw_type in ("service", "unclassified", "residential", "living_street")
        half_w = road_hw_map[hw_type]
        seg = []
        is_target_art = (
            hw_type in ("primary", "secondary", "tertiary")
            and any(k in r_name for k in ("Савушкина", "Приморский проспект", "Школьная", "Туристская", "Яхтенная", "Беговая", "Оптиков"))
        )
        allow_med = (
            hw_type in ("primary", "secondary")
            and any(k in r_name for k in ("Приморский проспект", "Школьная"))
            and "Савушкина" not in r_name
        )
        for x, y in _subdivide_polyline(pts, max_step=8.0):
            if (
                _is_local_road_clear(x, y)
                and not (skip_kres_strip and _is_krestovsky_park_lawn(x, y))
                and not _is_gazprom_arena_exclusion(x, y)
            ):
                seg.append((x, y))
            else:
                if len(seg) >= 2:
                    s_pts = _simplify_polyline(seg, min_step=3.0)
                    if not olgino_dup:
                        _emit_road_strip(s_pts, half_w, hw_type, allow_median=allow_med)
                        if is_target_art:
                            arterial_segs.append((s_pts, half_w, r_name))
                    st_count += 1
                seg = []
        if len(seg) >= 2:
            s_pts = _simplify_polyline(seg, min_step=3.0)
            if not olgino_dup:
                _emit_road_strip(s_pts, half_w, hw_type, allow_median=allow_med)
                if is_target_art:
                    arterial_segs.append((s_pts, half_w, r_name))
            if hw_type in ("primary", "secondary", "tertiary", "residential") and abs(cx) <= 2100.0 and abs(cy) <= 2100.0:
                acc_d = 30.0
                for idx in range(len(s_pts) - 1):
                    x0, y0 = s_pts[idx]
                    x1, y1 = s_pts[idx + 1]
                    sl = math.hypot(x1 - x0, y1 - y0)
                    acc_d += sl
                    if acc_d >= 72.0 and sl > 1e-3:
                        acc_d = 0.0
                        gk = (int(round(x1 / 38.0)), int(round(y1 / 38.0)))
                        if gk not in lamp_grid:
                            lamp_grid.add(gk)
                            nx, ny = -(y1 - y0) / sl, (x1 - x0) / sl
                            lx, ly = x1 + nx * (half_w + 0.9), y1 + ny * (half_w + 0.9)
                            zt = max(_terrain_z_at(lx, ly, z_sampler), 0.05)
                            _add_strut(bm_poles, (lx, ly, zt - 0.1), (lx, ly, zt + 5.8), radius=0.09, segments=5, mat_index=0)
                            _add_box_prim(bm_glow, (lx - nx * 0.65, ly - ny * 0.65, zt + 5.85), (0.48, 0.22, 0.12), yaw=math.atan2(-ny, -nx), mat_index=0)
            st_count += 1

    # Local sidewalks / walkways outside peninsula & Park 300-letiya
    if wf_data:
        for pw in wf_data.get("pedestrian_ways", []):
            if pw.get("bridge"):
                continue
            pts = pw.get("pts_xy") or []
            if len(pts) < 2:
                continue
            seg = []
            for x, y in _subdivide_polyline(pts, max_step=8.0):
                in_begovaya_plaza = (1305.0 <= x <= 1470.0 and 105.0 <= y <= 245.0) or (1345.0 <= x <= 1425.0 and 35.0 <= y <= 110.0)
                in_north_marsh = (-400.0 <= x <= 620.0 and 290.0 <= y <= 540.0)
                if (
                    _is_local_road_clear(x, y)
                    and not in_begovaya_plaza
                    and not in_north_marsh
                    and not _is_krestovsky_park_lawn(x, y)
                    and not _is_gazprom_arena_exclusion(x, y)
                ):
                    seg.append((x, y))
                else:
                    if len(seg) >= 2:
                        s_pts = _simplify_polyline(seg, min_step=3.0)
                        _add_extruded_strip(
                            bm_st, s_pts, 1.15,
                            z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.05) + 0.095,
                            z_bot_fn=lambda px, py, zt: zt - 0.24,
                            mat_index=1, cap_ends=False,
                        )
                    seg = []
            if len(seg) >= 2:
                s_pts = _simplify_polyline(seg, min_step=3.0)
                _add_extruded_strip(
                    bm_st, s_pts, 1.15,
                    z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.05) + 0.095,
                    z_bot_fn=lambda px, py, zt: zt - 0.24,
                    mat_index=1, cap_ends=False,
                )

    # Sprint 8: Pedestrian crosswalks, modern glass bus shelters & ~35 street vehicles inside R <= 2,000 m
    # strictly avoiding Begovaya intersection (1305..1470, 105..245) and Hero Peninsula
    cw_pts = []
    shelter_pts = []
    veh_pts = []

    def _is_r2km_furn_ok(px, py):
        if px * px + py * py > 4000000.0:
            return False
        if 1305.0 <= px <= 1470.0 and 105.0 <= py <= 245.0:
            return False
        if 1340.0 <= px <= 1425.0 and 35.0 <= py <= 115.0:
            return False
        if _in_hero_peninsula(px, py, margin=18.0):
            return False
        if -980.0 <= px <= -240.0 and -520.0 <= py <= 230.0:
            return False
        return True

    def _min_dist(px, py, pts_list):
        if not pts_list:
            return 1e9
        return min(math.hypot(px - q[0], py - q[1]) for q in pts_list)

    for s_pts, half_w, _rname in arterial_segs:
        for i in range(len(s_pts) - 1):
            x0, y0 = s_pts[i]
            x1, y1 = s_pts[i + 1]
            sl = math.hypot(x1 - x0, y1 - y0)
            if sl < 8.0:
                continue
            tx, ty = (x1 - x0) / sl, (y1 - y0) / sl
            nx, ny = -ty, tx
            yaw = math.atan2(ty, tx)
            # Sample candidate points along segment
            n_samp = max(1, int(sl / 22.0))
            for k in range(n_samp):
                frac = (k + 0.5) / n_samp
                mx = x0 + (x1 - x0) * frac
                my = y0 + (y1 - y0) * frac
                if not _is_r2km_furn_ok(mx, my):
                    continue
                zt = max(_terrain_z_at(mx, my, z_sampler), 0.05) + 0.135
                # Crosswalks every ~165m
                if _min_dist(mx, my, cw_pts) >= 165.0 and sl >= 18.0:
                    cw_pts.append((mx, my))
                    n_bars = max(4, int(half_w * 2.0 / 0.95))
                    for bi in range(n_bars):
                        lat = -half_w + 0.55 + bi * ((half_w * 2.0 - 1.1) / max(1, n_bars - 1))
                        _add_box_prim(
                            bm_st, (mx + nx * lat, my + ny * lat, zt + 0.012),
                            (2.8, 0.44, 0.014), yaw=yaw, mat_index=3,
                        )
                # Glass bus shelters every ~210m (up to 10)
                if len(shelter_pts) < 10 and _min_dist(mx, my, shelter_pts) >= 210.0 and _min_dist(mx, my, cw_pts) >= 14.0:
                    sx, sy = mx + nx * (half_w + 2.05), my + ny * (half_w + 2.05)
                    sz = max(_terrain_z_at(sx, sy, z_sampler), 0.05) + 0.09
                    shelter_pts.append((mx, my))
                    # Roof overhang & 4 steel posts
                    _add_box_prim(bm_furn, (sx, sy, sz + 2.48), (4.4, 1.55, 0.12), yaw=yaw, mat_index=0)
                    _add_box_prim(bm_furn, (sx, sy, sz + 2.39), (3.8, 0.28, 0.05), yaw=yaw, mat_index=2)
                    for pu in (-1.95, 1.95):
                        for pv in (-0.60, 0.60):
                            px_p = sx + tx * pu + nx * pv
                            py_p = sy + ty * pu + ny * pv
                            _add_strut(bm_furn, (px_p, py_p, sz - 0.05), (px_p, py_p, sz + 2.44), radius=0.055, segments=6, mat_index=0)
                    # Back & side tempered glass panels + timber bench
                    _add_box_prim(bm_furn, (sx + nx * 0.60, sy + ny * 0.60, sz + 1.24), (3.9, 0.06, 2.25), yaw=yaw, mat_index=1)
                    _add_box_prim(bm_furn, (sx - tx * 1.95, sy - ty * 1.95, sz + 1.24), (0.06, 1.18, 2.25), yaw=yaw, mat_index=1)
                    _add_box_prim(bm_furn, (sx + nx * 0.18, sy + ny * 0.18, sz + 0.46), (2.6, 0.48, 0.08), yaw=yaw, mat_index=3)
                # Off-lane roadside curb parking bays every ~38m (strictly outside driving lanes so moving traffic is unobstructed)
                if len(veh_pts) < 28 and _min_dist(mx, my, veh_pts) >= 38.0 and _min_dist(mx, my, cw_pts) >= 14.0 and _min_dist(mx, my, shelter_pts) >= 16.0:
                    side_dir = 1.0 if (len(veh_pts) % 2 == 0) else -1.0
                    lat_off = -side_dir * (half_w + 2.35)
                    vx, vy = mx + nx * lat_off, my + ny * lat_off
                    vyaw = yaw if side_dir > 0 else (yaw + math.pi)
                    vtx, vty = math.cos(vyaw), math.sin(vyaw)
                    vnx, vny = -vty, vtx
                    vz = max(_terrain_z_at(vx, vy, z_sampler), 0.05) + 0.11
                    veh_pts.append((mx, my))
                    # Paved curb pull-out parking bay pad under parked vehicle
                    _add_box_prim(bm_st, (vx, vy, vz - 0.04), (6.4, 2.55, 0.14), yaw=yaw, mat_index=0)
                    body_mat = 4 + (len(veh_pts) % 4)  # silver, navy, dark, white
                    v_len = 4.55 if (len(veh_pts) % 3 == 0) else 4.25
                    v_wid = 1.82
                    v_bh = 0.72
                    # Lower chassis + upper cabin/greenhouse (parked cleanly off-lane)
                    _add_box_prim(bm_furn, (vx, vy, vz + 0.24 + v_bh * 0.5), (v_len, v_wid, v_bh), yaw=vyaw, mat_index=body_mat)
                    _add_box_prim(bm_furn, (vx - vtx * 0.25, vy - vty * 0.25, vz + 0.96 + 0.28), (v_len * 0.54, v_wid * 0.86, 0.54), yaw=vyaw, mat_index=1)
                    for wx in (-v_len * 0.30, v_len * 0.30):
                        for wy in (-v_wid * 0.48, v_wid * 0.48):
                            wpx = vx + vtx * wx + vnx * wy
                            wpy = vy + vty * wx + vny * wy
                            _add_strut(bm_furn, (wpx - vnx * 0.12, wpy - vny * 0.12, vz + 0.34), (wpx + vnx * 0.12, wpy + vny * 0.12, vz + 0.34), radius=0.34, segments=8, mat_index=8)
                    for ly_off in (-v_wid * 0.34, v_wid * 0.34):
                        _add_box_prim(bm_furn, (vx + vtx * (v_len * 0.50 + 0.02) + vnx * ly_off, vy + vty * (v_len * 0.50 + 0.02) + vny * ly_off, vz + 0.62), (0.06, 0.26, 0.14), yaw=vyaw, mat_index=9)
                        _add_box_prim(bm_furn, (vx - vtx * (v_len * 0.50 + 0.02) + vnx * ly_off, vy - vty * (v_len * 0.50 + 0.02) + vny * ly_off, vz + 0.64), (0.06, 0.26, 0.14), yaw=vyaw, mat_index=10)

    # Olgino Coastal Embankment Trim within R <= 2,000 m (X=-1960..-974 along true shoreline contour)
    bm_olg_emb = bmesh.new()
    shore_curves = []
    for x0_s, x1_s, y_lo, y_hi, step_x in (
        (-1440.0, -974.0, -40.0, 220.0, 18.0),
        (-1960.0, -1560.0, 260.0, 460.0, 22.0),
    ):
        curve = []
        xc = x0_s
        while xc <= x1_s:
            found_y = None
            yc = y_lo
            while yc <= y_hi:
                if _terrain_z_at(xc, yc, z_sampler) >= -0.15:
                    found_y = yc
                    break
                yc += 4.0
            if found_y is not None:
                curve.append((xc, found_y))
            xc += step_x
        if len(curve) >= 2:
            shore_curves.append(curve)

    for curve in shore_curves:
        # 1) Sloped boulder riprap armor descending from +0.34m into the Gulf (-1.10m)
        _add_extruded_strip(
            bm_olg_emb, [(p[0], p[1] - 1.4) for p in curve], 2.4,
            z_top_fn=lambda px, py: max(_terrain_z_at(px, py + 1.4, z_sampler), 0.0) + 0.22,
            z_bot_fn=lambda px, py, zt: -1.10,
            mat_index=1, cap_ends=True,
        )
        # 2) Granite seawall coping & 2.2m coastal promenade walkway
        _add_extruded_strip(
            bm_olg_emb, [(p[0], p[1] + 0.6) for p in curve], 0.35,
            z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.02) + 0.44,
            z_bot_fn=lambda px, py, zt: zt - 0.65,
            mat_index=0, cap_ends=True,
        )
        _add_extruded_strip(
            bm_olg_emb, [(p[0], p[1] + 2.1) for p in curve], 1.20,
            z_top_fn=lambda px, py: max(_terrain_z_at(px, py, z_sampler), 0.02) + 0.26,
            z_bot_fn=lambda px, py, zt: zt - 0.35,
            mat_index=0, cap_ends=True,
        )
        # 3) Periodic granite bollards & coastal boulders along the promenade rim
        for bi in range(0, len(curve), 2):
            bx, by = curve[bi]
            bz = max(_terrain_z_at(bx, by + 0.6, z_sampler), 0.02) + 0.44
            _add_strut(bm_olg_emb, (bx, by + 0.6, bz - 0.05), (bx, by + 0.6, bz + 0.72), radius=0.11, segments=6, mat_index=0)
            _add_organic_leaf_tuft(bm_olg_emb, (bx + 2.0, by - 1.8, -0.05), rx=1.45, ry=1.15, rz=0.58, yaw=bx * 0.1, mat_index=1, seed=bi + 11)

    created = []
    st_obj = _finalize_bmesh_obj(
        bm_st, "Mesh_Lakhta_Local_OSM_Streets", "Lakhta_Local_OSM_Streets",
        parent_col, [mat_asphalt, mat_curb, mat_stripe, mat_crosswalk], stage=1,
    )
    if st_obj:
        st_obj["local_streets_count"] = st_count
        st_obj["crosswalks_count"] = len(cw_pts)
        created.append(st_obj)
    olg_emb_obj = _finalize_bmesh_obj(
        bm_olg_emb, "Mesh_Lakhta_Olgino_Coastal_Embankment", "Lakhta_Olgino_Coastal_Embankment",
        parent_col, [mat_curb, mat_boulder], stage=1,
    )
    if olg_emb_obj:
        created.append(olg_emb_obj)
    furn_obj = _finalize_bmesh_obj(
        bm_furn, "Mesh_Lakhta_Local_Street_Vehicles_And_Shelters", "Lakhta_Local_Street_Vehicles_And_Shelters",
        parent_col, [
            mat_pole, mat_shelter_glass, mat_glow, mat_bench_wood,
            mat_car_silver, mat_car_navy, mat_car_dark, mat_car_white,
            mat_tire, mat_headlight, mat_taillight,
        ], stage=1,
    )
    if furn_obj:
        furn_obj["bus_shelters_count"] = len(shelter_pts)
        furn_obj["street_vehicles_count"] = len(veh_pts)
        created.append(furn_obj)
    lp_obj = _finalize_bmesh_obj(
        bm_poles, "Mesh_Lakhta_Local_Street_Poles", "Lakhta_Local_Street_Lamps",
        parent_col, [mat_pole], stage=1,
    )
    if lp_obj:
        created.append(lp_obj)
    lg_obj = _finalize_bmesh_obj(
        bm_glow, "Mesh_Lakhta_Local_Street_Lamps_Glow", "Lakhta_Local_Street_Lamps_Glow",
        parent_col, [mat_glow], stage=1,
    )
    if lg_obj:
        created.append(lg_obj)
    return created


def _upgrade_gulf_water_with_bathymetry(z_sampler):
    """
    Sprint 52: Upgrades `Gulf_Of_Finland_Water` (Z = -0.60m) with a clean 26m subdivided inner Neva Bay
    mesh (`X in [-1400..4800], Y in [-3100..+500]`, skipping Lakhta foundation pit so Act I stays 100% dry!)
    stitched seamlessly to the 150km outer Baltic horizon, painted with exact physical `WaterAttr` RGBA vertex data:
      - R (`shallow_01`): Real Neva Bay shallow coastal translucency (warm sandy/peat teal near beaches -> deep Baltic indigo offshore)
      - G (`foam_01`):    Shoreline & flagpole-island wave-breaking surf foam zone
      - B (`shelter_01`): Sheltered coves, Rowing Canal, Piterland cove, Yacht Club harbor & rivers (calmer ripples vs windswept open Gulf)
    """
    water_obj = bpy.data.objects.get("Gulf_Of_Finland_Water")
    if water_obj is None or water_obj.type != "MESH" or z_sampler is None:
        return None

    x0, x1 = -1400.0, 4800.0
    y0, y1 = -3100.0, 500.0
    step = 26.0
    nx = int(round((x1 - x0) / step))
    ny = int(round((y1 - y0) / step))
    xs = [x0 + (x1 - x0) * (i / nx) for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * (j / ny) for j in range(ny + 1)]

    flag_islands = (
        (579.6, -413.7, 23.0),
        (831.7, -696.1, 23.0),
        (1447.6, -913.4, 23.0),
    )

    def _water_attr_at(wx, wy):
        z_bed = z_sampler(wx, wy, exclude_peninsula=True)
        depth_m = max(0.0, -0.60 - z_bed)
        # Shallow Neva Bay peat/sandy coastal band (strongest along Park 300-letiya & Krestovsky beaches!)
        shallow = max(0.0, min(1.0, 1.0 - depth_m / 0.88)) ** 1.35
        # Surf foam collar strictly within shallow breaking zone (depth < 0.26m) or hugging the 3 flagpole riprap islands / seawalls
        foam = max(0.0, min(1.0, 1.0 - depth_m / 0.28)) ** 1.4
        for fx, fy, fr in flag_islands:
            d_fi = math.hypot(wx - fx, wy - fy) - fr
            if d_fi < 14.0:
                foam = max(foam, max(0.0, min(1.0, 1.0 - max(0.0, d_fi) / 14.0)) ** 1.3)
                shallow = max(shallow, max(0.0, min(1.0, 1.0 - max(0.0, d_fi) / 28.0)) * 0.75)
        sd_pen = _signed_dist_peninsula(wx, wy)
        if 0.0 <= sd_pen < 16.0:
            foam = max(foam, max(0.0, min(1.0, 1.0 - sd_pen / 16.0)) * 0.85)
        # Rechnoy Yacht Club ring-mole surf & inner sheltered basin
        d_yc = math.hypot(wx - 3065.0, wy + 2345.0)
        if abs(d_yc - 114.0) < 13.0:
            foam = max(foam, max(0.0, min(1.0, 1.0 - abs(d_yc - 114.0) / 13.0)) * 0.85)

        # Shelter factor (1.0 in sheltered harbors, coves, Rowing Canal & Nevka channels -> calmer waves; 0.0 in windswept open Gulf!)
        shelter = 0.0
        if 210.0 <= wx <= 480.0 and -260.0 <= wy <= 165.0:
            shelter = 0.92  # Lakhta East Lagoon inlet
        elif 1950.0 <= wx <= 2620.0 and -760.0 <= wy <= -550.0:
            shelter = 0.85  # Piterland / Tri Vetra cove
        elif 2240.0 <= wx <= 3900.0 and -1390.0 <= wy <= -1120.0:
            shelter = 0.96  # Enclosed Rowing Canal
        elif wx >= 3250.0 and -1420.0 <= wy <= -620.0:
            shelter = 0.88  # Bolshaya & Srednyaya Nevka
        elif wx >= 2850.0 and -2320.0 <= wy <= -1950.0:
            shelter = 0.82  # Malaya Nevka
        elif d_yc < 110.0:
            shelter = 0.95  # Rechnoy Yacht Club harbor basin
        elif -1100.0 <= wx <= -420.0 and -220.0 <= wy <= 220.0:
            shelter = 0.85  # KZ-2 / Hercules Harbor inside C-breakwater
        return (shallow, foam, shelter, 1.0)

    bm = bmesh.new()
    grid_v = [[None] * (ny + 1) for _ in range(nx + 1)]
    grid_attr = [[(0.0, 0.0, 0.0, 1.0)] * (ny + 1) for _ in range(nx + 1)]

    # Pre-mark active cells strictly outside Lakhta foundation pit (so Act I excavation stays 100% dry!)
    active_cell = [[False] * ny for _ in range(nx)]
    for i in range(nx):
        xc = 0.5 * (xs[i] + xs[i + 1])
        for j in range(ny):
            yc = 0.5 * (ys[j] + ys[j + 1])
            if _signed_dist_peninsula(xc, yc) < -12.0:
                continue
            active_cell[i][j] = True

    for i in range(nx + 1):
        for j in range(ny + 1):
            # Only allocate vertices touched by an active cell or on the outer boundary of the inner box
            on_border = (i == 0 or i == nx or j == 0 or j == ny)
            used = on_border or any(
                active_cell[ci][cj]
                for ci in range(max(0, i - 1), min(nx, i + 1))
                for cj in range(max(0, j - 1), min(ny, j + 1))
            )
            if used:
                wx, wy = xs[i], ys[j]
                grid_v[i][j] = bm.verts.new((wx, wy, -0.60))
                grid_attr[i][j] = _water_attr_at(wx, wy)

    for i in range(nx):
        for j in range(ny):
            if not active_cell[i][j]:
                continue
            v00, v10, v11, v01 = grid_v[i][j], grid_v[i + 1][j], grid_v[i + 1][j + 1], grid_v[i][j + 1]
            if v00 and v10 and v11 and v01:
                try:
                    f = bm.faces.new((v00, v10, v11, v01))
                    f.smooth = True
                except ValueError:
                    pass

    # Seamless 150km outer Baltic horizon apron stitched cleanly around all 4 edges (shared manifold vertices, ZERO T-junctions!)
    far = 150000.0
    c_sw = bm.verts.new((-far, -far, -0.60))
    c_se = bm.verts.new((far, -far, -0.60))
    c_ne = bm.verts.new((far, far, -0.60))
    c_nw = bm.verts.new((-far, far, -0.60))
    south_far = [c_sw] + [bm.verts.new((-far + 2.0 * far * (i / nx), -far, -0.60)) for i in range(1, nx)] + [c_se]
    north_far = [c_nw] + [bm.verts.new((-far + 2.0 * far * (i / nx), far, -0.60)) for i in range(1, nx)] + [c_ne]
    west_far = [c_sw] + [bm.verts.new((-far, -far + 2.0 * far * (j / ny), -0.60)) for j in range(1, ny)] + [c_nw]
    east_far = [c_se] + [bm.verts.new((far, -far + 2.0 * far * (j / ny), -0.60)) for j in range(1, ny)] + [c_ne]
    for i in range(nx):
        try:
            bm.faces.new((south_far[i], south_far[i + 1], grid_v[i + 1][0], grid_v[i][0])).smooth = True
            bm.faces.new((grid_v[i][ny], grid_v[i + 1][ny], north_far[i + 1], north_far[i])).smooth = True
        except ValueError:
            pass
    for j in range(ny):
        try:
            bm.faces.new((west_far[j], grid_v[0][j], grid_v[0][j + 1], west_far[j + 1])).smooth = True
            bm.faces.new((grid_v[nx][j], east_far[j], east_far[j + 1], grid_v[nx][j + 1])).smooth = True
        except ValueError:
            pass

    # Store per-vertex `WaterAttr` RGBA byte color layer cleanly before writing to mesh
    vert_to_attr = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            if grid_v[i][j] is not None:
                vert_to_attr[grid_v[i][j]] = grid_attr[i][j]

    col_layer = bm.loops.layers.color.new("WaterAttr")
    for f in bm.faces:
        for lp in f.loops:
            lp[col_layer] = vert_to_attr.get(lp.vert, (0.0, 0.0, 0.0, 1.0))

    old_mats = list(water_obj.data.materials)
    new_mesh = bpy.data.meshes.new("Mesh_Gulf_Of_Finland_Water_Bathy")
    bm.to_mesh(new_mesh)
    bm.free()
    for m in old_mats:
        new_mesh.materials.append(m)
    old_mesh = water_obj.data
    water_obj.data = new_mesh
    if old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    print(f"[lakhta_surroundings] Upgraded Gulf_Of_Finland_Water w/ real Neva Bay bathymetry ({len(new_mesh.polygons)} quads, WaterAttr RGBA)")
    return water_obj


def build_surroundings(parent_col=None, mats=None):
    """
    Master entry point for 32km continuous coastal horizon, procedural multi-biome PBR terrain
    (`z16`, `z18`, `32km`, ZERO raw satellite image textures), reflective `Лахтинский разлив` &
    `Бобылка` water, Yuntolovo/Olgino 3D boreal forests, 3D local OSM streets (`Lakhta_Local_OSM_Streets`),
    integrated `lakhta_peninsula_paving` + `lakhta_kz2_harbor` + `lakhta_city_landmarks`, and 3DGS PointClouds.
    """
    col = _get_or_create_col("Lakhta_Real_Surroundings", parent_col)
    if not os.path.isfile(GEOREF_PATH) or not os.path.isfile(OSM_PATH):
        print("[lakhta_surroundings] Missing 3dgs_данные georef/OSM files; skipping surroundings.")
        return {}

    with open(GEOREF_PATH, "r", encoding="utf-8") as f:
        georef = json.load(f)
    with open(OSM_PATH, "r", encoding="utf-8") as f:
        osm_data = json.load(f)

    wf_data = None
    if os.path.isfile(WATERFRONT_PATH):
        with open(WATERFRONT_PATH, "r", encoding="utf-8") as f:
            wf_data = json.load(f)

    mats = mats or {}
    z_sampler = _build_smooth_height_sampler(osm_data, wf_data=wf_data)
    biome_sampler = _build_biome_mask_sampler(osm_data, wf_data=wf_data)
    b16_b = next((o["blender_bounds_m"] for o in georef.get("orthos", []) if o.get("zoom") == 16), None)
    b16_tup = (b16_b["x_min"], b16_b["x_max"], b16_b["y_min"], b16_b["y_max"]) if b16_b else None
    t_macro = build_macro_satellite_terrain(col, georef, osm_data, z_sampler=z_sampler, wf_data=wf_data, biome_sampler=biome_sampler)
    t_mid = build_mid_peninsula_ortho(col, georef, osm_data, z_sampler=z_sampler, wf_data=wf_data, biome_sampler=biome_sampler)
    t_regional = build_regional_horizon_terrain_32km(col, osm_data, mats, z_sampler=z_sampler, biome_sampler=biome_sampler, b16_bounds=b16_tup)
    razliv_objs = build_razliv_and_bobylka_water(col, osm_data, wf_data, mats)
    _upgrade_gulf_water_with_bathymetry(z_sampler)
    local_streets_objs = build_local_osm_streets(col, osm_data, wf_data, mats, z_sampler=z_sampler)
    forest_obj = build_boreal_forest_and_wetlands(col, osm_data, wf_data, mats, z_sampler=z_sampler)
    forest_massing_obj = build_yuntolovo_olgino_forest_massing(col, osm_data, wf_data, mats, z_sampler=z_sampler)
    east_trees_obj = build_east_cape_trees(col, mats)

    peninsula_paving_res = {}
    try:
        import lakhta_peninsula_paving
        if hasattr(lakhta_peninsula_paving, "build_peninsula_and_roads"):
            peninsula_paving_res = lakhta_peninsula_paving.build_peninsula_and_roads(
                col, mats, osm_data=osm_data, wf_data=wf_data, z_sampler=z_sampler,
            ) or {}
    except ImportError:
        print("[lakhta_surroundings] Note: lakhta_peninsula_paving module not present yet; skipping.")

    kz2_harbor_res = {}
    try:
        import lakhta_kz2_harbor
        if hasattr(lakhta_kz2_harbor, "build_kz2_and_harbor"):
            kz2_harbor_res = lakhta_kz2_harbor.build_kz2_and_harbor(
                col, mats, osm_data=osm_data, wf_data=wf_data, z_sampler=z_sampler,
            ) or {}
    except ImportError:
        print("[lakhta_surroundings] Note: lakhta_kz2_harbor module not present yet; skipping.")

    city_landmarks_res = {}
    try:
        import lakhta_city_landmarks
        if hasattr(lakhta_city_landmarks, "build_city_and_landmarks"):
            city_landmarks_res = lakhta_city_landmarks.build_city_and_landmarks(
                col, mats, osm_data, wf_data=wf_data, z_sampler=z_sampler,
            ) or {}
    except ImportError:
        print("[lakhta_surroundings] Note: lakhta_city_landmarks module not present yet; skipping.")

    splat_objs = import_3dgs_foliage_splats(col, z_sampler=z_sampler)

    return {
        "collection": col,
        "terrain_macro": t_macro,
        "terrain_mid": t_mid,
        "terrain_regional_32km": t_regional,
        "razliv_water_objects": razliv_objs,
        "local_streets_objects": local_streets_objs,
        "boreal_forest": forest_obj,
        "yuntolovo_forest_massing": forest_massing_obj,
        "east_cape_trees": east_trees_obj,
        "peninsula_paving": peninsula_paving_res,
        "kz2_harbor": kz2_harbor_res,
        "city_landmarks": city_landmarks_res,
        "splat_objects": splat_objs or [],
    }
