"""
Lakhta Center - Photorealistic St. Petersburg Mid-Field & Far-Field Cityscape & Landmarks (Blender 5.3+)
========================================================================================================
Builds authentic geospatial architectural surroundings from ~400m to 14km around Lakhta Center (0, 0):
1. Olgino & Historic Lakhta Village (West/North/NW of Lakhtinsky Razliv):
   - Strictly 1-2 story pitched-roof Russian cottages/dachas (honey timber, sage clapboard, cream plaster,
     overhanging gable/hipped slate/terracotta roofs, chimneys, sparse warm 2700K window glow) and
     low-rise commercial sheds along Primorskoye Shosse (ZERO high-rise apartment blocks in Olgino!).
2. Primorsky Waterfront Hero Buildings (across Protoka Bobylka East/SE & Park 300-letiya edge):
   - Lakhta Plaza: contemporary 5-story dark-glass & pale-stone residential cubes, curved hotel wing,
     and sculpted waterfront marina club on the Bobylka/Gulf cape.
   - MTS Live Hall / Tinkoff Arena (Lakhta Hall): oval ribbed silver-aluminum concert arena dome
     with glazed lobby colonnade and warm cantilevered eave lighting.
   - Piterland: terraced coastal retail complex + iconic 91m segmented white geodesic/arch waterpark dome.
3. Primorsky Residential District (Savushkina / Turistskaya / Begovaya / Yakhtennaya / SPCh):
   - Authentic 16-25 story St. Petersburg residential slabs & towers in warm terracotta brick, cream &
     slate-grey ventilated porcelain panels, recessed/projecting vertical glazed balcony bays, 3D roof
     parapets, dark mechanical penthouses, and coherent horizontal apartment night window clusters.
4. Park 300-letiya St. Petersburg:
   - Curved golden sandy crescent beach (wet-to-dry world-Z shader), granite beachfront promenade,
     radial paved alleys & 220m western star lawn, 22m Granite Lighthouse Column & 3 fountains,
     3D Baltic pine/birch groves, warm golden curved promenade lamp strings, and 3 surveyed offshore
     armored granite breakwaters/islands crowned with the 3 monumental 179.5m flagpoles & waving flags.
5. Neva Bay Bridges & Iconic Horizon Skyline:
   - Gazprom Arena (Krestovsky Island): 8 inclined 112m steel pylons, 32 radial stay cables, saucer roof
     with cyan-turquoise night crown & warm-white stadium bowl illumination.
   - WHSD (ZSD) Marine Viaduct & Twin Cable-Stayed Bridges: swept elevated double carriageway, inclined
     125m Petrovsky Fairway twin pylons + 112 stay cables, distant Korabelny Fairway twin cable-stayed
     bridge, warm highway streetlamp necklace, and 3-green / 1-red / 3-green shipping channel lights.
   - Yachts Bridge (Yakhtenny Most): arched pedestrian/cycle bridge with warm golden handrail lighting.
   - Distant Vasilievsky Island Alluvium (Namyv VO) & 3km-14km St. Petersburg Skyline + Horizon Glow.
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix
import mathutils.geometry as _mg


# ==============================================================================
# SURVEYED GEODETIC CONSTANTS (Scene Meters, North-Up: +X=East, +Y=North, Tower=(0,0))
# ==============================================================================

HERO_PENINSULA_POLY = [
    (-437.0, -173.0), (-432.0, -140.0), (-361.0, -129.0), (-195.0, -130.0),
    (-25.0, -131.5), (60.5, -131.5), (114.0, -149.0), (176.9, -167.8),
    (207.9, -140.2), (206.3, -125.0), (215.4, 67.0), (235.5, 129.4),
    (251.4, 154.9), (195.0, 198.0), (140.0, 188.0), (52.7, 172.2),
    (-35.0, 192.0), (-230.0, 208.0), (-437.0, 218.0),
]

GAZPROM_ARENA_CENTER = (2371.5, -1565.4)
ZSD_PYLON_N = (2088.0, -1068.0)
ZSD_PYLON_S = (1984.0, -1262.0)
# Shared canonical Northern ZSD / Planernaya Street clothoid highway corridor (Sprint 49: smooth 15-pt C1 tangent curve, ZERO kink!)
ZSD_NORTH_CORRIDOR_PTS = (
    (3140.0, 3200.0), (3136.0, 2100.0), (3128.0, 1250.0),
    (3115.0, 720.0), (3098.0, 400.0), (3078.0, 185.0),
    (3054.0, 10.0), (3026.0, -135.0), (2992.0, -258.0),
    (2952.0, -365.0), (2904.0, -456.0), (2848.0, -532.0),
    (2785.0, -594.0), (2718.0, -645.0), (2647.4, -689.6),
)
ZSD_PRIMORSKIY_INTERCHANGE_XY = (2952.0, -355.0)


def _dist_to_zsd_north(px, py):
    """Exact minimum 2D distance (meters) from (px, py) to the northern ZSD viaduct centerline."""
    best = 1e9
    for i in range(len(ZSD_NORTH_CORRIDOR_PTS) - 1):
        ax, ay = ZSD_NORTH_CORRIDOR_PTS[i]
        bx, by = ZSD_NORTH_CORRIDOR_PTS[i + 1]
        vx, vy = bx - ax, by - ay
        d2 = max(1e-6, vx * vx + vy * vy)
        t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / d2))
        d = math.hypot(px - (ax + t * vx), py - (ay + t * vy))
        if d < best:
            best = d
    return best
TINKOFF_ARENA_CENTER = (577.62, 221.69)
PITERLAND_DOME_CENTER = (1808.40, -695.96)
PARK300_LIGHTHOUSE_XY = (1265.5, -613.5)
PARK300_STAR_CIRCLE_XY = (794.9, -336.9)

# Sprint 36: Verified clear pedestrian walkway coordinates on Atlantic City landscaped forecourt plaza (Z=0.24m)
# Strictly outside Tower (1374.6,-130.9), Mall (way/163856666), parked cars, bus shelters & trees for @city_life_h!
ATLANTIC_PLAZA_SPOTS = [
    (1358.0, -56.0, 0.24, 0.35),
    (1361.5, -64.0, 0.24, -0.20),
    (1364.0, -76.0, 0.24, 0.80),
    (1356.0, -86.0, 0.24, 1.45),
    (1362.0, -40.0, 0.24, -0.60),
    (1367.0, -28.0, 0.24, 0.15),
    (1368.0, -166.0, 0.24, 0.55),
    (1372.0, -178.0, 0.24, -0.45),
    (1365.0, -196.0, 0.24, 1.10),
    (1370.0, -208.0, 0.24, -0.85),
    (1354.0, -158.0, 0.24, 0.25),
    (1358.0, -102.0, 0.24, 1.85),
]

# Sprint 37: Verified walkable (x, y, z) 3-tuples along Lakhta Plaza waterfront granite promenade & courtyard for @city_life_h
LAKHTA_PLAZA_SPOTS = [
    (422.5, 192.0, 0.78),
    (427.0, 168.0, 0.78),
    (437.5, 140.0, 0.78),
    (440.5, 112.0, 0.78),
    (447.0, 74.0, 0.78),
    (455.5, 36.0, 0.78),
    (466.0, 2.0, 0.78),
    (512.0, 78.0, 0.30),
    (574.0, 82.0, 0.30),
    (622.0, 56.0, 0.30),
]

# Sprint 38: Verified walkable (x, y, z) 3-tuples for ЖК «Три ветра» waterfront gabion promenade & courtyards (@city_life_h)
TRI_VETRA_SPOTS = [
    (1972.0, -626.0, 0.62),
    (1992.0, -629.0, 0.62),
    (2014.0, -631.0, 0.62),
    (2038.0, -630.0, 0.62),
    (2060.0, -627.0, 0.62),
    (2078.0, -622.0, 0.62),
    (1996.0, -592.0, 0.42),
    (2030.0, -590.0, 0.42),
    (2062.0, -590.0, 0.42),
    (2028.0, -558.0, 0.42),
]

# Sprint 38: Verified walkable (x, y, z) 3-tuples on «Тинькофф Арена / Лахта Холл» forecourt plaza (@city_life_h)
TINKOFF_ARENA_SPOTS = [
    (548.0, 184.0, 0.34),
    (556.0, 180.0, 0.34),
    (566.0, 177.0, 0.34),
    (575.0, 176.0, 0.34),
    (584.0, 177.0, 0.34),
    (594.0, 180.0, 0.34),
    (603.0, 184.0, 0.34),
    (562.0, 171.0, 0.34),
    (578.0, 170.0, 0.34),
    (592.0, 172.0, 0.34),
]

# Sprint 39 (Block D2): Verified walkable (x, y, z) 3-tuples along Batareynaya Alley, Central Fountain Plaza & Krestovsky Coastal Seawall (@city_life_h)
KRESTOVSKY_ALLEY_SPOTS = [
    (2710.4, -1593.5, 0.84),  # Batareynaya Alley west (u=340, v=-4.5)
    (2764.4, -1606.7, 0.84),  # Batareynaya Alley mid-west (u=395, v=+3.5)
    (2824.8, -1605.0, 0.84),  # Batareynaya Alley mid-east (u=455, v=-4.0)
    (2868.9, -1616.3, 0.84),  # Batareynaya Alley fountain approach (u=500, v=+3.0)
    (2943.6, -1604.4, 0.84),  # Central Fountain Plaza NE quadrant (R=23m)
    (2911.1, -1601.3, 0.84),  # Central Fountain Plaza NW quadrant (R=23m)
    (2914.2, -1633.7, 0.84),  # Central Fountain Plaza SW quadrant (R=23m)
    (2946.7, -1636.8, 0.84),  # Central Fountain Plaza SE quadrant (R=23m)
    (2991.0, -1621.5, 0.84),  # Batareynaya Alley east of Fountain Plaza (u=622, v=-3.5)
    (1816.8, -1649.0, 1.00),  # Western Krestovsky Coastal Seawall Jogging Promenade
    (1820.3, -1376.1, 1.00),  # NW Krestovsky Coastal Seawall Jogging Promenade
    (2265.0, -1223.5, 1.00),  # Northern Krestovsky Coastal Seawall Promenade (Yakhtenny Bridge vista)
]

# OSM building IDs handled by lakhta_peninsula_kz2.py or lakhta_geometry.py (strictly excluded here)
PENINSULA_KZ2_EXCLUDED_IDS = {
    "way/674245127",   # KZ-2 main complex
    "way/537949198",   # TPK 70MW energy plant
    "way/549162176",   # Substation Nevskaya Guba
    "way/371189768",   # Gazprom Lakhta utility
    "way/92352295",    # Drivepark
    "way/92352296",    # Gazpromneft
    "way/104045975",   # Rosneft
    "way/387403183",   # North driveway utility
    "way/1163087973",  # KPP 1
    "way/1215950398",  # KPP 2
    "way/1163087974",  # KPP 3
    "way/1097748941",  # Chapel inside NW breakwater harbor
}

# OSM building IDs replaced by dedicated high-detail landmark meshes in this module
HERO_LANDMARK_EXCLUDED_IDS = {
    # Lakhta Plaza cubes, curved hotel & waterfront Hercules pavilion
    "way/440731200", "way/440731201", "way/440731202",
    "way/405978359", "way/405978360", "way/315611545",
    "way/1216383906", "way/1346751786", "way/1346751787",
    "way/1216383910", "way/1216383911", "way/1216383914",
    "way/1216383915", "way/1216383916", "way/1216383917",
    "way/1216383918", "way/1216383921", "way/1216383922",
    "way/1216383923", "way/1216383940",
    "way/1133484837", "way/184555923", "way/184555924",
    # MTS Live Hall / Tinkoff Arena
    "way/367532612",
    # Piterland dome & mall sub-parts
    "way/55498111", "way/317789256", "way/317789257",
    "way/1041714585", "way/1041714586", "way/886683713",
    "way/294050494", "way/968199448", "way/968199449",
    "way/634359862", "way/1426773264",
    "way/1426773283", "way/1426773284", "way/1426773285",
    "way/1426773286", "way/1426773287", "way/1426773288",
    # Park 300-letiya offshore flagpole piers & coastal sailing pier
    "way/1426773312", "way/1426773298", "way/1426773294",
    "rel/19559611", "way/1426773257", "way/1426773258",
    # Gazprom Arena & Metro Zenit surface pavilions (handled by lakhta_metro_begovaya.py)
    "rel/8841754",
    "way/590181296",
    # Atlantic City & Tri Vetra (hero first-line Primorsky landmarks)
    "way/109714706", "way/163856666",
    "way/311520936", "way/311520937", "way/863721004", "way/863721015", "way/863721025",
}


# ==============================================================================
# LOW-LEVEL BMESH & MATERIAL HELPERS
# ==============================================================================

def _get_or_create_col(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def _resolve_mat(
    mats,
    keys,
    fallback_name,
    base_color=(0.35, 0.36, 0.38, 1.0),
    metallic=0.0,
    roughness=0.65,
    emission_color=None,
    emission_strength=0.0,
    register_key=None,
):
    """Safely resolves a material from `mats` dict or creates a clean Principled BSDF fallback."""
    if mats is not None:
        for k in keys:
            m = mats.get(k)
            if m is not None:
                return m
    existing = bpy.data.materials.get(fallback_name)
    if existing is not None:
        if mats is not None and register_key and register_key not in mats:
            mats[register_key] = existing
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
    if emission_color is not None:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if mats is not None and register_key:
        mats[register_key] = mat
    return mat


def _signed_dist_poly(x, y, poly):
    n = len(poly)
    inside = False
    min_d2 = float("inf")
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        denom_y = (yj - yi) if abs(yj - yi) > 1e-12 else 1e-12
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / denom_y + xi):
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


def _in_hero_peninsula(x, y, margin=6.0):
    return _signed_dist_poly(x, y, HERO_PENINSULA_POLY) <= margin


def _in_peninsula_kz2_zone(x, y):
    """True inside immediate KZ-2 / Overpass / TPK / NW C-breakwater harbor owned by lakhta_peninsula_kz2.py."""
    if _in_hero_peninsula(x, y, margin=8.0):
        return True
    # KZ-2 + E-W spine + TPK/Substation north yard
    if -645.0 <= x <= -225.0 and -135.0 <= y <= 215.0:
        return True
    # NW C-shaped breakwater yacht harbor
    if -985.0 <= x <= -585.0 and -520.0 <= y <= 12.0:
        return True
    # SE circular roundabout & Southern cape hairpin loop
    if 115.0 <= x <= 258.0 and -178.0 <= y <= 205.0:
        return True
    return False


def _terrain_z_at(x, y, z_sampler):
    if z_sampler is None:
        return 0.14
    try:
        z_val = z_sampler(x, y, exclude_peninsula=True)
    except TypeError:
        z_val = z_sampler(x, y)
    return float(z_val)


def _ground_z_at(x, y, z_sampler):
    """Exact world ground elevation matching lakhta_surroundings z16/32km regional terrain."""
    if max(abs(x), abs(y)) <= 2580.0:
        if z_sampler is not None:
            return _terrain_z_at(x, y, z_sampler)
        return 0.14 + max(0.0, (y - 550.0) * 0.0045)
    hills = (
        1.6 * math.sin(x / 1800.0) * math.cos(y / 1700.0)
        + 0.9 * math.cos((x + y) / 950.0)
        + max(0.0, (y - 550.0) * 0.0045)
    )
    return max(0.25, min(24.0, 0.28 + hills))


def _simplify_polyline(pts, min_step=2.0):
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


def _clean_ring(pts):
    if not pts or len(pts) < 3:
        return []
    ring = [(float(p[0]), float(p[1])) for p in pts]
    if len(ring) >= 4 and math.hypot(ring[0][0] - ring[-1][0], ring[0][1] - ring[-1][1]) < 0.15:
        ring = ring[:-1]
    dedup = []
    for p in ring:
        if not dedup or math.hypot(p[0] - dedup[-1][0], p[1] - dedup[-1][1]) >= 0.08:
            dedup.append(p)
    if len(dedup) >= 3 and math.hypot(dedup[0][0] - dedup[-1][0], dedup[0][1] - dedup[-1][1]) < 0.08:
        dedup.pop()
    return dedup if len(dedup) >= 3 else []


def _ensure_ccw(pts):
    area2 = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        area2 += x0 * y1 - x1 * y0
    return list(pts) if area2 >= 0.0 else list(reversed(pts))


def _add_extruded_strip(bm, pts, half_w, z_top_fn, z_bot_fn, mat_index=0, cap_ends=True):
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
        for q in (
            (right_top[i], right_top[i + 1], left_top[i + 1], left_top[i]),
            (left_bot[i], left_bot[i + 1], left_top[i + 1], left_top[i]),
            (right_top[i], right_top[i + 1], right_bot[i + 1], right_bot[i]),
        ):
            try:
                f = bm.faces.new(q)
                f.material_index = mat_index
                added += 1
            except ValueError:
                pass
    if cap_ends:
        for cap in (
            (left_bot[0], left_top[0], right_top[0], right_bot[0]),
            (right_bot[-1], right_top[-1], left_top[-1], left_bot[-1]),
        ):
            try:
                f = bm.faces.new(cap)
                f.material_index = mat_index
                added += 1
            except ValueError:
                pass
    return added


def _add_strut(bm, p0, p1, radius=0.18, segments=6, mat_index=0, r_top=None, smooth=False):
    """O(1) direct BMesh tapered cylinder/strut emitter (avoids quadratic bmesh.ops.create_cone overhead)."""
    v0 = Vector(p0)
    v1 = Vector(p1)
    diff = v1 - v0
    length = diff.length
    if length < 0.04 or segments < 3:
        return
    rot = diff.normalized().to_track_quat('Z', 'Y').to_matrix().to_3x3()
    u_ax = rot @ Vector((1.0, 0.0, 0.0))
    v_ax = rot @ Vector((0.0, 1.0, 0.0))
    rad2 = radius if r_top is None else r_top
    vb = []
    vt = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        dir_r = u_ax * math.cos(ang) + v_ax * math.sin(ang)
        vb.append(bm.verts.new(v0 + dir_r * radius))
        vt.append(bm.verts.new(v1 + dir_r * rad2))
    for i in range(segments):
        inext = (i + 1) % segments
        try:
            f = bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = mat_index
            if smooth:
                f.smooth = True
        except ValueError:
            pass
    if radius > 1e-4:
        try:
            fb = bm.faces.new(list(reversed(vb)))
            fb.material_index = mat_index
        except ValueError:
            pass
    if rad2 > 1e-4:
        try:
            ft = bm.faces.new(vt)
            ft.material_index = mat_index
        except ValueError:
            pass


def _add_box_prim(bm, center, size_xyz, yaw=0.0, mat_index=0):
    """O(1) direct BMesh box emitter (avoids quadratic bmesh.ops.create_cube overhead)."""
    cx, cy, cz = center
    hx, hy, hz = size_xyz[0] * 0.5, size_xyz[1] * 0.5, size_xyz[2] * 0.5
    ca, sa = math.cos(yaw), math.sin(yaw)
    ux, uy = ca * hx, sa * hx
    vx, vy = -sa * hy, ca * hy
    v000 = bm.verts.new((cx - ux - vx, cy - uy - vy, cz - hz))
    v100 = bm.verts.new((cx + ux - vx, cy + uy - vy, cz - hz))
    v110 = bm.verts.new((cx + ux + vx, cy + uy + vy, cz - hz))
    v010 = bm.verts.new((cx - ux + vx, cy - uy + vy, cz - hz))
    v001 = bm.verts.new((cx - ux - vx, cy - uy - vy, cz + hz))
    v101 = bm.verts.new((cx + ux - vx, cy + uy - vy, cz + hz))
    v111 = bm.verts.new((cx + ux + vx, cy + uy + vy, cz + hz))
    v011 = bm.verts.new((cx - ux + vx, cy - uy + vy, cz + hz))
    for q in (
        (v000, v010, v110, v100),
        (v001, v101, v111, v011),
        (v000, v100, v101, v001),
        (v100, v110, v111, v101),
        (v110, v010, v011, v111),
        (v010, v000, v001, v011),
    ):
        try:
            f = bm.faces.new(q)
            f.material_index = mat_index
        except ValueError:
            pass


def _add_polygon_prism(bm, pts, z_bot, z_top, wall_mat_idx=0, top_mat_idx=None, cap_bot=False):
    """Extrudes an arbitrary concave/convex 2D polygon cleanly with outward normals."""
    ring = _clean_ring(pts)
    if len(ring) < 3 or z_top <= z_bot + 0.01:
        return False
    ring = _ensure_ccw(ring)
    t_idx = wall_mat_idx if top_mat_idx is None else top_mat_idx
    try:
        vb = [bm.verts.new((px, py, z_bot)) for px, py in ring]
        vt = [bm.verts.new((px, py, z_top)) for px, py in ring]
        n = len(ring)
        for i in range(n):
            inext = (i + 1) % n
            f = bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = wall_mat_idx
        if n <= 4:
            ft = bm.faces.new(vt)
            ft.material_index = t_idx
            if cap_bot:
                fb = bm.faces.new(list(reversed(vb)))
                fb.material_index = wall_mat_idx
        else:
            tris = _mg.tessellate_polygon([[Vector((px, py, 0.0)) for px, py in ring]])
            for tri in tris:
                i0, i1, i2 = tri
                if i0 != i1 and i1 != i2 and i0 != i2:
                    try:
                        ft = bm.faces.new((vt[i0], vt[i1], vt[i2]))
                        ft.material_index = t_idx
                    except ValueError:
                        pass
            if cap_bot:
                for tri in tris:
                    i0, i1, i2 = tri
                    if i0 != i1 and i1 != i2 and i0 != i2:
                        try:
                            fb = bm.faces.new((vb[i2], vb[i1], vb[i0]))
                            fb.material_index = wall_mat_idx
                        except ValueError:
                            pass
        return True
    except Exception:
        return False


def _add_roof_parapet_ring(bm, pts, z_roof, height=1.10, thickness=0.55, mat_index=0):
    """Adds a 3D roof parapet curb around a flat roof perimeter for authentic shadow lines."""
    ring = _clean_ring(pts)
    if len(ring) < 3:
        return
    closed = list(ring) + [ring[0]]
    _add_extruded_strip(
        bm, closed, thickness * 0.5,
        z_top_fn=lambda x, y: z_roof + height,
        z_bot_fn=lambda x, y, zt: z_roof - 0.08,
        mat_index=mat_index,
        cap_ends=False,
    )


def _oriented_bbox(pts):
    """Computes dominant edge-aligned OBB: returns (cx, cy, ux, uy, len_u, len_v, min_u, max_u, min_v, max_v)."""
    ring = _clean_ring(pts)
    if len(ring) < 3:
        return None
    best_len = -1.0
    ux, uy = 1.0, 0.0
    n = len(ring)
    for i in range(n):
        dx = ring[(i + 1) % n][0] - ring[i][0]
        dy = ring[(i + 1) % n][1] - ring[i][1]
        el = math.hypot(dx, dy)
        if el > best_len:
            best_len = el
            ux, uy = dx / el, dy / el
    vx, vy = -uy, ux
    us = [p[0] * ux + p[1] * uy for p in ring]
    vs = [p[0] * vx + p[1] * vy for p in ring]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)
    len_u = max_u - min_u
    len_v = max_v - min_v
    if len_v > len_u:
        ux, uy, vx, vy = vx, vy, -ux, -uy
        min_u, max_u, min_v, max_v = min_v, max_v, -max_u, -min_u
        len_u, len_v = max_u - min_u, max_v - min_v
    cu = 0.5 * (min_u + max_u)
    cv = 0.5 * (min_v + max_v)
    cx = cu * ux + cv * vx
    cy = cu * uy + cv * vy
    return (cx, cy, ux, uy, vx, vy, len_u, len_v)


def _finalize_bmesh_obj(bm, mesh_name, obj_name, parent_col, materials, stage=1):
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
    obj = bpy.data.objects.get(obj_name)
    if obj is not None:
        old_mesh = obj.data
        obj.data = mesh
        if old_mesh and old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    else:
        obj = bpy.data.objects.new(obj_name, mesh)
        parent_col.objects.link(obj)
    obj["stage"] = stage
    return obj


def _det_hash(x, y, salt=0):
    """Deterministic [0, 1) hash from XY scene coordinates."""
    v = math.sin(x * 12.9898 + y * 78.233 + salt * 37.719) * 43758.5453
    return v - math.floor(v)


def _is_olgino_or_lakhta_cottage_zone(cx, cy):
    """
    True when (cx, cy) lies in Olgino, Historic Lakhta Village, Konnaya Lakhta,
    or North/NW of Lakhtinsky Razliv — where multi-story apartment blocks MUST NEVER appear!
    """
    # Lakhta Plaza / Tinkoff Arena enclave across Bobylka is NOT Olgino
    if 370.0 <= cx <= 705.0 and -195.0 <= cy <= 268.0:
        return False
    # Primorsky Residential District & Park 300-letiya are at X >= 655 (or X >= 540 south of Y=-200)
    if cx >= 655.0:
        return False
    if cx >= 540.0 and cy < -195.0:
        return False
    return True


# ==============================================================================
# 1A. OLGINO & HISTORIC LAKHTA VILLAGE (1-2 STORY COTTAGES & LOW-RISE SHEDS)
# ==============================================================================

def _add_framed_window_3d(bm, wx, wy, wz, yaw, win_w=1.35, win_h=1.38, mat_frame=2, mat_glass=3):
    """O(1) 3D recessed window: outer dark frame, recessed warm glass pane, center mullion & sill."""
    c_y, s_y = math.cos(yaw), math.sin(yaw)
    # Outward normal when yaw aligns along wall edge (u = (c_y, s_y)) is (s_y, -c_y)
    nx, ny = s_y, -c_y
    # Dark outer frame box (+0.08m outward)
    _add_box_prim(bm, (wx + nx * 0.06, wy + ny * 0.06, wz), (win_w, 0.16, win_h), yaw=yaw, mat_index=mat_frame)
    # Recessed reflective warm glass pane (+0.11m outward inside frame)
    _add_box_prim(bm, (wx + nx * 0.11, wy + ny * 0.11, wz), (max(0.45, win_w - 0.24), 0.06, max(0.45, win_h - 0.24)), yaw=yaw, mat_index=mat_glass)
    # Central vertical mullion bar + projecting bottom sill
    _add_box_prim(bm, (wx + nx * 0.13, wy + ny * 0.13, wz), (0.08, 0.08, max(0.45, win_h - 0.18)), yaw=yaw, mat_index=mat_frame)
    _add_box_prim(bm, (wx + nx * 0.12, wy + ny * 0.12, wz - win_h * 0.5 - 0.04), (win_w + 0.14, 0.24, 0.10), yaw=yaw, mat_index=mat_frame)


def _add_cafe_umbrella_and_table(bm, x, y, z_base, mat_pole=3, mat_canopy=1, mat_table=5):
    """O(1) outdoor terrace parasol umbrella + round cafe table + 2 seating stools."""
    _add_strut(bm, (x, y, z_base), (x, y, z_base + 2.45), radius=0.045, segments=5, mat_index=mat_pole)
    _add_disc_prism(bm, x, y, 1.52, 0.10, z_base + 2.08, z_base + 2.52, segments=6, mat_side=mat_canopy, mat_top=mat_canopy, cap_bot=True)
    _add_strut(bm, (x + 0.65, y + 0.25, z_base), (x + 0.65, y + 0.25, z_base + 0.74), radius=0.04, segments=4, mat_index=mat_pole)
    _add_disc_prism(bm, x + 0.65, y + 0.25, 0.52, 0.52, z_base + 0.72, z_base + 0.78, segments=8, mat_side=mat_table, mat_top=mat_table)
    for sx_o, sy_o in ((0.65, -0.52), (0.65, 1.02)):
        _add_disc_prism(bm, x + sx_o, y + sy_o, 0.22, 0.22, z_base + 0.02, z_base + 0.45, segments=6, mat_side=mat_pole, mat_top=mat_table)


_SIGN_GLYPHS = {
    "П": ((0.12, 0.0, 0.18, 1.0), (0.88, 0.0, 0.18, 1.0), (0.50, 0.90, 0.94, 0.20)),
    "И": ((0.12, 0.0, 0.18, 1.0), (0.88, 0.0, 0.18, 1.0), (0.50, 0.50, 0.72, 0.18)),
    "Т": ((0.50, 0.0, 0.18, 1.0), (0.50, 0.90, 0.96, 0.20)),
    "Е": ((0.14, 0.0, 0.18, 1.0), (0.52, 0.90, 0.86, 0.20), (0.48, 0.50, 0.74, 0.18), (0.52, 0.10, 0.86, 0.20)),
    "Р": ((0.14, 0.0, 0.18, 1.0), (0.52, 0.90, 0.82, 0.20), (0.52, 0.52, 0.82, 0.18), (0.84, 0.71, 0.18, 0.46)),
    "Л": ((0.22, 0.0, 0.18, 0.96), (0.84, 0.0, 0.18, 1.0), (0.56, 0.90, 0.72, 0.20)),
    "Э": ((0.84, 0.0, 0.18, 1.0), (0.46, 0.90, 0.82, 0.20), (0.48, 0.50, 0.78, 0.18), (0.46, 0.10, 0.82, 0.20), (0.14, 0.70, 0.16, 0.35), (0.14, 0.30, 0.16, 0.35)),
    "Н": ((0.12, 0.0, 0.18, 1.0), (0.88, 0.0, 0.18, 1.0), (0.50, 0.50, 0.84, 0.18)),
    "Д": ((0.24, 0.18, 0.17, 0.82), (0.76, 0.18, 0.17, 0.82), (0.50, 0.90, 0.66, 0.20), (0.50, 0.18, 0.88, 0.17), (0.14, 0.0, 0.15, 0.22), (0.86, 0.0, 0.15, 0.22)),
    "Г": ((0.16, 0.0, 0.18, 1.0), (0.52, 0.90, 0.86, 0.20)),
    "А": ((0.14, 0.0, 0.18, 0.98), (0.86, 0.0, 0.18, 0.98), (0.50, 0.90, 0.78, 0.20), (0.50, 0.46, 0.78, 0.18)),
    "З": ((0.84, 0.0, 0.18, 1.0), (0.48, 0.90, 0.82, 0.20), (0.54, 0.52, 0.70, 0.18), (0.48, 0.10, 0.82, 0.20)),
    "О": ((0.14, 0.0, 0.18, 1.0), (0.86, 0.0, 0.18, 1.0), (0.50, 0.90, 0.82, 0.20), (0.50, 0.10, 0.82, 0.20)),
    "М": ((0.12, 0.0, 0.18, 1.0), (0.88, 0.0, 0.18, 1.0), (0.50, 0.62, 0.20, 0.56), (0.50, 0.86, 0.78, 0.20)),
    "L": ((0.16, 0.0, 0.18, 1.0), (0.52, 0.10, 0.82, 0.20)),
    "A": ((0.14, 0.0, 0.18, 0.98), (0.86, 0.0, 0.18, 0.98), (0.50, 0.90, 0.78, 0.20), (0.50, 0.46, 0.78, 0.18)),
    "K": ((0.16, 0.0, 0.18, 1.0), (0.52, 0.52, 0.68, 0.18), (0.82, 0.76, 0.18, 0.48), (0.82, 0.24, 0.18, 0.48)),
    "H": ((0.12, 0.0, 0.18, 1.0), (0.88, 0.0, 0.18, 1.0), (0.50, 0.50, 0.84, 0.18)),
    "T": ((0.50, 0.0, 0.18, 1.0), (0.50, 0.90, 0.96, 0.20)),
    "P": ((0.14, 0.0, 0.18, 1.0), (0.52, 0.90, 0.82, 0.20), (0.52, 0.52, 0.82, 0.18), (0.84, 0.71, 0.18, 0.46)),
    "Z": ((0.50, 0.90, 0.88, 0.20), (0.50, 0.50, 0.68, 0.18), (0.50, 0.10, 0.88, 0.20), (0.80, 0.70, 0.18, 0.40), (0.20, 0.30, 0.18, 0.40)),
    "M": ((0.12, 0.0, 0.18, 1.0), (0.88, 0.0, 0.18, 1.0), (0.50, 0.62, 0.20, 0.56), (0.50, 0.86, 0.78, 0.20)),
    "S": ((0.50, 0.90, 0.86, 0.20), (0.16, 0.70, 0.18, 0.42), (0.50, 0.50, 0.84, 0.18), (0.84, 0.30, 0.18, 0.42), (0.50, 0.10, 0.86, 0.20)),
    "I": ((0.50, 0.0, 0.20, 1.0), (0.50, 0.90, 0.64, 0.18), (0.50, 0.10, 0.64, 0.18)),
    "V": ((0.16, 0.35, 0.18, 0.70), (0.84, 0.35, 0.18, 0.70), (0.50, 0.10, 0.62, 0.22)),
    "E": ((0.14, 0.0, 0.18, 1.0), (0.52, 0.90, 0.86, 0.20), (0.48, 0.50, 0.74, 0.18), (0.52, 0.10, 0.86, 0.20)),
}


# Sprint 35: Crisp vector-stroke channel-letter glyphs (normalized [0..1] x [0..1] segment pairs ((x0,y0),(x1,y1)))
# Ensures unmistakable Cyrillic И (diagonal), Л (sloped left leg), Э (open left C-curve), Д (raised baseline + serif feet)!
_SIGN_VECTOR_GLYPHS = {
    "П": (
        ((0.14, 0.00), (0.14, 1.00)),
        ((0.86, 0.00), (0.86, 1.00)),
        ((0.10, 0.94), (0.90, 0.94)),
    ),
    "И": (
        ((0.14, 0.00), (0.14, 1.00)),
        ((0.86, 0.00), (0.86, 1.00)),
        ((0.14, 0.08), (0.86, 0.92)),
    ),
    "Т": (
        ((0.50, 0.00), (0.50, 0.95)),
        ((0.06, 0.94), (0.94, 0.94)),
    ),
    "Е": (
        ((0.16, 0.00), (0.16, 1.00)),
        ((0.14, 0.94), (0.88, 0.94)),
        ((0.14, 0.50), (0.76, 0.50)),
        ((0.14, 0.06), (0.88, 0.06)),
    ),
    "Р": (
        ((0.16, 0.00), (0.16, 1.00)),
        ((0.14, 0.94), (0.74, 0.94)),
        ((0.74, 0.94), (0.86, 0.80)),
        ((0.86, 0.80), (0.86, 0.62)),
        ((0.86, 0.62), (0.74, 0.49)),
        ((0.74, 0.49), (0.14, 0.49)),
    ),
    "Л": (
        ((0.84, 0.00), (0.84, 1.00)),
        ((0.36, 0.94), (0.88, 0.94)),
        ((0.38, 0.94), (0.24, 0.22)),
        ((0.24, 0.22), (0.08, 0.06)),
    ),
    "Э": (
        ((0.14, 0.86), (0.34, 0.94)),
        ((0.34, 0.94), (0.72, 0.94)),
        ((0.72, 0.94), (0.86, 0.78)),
        ((0.86, 0.78), (0.86, 0.22)),
        ((0.86, 0.22), (0.72, 0.06)),
        ((0.72, 0.06), (0.34, 0.06)),
        ((0.34, 0.06), (0.14, 0.14)),
        ((0.30, 0.50), (0.84, 0.50)),
    ),
    "Н": (
        ((0.14, 0.00), (0.14, 1.00)),
        ((0.86, 0.00), (0.86, 1.00)),
        ((0.14, 0.50), (0.86, 0.50)),
    ),
    "Д": (
        ((0.30, 0.94), (0.78, 0.94)),
        ((0.32, 0.94), (0.20, 0.18)),
        ((0.76, 0.94), (0.76, 0.18)),
        ((0.06, 0.18), (0.94, 0.18)),
        ((0.10, 0.20), (0.10, -0.05)),
        ((0.90, 0.20), (0.90, -0.05)),
    ),
    "М": (
        ((0.12, 0.00), (0.12, 1.00)),
        ((0.88, 0.00), (0.88, 1.00)),
        ((0.12, 0.96), (0.50, 0.34)),
        ((0.88, 0.96), (0.50, 0.34)),
    ),
    "К": (
        ((0.16, 0.00), (0.16, 1.00)),
        ((0.16, 0.48), (0.86, 0.96)),
        ((0.30, 0.56), (0.88, 0.02)),
    ),
    "У": (
        ((0.14, 0.98), (0.52, 0.44)),
        ((0.86, 0.98), (0.34, 0.04)),
        ((0.34, 0.04), (0.14, 0.06)),
    ),
    "Й": (
        ((0.14, 0.00), (0.14, 0.88)),
        ((0.86, 0.00), (0.86, 0.88)),
        ((0.14, 0.08), (0.86, 0.82)),
        ((0.32, 1.04), (0.68, 1.04)),
    ),
    "A": (
        ((0.12, 0.00), (0.50, 0.98)),
        ((0.88, 0.00), (0.50, 0.98)),
        ((0.26, 0.36), (0.74, 0.36)),
    ),
    "T": (
        ((0.50, 0.00), (0.50, 0.95)),
        ((0.06, 0.94), (0.94, 0.94)),
    ),
    "L": (
        ((0.18, 0.00), (0.18, 1.00)),
        ((0.16, 0.06), (0.88, 0.06)),
    ),
    "N": (
        ((0.14, 0.00), (0.14, 1.00)),
        ((0.86, 0.00), (0.86, 1.00)),
        ((0.14, 0.94), (0.86, 0.06)),
    ),
    "I": (
        ((0.50, 0.00), (0.50, 1.00)),
        ((0.26, 0.94), (0.74, 0.94)),
        ((0.26, 0.06), (0.74, 0.06)),
    ),
    "C": (
        ((0.86, 0.84), (0.64, 0.94)),
        ((0.64, 0.94), (0.32, 0.94)),
        ((0.32, 0.94), (0.14, 0.74)),
        ((0.14, 0.74), (0.14, 0.26)),
        ((0.14, 0.26), (0.32, 0.06)),
        ((0.32, 0.06), (0.64, 0.06)),
        ((0.64, 0.06), (0.86, 0.16)),
    ),
    "Y": (
        ((0.12, 0.98), (0.50, 0.48)),
        ((0.88, 0.98), (0.50, 0.48)),
        ((0.50, 0.48), (0.50, 0.00)),
    ),
    "О": (
        ((0.16, 0.18), (0.16, 0.82)),
        ((0.16, 0.82), (0.34, 0.94)),
        ((0.34, 0.94), (0.66, 0.94)),
        ((0.66, 0.94), (0.84, 0.82)),
        ((0.84, 0.82), (0.84, 0.18)),
        ((0.84, 0.18), (0.66, 0.06)),
        ((0.66, 0.06), (0.34, 0.06)),
        ((0.34, 0.06), (0.16, 0.18)),
    ),
    "Ь": (
        ((0.18, 0.00), (0.18, 1.00)),
        ((0.16, 0.50), (0.72, 0.50)),
        ((0.72, 0.50), (0.86, 0.36)),
        ((0.86, 0.36), (0.86, 0.18)),
        ((0.86, 0.18), (0.72, 0.06)),
        ((0.72, 0.06), (0.16, 0.06)),
    ),
    "H": (
        ((0.14, 0.00), (0.14, 1.00)),
        ((0.86, 0.00), (0.86, 1.00)),
        ((0.14, 0.50), (0.86, 0.50)),
    ),
    "P": (
        ((0.16, 0.00), (0.16, 1.00)),
        ((0.14, 0.94), (0.74, 0.94)),
        ((0.74, 0.94), (0.86, 0.80)),
        ((0.86, 0.80), (0.86, 0.62)),
        ((0.86, 0.62), (0.74, 0.49)),
        ((0.74, 0.49), (0.14, 0.49)),
    ),
    "Z": (
        ((0.12, 0.94), (0.88, 0.94)),
        ((0.88, 0.94), (0.12, 0.06)),
        ((0.12, 0.06), (0.88, 0.06)),
    ),
    "Х": (
        ((0.14, 0.00), (0.86, 1.00)),
        ((0.86, 0.00), (0.14, 1.00)),
    ),
}


def _add_sign_channel_stroke(bm, cx, cy, cz, c_y, s_y, nx, ny, u0, z0, u1, z1, stroke_t, depth, mat_back, mat_glow):
    """Builds a crisp 3D architectural channel-letter stroke: dark channel sides/back + bright glowing front face ONLY."""
    du, dz = u1 - u0, z1 - z0
    ln = math.hypot(du, dz)
    if ln < 1e-4:
        return
    tx, tz = du / ln, dz / ln
    # Slight miter end-extension so joined strokes meet cleanly with zero gaps
    ext = stroke_t * 0.36
    au0, az0 = u0 - tx * ext, z0 - tz * ext
    au1, az1 = u1 + tx * ext, z1 + tz * ext
    pu, pz = -tz * (stroke_t * 0.5), tx * (stroke_t * 0.5)

    pts_2d = (
        (au0 - pu, az0 - pz),
        (au1 - pu, az1 - pz),
        (au1 + pu, az1 + pz),
        (au0 + pu, az0 + pz),
    )
    off_b = 0.23
    off_f = 0.23 + depth
    vb = [bm.verts.new((cx + pu_i * c_y + nx * off_b, cy + pu_i * s_y + ny * off_b, cz + pz_i)) for pu_i, pz_i in pts_2d]
    vf = [bm.verts.new((cx + pu_i * c_y + nx * off_f, cy + pu_i * s_y + ny * off_f, cz + pz_i)) for pu_i, pz_i in pts_2d]
    # Front illuminated face ONLY uses mat_glow; sides & back use dark channel housing mat_back (zero oblique color bleed!)
    try:
        ff = bm.faces.new((vf[0], vf[1], vf[2], vf[3]))
        ff.material_index = mat_glow
    except ValueError:
        pass
    try:
        fb = bm.faces.new((vb[3], vb[2], vb[1], vb[0]))
        fb.material_index = mat_back
    except ValueError:
        pass
    for k in range(4):
        kn = (k + 1) % 4
        try:
            fs = bm.faces.new((vb[k], vb[kn], vf[kn], vf[k]))
            fs.material_index = mat_back
        except ValueError:
            pass


def _add_3d_sign_letters(bm, center, text, yaw, char_h=1.65, char_w=1.15, depth=0.30, mat_back=3, mat_glow=4):
    """Builds a dark header fascia backing bar + crisp 3D glowing channel-letters facing outward (-normal)."""
    cx, cy, cz = center
    c_y, s_y = math.cos(yaw), math.sin(yaw)
    nx, ny = s_y, -c_y
    chars = list(text.upper())
    step_x = char_w * 1.44
    offsets = []
    cur_u = 0.0
    for idx, ch in enumerate(chars):
        if idx > 0:
            extra = 0.14 * char_w if (ch == "Д" or chars[idx - 1] == "Д") else 0.0
            cur_u += step_x + extra
        offsets.append(cur_u)
    mid_u = 0.5 * (offsets[0] + offsets[-1]) if offsets else 0.0
    offsets = [u - mid_u for u in offsets]
    total_w = (offsets[-1] - offsets[0] if len(offsets) > 1 else 0.0) + char_w * 2.1
    # Dark architectural fascia backing panel
    _add_box_prim(bm, (cx, cy, cz), (total_w, 0.44, char_h * 1.48), yaw=yaw, mat_index=mat_back)
    stroke_t = char_h * 0.118
    for idx, ch in enumerate(chars):
        ch_u = offsets[idx]
        v_segs = _SIGN_VECTOR_GLYPHS.get(ch)
        if v_segs:
            for (x0, y0), (x1, y1) in v_segs:
                u0 = ch_u + (x0 - 0.5) * char_w
                z0 = (y0 - 0.5) * char_h
                u1 = ch_u + (x1 - 0.5) * char_w
                z1 = (y1 - 0.5) * char_h
                _add_sign_channel_stroke(bm, cx, cy, cz, c_y, s_y, nx, ny, u0, z0, u1, z1, stroke_t, depth, mat_back, mat_glow)
            continue
        strokes = _SIGN_GLYPHS.get(ch)
        if not strokes:
            continue
        for sx_f, sy_f, sw_f, sh_f in strokes:
            du = ch_u + (sx_f - 0.5) * char_w
            dz = 0.0 if abs(sh_f - 1.0) < 0.05 else (sy_f - 0.5) * char_h
            bh = sh_f * char_h
            bw = sw_f * char_w
            _add_box_prim(
                bm,
                (cx + du * c_y + nx * (0.24 + depth * 0.5), cy + du * s_y + ny * (0.24 + depth * 0.5), cz + dz),
                (bw, depth, bh), yaw=yaw, mat_index=mat_glow,
            )


def _add_pitched_cottage(
    bm, pts, z0, wall_h, ridge_h,
    wall_mat_idx=0, roof_mat_idx=1, trim_mat_idx=2, seed=0.5,
    win_mat_idx=3, plinth_mat_idx=4, chimney_mat_idx=5, door_mat_idx=6,
    is_near_2km=False,
):
    """
    Builds an authentic 1-2 story Russian dacha / cottage with:
    - 0.45m dark stone foundation plinth (`plinth_mat_idx`)
    - Footprint walls (`house_clapboard_siding` / `cottage_wall_wood`)
    - Overhanging pitched gable or hipped roof (`cottage_roof_slate`) + ridge cap & gable bargeboards
    - Brick chimney stack, front door w/ stepped stoop + porch canopy
    - 3D recessed framed windows (`olgino_window_warm`) on front, back & side walls (`2-4` per facade)
    """
    obb = _oriented_bbox(pts)
    if obb is None:
        return False
    cx, cy, ux, uy, vx, vy, len_u, len_v = obb
    if len_u < 2.2 or len_v < 2.2:
        return False

    yaw_c = math.atan2(uy, ux)
    z_eave = z0 + wall_h
    ring = _clean_ring(pts)
    area_poly = 0.0
    for i in range(len(ring)):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % len(ring)]
        area_poly += 0.5 * (x0 * y1 - x1 * y0)
    area_poly = abs(area_poly)
    obb_area = max(1.0, len_u * len_v)
    is_complex_poly = (len(ring) > 6 or area_poly < 0.68 * obb_area)

    if is_complex_poly:
        _add_polygon_prism(bm, ring, z0, z_eave, wall_mat_idx=wall_mat_idx, top_mat_idx=roof_mat_idx)
        if is_near_2km:
            _add_roof_parapet_ring(bm, ring, z0 + 0.02, height=0.46, thickness=0.28, mat_index=plinth_mat_idx)
        ru = len_u * 0.40 + 0.35
        rv = len_v * 0.36 + 0.35
    else:
        _add_box_prim(bm, (cx, cy, z0 + wall_h * 0.5), (len_u, len_v, wall_h), yaw=yaw_c, mat_index=wall_mat_idx)
        if is_near_2km:
            _add_box_prim(bm, (cx, cy, z0 + 0.24), (len_u + 0.24, len_v + 0.24, 0.50), yaw=yaw_c, mat_index=plinth_mat_idx)
        ru = len_u * 0.5 + 0.42
        rv = len_v * 0.5 + 0.42

    # Build 3D overhanging gable or hipped roof
    hip_inset = (ru * 0.34) if (seed > 0.58 and ru > 3.2) else 0.0
    z_ridge = z_eave + ridge_h

    def wpt(du, dv, z):
        return bm.verts.new((cx + du * ux + dv * vx, cy + du * uy + dv * vy, z))

    c00 = wpt(-ru, -rv, z_eave)
    c10 = wpt(ru, -rv, z_eave)
    c11 = wpt(ru, rv, z_eave)
    c01 = wpt(-ru, rv, z_eave)
    r0 = wpt(-ru + hip_inset, 0.0, z_ridge)
    r1 = wpt(ru - hip_inset, 0.0, z_ridge)

    try:
        f_s = bm.faces.new((c00, c10, r1, r0))
        f_s.material_index = roof_mat_idx
        f_n = bm.faces.new((c11, c01, r0, r1))
        f_n.material_index = roof_mat_idx
        end_mat = roof_mat_idx if hip_inset > 0.05 else wall_mat_idx
        f_w = bm.faces.new((c01, c00, r0))
        f_w.material_index = end_mat
        f_e = bm.faces.new((c10, c11, r1))
        f_e.material_index = end_mat
        f_b = bm.faces.new((c01, c11, c10, c00))
        f_b.material_index = trim_mat_idx
    except ValueError:
        pass

    # Roof ridge trim cap + gable bargeboards inside R <= 2km
    if is_near_2km:
        p_r0 = (cx + (-ru + hip_inset) * ux, cy + (-ru + hip_inset) * uy, z_ridge + 0.06)
        p_r1 = (cx + (ru - hip_inset) * ux, cy + (ru - hip_inset) * uy, z_ridge + 0.06)
        _add_strut(bm, p_r0, p_r1, radius=0.12, segments=4, mat_index=trim_mat_idx)
        for du_g, dv_g, p_ridge in (
            (-ru, -rv, p_r0), (-ru, rv, p_r0), (ru, -rv, p_r1), (ru, rv, p_r1),
        ):
            p_eave = (cx + du_g * ux + dv_g * vx, cy + du_g * uy + dv_g * vy, z_eave + 0.04)
            _add_strut(bm, p_eave, p_ridge, radius=0.10, segments=4, mat_index=trim_mat_idx)

    # Brick/steel chimney stack on cottages
    if (is_near_2km and len_u >= 5.2) or (len_u >= 7.2 and seed > 0.28):
        ch_u = (0.22 if seed < 0.65 else -0.22) * len_u
        ch_v = 0.16 * len_v
        ch_x = cx + ch_u * ux + ch_v * vx
        ch_y = cy + ch_u * uy + ch_v * vy
        _add_box_prim(bm, (ch_x, ch_y, z_ridge - 0.05), (0.68, 0.68, 1.55), yaw=yaw_c, mat_index=chimney_mat_idx if is_near_2km else trim_mat_idx)
        if is_near_2km:
            _add_box_prim(bm, (ch_x, ch_y, z_ridge + 0.78), (0.84, 0.84, 0.14), yaw=yaw_c, mat_index=trim_mat_idx)

    # Entry porch, front door w/ dark frame & stepped stoop on front wall (strictly below ridge!)
    porch_side = 1.0 if seed < 0.5 else -1.0
    if len_u >= 4.4 and len_v >= 3.6:
        if is_near_2km:
            dx_d = cx + porch_side * (len_v * 0.5 + 0.05) * vx
            dy_d = cy + porch_side * (len_v * 0.5 + 0.05) * vy
            _add_box_prim(bm, (dx_d, dy_d, z0 + 1.50), (1.16, 0.16, 2.22), yaw=yaw_c, mat_index=trim_mat_idx)
            _add_box_prim(bm, (dx_d + porch_side * 0.05 * vx, dy_d + porch_side * 0.05 * vy, z0 + 1.48), (0.94, 0.10, 2.08), yaw=yaw_c, mat_index=door_mat_idx)
        px_p = cx + porch_side * (len_v * 0.5 + 0.95) * vx
        py_p = cy + porch_side * (len_v * 0.5 + 0.95) * vy
        _add_box_prim(bm, (px_p, py_p, z0 + 0.42), (2.4, 1.9, 0.84), yaw=yaw_c, mat_index=plinth_mat_idx if is_near_2km else trim_mat_idx)
        if is_near_2km:
            _add_box_prim(bm, (px_p + porch_side * 1.15 * vx, py_p + porch_side * 1.15 * vy, z0 + 0.24), (2.0, 0.70, 0.42), yaw=yaw_c, mat_index=plinth_mat_idx)
        _add_box_prim(bm, (px_p, py_p, z0 + 2.85), (2.7, 2.2, 0.22), yaw=yaw_c, mat_index=roof_mat_idx)
        for su in (-1.05, 1.05):
            _add_strut(
                bm,
                (px_p + su * ux + porch_side * 0.85 * vx, py_p + su * uy + porch_side * 0.85 * vy, z0 + 0.84),
                (px_p + su * ux + porch_side * 0.85 * vx, py_p + su * uy + porch_side * 0.85 * vy, z0 + 2.80),
                radius=0.09, segments=4, mat_index=trim_mat_idx,
            )

    # 3D Recessed Framed Windows (`olgino_window_warm`) on front, back & side walls inside R <= 2km!
    if is_near_2km:
        z_levels = [z0 + 1.65]
        if wall_h >= 4.2:
            z_levels.append(z0 + 3.65)
        if is_complex_poly:
            ccw_r = _ensure_ccw(ring)
            for idx_e in range(len(ccw_r)):
                p0_e = ccw_r[idx_e]
                p1_e = ccw_r[(idx_e + 1) % len(ccw_r)]
                sl_e = math.hypot(p1_e[0] - p0_e[0], p1_e[1] - p0_e[1])
                if sl_e < 3.0:
                    continue
                eyaw = math.atan2(p1_e[1] - p0_e[1], p1_e[0] - p0_e[0])
                n_we = max(1, min(4, int(sl_e // 3.4)))
                for wi in range(n_we):
                    tf = (wi + 0.5) / n_we
                    wx = p0_e[0] + (p1_e[0] - p0_e[0]) * tf
                    wy = p0_e[1] + (p1_e[1] - p0_e[1]) * tf
                    for zw in z_levels:
                        if zw + 0.65 < z_eave - 0.15:
                            _add_framed_window_3d(bm, wx, wy, zw, eyaw, win_w=1.22, win_h=1.26, mat_frame=trim_mat_idx, mat_glass=win_mat_idx)
        else:
            # Long walls (side_v = -1 faces -v -> edge yaw = yaw_c; side_v = +1 faces +v -> edge yaw = yaw_c + pi)
            n_wu = max(2, min(4, int(len_u // 3.1)))
            for sv in (-1.0, 1.0):
                wyaw = yaw_c if sv < 0.0 else (yaw_c + math.pi)
                for wi in range(n_wu):
                    fu = (-0.5 + (wi + 0.5) / n_wu) * (len_u - 1.4)
                    # Avoid covering the ground-floor porch door slot on porch_side
                    wx = cx + fu * ux + sv * (len_v * 0.5) * vx
                    wy = cy + fu * uy + sv * (len_v * 0.5) * vy
                    for zi, zw in enumerate(z_levels):
                        if zi == 0 and sv * porch_side > 0.0 and abs(fu) < 1.35:
                            continue
                        if zw + 0.65 < z_eave - 0.15:
                            _add_framed_window_3d(bm, wx, wy, zw, wyaw, win_w=1.28, win_h=1.30, mat_frame=trim_mat_idx, mat_glass=win_mat_idx)
            # Short / gable end walls (side_u = +1 faces +u -> edge yaw = yaw_c + pi/2; -1 -> yaw_c - pi/2)
            n_wv = max(1, min(3, int(len_v // 3.3)))
            for su in (-1.0, 1.0):
                wyaw = yaw_c + (math.pi * 0.5 if su > 0.0 else -math.pi * 0.5)
                for wi in range(n_wv):
                    fv = (-0.5 + (wi + 0.5) / n_wv) * (len_v - 1.4)
                    wx = cx + su * (len_u * 0.5) * ux + fv * vx
                    wy = cy + su * (len_u * 0.5) * uy + fv * vy
                    for zw in z_levels:
                        if zw + 0.65 < z_eave - 0.15:
                            _add_framed_window_3d(bm, wx, wy, zw, wyaw, win_w=1.18, win_h=1.24, mat_frame=trim_mat_idx, mat_glass=win_mat_idx)
                # Attic gable window on vertical-gable cottages
                if hip_inset <= 0.05 and ridge_h >= 1.35:
                    _add_framed_window_3d(bm, cx + su * (len_u * 0.5) * ux, cy + su * (len_u * 0.5) * uy, z_eave + ridge_h * 0.40, wyaw, win_w=0.95, win_h=0.88, mat_frame=trim_mat_idx, mat_glass=win_mat_idx)

    # Dormer window box on 2-story cottages (wall_h >= 4.2m, len_u >= 7.0m, roof height stays <= ridge)
    if wall_h >= 4.2 and len_u >= 7.0:
        dm_side = -1.0 if seed < 0.5 else 1.0
        dx_m = cx + dm_side * (len_v * 0.22) * vx
        dy_m = cy + dm_side * (len_v * 0.22) * vy
        _add_box_prim(bm, (dx_m, dy_m, z_eave + ridge_h * 0.36), (2.0, 1.8, max(0.85, ridge_h * 0.55)), yaw=yaw_c, mat_index=wall_mat_idx)
        _add_box_prim(bm, (dx_m, dy_m, z_eave + ridge_h * 0.66), (2.3, 2.1, 0.20), yaw=yaw_c, mat_index=roof_mat_idx)
    return True


def _add_sculpted_parked_car(
    bm, cx, cy, cz, yaw,
    mat_body=0, mat_glass=1, mat_wheel=2, mat_lamp=3,
    scale=1.0, mat_alloy=None, mat_tail=None, mat_trim=None, style="auto",
):
    """Sprint 41 Fast O(1) Sculpted 3D Modern European Sedan / Crossover (ZERO LEGO boxes!).
    Multi-station tapered aerodynamic bodywork, raked windshield & rear glass, painted roofline,
    recessed dark grille, LED DRL headlights, crimson LED tailbar (`car_taillight_red`), wing mirrors,
    and 4 recessed round wheels (`car_rubber_tire` + bright `car_alloy_wheel` rims).
    """
    if mat_alloy is None:
        mat_alloy = mat_lamp
    if mat_tail is None:
        mat_tail = mat_lamp
    if mat_trim is None:
        mat_trim = mat_wheel

    h_var = _det_hash(cx * 1.17 + yaw * 3.1, cy * 0.93, salt=741)
    is_suv = (style == "suv") or (style == "auto" and h_var > 0.52)
    sc = scale * (0.97 + 0.08 * _det_hash(cx, cy, salt=742))
    c_y, s_y = math.cos(yaw), math.sin(yaw)

    def _cp(lx, ly, lz):
        x = lx * sc
        y = ly * sc
        z = lz * sc
        return (cx + x * c_y - y * s_y, cy + x * s_y + y * c_y, cz + z)

    def _add_loft(stations_xyz, mat_idx, smooth=True, cap_front=True, cap_rear=True):
        """Lofts closed 4-point cross-sections [(p_bl, p_br, p_tr, p_tl), ...] cleanly."""
        rings = [[bm.verts.new(_cp(*pt)) for pt in st] for st in stations_xyz]
        n_st = len(rings)
        for i in range(n_st - 1):
            r0, r1 = rings[i], rings[i + 1]
            for k in range(4):
                kn = (k + 1) % 4
                try:
                    f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
                    f.material_index = mat_idx
                    f.smooth = smooth
                except ValueError:
                    pass
        if cap_front:
            try:
                f0 = bm.faces.new((rings[0][0], rings[0][3], rings[0][2], rings[0][1]))
                f0.material_index = mat_idx
                f0.smooth = False
            except ValueError:
                pass
        if cap_rear:
            try:
                fn = bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
                fn.material_index = mat_idx
                fn.smooth = False
            except ValueError:
                pass

    # 1) Multi-station aerodynamic lower body hull (+X forward nose -> -X rear tail)
    z_cl = 0.24 if is_suv else 0.19
    if is_suv:
        body_st = [
            # (x, hw_bot, hw_belt, z_bot, z_belt)
            (2.26, 0.72, 0.76, z_cl + 0.14, 0.76),
            (2.06, 0.88, 0.88, z_cl + 0.03, 0.90),
            (1.42, 0.94, 0.91, z_cl,        0.97),
            (0.76, 0.95, 0.91, z_cl,        1.03),
            (-0.28, 0.95, 0.91, z_cl,       1.05),
            (-1.42, 0.94, 0.90, z_cl,       1.07),
            (-2.08, 0.87, 0.84, z_cl + 0.05, 1.02),
            (-2.24, 0.74, 0.73, z_cl + 0.16, 0.84),
        ]
    else:
        body_st = [
            (2.32, 0.70, 0.74, z_cl + 0.10, 0.63),
            (2.10, 0.87, 0.86, z_cl + 0.02, 0.77),
            (1.42, 0.93, 0.89, z_cl,        0.86),
            (0.74, 0.94, 0.89, z_cl,        0.92),
            (-0.24, 0.94, 0.89, z_cl,       0.94),
            (-1.38, 0.93, 0.88, z_cl,       0.96),
            (-2.14, 0.85, 0.82, z_cl + 0.04, 0.90),
            (-2.28, 0.71, 0.70, z_cl + 0.12, 0.73),
        ]

    body_quads = [
        ((x, -hwb, zb), (x, hwb, zb), (x, hwt, zt), (x, -hwt, zt))
        for (x, hwb, hwt, zb, zt) in body_st
    ]
    _add_loft(body_quads, mat_body, smooth=True)

    # Dark lower rocker sill / front splitter & rear bumper diffuser trim
    _add_box_prim(bm, _cp(0.0, 0.0, z_cl - 0.02), (4.10 * sc, 1.78 * sc, 0.10 * sc), yaw=yaw, mat_index=mat_trim)
    # Recessed dark front radiator grille + lower intake
    x_gr = 2.25 if is_suv else 2.31
    z_gr = 0.60 if is_suv else 0.50
    _add_box_prim(bm, _cp(x_gr, 0.0, z_gr), (0.08 * sc, 0.96 * sc, 0.24 * sc), yaw=yaw, mat_index=mat_trim)
    # Crisp twin angled LED DRL headlights (left & right)
    for sy_h in (-0.64, 0.64):
        _add_box_prim(bm, _cp(x_gr - 0.06, sy_h, z_gr + 0.10), (0.14 * sc, 0.34 * sc, 0.11 * sc), yaw=yaw, mat_index=mat_lamp)
    # Full-width ruby-crimson LED tailbar (`car_taillight_red`) + crisp white rear/front license plates
    x_tl = -2.23 if is_suv else -2.27
    z_tl = 0.86 if is_suv else 0.76
    _add_box_prim(bm, _cp(x_tl, 0.0, z_tl), (0.07 * sc, 1.46 * sc, 0.11 * sc), yaw=yaw, mat_index=mat_tail)
    for sy_t in (-0.66, 0.66):
        _add_box_prim(bm, _cp(x_tl + 0.08, sy_t, z_tl), (0.18 * sc, 0.22 * sc, 0.12 * sc), yaw=yaw, mat_index=mat_tail)
    # Recessed rear license plate & front bumper plate (alloy/bright accent)
    _add_box_prim(bm, _cp(x_tl - 0.01, 0.0, z_tl - 0.22), (0.04 * sc, 0.46 * sc, 0.11 * sc), yaw=yaw, mat_index=mat_alloy)
    _add_box_prim(bm, _cp(x_gr + 0.03, 0.0, z_gr - 0.17), (0.04 * sc, 0.44 * sc, 0.10 * sc), yaw=yaw, mat_index=mat_alloy)

    # 2) Sculpted Tapered Greenhouse Cabin (raked windshield, side glazing, rear glass) + Painted Roof Cap
    if is_suv:
        gh_st = [
            (0.80, 0.84, 1.00),
            (0.24, 0.69, 1.56),
            (-1.38, 0.67, 1.55),
            (-1.98, 0.80, 1.00),
        ]
    else:
        gh_st = [
            (0.76, 0.83, 0.90),
            (0.16, 0.66, 1.41),
            (-0.78, 0.64, 1.41),
            (-1.54, 0.81, 0.93),
        ]
    # Build greenhouse glazing loft (4-station smooth tapered greenhouse prism)
    gh_quads = [
        ((gh_st[0][0], -gh_st[0][1], gh_st[0][2]), (gh_st[0][0], gh_st[0][1], gh_st[0][2]),
         (gh_st[0][0] - 0.02, gh_st[0][1] - 0.02, gh_st[0][2] + 0.04), (gh_st[0][0] - 0.02, -(gh_st[0][1] - 0.02), gh_st[0][2] + 0.04)),
        ((gh_st[1][0], -0.84, gh_st[0][2] + 0.02), (gh_st[1][0], 0.84, gh_st[0][2] + 0.02),
         (gh_st[1][0], gh_st[1][1], gh_st[1][2]), (gh_st[1][0], -gh_st[1][1], gh_st[1][2])),
        ((gh_st[2][0], -0.83, gh_st[3][2] + 0.02), (gh_st[2][0], 0.83, gh_st[3][2] + 0.02),
         (gh_st[2][0], gh_st[2][1], gh_st[2][2]), (gh_st[2][0], -gh_st[2][1], gh_st[2][2])),
        ((gh_st[3][0], -gh_st[3][1], gh_st[3][2]), (gh_st[3][0], gh_st[3][1], gh_st[3][2]),
         (gh_st[3][0] + 0.02, gh_st[3][1] - 0.02, gh_st[3][2] + 0.04), (gh_st[3][0] + 0.02, -(gh_st[3][1] - 0.02), gh_st[3][2] + 0.04)),
    ]
    _add_loft(gh_quads, mat_glass, smooth=True, cap_front=False, cap_rear=False)

    # Painted body-colored roof panel cap flush with greenhouse crown + optional SUV roof rails
    r_x0, r_hw0, r_z0 = gh_st[1]
    r_x1, r_hw1, r_z1 = gh_st[2]
    _add_box_prim(
        bm,
        _cp(0.5 * (r_x0 + r_x1), 0.0, 0.5 * (r_z0 + r_z1) + 0.008),
        ((r_x0 - r_x1 - 0.04) * sc, (r_hw0 + r_hw1 - 0.14) * sc, 0.048 * sc),
        yaw=yaw, mat_index=mat_body,
    )
    if is_suv:
        for sy_r in (-0.54, 0.54):
            _add_box_prim(bm, _cp(0.5 * (r_x0 + r_x1), sy_r, r_z0 + 0.052), ((r_x0 - r_x1 - 0.18) * sc, 0.038 * sc, 0.038 * sc), yaw=yaw, mat_index=mat_alloy)

    # Aerodynamic twin side wing mirrors (body-colored caps on slim dark stalks)
    z_mir = 1.06 if is_suv else 0.96
    for sy_m in (-1.01, 1.01):
        _add_box_prim(bm, _cp(0.52, sy_m * 0.92, z_mir - 0.03), (0.10 * sc, 0.14 * sc, 0.05 * sc), yaw=yaw, mat_index=mat_trim)
        _add_box_prim(bm, _cp(0.49, sy_m, z_mir), (0.17 * sc, 0.18 * sc, 0.11 * sc), yaw=yaw, mat_index=mat_body)

    # 3) 4 True Cylindrical Sculpted Rubber Tires (`car_rubber_tire`) + Recessed Bright Alloy Rims (`car_alloy_wheel`)
    r_tire = 0.355 if is_suv else 0.325
    r_rim = r_tire * 0.64
    w_tire = 0.24
    n_wseg = 10
    for wx_o in (-1.36, 1.38):
        for sy_w in (-1.0, 1.0):
            wy_in = sy_w * (0.91 - w_tire)
            wy_out = sy_w * 0.93
            wy_rim = sy_w * 0.938
            v_in = []
            v_out = []
            v_rim = []
            for k in range(n_wseg):
                a_w = 2.0 * math.pi * k / n_wseg
                dx_w = r_tire * math.cos(a_w)
                dz_w = r_tire * math.sin(a_w)
                dx_r = r_rim * math.cos(a_w)
                dz_r = r_rim * math.sin(a_w)
                v_in.append(bm.verts.new(_cp(wx_o + dx_w, wy_in, r_tire + dz_w)))
                v_out.append(bm.verts.new(_cp(wx_o + dx_w, wy_out, r_tire + dz_w)))
                v_rim.append(bm.verts.new(_cp(wx_o + dx_r, wy_rim, r_tire + dz_r)))
            for k in range(n_wseg):
                kn = (k + 1) % n_wseg
                try:
                    q_tr = (v_in[k], v_in[kn], v_out[kn], v_out[k]) if sy_w > 0 else (v_out[k], v_out[kn], v_in[kn], v_in[k])
                    ft = bm.faces.new(q_tr)
                    ft.material_index = mat_wheel
                    ft.smooth = True
                except ValueError:
                    pass
                try:
                    q_sw = (v_out[k], v_out[kn], v_rim[kn], v_rim[k]) if sy_w > 0 else (v_rim[k], v_rim[kn], v_out[kn], v_out[k])
                    fs = bm.faces.new(q_sw)
                    fs.material_index = mat_wheel
                    fs.smooth = False
                except ValueError:
                    pass
            try:
                f_rim = bm.faces.new(v_rim if sy_w > 0 else list(reversed(v_rim)))
                f_rim.material_index = mat_alloy
                f_rim.smooth = False
            except ValueError:
                pass


def _add_parked_car(bm, cx, cy, cz, yaw, mat_body=0, mat_glass=1, mat_wheel=2, mat_lamp=3, scale=1.0, mat_alloy=None, mat_tail=None, mat_trim=None, style="auto"):
    """Delegates all static parked/street cars cleanly to Sprint 41 sculpted multi-station helper (ZERO LEGO boxes!)."""
    _add_sculpted_parked_car(
        bm, cx, cy, cz, yaw,
        mat_body=mat_body, mat_glass=mat_glass, mat_wheel=mat_wheel, mat_lamp=mat_lamp,
        scale=scale, mat_alloy=mat_alloy, mat_tail=mat_tail, mat_trim=mat_trim, style=style,
    )


# ==============================================================================
# 1B. PRIMORSKY WATERFRONT HERO BUILDINGS (LAKHTA PLAZA, TINKOFF ARENA, PITERLAND)
# ==============================================================================

def _build_waterfront_hero_buildings(parent_col, mats, osm_data, z_sampler):
    """
    Constructs high-detail architectural waterfront & first-line Primorsky hero landmarks:
    1. SPB_Waterfront_Lakhta_Plaza: 5 contemporary 8-level dark-glass & travertine residences + curved hotel
       with dense curtain mullions, horizontal shading louvers, HVAC chillers, outdoor cafe pergolas,
       wooden boardwalks, quay railings, multi-lobe organic trees, bollards, 18 cars & cape yacht-club.
    2. SPB_Waterfront_Tinkoff_Arena: MTS Live Hall / Tinkoff Arena 64-seg glazed rotunda w/ curtain mullions,
       32 V-columns & colonnade dome ribs, skylight spine + HVAC, "MTS LIVE HALL" lit frieze, forecourt steps,
       planters/benches, 16 organic trees & 14 parked cars.
    3. SPB_Waterfront_Piterland_Dome: Piterland 4-story glazed mall w/ bay windows, mullions & HVAC,
       91m geodesic dome w/ lattice cross-bracing & glowing `piterland_etfe_glow` skylight, boardwalks, trees & cars.
    4. SPB_Hero_Atlantic_And_TriVetra: Atlantic City 27-story `atlantic_curtain_blue` tower + 3-story glazed mall
       with spires, signage & parking, plus Tri Vetra 3x 13-story towers w/ vertical fins, cantilevered balconies & terrace trees.
    """
    mat_dark_glass = _resolve_mat(mats, ["kz2_curtain_wall", "mfb_interior", "glass"], "Fallback_Hero_DarkGlass", (0.04, 0.09, 0.17, 1.0), metallic=0.35, roughness=0.06)
    mat_atlantic_blue = _resolve_mat(mats, ["atlantic_curtain_blue", "kz2_curtain_wall"], "Fallback_Atlantic_BlueGlass", (0.06, 0.16, 0.34, 1.0), metallic=0.45, roughness=0.06)
    mat_travertine = _resolve_mat(mats, ["travertine_warm", "east_pavilion_stone", "primorsky_porcelain_cream"], "Fallback_Hero_Travertine", (0.58, 0.54, 0.48, 1.0), roughness=0.52)
    mat_stone = _resolve_mat(mats, ["east_pavilion_stone", "plaza_granite_radial"], "Fallback_Hero_Stone", (0.48, 0.48, 0.47, 1.0), roughness=0.58)
    mat_louver = _resolve_mat(mats, ["aluminum_louver", "mullion"], "Fallback_Hero_Louver", (0.32, 0.34, 0.37, 1.0), metallic=0.72, roughness=0.34)
    mat_silver_dome = _resolve_mat(mats, ["mfb_perforated_roof", "brushed_stainless", "steel_spire"], "Fallback_Silver_Dome", (0.68, 0.71, 0.75, 1.0), metallic=0.84, roughness=0.26)
    mat_mullion = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Hero_Mullion", (0.10, 0.11, 0.13, 1.0), metallic=0.80, roughness=0.32)
    mat_warm_cove = _resolve_mat(mats, ["waterfront_step_cove_led", "plaza_warm_led"], "Fallback_Hero_WarmCove", (1.0, 0.80, 0.48, 1.0), emission_color=(1.0, 0.74, 0.36, 1.0), emission_strength=0.0)
    mat_wood = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_Hero_Wood", (0.42, 0.28, 0.16, 1.0), roughness=0.62)
    mat_piterland = _resolve_mat(mats, ["piterland_dome"], "Fallback_Piterland_Dome", (0.82, 0.84, 0.86, 1.0), roughness=0.28, emission_color=(1.0, 0.84, 0.58, 1.0), emission_strength=0.0)
    mat_piterland_sky = _resolve_mat(mats, ["piterland_etfe_glow", "piterland_dome"], "Fallback_Piterland_Skylight_Glow", (0.88, 0.91, 0.95, 1.0), roughness=0.22, emission_color=(0.94, 0.88, 0.76, 1.0), emission_strength=0.45)
    mat_piterland_pillow = _resolve_mat(mats, ["piterland_etfe_pillow", "piterland_etfe_glow", "piterland_dome"], "Fallback_Piterland_PillowCushion", (0.80, 0.84, 0.88, 1.0), roughness=0.20, emission_strength=0.0)
    mat_grass = _resolve_mat(mats, ["terrain_biome_grass", "promenade_lawn"], "Fallback_Hero_Grass", (0.14, 0.26, 0.10, 1.0), roughness=0.86)
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_Hero_Asphalt", (0.10, 0.10, 0.11, 1.0), roughness=0.78)
    mat_granite_pave = _resolve_mat(mats, ["plaza_granite_radial", "promenade_granite"], "Fallback_Hero_Pave", (0.46, 0.45, 0.43, 1.0), roughness=0.58)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_Hero_Lamp", (1.0, 0.80, 0.42, 1.0), emission_color=(1.0, 0.72, 0.28, 1.0), emission_strength=12.0)
    mat_boulder = _resolve_mat(mats, ["park300_shore_boulder", "breakwater_boulder"], "Fallback_Hero_Boulder", (0.34, 0.34, 0.35, 1.0), roughness=0.85)
    mat_granite_dark = _resolve_mat(mats, ["waterfront_granite", "promenade_granite"], "Fallback_Hero_DarkGranite", (0.28, 0.28, 0.30, 1.0), roughness=0.66)
    mat_pine = _resolve_mat(mats, ["baltic_pine_foliage"], "Fallback_Hero_Pine", (0.06, 0.15, 0.07, 1.0), roughness=0.82)
    mat_foliage = _resolve_mat(mats, ["baltic_birch_foliage"], "Fallback_Hero_Foliage", (0.12, 0.24, 0.09, 1.0), roughness=0.78)
    mat_bark = _resolve_mat(mats, ["tree_trunk_bark"], "Fallback_Hero_Bark", (0.20, 0.14, 0.10, 1.0), roughness=0.90)
    mat_car_silver = _resolve_mat(None, [], "Mat_Hero_Car_Silver", (0.64, 0.67, 0.72, 1.0), metallic=0.78, roughness=0.20)
    mat_car_cobalt = _resolve_mat(None, [], "Mat_Hero_Car_Cobalt", (0.07, 0.16, 0.38, 1.0), metallic=0.68, roughness=0.20)
    mat_car_pearl = _resolve_mat(None, [], "Mat_Hero_Car_PearlWhite", (0.76, 0.77, 0.79, 1.0), metallic=0.32, roughness=0.18)
    mat_car_graphite = _resolve_mat(None, [], "Mat_Hero_Car_Graphite", (0.14, 0.15, 0.17, 1.0), metallic=0.72, roughness=0.22)
    mat_car_tire = _resolve_mat(mats, ["car_rubber_tire", "mullion"], "Fallback_Hero_CarTire", (0.04, 0.045, 0.05, 1.0), roughness=0.84)
    mat_car_alloy = _resolve_mat(mats, ["car_alloy_wheel", "brushed_stainless"], "Fallback_Hero_CarAlloy", (0.68, 0.70, 0.74, 1.0), metallic=0.92, roughness=0.20)
    mat_car_tail = _resolve_mat(mats, ["car_taillight_red", "aviation_red"], "Fallback_Hero_CarTailRed", (0.68, 0.04, 0.06, 1.0), roughness=0.08, emission_color=(0.82, 0.04, 0.05, 1.0), emission_strength=0.45)
    mat_pit_ribbed = _resolve_mat(mats, ["piterland_cladding_ribbed", "aluminum_louver"], "Fallback_Piterland_Ribbed", (0.50, 0.54, 0.60, 1.0), metallic=0.72, roughness=0.32)
    mat_umbrella = _resolve_mat(mats, ["courtyard_playground_warm", "travertine_warm"], "Fallback_Cafe_Canopy", (0.86, 0.76, 0.58, 1.0), roughness=0.58)
    mat_silver_roof = _resolve_mat(mats, ["brushed_stainless", "mfb_perforated_roof", "steel_spire"], "Fallback_Hero_SilverRoof", (0.64, 0.67, 0.72, 1.0), metallic=0.80, roughness=0.28)
    mat_cream = _resolve_mat(mats, ["primorsky_porcelain_cream"], "Fallback_Hero_Cream", (0.76, 0.74, 0.70, 1.0), roughness=0.42)
    mat_ac_cream = _resolve_mat(mats, ["atlantic_podium_cream", "primorsky_porcelain_cream"], "Fallback_Atlantic_Cream", (0.78, 0.76, 0.71, 1.0), roughness=0.42)
    mat_ac_crown = _resolve_mat(mats, ["atlantic_crown_glow", "plaza_warm_led"], "Fallback_Atlantic_Crown", (0.86, 0.89, 0.92, 1.0), roughness=0.26, emission_color=(0.94, 0.96, 1.0, 1.0), emission_strength=0.0)
    mat_ac_red = _resolve_mat(mats, ["courtyard_epdm_red", "yakhtenny_red_bikelane"], "Fallback_Atlantic_SignRed", (0.64, 0.22, 0.18, 1.0), roughness=0.62)
    mat_ac_green = _resolve_mat(mats, ["courtyard_epdm_green"], "Fallback_Atlantic_SignGreen", (0.16, 0.42, 0.24, 1.0), roughness=0.62)
    mat_ac_beacon = _resolve_mat(mats, ["aviation_red"], "Fallback_Atlantic_Beacon", (0.95, 0.06, 0.05, 1.0), emission_color=(1.0, 0.06, 0.04, 1.0), emission_strength=16.0)
    mat_ac_paint = _resolve_mat(mats, ["road_marking_white"], "Fallback_Atlantic_LineWhite", (0.90, 0.90, 0.88, 1.0), roughness=0.62)
    mat_lp_white = _resolve_mat(mats, ["lakhta_plaza_ribbon_white"], "Fallback_LP_RibbonWhite", (0.84, 0.85, 0.86, 1.0), roughness=0.28)
    mat_lp_charcoal = _resolve_mat(mats, ["lakhta_plaza_charcoal_porcelain"], "Fallback_LP_Charcoal", (0.16, 0.17, 0.19, 1.0), roughness=0.46)
    mat_lp_grey = _resolve_mat(mats, ["primorsky_porcelain_grey", "east_pavilion_stone"], "Fallback_LP_GreyTile", (0.50, 0.52, 0.54, 1.0), roughness=0.46)
    mat_lp_birch_bark = _resolve_mat(mats, ["nordic_birch_bark", "tree_trunk_bark"], "Fallback_LP_BirchBark", (0.78, 0.76, 0.72, 1.0), roughness=0.72)
    mat_lp_boulder = _resolve_mat(mats, ["park300_boulder_pink", "breakwater_boulder"], "Fallback_LP_RiprapStone", (0.38, 0.34, 0.32, 1.0), roughness=0.78)
    mat_lp_smoke = _resolve_mat(mats, ["atrium_smoked_glass", "kz2_curtain_wall"], "Fallback_LP_BalconyGlass", (0.08, 0.12, 0.16, 1.0), metallic=0.22, roughness=0.06)
    mat_lp_sign_glow = _resolve_mat(mats, ["atlantic_crown_glow", "street_lamp_warm"], "Fallback_LP_SignWhite", (0.92, 0.94, 0.96, 1.0), roughness=0.22, emission_color=(0.96, 0.97, 1.0, 1.0), emission_strength=2.8)
    # Sprint 38 Block D1 materials (Tri Vetra & Tinkoff Arena / Lakhta Hall)
    mat_tv_ivory = _resolve_mat(mats, ["trivetra_ivory_porcelain", "atlantic_podium_cream"], "Fallback_TV_Ivory", (0.86, 0.84, 0.78, 1.0), roughness=0.40)
    mat_tv_sage = _resolve_mat(mats, ["trivetra_sage_accent"], "Fallback_TV_Sage", (0.48, 0.58, 0.54, 1.0), roughness=0.44)
    mat_tv_greige = _resolve_mat(mats, ["trivetra_greige_porcelain", "travertine_warm"], "Fallback_TV_Greige", (0.62, 0.56, 0.50, 1.0), roughness=0.46)
    mat_tv_gabion = _resolve_mat(mats, ["trivetra_gabion_stone", "breakwater_boulder"], "Fallback_TV_Gabion", (0.48, 0.44, 0.40, 1.0), roughness=0.82)
    mat_tk_drum = _resolve_mat(mats, ["tinkoff_drum_composite", "atlantic_podium_cream"], "Fallback_TK_Drum", (0.80, 0.79, 0.77, 1.0), roughness=0.34)
    mat_tk_visor = _resolve_mat(mats, ["tinkoff_visor_charcoal", "mullion"], "Fallback_TK_Visor", (0.14, 0.15, 0.17, 1.0), metallic=0.72, roughness=0.36)
    mat_tk_marquee = _resolve_mat(mats, ["tinkoff_marquee_glow", "atlantic_crown_glow"], "Fallback_TK_Marquee", (0.95, 0.96, 0.98, 1.0), roughness=0.20, emission_color=(0.98, 0.98, 1.0, 1.0), emission_strength=4.2)
    mat_terracotta = _resolve_mat(mats, ["primorsky_terracotta_paver", "yakhtenny_red_bikelane"], "Fallback_TV_Terracotta", (0.58, 0.28, 0.22, 1.0), roughness=0.78)
    mat_bollard_yellow = _resolve_mat(mats, ["spb_ped_sign_neonyellow", "hercules_crane_yellow"], "Fallback_TK_BollardYellow", (0.92, 0.78, 0.12, 1.0), roughness=0.42)

    bldg_by_id = {str(b.get("osm_id")): b for b in osm_data.get("buildings", []) if b.get("osm_id")}

    # --- 1. SPRINT 37 1-TO-1 PHOTO-GRADE МФК «ЛАХТА ПЛАЗА» (CRUISE-SHIP PILOTIS + 5 STEPPED BLOCKS + HOTEL + RIPRAP PROMENADE, ref_g_07..09!) ---
    bm_plaza = bmesh.new()
    # mats: [0=dark_glass, 1=travertine, 2=louver, 3=mullion, 4=warm_cove, 5=wood, 6=granite_pave, 7=grass,
    #        8=lamp, 9=lp_boulder, 10=granite_dark, 11=foliage, 12=hull, 13=pine, 14=bark, 15=car_silver,
    #        16=car_cobalt, 17=umbrella, 18=silver_roof, 19=cream, 20=lp_white, 21=lp_charcoal, 22=lp_grey,
    #        23=lp_birch_bark, 24=lp_smoke, 25=atlantic_blue, 26=lp_sign_glow, 27=asphalt, 28=ac_paint]

    def _add_french_balcony(bm_t, bx, by, bz, yaw_b, w_b=2.45, d_b=1.40, h_rail=1.10):
        """Staggered protruding rectangular glass-balustrade French balcony (ref_g_07!)."""
        cb, sb = math.cos(yaw_b), math.sin(yaw_b)
        nx_b, ny_b = sb, -cb
        # Thin cantilevered light-grey slab + smoked/clear glass balustrade + slim silver top handrail
        cx_s = bx + nx_b * (d_b * 0.5)
        cy_s = by + ny_b * (d_b * 0.5)
        _add_box_prim(bm_t, (cx_s, cy_s, bz), (w_b, d_b, 0.22), yaw=yaw_b, mat_index=22)
        # Front glass + left/right side glass panels
        _add_box_prim(bm_t, (bx + nx_b * (d_b - 0.05), by + ny_b * (d_b - 0.05), bz + 0.11 + h_rail * 0.5), (w_b - 0.06, 0.06, h_rail), yaw=yaw_b, mat_index=24)
        _add_box_prim(bm_t, (bx + nx_b * (d_b - 0.05), by + ny_b * (d_b - 0.05), bz + 0.11 + h_rail), (w_b, 0.11, 0.08), yaw=yaw_b, mat_index=18)
        for s_w in (-1.0, 1.0):
            sx_w = bx + s_w * (w_b * 0.5 - 0.04) * cb + nx_b * (d_b * 0.5)
            sy_w = by + s_w * (w_b * 0.5 - 0.04) * sb + ny_b * (d_b * 0.5)
            _add_box_prim(bm_t, (sx_w, sy_w, bz + 0.11 + h_rail * 0.5), (0.06, d_b, h_rail), yaw=yaw_b, mat_index=24)
            _add_box_prim(bm_t, (sx_w, sy_w, bz + 0.11 + h_rail), (0.10, d_b, 0.08), yaw=yaw_b, mat_index=18)

    # 1A-1. 5 Stepped 8-Story «Лахта Плаза» Dark-Charcoal & Light-Grey Porcelain Blocks (ref_g_09 right!) + Main Hotel Block (way/315611545, ref_g_07/08!)
    cube_ids = [
        ("way/440731200", 26.8, False),
        ("way/440731201", 26.8, False),
        ("way/440731202", 26.8, False),
        ("way/405978359", 27.2, False),
        ("way/405978360", 27.2, False),
        ("way/315611545", 27.6, True),   # Main «ОТЕЛЬ LAHTA PLAZA» mirror-glass cube w/ staggered French balconies & rooftop channel letters!
    ]
    for b_idx, (bid, h_cube, is_hotel_cube) in enumerate(cube_ids):
        b = bldg_by_id.get(bid)
        if not b:
            continue
        obb = _oriented_bbox(b.get("outer_xy") or [])
        if not obb:
            continue
        cx, cy, ux, uy, vx, vy, len_u, len_v = obb
        yaw = math.atan2(uy, ux)
        z0 = min(0.05, _ground_z_at(cx, cy, z_sampler) - 0.35)
        fl_step = (h_cube - 4.2) / 7.0

        # Recessed glazed ground-floor arcade plinth (Z=0..4.2m) w/ warm interior glow band
        _add_box_prim(bm_plaza, (cx, cy, z0 + 2.1), (len_u - 1.4, len_v - 1.4, 4.2), yaw=yaw, mat_index=0)
        _add_box_prim(bm_plaza, (cx, cy, z0 + 4.15), (len_u + 0.3, len_v + 0.3, 0.38), yaw=yaw, mat_index=21)
        _add_box_prim(bm_plaza, (cx, cy, z0 + 3.82), (len_u - 1.6, len_v - 1.6, 0.24), yaw=yaw, mat_index=4)

        if is_hotel_cube:
            # Iconic «ОТЕЛЬ LAHTA PLAZA» Hotel Cube (ref_g_07 & ref_g_08!):
            # Mirror-reflective silver-blue curtain glass + recessed dark-charcoal porcelain vertical stairwell spine + staggered French balconies!
            _add_box_prim(bm_plaza, (cx, cy, z0 + 4.2 + (h_cube - 4.2) * 0.5), (len_u, len_v, h_cube - 4.2), yaw=yaw, mat_index=25)
            # Signature dark-charcoal vertical porcelain core band cutting cleanly through the glass facade (ref_g_07 center-right!)
            for sv_c in (-1.0, 1.0):
                _add_box_prim(bm_plaza, (cx + 0.12 * len_u * ux + sv_c * (len_v * 0.5 - 0.25) * vx,
                                         cy + 0.12 * len_u * uy + sv_c * (len_v * 0.5 - 0.25) * vy,
                                         z0 + 4.2 + (h_cube - 4.2) * 0.5), (7.6, 0.85, h_cube - 4.0), yaw=yaw, mat_index=21)
            # Subtle silver curtain mullion grid + evening warm apartment glow strips
            for fl_i in range(1, 8):
                zf = z0 + 4.2 + fl_i * fl_step
                _add_box_prim(bm_plaza, (cx, cy, zf), (len_u + 0.22, len_v + 0.22, 0.22), yaw=yaw, mat_index=3)
            # Iconic checkerboard staggered protruding glass-balustrade French balconies across ALL 4 facades & 7 upper floors (ref_g_07!)
            for fl_i in range(7):
                zf = z0 + 4.35 + fl_i * fl_step
                for sv_f in (-1.0, 1.0):
                    f_yaw = yaw if sv_f < 0 else yaw + math.pi
                    n_col = max(4, int(len_u // 5.2))
                    for ci_b in range(n_col):
                        if (ci_b + fl_i) % 2 != 0:
                            continue
                        fu_b = (-0.42 + 0.84 * (ci_b / max(1, n_col - 1))) * len_u
                        if abs(fu_b - 0.12 * len_u) < 4.5:
                            continue  # Keep recessed charcoal stairwell band clear of balconies (ref_g_07!)
                        _add_french_balcony(bm_plaza, cx + fu_b * ux + sv_f * (len_v * 0.5) * vx, cy + fu_b * uy + sv_f * (len_v * 0.5) * vy, zf, f_yaw)
                for su_f in (-1.0, 1.0):
                    f_yaw = yaw + (0.5 * math.pi if su_f > 0 else -0.5 * math.pi)
                    n_col = max(4, int(len_v // 5.2))
                    for ci_b in range(n_col):
                        if (ci_b + fl_i) % 2 != 0:
                            continue
                        fv_b = (-0.42 + 0.84 * (ci_b / max(1, n_col - 1))) * len_v
                        _add_french_balcony(bm_plaza, cx + su_f * (len_u * 0.5) * ux + fv_b * vx, cy + su_f * (len_u * 0.5) * uy + fv_b * vy, zf, f_yaw)
            # Crisp Illuminated White Rooftop Channel Letters "ОТЕЛЬ LAHTA PLAZA" flush-aligned w/ rotated OBB parapet (ref_g_07 & ref_g_08!)
            _add_3d_sign_letters(
                bm_plaza,
                (cx - (len_v * 0.5 + 0.18) * vx, cy - (len_v * 0.5 + 0.18) * vy, z0 + h_cube + 2.05),
                "ОТЕЛЬ LAHTA PLAZA", yaw, char_h=1.65, char_w=1.02, depth=0.34, mat_back=3, mat_glow=26,
            )
            _add_3d_sign_letters(
                bm_plaza,
                (cx - (len_u * 0.5 + 0.18) * ux, cy - (len_u * 0.5 + 0.18) * uy, z0 + h_cube + 2.05),
                "ОТЕЛЬ LAHTA PLAZA", yaw - 0.5 * math.pi, char_h=1.65, char_w=1.02, depth=0.34, mat_back=3, mat_glow=26,
            )
        else:
            # 5 Stepped 8-Story Apartment Blocks (ref_g_09 right!):
            # Alternating deep matte charcoal-slate porcelain (`lakhta_plaza_charcoal_porcelain`) & cool light-grey porcelain stepped volumes!
            # Recessed dark-glass core + proud stepped charcoal & light-grey architectural cladding wings
            _add_box_prim(bm_plaza, (cx, cy, z0 + 4.2 + (h_cube - 4.2) * 0.5), (len_u - 0.5, len_v - 0.5, h_cube - 4.2), yaw=yaw, mat_index=25)
            # Left/North charcoal-porcelain stepped wing (proud +0.6m) + Right/South light-grey porcelain wing (proud +0.4m, ref_g_09!)
            _add_box_prim(bm_plaza, (cx - len_u * 0.26 * ux, cy - len_u * 0.26 * uy, z0 + 4.2 + (h_cube - 3.6) * 0.5), (len_u * 0.46, len_v + 0.5, h_cube - 3.6), yaw=yaw, mat_index=21)
            _add_box_prim(bm_plaza, (cx + len_u * 0.24 * ux, cy + len_u * 0.24 * uy, z0 + 4.2 + (h_cube - 4.2) * 0.5), (len_u * 0.48, len_v + 0.3, h_cube - 4.2), yaw=yaw, mat_index=22)
            # Deep vertical recessed glazed window slots cutting both wings + floor cornice reveals + warm evening glow accents
            for fl_i in range(1, 8):
                zf = z0 + 4.2 + fl_i * fl_step
                _add_box_prim(bm_plaza, (cx, cy, zf), (len_u + 0.65, len_v + 0.65, 0.26), yaw=yaw, mat_index=21 if fl_i % 2 == 0 else 22)
                for su_w in (-0.36, -0.14, 0.14, 0.36):
                    for sv_w in (-1.0, 1.0):
                        wx_b = cx + su_w * len_u * ux + sv_w * (len_v * 0.5 + 0.22) * vx
                        wy_b = cy + su_w * len_u * uy + sv_w * (len_v * 0.5 + 0.22) * vy
                        _add_box_prim(bm_plaza, (wx_b, wy_b, zf - fl_step * 0.48), (2.4, 0.35, fl_step * 0.68), yaw=yaw, mat_index=25 if (fl_i + b_idx) % 4 != 0 else 4)
            # Staggered protruding glass-balustrade French balconies on waterfront & courtyard faces (ref_g_07/09!)
            for fl_i in range(1, 7):
                zf = z0 + 4.35 + fl_i * fl_step
                for sv_f in (-1.0, 1.0):
                    f_yaw = yaw if sv_f < 0 else yaw + math.pi
                    for ci_b in range(3):
                        if (ci_b + fl_i + b_idx) % 2 != 0:
                            continue
                        fu_b = (-0.32 + 0.32 * ci_b) * len_u
                        _add_french_balcony(bm_plaza, cx + fu_b * ux + sv_f * (len_v * 0.5 + 0.25) * vx, cy + fu_b * uy + sv_f * (len_v * 0.5 + 0.25) * vy, zf, f_yaw, w_b=2.3, d_b=1.25)
                for su_f in (-1.0, 1.0):
                    f_yaw = yaw + (0.5 * math.pi if su_f > 0 else -0.5 * math.pi)
                    if (fl_i + b_idx) % 2 == 0:
                        _add_french_balcony(bm_plaza, cx + su_f * (len_u * 0.5 + 0.25) * ux, cy + su_f * (len_u * 0.5 + 0.25) * uy, zf, f_yaw, w_b=2.4, d_b=1.25)

        # Crisp dark-charcoal parapet, mechanical penthouse & HVAC chillers crowning every block (ref_g_09!)
        _add_box_prim(bm_plaza, (cx, cy, z0 + h_cube + 0.45), (len_u + 0.5, len_v + 0.5, 0.90), yaw=yaw, mat_index=21)
        _add_box_prim(bm_plaza, (cx, cy, z0 + h_cube + 0.50), (len_u - 1.2, len_v - 1.2, 0.25), yaw=yaw, mat_index=18)
        _add_box_prim(bm_plaza, (cx - len_u * 0.14 * ux, cy - len_u * 0.14 * uy, z0 + h_cube + 1.85), (len_u * 0.38, len_v * 0.36, 2.7), yaw=yaw, mat_index=21)
        _add_box_prim(bm_plaza, (cx + len_u * 0.24 * ux, cy + len_u * 0.24 * uy, z0 + h_cube + 1.35), (4.6, 3.4, 1.8), yaw=yaw, mat_index=2)
        _add_disc_prism(bm_plaza, cx + len_u * 0.24 * ux, cy + len_u * 0.24 * uy, 0.85, 0.85, z0 + h_cube + 2.25, z0 + h_cube + 2.60, segments=8, mat_side=18, mat_top=3)

    # 1A-2. Iconic Waterfront Curved Cruise-Ship Building on Flared White Mushroom Pilotis (way/1346751786 @ (454.0, 185.1), ref_g_09 left!)
    hotel_b = bldg_by_id.get("way/1346751786") or bldg_by_id.get("way/1216383906")
    if hotel_b:
        h_pts = _clean_ring(hotel_b.get("outer_xy") or [])
        if len(h_pts) >= 3:
            ring_h = _ensure_ccw(h_pts)
            h_cx = sum(p[0] for p in ring_h) / len(ring_h)
            h_cy = sum(p[1] for p in ring_h) / len(ring_h)
            # 1) Recessed continuous dark-glazed ground lobby under elevated cruise-ship belly (Z=-0.3..4.75m, inset 0.78x)
            h_lobby = [(h_cx + (px - h_cx) * 0.78, h_cy + (py - h_cy) * 0.78) for px, py in ring_h]
            _add_polygon_prism(bm_plaza, h_lobby, -0.35, 4.75, wall_mat_idx=25, top_mat_idx=20)
            _add_roof_parapet_ring(bm_plaza, h_lobby, 4.25, height=0.28, thickness=0.40, mat_index=4)  # warm lobby soffit glow!
            # 2) 14 Flared Sculptural White Mushroom Pilotis Columns elevating the cruise-ship overhang (Z=0.0..4.85m, ref_g_09!)
            h_piloti_ring = _resample_polyline(ring_h + [ring_h[0]], step=16.5)[:-1]
            for px_c, py_c in h_piloti_ring:
                # Inset 2.6m inside outer overhanging edge so sculptural flared white mushroom heads bloom cleanly into the soffit!
                dx_c, dy_c = h_cx - px_c, h_cy - py_c
                dl_c = max(1e-4, math.hypot(dx_c, dy_c))
                cx_p = px_c + (dx_c / dl_c) * 2.6
                cy_p = py_c + (dy_c / dl_c) * 2.6
                _add_disc_prism(bm_plaza, cx_p, cy_p, 0.72, 0.64, -0.20, 2.55, segments=16, mat_side=20, mat_top=20)
                _add_disc_prism(bm_plaza, cx_p, cy_p, 0.64, 1.05, 2.55, 3.65, segments=16, mat_side=20, mat_top=20)
                _add_disc_prism(bm_plaza, cx_p, cy_p, 1.05, 2.10, 3.65, 4.75, segments=16, mat_side=20, mat_top=20)
            # 3) Thick Rounded White Underside Soffit Slab (Z=4.65..5.70m, lakhta_plaza_ribbon_white!)
            _add_polygon_prism(bm_plaza, ring_h, 4.65, 5.70, wall_mat_idx=20, top_mat_idx=20)
            # 4) Recessed Continuous Reflective Dark Steel-Blue Ribbon Glazing Core (Z=5.65..29.60m, inset 0.45m behind proud white ribbons!)
            h_glass = [(h_cx + (px - h_cx) * 0.986, h_cy + (py - h_cy) * 0.986) for px, py in ring_h]
            _add_polygon_prism(bm_plaza, h_glass, 5.65, 29.60, wall_mat_idx=25, top_mat_idx=18)
            # 5) 8 Sweeping Rounded Horizontal White Spandrel Ribbons wrapping ALL 42 curved vertices (lakhta_plaza_ribbon_white, ref_g_09!)
            for fl_r in range(8):
                zr = 5.65 + fl_r * 3.12
                # Chamfered thick ribbon nose (stepped upper/mid/lower band for sleek rounded cruise-ship contour!)
                _add_roof_parapet_ring(bm_plaza, ring_h, zr, height=0.96, thickness=1.05, mat_index=20)
                _add_roof_parapet_ring(bm_plaza, ring_h, zr + 0.14, height=0.68, thickness=1.32, mat_index=20)
            # Top crowning white ribbon fascia + glass terrace balustrade (Z=29.55..30.65m) & 1st-floor terrace balustrade (Z=5.70..6.75m)
            _add_roof_parapet_ring(bm_plaza, ring_h, 29.55, height=0.95, thickness=1.18, mat_index=20)
            _add_roof_parapet_ring(bm_plaza, ring_h, 5.72, height=1.02, thickness=0.14, mat_index=24)
            _add_roof_parapet_ring(bm_plaza, ring_h, 30.52, height=0.92, thickness=0.12, mat_index=24)
            # Slim vertical dark curtain mullions around the 42-vertex ribbon glazing
            for p0h, p1h in zip(ring_h, ring_h[1:] + ring_h[:1]):
                sl_h = math.hypot(p1h[0] - p0h[0], p1h[1] - p0h[1])
                if sl_h >= 2.6:
                    nf = max(1, min(18, int(sl_h // 2.8)))
                    for fi in range(nf):
                        t_f = (fi + 0.5) / nf
                        mx_h = p0h[0] + (p1h[0] - p0h[0]) * t_f
                        my_h = p0h[1] + (p1h[1] - p0h[1]) * t_f
                        mx_in = h_cx + (mx_h - h_cx) * 0.99
                        my_in = h_cy + (my_h - h_cy) * 0.99
                        _add_strut(bm_plaza, (mx_in, my_in, 5.65), (mx_in, my_in, 29.60), radius=0.11, segments=4, mat_index=3)
            # Crisp Rooftop Mechanical Penthouses, Silver HVAC Chillers & Skylight Monitor on Cruise-Ship Roof (ref_g_09!)
            _add_box_prim(bm_plaza, (h_cx - 8.0, h_cy + 4.0, 31.0), (18.0, 8.5, 2.8), yaw=0.12, mat_index=20)
            _add_box_prim(bm_plaza, (h_cx - 8.0, h_cy + 4.0, 32.45), (18.4, 8.9, 0.24), yaw=0.12, mat_index=18)
            for hx_off, hy_off in ((-22.0, 14.0), (14.0, -8.0), (16.0, 12.0)):
                _add_box_prim(bm_plaza, (h_cx + hx_off, h_cy + hy_off, 30.8), (6.4, 4.6, 2.2), yaw=0.12, mat_index=2)
                _add_disc_prism(bm_plaza, h_cx + hx_off - 1.4, h_cy + hy_off, 0.95, 0.95, 31.9, 32.3, segments=8, mat_side=18, mat_top=3)
                _add_disc_prism(bm_plaza, h_cx + hx_off + 1.4, h_cy + hy_off, 0.95, 0.95, 31.9, 32.3, segments=8, mat_side=18, mat_top=3)

    # 1A-3. Landscaped Granite Waterfront Promenade, Craggy Baltic Granite Riprap Shore & Nordic Birch Courtyards (ref_g_09 foreground!)
    courtyard_pts = [
        (462.0, -10.0), (698.0, -8.0), (698.0, 152.0),
        (494.0, 222.0), (414.0, 220.0), (416.0, 176.0),
        (434.0, 148.0), (436.0, 108.0), (446.0, 52.0),
    ]
    _add_polygon_prism(bm_plaza, courtyard_pts, -1.2, 0.28, wall_mat_idx=10, top_mat_idx=6)
    quay_edge = [
        (414.0, 220.0), (416.0, 176.0), (434.0, 148.0),
        (436.0, 108.0), (446.0, 52.0), (462.0, -10.0), (585.0, -9.0),
    ]
    quay_res = _resample_polyline(quay_edge, step=4.8)
    # Granite waterfront retaining curb + continuous granite promenade terrace (replacing stark white flat slab!)
    _add_extruded_strip(bm_plaza, quay_edge, 4.8, z_top_fn=lambda x, y: 0.76, z_bot_fn=lambda x, y, zt: -0.60, mat_index=6)
    _add_extruded_strip(bm_plaza, quay_edge, 1.0, z_top_fn=lambda x, y: 0.96, z_bot_fn=lambda x, y, zt: -1.10, mat_index=10)
    # Dense Banked Craggy Angular Baltic Granite Riprap Armor Boulders sloping naturally into the Gulf water (ref_g_09 foreground!)
    for qi_r, (qx, qy) in enumerate(_resample_polyline(quay_edge, step=3.2)):
        q_next = _resample_polyline(quay_edge, step=3.2)[min(len(_resample_polyline(quay_edge, step=3.2)) - 1, qi_r + 1)]
        q_prev = _resample_polyline(quay_edge, step=3.2)[max(0, qi_r - 1)]
        tx_q, ty_q = q_next[0] - q_prev[0], q_next[1] - q_prev[1]
        tl_q = max(1e-4, math.hypot(tx_q, ty_q))
        # Outward water-facing normal (-X / -Y toward Bobylka & Gulf!)
        nx_q, ny_q = ty_q / tl_q, -tx_q / tl_q
        if (560.0 - qx) * nx_q + (90.0 - qy) * ny_q > 0.0:
            nx_q, ny_q = -nx_q, -ny_q
        for tier_r in range(3):
            sr_q = _det_hash(qx + tier_r * 3.1, qy + qi_r * 2.3, salt=221 + tier_r)
            off_out = 2.0 + tier_r * 2.1 + (sr_q - 0.5) * 1.1
            zz_q = 0.44 - tier_r * 0.28 + (sr_q - 0.5) * 0.16
            rr_q = 0.68 + 0.65 * sr_q
            _add_craggy_boulder(
                bm_plaza, qx + nx_q * off_out, qy + ny_q * off_out, zz_q,
                rr_q * 1.28, rr_q * 0.94, rr_q * 0.62, mat_index=9, seed=sr_q + qi_r * 0.17,
            )
    # Warm timber-slat waterfront benches & sleek modern dark light poles marching along the granite promenade (ref_g_09!)
    for qi in range(1, len(quay_res) - 1):
        q0, q1 = quay_res[qi], quay_res[qi + 1]
        tx_q, ty_q = q1[0] - q0[0], q1[1] - q0[1]
        tl_q = max(1e-4, math.hypot(tx_q, ty_q))
        yaw_q = math.atan2(ty_q, tx_q)
        nx_in, ny_in = -ty_q / tl_q, tx_q / tl_q
        if (560.0 - q0[0]) * nx_in + (90.0 - q0[1]) * ny_in < 0.0:
            nx_in, ny_in = -nx_in, -ny_in
        if qi % 3 == 0:
            # Concrete-base + warm timber-slat waterfront bench (ref_g_09!)
            bx_q, by_q = q0[0] + nx_in * 1.4, q0[1] + ny_in * 1.4
            _add_box_prim(bm_plaza, (bx_q, by_q, 0.96), (2.6, 0.72, 0.36), yaw=yaw_q, mat_index=10)
            _add_box_prim(bm_plaza, (bx_q, by_q, 1.18), (2.5, 0.68, 0.10), yaw=yaw_q, mat_index=5)
        if qi % 5 == 0:
            _add_lamp_unit(bm_plaza, q0[0] + nx_in * 0.85, q0[1] + ny_in * 0.85, 0.76, pole_h=4.6, bulb_r=0.22, mat_pole=3, mat_bulb=8)

    # Landscaped Green Courtyard Gardens, Multi-Stem Nordic Silver Birches (`nordic_birch_bark`!) & Shrubs
    for lx_p, ly_p, lw_p, ld_p in (
        (488.0, 146.0, 18.0, 12.0), (502.0, 86.0, 16.0, 14.0), (518.0, 34.0, 16.0, 12.0),
        (572.0, 118.0, 22.0, 16.0), (586.0, 62.0, 22.0, 16.0), (618.0, 18.0, 20.0, 14.0),
    ):
        _add_box_prim(bm_plaza, (lx_p, ly_p, 0.36), (lw_p + 0.6, ld_p + 0.6, 0.24), yaw=-0.12, mat_index=10)
        _add_box_prim(bm_plaza, (lx_p, ly_p, 0.44), (lw_p, ld_p, 0.16), yaw=-0.12, mat_index=7)
        for sh_dx, sh_dy in ((-4.2, 2.2), (4.4, -2.0), (0.0, 3.2)):
            _add_organic_foliage_cluster(bm_plaza, lx_p + sh_dx, ly_p + sh_dy, 0.52, _det_hash(lx_p + sh_dx, ly_p + sh_dy, salt=212), mode="shrub", mat_pine=13, mat_birch=11, mat_bark=14)
        _add_lamp_unit(bm_plaza, lx_p + lw_p * 0.45, ly_p - ld_p * 0.45, 0.30, pole_h=4.5, bulb_r=0.24, mat_pole=3, mat_bulb=8)

    # 24 Multi-Branch Nordic White-Barked Silver Birches (`nordic_birch_bark` slot 23!) & Baltic Scots Pines (ZERO clay spheres!)
    # Sprint 41 Cosmetic Fix (blockd1_02): shifted south-frontage birches laterally to flanks so "ЛАХТА ХОЛЛ" is 100% unobstructed!
    plaza_tree_pts = [
        (430.0, 136.0), (438.0, 84.0), (450.0, 28.0), (464.0, 142.0), (484.0, 152.0),
        (498.0, 92.0), (512.0, 38.0), (518.0, 134.0), (558.0, 138.0), (566.0, 18.0),
        (578.0, 114.0), (584.0, 68.0), (596.0, 56.0), (618.0, 24.0), (632.0, 96.0),
        (648.0, 138.0), (664.0, 124.0), (682.0, 114.0), (498.0, 174.0), (528.0, 178.0),
        (540.5, 170.0), (606.0, 160.0), (626.0, 154.0), (610.0, 14.0),
    ]
    for pti, (tx_p, ty_p) in enumerate(plaza_tree_pts):
        is_pine_lp = (pti % 3 == 0)
        _add_organic_foliage_cluster(
            bm_plaza, tx_p, ty_p, 0.48, _det_hash(tx_p, ty_p, salt=210 + pti),
            mode="pine" if is_pine_lp else "birch",
            mat_pine=13, mat_birch=11, mat_bark=14 if is_pine_lp else 23,  # Authentic white-barked Nordic Silver Birches!
        )

    # Off-lane Lined Asphalt Parking Bays w/ 24 Sculpted 3D Parked Sedans/Crossovers along South & East Lakhta Plaza Aprons
    _add_box_prim(bm_plaza, (578.0, -3.5, 0.30), (195.0, 8.2, 0.08), yaw=0.01, mat_index=27)
    _add_box_prim(bm_plaza, (615.0, 146.0, 0.30), (145.0, 8.2, 0.08), yaw=0.0, mat_index=27)
    for ci in range(24):
        if ci < 14:
            cx_v = 486.0 + ci * 13.5
            cy_v = -3.5
            yaw_v = math.pi * 0.5
        else:
            cx_v = 548.0 + (ci - 14) * 13.8
            cy_v = 146.0
            yaw_v = math.pi * 0.5
        _add_box_prim(bm_plaza, (cx_v + 1.5, cy_v, 0.35), (0.12, 4.8, 0.03), yaw=0.0, mat_index=28)
        _add_sculpted_parked_car(
            bm_plaza, cx_v, cy_v, 0.34, yaw_v,
            mat_body=(15, 16, 32, 33)[ci % 4], mat_glass=0, mat_wheel=29, mat_lamp=8,
            mat_alloy=30, mat_tail=31, mat_trim=3,
        )

    # Sculpted Low Waterfront Yacht-Club / Cape Pavilion (way/1133484837: X[378.4..516.0], Y[-172.5..-25.2])
    cape_b = bldg_by_id.get("way/1133484837")
    cape_pts = _clean_ring((cape_b or {}).get("outer_xy") or [])
    if len(cape_pts) < 3:
        cape_pts = [
            (378.4, -115.0), (465.5, -25.2), (516.0, -162.6),
            (448.3, -172.5), (408.0, -150.0),
        ]
    _add_polygon_prism(bm_plaza, cape_pts, -1.6, 1.45, wall_mat_idx=10, top_mat_idx=6)
    cape_ring_closed = list(_ensure_ccw(cape_pts))
    cape_ring_closed.append(cape_ring_closed[0])
    _add_extruded_strip(bm_plaza, cape_ring_closed, 0.95, z_top_fn=lambda x, y: 1.78, z_bot_fn=lambda x, y, zt: -1.40, mat_index=10)
    _add_extruded_strip(bm_plaza, cape_ring_closed, 5.8, z_top_fn=lambda x, y: 0.72, z_bot_fn=lambda x, y, zt: -1.65, mat_index=9)
    arc_pav = [
        (416.0, -124.0), (432.0, -92.0), (456.0, -76.0),
        (476.0, -96.0), (482.0, -132.0),
    ]
    _add_extruded_strip(bm_plaza, arc_pav, 7.5, z_top_fn=lambda x, y: 7.4, z_bot_fn=lambda x, y, zt: 1.40, mat_index=0)
    _add_extruded_strip(bm_plaza, arc_pav, 8.6, z_top_fn=lambda x, y: 8.0, z_bot_fn=lambda x, y, zt: 7.35, mat_index=5)
    _add_extruded_strip(bm_plaza, arc_pav, 8.1, z_top_fn=lambda x, y: 4.55, z_bot_fn=lambda x, y, zt: 4.25, mat_index=4)
    # 2nd-level projecting outdoor terrace balcony + stainless railings & waterfront cafe umbrellas/tables on Cape Yacht-Club
    _add_extruded_strip(bm_plaza, arc_pav, 9.6, z_top_fn=lambda x, y: 4.35, z_bot_fn=lambda x, y, zt: 4.10, mat_index=5)
    for api in range(len(arc_pav) - 1):
        ap0, ap1 = arc_pav[api], arc_pav[api + 1]
        _add_strut(bm_plaza, (ap0[0], ap0[1], 4.35), (ap0[0], ap0[1], 5.38), radius=0.06, segments=4, mat_index=3)
        _add_strut(bm_plaza, (ap0[0], ap0[1], 5.36), (ap1[0], ap1[1], 5.36), radius=0.05, segments=4, mat_index=3)
    for ux_c, uy_c in ((428.0, -76.0), (442.0, -68.0), (464.0, -64.0), (484.0, -88.0), (492.0, -118.0), (452.0, -124.0), (434.0, -142.0), (468.0, -148.0)):
        _add_cafe_umbrella_and_table(bm_plaza, ux_c, uy_c, 1.48, mat_pole=3, mat_canopy=17, mat_table=5)
    _add_extruded_strip(bm_plaza, [(402.0, -116.0), (334.0, -124.0)], 2.2, z_top_fn=lambda x, y: 0.75, z_bot_fn=lambda x, y, zt: 0.35, mat_index=5)
    for px_m in (382.0, 362.0, 342.0):
        _add_strut(bm_plaza, (px_m, -119.5, -2.0), (px_m, -120.5, 0.7), radius=0.22, segments=6, mat_index=3)

    # --- 1B. CAPE YACHT-CLUB RAILINGS, GREENERY PLANTERS & MOORED SAILBOATS ---
    n_cape_r = len(cape_ring_closed) - 1
    for ci in range(n_cape_r):
        p0c = cape_ring_closed[ci]
        p1c = cape_ring_closed[ci + 1]
        seg_lc = math.hypot(p1c[0] - p0c[0], p1c[1] - p0c[1])
        n_sp = max(2, int(math.ceil(seg_lc / 4.0)))
        for si in range(n_sp):
            t0 = si / n_sp
            t1 = (si + 1) / n_sp
            ax0, ay0 = p0c[0] + (p1c[0] - p0c[0]) * t0, p0c[1] + (p1c[1] - p0c[1]) * t0
            ax1, ay1 = p0c[0] + (p1c[0] - p0c[0]) * t1, p0c[1] + (p1c[1] - p0c[1]) * t1
            _add_strut(bm_plaza, (ax0, ay0, 1.75), (ax0, ay0, 2.82), radius=0.055, segments=5, mat_index=3)
            _add_strut(bm_plaza, (ax0, ay0, 2.80), (ax1, ay1, 2.80), radius=0.045, segments=5, mat_index=3)
            _add_strut(bm_plaza, (ax0, ay0, 2.30), (ax1, ay1, 2.30), radius=0.03, segments=4, mat_index=3)

    mat_hull = _resolve_mat(None, [], "Mat_YachtClub_Sailboat_Hull", (0.90, 0.91, 0.93, 1.0), metallic=0.10, roughness=0.22)
    for px_g, py_g, yaw_g in ((442.0, -56.0, 0.4), (476.0, -76.0, -0.3), (452.0, -148.0, 0.1), (414.0, -142.0, -0.5)):
        _add_box_prim(bm_plaza, (px_g, py_g, 1.65), (9.5, 4.2, 0.55), yaw=yaw_g, mat_index=10)
        _add_box_prim(bm_plaza, (px_g, py_g, 1.94), (8.7, 3.4, 0.14), yaw=yaw_g, mat_index=7)
        for sd_x in (-2.4, 0.0, 2.4):
            _add_organic_foliage_cluster(bm_plaza, px_g + sd_x, py_g, 2.05, _det_hash(px_g + sd_x, py_g, salt=215), mode="shrub", mat_pine=13, mat_birch=11, mat_bark=14)

    _add_extruded_strip(bm_plaza, [(362.0, -120.8), (358.0, -88.0)], 1.15, z_top_fn=lambda x, y: 0.55, z_bot_fn=lambda x, y, zt: 0.15, mat_index=5)
    _add_extruded_strip(bm_plaza, [(342.0, -123.2), (338.0, -155.0)], 1.15, z_top_fn=lambda x, y: 0.55, z_bot_fn=lambda x, y, zt: 0.15, mat_index=5)
    sailboat_berths = [
        (351.0, -102.0, 1.48, 12.2),
        (366.0, -101.0, 1.48, 13.0),
        (331.0, -138.0, -1.62, 12.4),
        (346.0, -140.0, -1.62, 13.6),
        (344.0, -106.0, 1.48, 11.8),
    ]
    for bx, by, byaw, blen in sailboat_berths:
        ca_b, sa_b = math.cos(byaw), math.sin(byaw)
        _add_box_prim(bm_plaza, (bx, by, -0.05), (blen * 0.68, 2.8, 1.25), yaw=byaw, mat_index=12)
        _add_strut(bm_plaza, (bx + blen * 0.32 * ca_b, by + blen * 0.32 * sa_b, -0.05), (bx + blen * 0.54 * ca_b, by + blen * 0.54 * sa_b, 0.18), radius=1.35, segments=6, mat_index=12, r_top=0.18)
        _add_box_prim(bm_plaza, (bx, by, 0.62), (blen * 0.64, 2.5, 0.12), yaw=byaw, mat_index=5)
        _add_box_prim(bm_plaza, (bx - 0.8 * ca_b, by - 0.8 * sa_b, 1.05), (4.0, 1.7, 0.82), yaw=byaw, mat_index=0)
        mast_h_b = blen * 1.15
        _add_strut(bm_plaza, (bx + 0.5 * ca_b, by + 0.5 * sa_b, 0.7), (bx + 0.5 * ca_b, by + 0.5 * sa_b, 0.7 + mast_h_b), radius=0.09, segments=6, mat_index=3, r_top=0.05)
        _add_strut(bm_plaza, (bx + 0.5 * ca_b, by + 0.5 * sa_b, 0.7 + mast_h_b), (bx + blen * 0.50 * ca_b, by + blen * 0.50 * sa_b, 0.65), radius=0.03, segments=4, mat_index=3)
        _add_strut(bm_plaza, (bx + 0.5 * ca_b, by + 0.5 * sa_b, 0.7 + mast_h_b * 0.92), (bx - blen * 0.35 * ca_b, by - blen * 0.35 * sa_b, 0.75), radius=0.03, segments=4, mat_index=3)

    obj_plaza = _finalize_bmesh_obj(
        bm_plaza,
        "Mesh_SPB_Waterfront_Lakhta_Plaza",
        "SPB_Waterfront_Lakhta_Plaza",
        parent_col,
        [mat_dark_glass, mat_travertine, mat_louver, mat_mullion, mat_warm_cove, mat_wood, mat_granite_pave, mat_grass,
         mat_lamp, mat_lp_boulder, mat_granite_dark, mat_foliage, mat_hull, mat_pine, mat_bark, mat_car_silver,
         mat_car_cobalt, mat_umbrella, mat_silver_roof, mat_cream, mat_lp_white, mat_lp_charcoal, mat_lp_grey,
         mat_lp_birch_bark, mat_lp_smoke, mat_atlantic_blue, mat_lp_sign_glow, mat_asphalt, mat_ac_paint,
         mat_car_tire, mat_car_alloy, mat_car_tail, mat_car_pearl, mat_car_graphite],
        stage=1,
    )

    # --- 2. SPRINT 38 1-TO-1 PHOTO-GRADE «ТИНЬКОФФ АРЕНА / ЛАХТА ХОЛЛ» (way/367532612 @ (577.6, 221.7), ref_d1_04/05/06!) ---
    bm_arena = bmesh.new()
    # mats: [0=tk_drum, 1=atlantic_blue, 2=tk_visor, 3=mullion, 4=warm_cove, 5=louver, 6=granite_pave, 7=asphalt,
    #        8=lamp, 9=pine, 10=foliage, 11=lp_birch_bark, 12=wood, 13=car_silver, 14=car_cobalt, 15=tk_marquee,
    #        16=ac_red, 17=bollard_yellow, 18=silver_roof, 19=ac_paint, 20=bark]
    ax, ay = TINKOFF_ARENA_CENTER
    rx_a, ry_a = 45.8, 33.8
    yaw_t = math.radians(-16.0)
    ct, st = math.cos(yaw_t), math.sin(yaw_t)
    n_az = 72  # 72 segments -> 72 crisp radial under-ribs on cantilevered perimeter visor (ref_d1_04!)

    def t_pt(sc_x, sc_y, ang, z):
        lx = rx_a * sc_x * math.cos(ang)
        ly = ry_a * sc_y * math.sin(ang)
        return (ax + lx * ct - ly * st, ay + lx * st + ly * ct, z)

    # 1) Concrete Block-Paved Forecourt Plaza, Asphalt Perimeter Parking & 20 Yellow Cylindrical Safety Bollards (ref_d1_04/06!)
    _add_box_prim(bm_arena, (ax - 4.0, ay - 8.0, 0.05), (156.0, 106.0, 0.56), yaw=yaw_t, mat_index=6)
    _add_box_prim(bm_arena, (ax + 12.0, ay - 46.0, 0.34), (104.0, 24.0, 0.08), yaw=yaw_t, mat_index=7)
    # 20 Iconic Yellow Cylindrical Concrete Safety Bollards lining the forecourt edge (ref_d1_06!)
    for bi in range(-10, 10):
        bl_x = ax + (bi * 4.6) * ct - (-43.0) * st
        bl_y = ay + (bi * 4.6) * st + (-43.0) * ct
        _add_disc_prism(bm_arena, bl_x, bl_y, 0.22, 0.20, 0.32, 1.05, segments=10, mat_side=17, mat_top=17)
    for lk in range(-4, 5):
        _add_lamp_unit(bm_arena, ax + lk * 16.0 * ct - (-44.5) * st, ay + lk * 16.0 * st + (-44.5) * ct, 0.32, pole_h=5.4, bulb_r=0.26, mat_pole=2, mat_bulb=8)

    # 2) Satin Ivory Alucobond Cylindrical Drum (Z=0.25..21.6m, tinkoff_drum_composite) w/ 3-Tier Curved Deep-Blue Entrance Portal & Upper Ribbon Windows (ref_d1_04/05/06!)
    # Main entrance portal faces South/SW: local angle ang_mid = -pi/2 (-90 deg -> facing straight toward Primorsky Prospekt!)
    portal_ang = -0.5 * math.pi
    drum_z_bands = [
        (0.25, 4.60, "ground"),    # Ground lobby doors (portal) vs ivory Alucobond w/ side punch windows
        (4.60, 5.45, "spandrel"),  # Crisp Alucobond horizontal fascia band
        (5.45, 10.55, "mezz"),     # 2nd floor curved blue glass bay + narrow flanking vertical slot windows (ref_d1_04!)
        (10.55, 11.45, "visor"),   # Visor collar band
        (11.45, 20.40, "upper"),   # Sweeping tall curved blue-glass portal crown + flanking side ribbon windows (ref_d1_04/05!)
        (20.40, 21.65, "parapet"), # Top Alucobond parapet coping ring
    ]
    for zb, zt, b_kind in drum_z_bands:
        vb = [bm_arena.verts.new(t_pt(1.0, 1.0, 2.0 * math.pi * i / n_az, zb)) for i in range(n_az)]
        vt = [bm_arena.verts.new(t_pt(1.0, 1.0, 2.0 * math.pi * i / n_az, zt)) for i in range(n_az)]
        for i in range(n_az):
            inext = (i + 1) % n_az
            ang_c = 2.0 * math.pi * (i + 0.5) / n_az
            # Signed angular distance from main South/SW entrance portal (-pi/2)
            da = math.atan2(math.sin(ang_c - portal_ang), math.cos(ang_c - portal_ang))
            abs_da = abs(da)
            m_idx = 0  # Default warm satin ivory Alucobond drum (tinkoff_drum_composite)
            if b_kind == "ground":
                if abs_da < 0.42:
                    m_idx = 1  # Continuous dark-framed glass lobby doors!
                elif 0.50 < abs_da < 0.58:
                    m_idx = 1  # Flanking vertical side entry doors (ref_d1_04!)
            elif b_kind == "mezz":
                if abs_da < 0.42:
                    m_idx = 1  # Wide curved 2nd-floor blue curtain-glass bay!
                elif 0.50 < abs_da < 0.58:
                    m_idx = 1  # Signature twin narrow vertical tall slot windows flanking main bay (ref_d1_04!)
                elif 0.85 < abs_da < 1.15:
                    m_idx = 1  # Side punch windows
            elif b_kind == "upper":
                if abs_da < 0.62:
                    m_idx = 1  # Sweeping 3rd/4th-floor tall curved deep-blue curtain-glass portal crown (ref_d1_04!)
                elif 0.82 < abs_da < 1.95:
                    m_idx = 1  # Upper curved perimeter ribbon windows along both flanks (ref_d1_05/06!)
            elif b_kind == "visor":
                m_idx = 2
            try:
                f = bm_arena.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
                f.material_index = m_idx
                f.smooth = True
            except ValueError:
                pass

    # Warm 3000K recessed interior lobby glow core visible through ground & mezzanine entrance doors (ref_d1_06!)
    vb_l = [bm_arena.verts.new(t_pt(0.955, 0.955, portal_ang + (-0.44 + 0.88 * k / 12.0), 0.35)) for k in range(13)]
    vt_l = [bm_arena.verts.new(t_pt(0.955, 0.955, portal_ang + (-0.44 + 0.88 * k / 12.0), 9.90)) for k in range(13)]
    for k in range(12):
        try:
            fl = bm_arena.faces.new((vb_l[k], vb_l[k + 1], vt_l[k + 1], vt_l[k]))
            fl.material_index = 4  # Warm interior lobby glow at twilight/night!
        except ValueError:
            pass

    # Crisp Vertical & Horizontal Dark Charcoal Curtain Mullions across the 3-tier entrance glass & upper ribbon windows (ref_d1_04!)
    for i in range(n_az):
        ang = 2.0 * math.pi * i / n_az
        da = abs(math.atan2(math.sin(ang - portal_ang), math.cos(ang - portal_ang)))
        if da <= 0.64:
            _add_strut(bm_arena, t_pt(1.005, 1.005, ang, 0.30), t_pt(1.005, 1.005, ang, 20.45), radius=0.095, segments=4, mat_index=2)
        elif 0.80 <= da <= 1.96:
            _add_strut(bm_arena, t_pt(1.005, 1.005, ang, 11.45), t_pt(1.005, 1.005, ang, 20.40), radius=0.085, segments=4, mat_index=2)
    for z_m_h in (3.20, 4.62, 5.45, 7.95, 10.55, 13.60, 15.80, 18.00, 20.40):
        for i in range(n_az):
            a0, a1 = 2.0 * math.pi * i / n_az, 2.0 * math.pi * ((i + 1) % n_az) / n_az
            da = abs(math.atan2(math.sin(0.5 * (a0 + a1) - portal_ang), math.cos(0.5 * (a0 + a1) - portal_ang)))
            if da < 0.64 or (z_m_h >= 11.4 and da < 1.96):
                _add_strut(bm_arena, t_pt(1.006, 1.006, a0, z_m_h), t_pt(1.006, 1.006, a1, z_m_h), radius=0.085, segments=4, mat_index=2)

    # 3) Bold Cantilevered Dark-Charcoal Structural Perimeter Visor (tinkoff_visor_charcoal) w/ 72 CRISP RADIAL UNDER-RIBS (ref_d1_04!)
    vis_in_b = [bm_arena.verts.new(t_pt(1.00, 1.00, 2.0 * math.pi * i / n_az, 10.75)) for i in range(n_az)]
    vis_in_t = [bm_arena.verts.new(t_pt(1.00, 1.00, 2.0 * math.pi * i / n_az, 11.22)) for i in range(n_az)]
    vis_out_b = [bm_arena.verts.new(t_pt(1.085, 1.095, 2.0 * math.pi * i / n_az, 10.88)) for i in range(n_az)]
    vis_out_t = [bm_arena.verts.new(t_pt(1.085, 1.095, 2.0 * math.pi * i / n_az, 11.24)) for i in range(n_az)]
    for i in range(n_az):
        inext = (i + 1) % n_az
        for qv in (
            (vis_in_t[i], vis_in_t[inext], vis_out_t[inext], vis_out_t[i]),
            (vis_out_b[i], vis_out_b[inext], vis_out_t[inext], vis_out_t[i]),
            (vis_in_b[inext], vis_in_b[i], vis_out_b[i], vis_out_b[inext]),
        ):
            try:
                fv = bm_arena.faces.new(qv)
                fv.material_index = 2  # tinkoff_visor_charcoal!
            except ValueError:
                pass
        # 72 Crisp Radial Structural Under-Rib Brackets + secondary diagonal web struts & outer fascia rim (ref_d1_04!)
        ang_r = 2.0 * math.pi * i / n_az
        ang_r_next = 2.0 * math.pi * ((i + 1) % n_az) / n_az
        ang_r2 = 2.0 * math.pi * (i + 0.5) / n_az
        _add_strut(bm_arena, t_pt(0.998, 0.998, ang_r, 10.18), t_pt(1.084, 1.094, ang_r, 10.90), radius=0.095, r_top=0.065, segments=6, mat_index=2)
        _add_strut(bm_arena, t_pt(1.002, 1.002, ang_r, 10.84), t_pt(1.084, 1.094, ang_r, 10.90), radius=0.080, segments=5, mat_index=2)
        _add_strut(bm_arena, t_pt(1.000, 1.000, ang_r2, 10.32), t_pt(1.082, 1.092, ang_r2, 10.92), radius=0.065, r_top=0.048, segments=5, mat_index=2)
        # Continuous cantilevered visor outer fascia rim & mid-span coffer purlin ring
        _add_strut(bm_arena, t_pt(1.086, 1.096, ang_r, 11.06), t_pt(1.086, 1.096, ang_r_next, 11.06), radius=0.085, segments=5, mat_index=3)
        _add_strut(bm_arena, t_pt(1.044, 1.050, ang_r, 10.86), t_pt(1.044, 1.050, ang_r_next, 10.86), radius=0.055, segments=4, mat_index=2)
        # Vertical & Horizontal Alucobond composite cladding cassette reveal seams around the full curved drum (ref_d1_04/05!)
        _add_strut(bm_arena, t_pt(1.002, 1.002, ang_r, 0.30), t_pt(1.002, 1.002, ang_r, 21.55), radius=0.048, segments=4, mat_index=3)
        for z_cass in (2.30, 4.62, 5.45, 7.95, 13.60, 15.80, 18.00, 20.40, 21.62):
            _add_strut(bm_arena, t_pt(1.003, 1.003, ang_r, z_cass), t_pt(1.003, 1.003, ang_r_next, z_cass), radius=0.042, segments=4, mat_index=3)
        # Rooftop perimeter maintenance parapet handrail & standing-seam acoustic dome ribs + concentric dome purlin rings
        _add_strut(bm_arena, t_pt(0.992, 0.992, ang_r, 21.60), t_pt(0.992, 0.992, ang_r, 22.65), radius=0.045, segments=4, mat_index=3)
        _add_strut(bm_arena, t_pt(0.992, 0.992, ang_r, 22.62), t_pt(0.992, 0.992, ang_r_next, 22.62), radius=0.040, segments=4, mat_index=3)
        for r_rib in range(6):
            u0_r, u1_r = r_rib / 7.0, (r_rib + 1) / 7.0
            sc0_r, sc1_r = math.cos(u0_r * math.pi * 0.5) * 1.00, math.cos(u1_r * math.pi * 0.5) * 1.00
            z0_r, z1_r = 21.58 + 4.82 * math.sin(u0_r * math.pi * 0.5), 21.58 + 4.82 * math.sin(u1_r * math.pi * 0.5)
            _add_strut(bm_arena, t_pt(sc0_r, sc0_r, ang_r, z0_r), t_pt(sc1_r, sc1_r, ang_r, z1_r), radius=0.085, segments=4, mat_index=5)
            if r_rib in (1, 3, 5):
                _add_strut(bm_arena, t_pt(sc1_r, sc1_r, ang_r, z1_r), t_pt(sc1_r, sc1_r, ang_r_next, z1_r), radius=0.055, segments=4, mat_index=5)

    # Entrance vestibule stainless double-door frames, door headers & warm canopy soffit downlights (ref_d1_04/06!)
    for d_i in range(-6, 7):
        ang_d0 = portal_ang + d_i * 0.062
        ang_d1 = portal_ang + (d_i + 0.86) * 0.062
        _add_strut(bm_arena, t_pt(1.008, 1.008, ang_d0, 0.30), t_pt(1.008, 1.008, ang_d0, 3.15), radius=0.055, segments=4, mat_index=18)
        _add_strut(bm_arena, t_pt(1.008, 1.008, ang_d0, 3.15), t_pt(1.008, 1.008, ang_d1, 3.15), radius=0.055, segments=4, mat_index=18)
        _add_strut(bm_arena, t_pt(1.009, 1.009, ang_d0, 1.15), t_pt(1.009, 1.009, ang_d1, 1.15), radius=0.032, segments=4, mat_index=18)
        _add_box_prim(bm_arena, t_pt(1.045, 1.052, 0.5 * (ang_d0 + ang_d1), 10.80), (0.38, 0.38, 0.06), yaw=yaw_t, mat_index=8)

    # 4) Crisp Illuminated Curved Channel-Letter Marquee "ЛАХТА ХОЛЛ" + Red Accent Badge perched right above the ribbed visor (ref_d1_04/06!)
    sign_p = t_pt(1.055, 1.065, portal_ang, 13.05)
    _add_3d_sign_letters(bm_arena, sign_p, "ЛАХТА ХОЛЛ", yaw_t, char_h=2.15, char_w=1.42, depth=0.38, mat_back=2, mat_glow=15)
    # Iconic bright red architectural emblem badge w/ dark bezel & white luminous bars flanking the left of "ЛАХТА ХОЛЛ" (ref_d1_04/06!)
    badge_yaw = yaw_t - 0.24
    badge_p = t_pt(1.060, 1.070, portal_ang - 0.31, 13.05)
    bnx, bny = math.sin(badge_yaw), -math.cos(badge_yaw)
    _add_box_prim(bm_arena, (badge_p[0] - bnx * 0.10, badge_p[1] - bny * 0.10, badge_p[2]), (4.5, 0.36, 2.55), yaw=badge_yaw, mat_index=2)
    _add_box_prim(bm_arena, badge_p, (4.1, 0.38, 2.15), yaw=badge_yaw, mat_index=16)
    for b_off, b_h in ((-1.0, 1.35), (0.0, 1.65), (1.0, 1.15)):
        bx_c = badge_p[0] + math.cos(badge_yaw) * b_off + bnx * 0.22
        by_c = badge_p[1] + math.sin(badge_yaw) * b_off + bny * 0.22
        _add_box_prim(bm_arena, (bx_c, by_c, badge_p[2]), (0.42, 0.12, b_h), yaw=badge_yaw, mat_index=15)

    # 5) Sculpted Low-Profile Rooftop Acoustic Saucer Crown & Brushed-Silver HVAC Mechanical Yard (ref_d1_05/06!)
    n_rings = 7
    ring_verts = []
    for ri in range(n_rings):
        u = ri / n_rings
        ang_el = u * (math.pi * 0.5)
        sc = math.cos(ang_el) * 0.995
        zd = 21.55 + 4.8 * math.sin(ang_el)
        ring_verts.append([bm_arena.verts.new(t_pt(sc, sc, 2.0 * math.pi * i / n_az, zd)) for i in range(n_az)])
    for ri in range(n_rings - 1):
        r0_v, r1_v = ring_verts[ri], ring_verts[ri + 1]
        m_dome = 1 if ri >= n_rings - 2 else 18
        for i in range(n_az):
            inext = (i + 1) % n_az
            try:
                f = bm_arena.faces.new((r0_v[i], r0_v[inext], r1_v[inext], r1_v[i]))
                f.material_index = m_dome
                f.smooth = True
            except ValueError:
                pass
    apex_v = bm_arena.verts.new((ax, ay, 26.45))
    last_r = ring_verts[-1]
    for i in range(n_az):
        inext = (i + 1) % n_az
        try:
            f = bm_arena.faces.new((last_r[i], last_r[inext], apex_v))
            f.material_index = 18
        except ValueError:
            pass
    # Raised skylight lantern spine + 4 rooftop HVAC chillers & acoustic screen
    _add_box_prim(bm_arena, (ax, ay, 26.6), (24.0, 7.2, 1.5), yaw=yaw_t, mat_index=1)
    for hx_o, hy_o in ((-18.0, 12.0), (18.0, 12.0), (-18.0, -12.0), (18.0, -12.0)):
        hx, hy = ax + hx_o * ct - hy_o * st, ay + hx_o * st + hy_o * ct
        _add_box_prim(bm_arena, (hx, hy, 23.8), (5.2, 3.6, 2.4), yaw=yaw_t, mat_index=5)
        _add_disc_prism(bm_arena, hx, hy, 1.0, 1.0, 25.0, 25.4, segments=8, mat_side=18, mat_top=2)

    # 6) Perimeter Concrete Planters, Timber Benches, Multi-Branch Nordic Silver Birches (strictly flanking West/East/North — NEVER inside South forecourt/parking!) & 24 Lined Parked Cars (ref_d1_04/06!)
    for pi in range(18):
        ang_loc = 2.0 * math.pi * pi / 18.0
        da_pl = abs(math.atan2(math.sin(ang_loc - portal_ang), math.cos(ang_loc - portal_ang)))
        if da_pl < 0.85:
            continue  # Keep entire South/SW entrance plaza & asphalt parking apron 100% clear!
        px_pl, py_pl, _ = t_pt(1.24, 1.28, ang_loc, 0.56)
        px_out, py_out, _ = t_pt(1.42, 1.46, ang_loc, 0.34)
        ang_w = ang_loc + yaw_t
        _add_box_prim(bm_arena, (px_pl, py_pl, 0.56), (5.4, 2.6, 0.52), yaw=ang_w, mat_index=6)
        _add_box_prim(bm_arena, (px_pl + 2.4 * math.cos(ang_w), py_pl + 2.4 * math.sin(ang_w), 0.72), (0.75, 2.4, 0.44), yaw=ang_w, mat_index=12)
        _add_organic_foliage_cluster(bm_arena, px_pl, py_pl, 0.80, _det_hash(px_pl, py_pl, salt=220 + pi), mode="birch", mat_pine=9, mat_birch=10, mat_bark=11)
        _add_organic_foliage_cluster(bm_arena, px_out, py_out, 0.34, _det_hash(px_out, py_out, salt=230 + pi), mode="pine" if pi % 3 == 0 else "birch", mat_pine=9, mat_birch=10, mat_bark=20 if pi % 3 == 0 else 11)
        if pi % 2 == 0:
            _add_organic_foliage_cluster(bm_arena, px_pl - 2.1 * math.sin(ang_w), py_pl + 2.1 * math.cos(ang_w), 0.80, _det_hash(px_pl, py_pl, salt=235 + pi), mode="shrub", mat_pine=9, mat_birch=10, mat_bark=20)
    for ci in range(24):
        cx_v = ax + (-52.0 + ci * 4.6) * ct - (-47.0) * st
        cy_v = ay + (-52.0 + ci * 4.6) * st + (-47.0) * ct
        _add_box_prim(bm_arena, (cx_v + 1.5 * ct, cy_v + 1.5 * st, 0.39), (0.12, 4.8, 0.03), yaw=yaw_t, mat_index=19)
        _add_sculpted_parked_car(
            bm_arena, cx_v, cy_v, 0.38, yaw_t + math.pi * 0.5 + (math.pi if ci % 5 == 0 else 0.0),
            mat_body=(13, 14, 24, 25)[ci % 4], mat_glass=1, mat_wheel=21, mat_lamp=8,
            mat_alloy=22, mat_tail=23, mat_trim=3,
        )

    obj_arena = _finalize_bmesh_obj(
        bm_arena,
        "Mesh_SPB_Waterfront_Tinkoff_Arena",
        "SPB_Waterfront_Tinkoff_Arena",
        parent_col,
        [mat_tk_drum, mat_atlantic_blue, mat_tk_visor, mat_mullion, mat_warm_cove, mat_louver, mat_granite_pave, mat_asphalt,
         mat_lamp, mat_pine, mat_foliage, mat_lp_birch_bark, mat_wood, mat_car_silver, mat_car_cobalt, mat_tk_marquee,
         mat_ac_red, mat_bollard_yellow, mat_silver_roof, mat_ac_paint, mat_bark,
         mat_car_tire, mat_car_alloy, mat_car_tail, mat_car_pearl, mat_car_graphite],
        stage=1,
    )

    # --- 3. SPRINT 32 1-TO-1 PITERLAND MALL & 48-GORE INFLATED PILLOWED TRANSLUCENT ETFE DOME (ref_cor_01/02) ---
    # Strictly HOLLOW inside R <= 45.2m, Z = 1.2..45.5m so Aquapark interior glulam arches, Pirate Frigate & slides shine cleanly!
    bm_pit = bmesh.new()
    # mats: [0=piterland_dome, 1=dark_glass, 2=stone, 3=silver_dome, 4=mullion, 5=wood, 6=granite_pave, 7=lamp,
    #        8=piterland_sky, 9=pine, 10=birch, 11=bark, 12=car_silver, 13=car_cobalt, 14=pit_ribbed, 15=warm_cove,
    #        16=grass, 17=umbrella, 18=piterland_pillow, 19=atlantic_blue]
    dx_p, dy_p = PITERLAND_DOME_CENTER
    r_dome = 45.5
    z_drum_base = -0.6
    z_dome_spring = 11.5
    dome_rise = 35.3

    def _push_outside_dome(pts_in, r_clear=46.6):
        out = []
        for px_o, py_o in pts_in:
            vx_o, vy_o = px_o - dx_p, py_o - dy_p
            rr_o = math.hypot(vx_o, vy_o)
            if rr_o < r_clear:
                sc_o = r_clear / max(rr_o, 1e-4)
                px_o, py_o = dx_p + vx_o * sc_o, dy_p + vy_o * sc_o
            out.append((px_o, py_o))
        return out

    # Flanking & North Mall Wings (way/1041714586 strictly pushed R >= 46.6m outside dome -> ZERO slab cutting through Aquapark!)
    pit_upper = bldg_by_id.get("way/1041714586")
    if pit_upper:
        pu_raw = _clean_ring(pit_upper.get("outer_xy") or [])
        if len(pu_raw) >= 3:
            pu_pts = _push_outside_dome(pu_raw, r_clear=46.6)
            # Lower 4-story glazed steel-blue & composite retail wing (Z=-0.6..17.2m, ref_cor_02)
            _add_polygon_prism(bm_pit, pu_pts, -0.6, 17.2, wall_mat_idx=19, top_mat_idx=3)
            for z_fl_p in (4.2, 8.4, 12.6, 17.0):
                _add_roof_parapet_ring(bm_pit, pu_pts, z_fl_p, height=0.38, thickness=0.56, mat_index=3)
            # Upper composite-clad mall wing (Z=17.1..24.5m, Sprint 50: realistic architectural ribbed slate roof matching satellite photo!)
            _add_polygon_prism(bm_pit, pu_pts, 17.1, 24.5, wall_mat_idx=14, top_mat_idx=14)
            _add_roof_parapet_ring(bm_pit, pu_pts, 24.5, height=1.15, thickness=0.72, mat_index=4)
            _add_roof_parapet_ring(bm_pit, pu_pts, 23.6, height=0.45, thickness=0.84, mat_index=15)
            # Rooftop translucent skylight ridge strips on main mall roof (matches satellite photo!)
            _add_box_prim(bm_pit, (1765.0, -585.0, 25.0), (14.0, 72.0, 1.1), yaw=math.radians(-16.0), mat_index=18)
            _add_box_prim(bm_pit, (1825.0, -565.0, 25.0), (14.0, 58.0, 1.1), yaw=math.radians(-16.0), mat_index=18)
            ring_pu = _ensure_ccw(pu_pts)
            south_edge = None
            best_south_score = 1e9
            for p0u, p1u in zip(ring_pu, ring_pu[1:] + ring_pu[:1]):
                slu = math.hypot(p1u[0] - p0u[0], p1u[1] - p0u[1])
                if slu < 4.0:
                    continue
                du_x, du_y = (p1u[0] - p0u[0]) / slu, (p1u[1] - p0u[1]) / slu
                nx_u, ny_u = du_y, -du_x
                y_mid = 0.5 * (p0u[1] + p1u[1])
                x_mid = 0.5 * (p0u[0] + p1u[0])
                yaw_u = math.atan2(du_y, du_x)
                nr_u = max(2, min(20, int(slu // 4.2)))
                for ri in range(nr_u):
                    tf = (ri + 0.5) / nr_u
                    rx_u, ry_u = p0u[0] + (p1u[0] - p0u[0]) * tf, p0u[1] + (p1u[1] - p0u[1]) * tf
                    _add_box_prim(bm_pit, (rx_u + nx_u * 0.24, ry_u + ny_u * 0.24, 12.2), (0.28, 0.45, 24.4), yaw=yaw_u, mat_index=4)
                if slu >= 14.0:
                    _add_box_prim(bm_pit, (x_mid + nx_u * 0.16, y_mid + ny_u * 0.16, 20.6), (slu * 0.68, 0.34, 4.8), yaw=yaw_u, mat_index=19)
                if ny_u < -0.35 and slu >= 16.0 and math.hypot(x_mid - dx_p, y_mid - dy_p) >= 58.0 and y_mid < best_south_score:
                    best_south_score = y_mid
                    south_edge = (x_mid + nx_u * 0.55, y_mid + ny_u * 0.55, yaw_u, slu)
            if south_edge:
                cw_s = min(1.32, max(0.85, (south_edge[3] - 5.0) / 13.6))
                _add_3d_sign_letters(bm_pit, (south_edge[0], south_edge[1], 25.85), "ПИТЕРЛЭНД", south_edge[2], char_h=2.05, char_w=cw_s, depth=0.38, mat_back=4, mat_glow=7)
            # Rooftop HVAC plant enclosures & skylight monitors strictly north of dome (y >= -610)
            for hx_p, hy_p in ((1755.0, -565.0), (1805.0, -562.0), (1855.0, -568.0), (1775.0, -608.0), (1845.0, -606.0)):
                _add_box_prim(bm_pit, (hx_p, hy_p, 25.6), (7.5, 5.0, 2.4), yaw=0.1, mat_index=14)
                _add_disc_prism(bm_pit, hx_p - 1.6, hy_p, 1.1, 1.1, 26.8, 27.3, segments=8, mat_side=4, mat_top=4)
                _add_disc_prism(bm_pit, hx_p + 1.6, hy_p, 1.1, 1.1, 26.8, 27.3, segments=8, mat_side=4, mat_top=4)
    else:
        # Clean synthetic West + North steel-blue mall wing fallback when OSM buildings absent (isolated preview!)
        _add_box_prim(bm_pit, (dx_p - 78.0, dy_p + 18.0, 11.8), (62.0, 56.0, 24.8), yaw=0.0, mat_index=19)
        _add_box_prim(bm_pit, (dx_p, dy_p + 76.0, 11.8), (118.0, 54.0, 24.8), yaw=0.0, mat_index=14)
        _add_3d_sign_letters(bm_pit, (dx_p - 76.0, dy_p - 10.6, 25.4), "ПИТЕРЛЭНД", 0.0, char_h=2.20, char_w=1.50, depth=0.40, mat_back=4, mat_glow=7)

    # 2-Story Circular Glazed Waterfront Drum (R=45.6..46.6m, Z=-0.6..11.5m, 100% HOLLOW inside R<45.2m! ref_cor_01)
    n_gores = 48
    vb_d = [bm_pit.verts.new((dx_p + (r_dome + 0.35) * math.cos(2.0 * math.pi * i / n_gores),
                              dy_p + (r_dome + 0.35) * math.sin(2.0 * math.pi * i / n_gores), z_drum_base)) for i in range(n_gores)]
    vt_d = [bm_pit.verts.new((dx_p + (r_dome + 0.15) * math.cos(2.0 * math.pi * i / n_gores),
                              dy_p + (r_dome + 0.15) * math.sin(2.0 * math.pi * i / n_gores), z_dome_spring)) for i in range(n_gores)]
    for i in range(n_gores):
        inext = (i + 1) % n_gores
        try:
            f = bm_pit.faces.new((vb_d[i], vb_d[inext], vt_d[inext], vt_d[i]))
            f.material_index = 1
            f.smooth = True
        except ValueError:
            pass
        ang_p = 2.0 * math.pi * i / n_gores
        # Bold vertical light-grey composite drum piers + glazed mullion rhythm (ref_cor_01)
        _add_box_prim(bm_pit, (dx_p + (r_dome + 0.45) * math.cos(ang_p), dy_p + (r_dome + 0.45) * math.sin(ang_p), 5.6),
                      (0.68, 0.56, 12.0), yaw=ang_p, mat_index=3)
    # 2 crisp horizontal circular waterfront drum fascia bands (mid-gallery Z=5.4m & spring cornice Z=11.45m, ref_cor_01)
    for z_fb, r_fb, h_fb in ((5.35, r_dome + 0.95, 0.72), (11.45, r_dome + 0.72, 0.88)):
        for i in range(n_gores):
            a0 = 2.0 * math.pi * i / n_gores
            a1 = 2.0 * math.pi * ((i + 1) % n_gores) / n_gores
            am = 0.5 * (a0 + a1)
            seg_w = 2.0 * r_fb * math.sin(math.pi / n_gores) + 0.12
            _add_box_prim(bm_pit, (dx_p + r_fb * math.cos(am), dy_p + r_fb * math.sin(am), z_fb),
                          (1.10, seg_w, h_fb), yaw=am, mat_index=3)

    # 48 SMOOTH VERTICALLY PILLOWED TRANSLUCENT ETFE AIR-CUSHIONS (ref_cor_01 — ZERO flat geodesic triangles!)
    # Each gore bulges smoothly outward (+0.58m pillow crown) across sub_u=4 angular subdivisions between pinched clamp seams!
    sub_u = 4
    n_lat_p = 14
    n_ang_tot = n_gores * sub_u
    pillow_rings = []
    for li in range(n_lat_p):
        theta = (li / n_lat_p) * (math.pi * 0.492)
        base_r = r_dome * math.cos(theta)
        base_z = z_dome_spring + dome_rise * math.sin(theta)
        bulge_env = math.sin(theta * 1.85) if theta < 0.25 * math.pi else math.cos((theta - 0.25 * math.pi) * 1.85)
        bulge_amp = 0.58 * max(0.08, bulge_env) * (1.0 - 0.72 * (li / n_lat_p))
        ring_v = []
        for gi in range(n_gores):
            for su in range(sub_u):
                ang = 2.0 * math.pi * (gi + su / sub_u) / n_gores
                # Smooth inflated cushion arc sin(pi * su / sub_u): 0 at clamp valleys, +bulge_amp at cushion crown!
                b_off = bulge_amp * math.sin(math.pi * (su / sub_u))
                rr = base_r + b_off * math.cos(theta)
                zz = base_z + b_off * math.sin(theta)
                ring_v.append(bm_pit.verts.new((dx_p + rr * math.cos(ang), dy_p + rr * math.sin(ang), zz)))
        pillow_rings.append(ring_v)
    d_apex = bm_pit.verts.new((dx_p, dy_p, z_dome_spring + dome_rise + 0.25))

    for li in range(n_lat_p - 1):
        r0_v, r1_v = pillow_rings[li], pillow_rings[li + 1]
        for k in range(n_ang_tot):
            kn = (k + 1) % n_ang_tot
            try:
                f = bm_pit.faces.new((r0_v[k], r0_v[kn], r1_v[kn], r1_v[k]))
                f.material_index = 18  # piterland_etfe_pillow glossy translucent milky-silver air-cushion!
                f.smooth = True
            except ValueError:
                pass
    top_r = pillow_rings[-1]
    for k in range(n_ang_tot):
        kn = (k + 1) % n_ang_tot
        try:
            f = bm_pit.faces.new((top_r[k], top_r[kn], d_apex))
            f.material_index = 18
            f.smooth = True
        except ValueError:
            pass

    # 48 Slim Silver Aluminum Meridian Clamp Seams + 5 Subtle Horizontal Cushion Seams + Iconic Top Finial Mast (ref_cor_01!)
    for gi in range(n_gores):
        ang = 2.0 * math.pi * gi / n_gores
        ca_d, sa_d = math.cos(ang), math.sin(ang)
        for li in range(n_lat_p):
            th0 = (li / n_lat_p) * (math.pi * 0.492)
            th1 = ((li + 1) / n_lat_p) * (math.pi * 0.492) if li < n_lat_p - 1 else (math.pi * 0.5)
            p0 = (dx_p + (r_dome + 0.08) * math.cos(th0) * ca_d,
                  dy_p + (r_dome + 0.08) * math.cos(th0) * sa_d,
                  z_dome_spring + (dome_rise + 0.08) * math.sin(th0))
            p1 = (dx_p + (r_dome + 0.08) * math.cos(th1) * ca_d,
                  dy_p + (r_dome + 0.08) * math.cos(th1) * sa_d,
                  z_dome_spring + (dome_rise + 0.08) * math.sin(th1))
            _add_strut(bm_pit, p0, p1, radius=0.12, segments=4, mat_index=3)
    for li_h in (3, 6, 9, 12):
        th = (li_h / n_lat_p) * (math.pi * 0.492)
        rr = (r_dome + 0.14) * math.cos(th)
        zz = z_dome_spring + (dome_rise + 0.14) * math.sin(th)
        for gi in range(n_gores):
            a0 = 2.0 * math.pi * gi / n_gores
            a1 = 2.0 * math.pi * ((gi + 1) % n_gores) / n_gores
            _add_strut(bm_pit, (dx_p + rr * math.cos(a0), dy_p + rr * math.sin(a0), zz),
                       (dx_p + rr * math.cos(a1), dy_p + rr * math.sin(a1), zz), radius=0.075, segments=4, mat_index=3)
    # Central top finial spire & twin angled apex gantry rails (ref_cor_01 silhouette!)
    z_top_d = z_dome_spring + dome_rise + 0.20
    _add_disc_prism(bm_pit, dx_p, dy_p, 2.2, 1.4, z_top_d - 0.4, z_top_d + 0.45, segments=16, mat_side=3, mat_top=3)
    _add_strut(bm_pit, (dx_p, dy_p, z_top_d + 0.4), (dx_p, dy_p, z_top_d + 4.8), radius=0.14, r_top=0.03, segments=8, mat_index=3)
    for sg_g in (-1.0, 1.0):
        _add_strut(bm_pit, (dx_p + sg_g * 2.8, dy_p, z_top_d + 0.9), (dx_p + sg_g * 7.8, dy_p, z_top_d - 0.6), radius=0.16, segments=5, mat_index=3)

    # Multi-tier coastal granite & timber boardwalk decks + West Park 300 landscaped transition + 20 botanical trees + 16 cars
    # Sprint 35: Fill bare flat grey gap between Park 300 & Piterland West wing (living_06 bottom-left) w/ lush park lawn, curved granite path & 8 botanical trees!
    west_park_lawn = [
        (1612.0, -756.0), (1668.0, -750.0), (1730.0, -748.0),
        (1736.0, -700.0), (1668.0, -695.0), (1612.0, -704.0),
    ]
    _add_polygon_prism(bm_pit, west_park_lawn, -1.2, 0.64, wall_mat_idx=2, top_mat_idx=16)
    west_prom_pts = _resample_polyline(
        [(1616.0, -754.0), (1658.0, -746.0), (1702.0, -744.0), (1738.0, -748.0)], step=10.0,
    )
    _add_extruded_strip(
        bm_pit, west_prom_pts, 4.4,
        z_top_fn=lambda x, y: 0.76, z_bot_fn=lambda x, y, zt: 0.25, mat_index=6,
    )
    for w_lx, w_ly in ((1634.0, -746.0), (1666.0, -739.5), (1698.0, -738.5), (1724.0, -741.0)):
        _add_lamp_unit(bm_pit, w_lx, w_ly, 0.76, pole_h=4.6, bulb_r=0.26, mat_pole=4, mat_bulb=7)
    for w_bx, w_by, w_byaw in ((1648.0, -741.0, 0.16), (1682.0, -739.5, 0.05), (1712.0, -740.5, -0.10)):
        _add_box_prim(bm_pit, (w_bx, w_by, 1.02), (2.4, 0.62, 0.44), yaw=w_byaw, mat_index=5)
        _add_box_prim(bm_pit, (w_bx, w_by, 0.80), (2.2, 0.55, 0.12), yaw=w_byaw, mat_index=4)
    # 8 full botanical branching Birch & Pine trees + 4 shrubs landscaping the West Piterland green park lawn
    for wt_i, (wt_x, wt_y, wt_m) in enumerate((
        (1624.0, -726.0, "birch"), (1644.0, -714.0, "pine"), (1662.0, -728.0, "birch"),
        (1680.0, -712.0, "birch"), (1696.0, -726.0, "pine"), (1714.0, -714.0, "birch"),
        (1636.0, -736.0, "birch"), (1708.0, -732.0, "pine"),
    )):
        _add_organic_foliage_cluster(
            bm_pit, wt_x, wt_y, 0.66, _det_hash(wt_x, wt_y, salt=270 + wt_i),
            mode=wt_m, mat_pine=9, mat_birch=10, mat_bark=11,
        )
    for ws_i, (ws_x, ws_y) in enumerate(((1652.0, -735.0), (1674.0, -734.0), (1690.0, -735.0), (1718.0, -726.0))):
        _add_organic_foliage_cluster(
            bm_pit, ws_x, ws_y, 0.66, _det_hash(ws_x, ws_y, salt=280 + ws_i),
            mode="shrub", mat_pine=9, mat_birch=10, mat_bark=11,
        )

    pit_apron = [
        (1712.0, -735.0), (1742.0, -768.0), (1810.0, -784.0),
        (1884.0, -764.0), (1904.0, -712.0), (1865.0, -685.0), (1735.0, -695.0),
    ]
    _add_polygon_prism(bm_pit, pit_apron, -1.6, 0.75, wall_mat_idx=2, top_mat_idx=6)
    _add_extruded_strip(
        bm_pit, [(1720.0, -748.0), (1770.0, -770.0), (1830.0, -776.0), (1882.0, -750.0)], 6.5,
        z_top_fn=lambda x, y: 1.25, z_bot_fn=lambda x, y, zt: 0.70, mat_index=5,
    )
    for lx_d, ly_d in ((1732.0, -752.0), (1772.0, -771.0), (1815.0, -778.0), (1858.0, -766.0)):
        _add_lamp_unit(bm_pit, lx_d, ly_d, 1.25, pole_h=4.4, bulb_r=0.26, mat_pole=4, mat_bulb=7)
    for stp in range(4):
        _add_box_prim(bm_pit, (1765.0, -758.0 - stp * 1.3, 1.15 - stp * 0.22), (18.0, 1.4, 0.30), yaw=-0.25, mat_index=2)
    for tier_s in range(3):
        _add_extruded_strip(
            bm_pit, [(1734.0, -744.0 + tier_s * 1.8), (1772.0, -764.0 + tier_s * 1.8), (1828.0, -770.0 + tier_s * 1.8), (1872.0, -746.0 + tier_s * 1.8)],
            0.9, z_top_fn=lambda x, y, t=tier_s: 1.55 + t * 0.42, z_bot_fn=lambda x, y, zt, t=tier_s: 1.15 + t * 0.42, mat_index=5,
        )
    for pl_x, pl_y, pl_yaw in ((1732.0, -720.0, -0.25), (1758.0, -736.0, -0.28), (1856.0, -738.0, 0.28), (1880.0, -714.0, 0.35), (1724.0, -700.0, -0.15), (1886.0, -692.0, 0.20)):
        _add_box_prim(bm_pit, (pl_x, pl_y, 1.08), (7.6, 3.2, 0.66), yaw=pl_yaw, mat_index=2)
        _add_box_prim(bm_pit, (pl_x, pl_y, 1.44), (6.9, 2.5, 0.12), yaw=pl_yaw, mat_index=16)
        _add_organic_foliage_cluster(bm_pit, pl_x - 1.8, pl_y, 1.48, _det_hash(pl_x, pl_y, salt=245), mode="shrub", mat_pine=9, mat_birch=10, mat_bark=11)
        _add_organic_foliage_cluster(bm_pit, pl_x + 1.8, pl_y, 1.48, _det_hash(pl_x, pl_y, salt=246), mode="shrub", mat_pine=9, mat_birch=10, mat_bark=11)
        _add_cafe_umbrella_and_table(bm_pit, pl_x + 5.2, pl_y - 3.0, 0.78, mat_pole=4, mat_canopy=17, mat_table=5)
    for bi_p in range(18):
        bx_pt = 1720.0 + bi_p * 9.5
        by_pt = -742.0 - math.sin(bi_p / 17.0 * math.pi) * 32.0
        _add_disc_prism(bm_pit, bx_pt, by_pt, 0.14, 0.11, 0.75, 1.58, segments=6, mat_side=4, mat_top=7)
    for pti in range(12):
        ang_pt = 2.0 * math.pi * (0.58 + 0.04 * pti)
        tx_d = dx_p + (58.0 + (pti % 2) * 10.0) * math.cos(ang_pt)
        ty_d = dy_p + (58.0 + (pti % 2) * 10.0) * math.sin(ang_pt)
        _add_organic_foliage_cluster(bm_pit, tx_d, ty_d, 0.80, _det_hash(tx_d, ty_d, salt=240 + pti), mode="pine" if pti % 3 == 0 else "birch", mat_pine=9, mat_birch=10, mat_bark=11)
    for ci in range(16):
        cx_v = 1715.0 + ci * 10.5
        cy_v = -532.0 - (ci % 2) * 7.5
        _add_sculpted_parked_car(
            bm_pit, cx_v, cy_v, 0.25, 0.15,
            mat_body=(12, 13, 23, 24)[ci % 4], mat_glass=1, mat_wheel=20, mat_lamp=7,
            mat_alloy=21, mat_tail=22, mat_trim=4,
        )

    obj_pit = _finalize_bmesh_obj(
        bm_pit,
        "Mesh_SPB_Waterfront_Piterland_Dome",
        "SPB_Waterfront_Piterland_Dome",
        parent_col,
        [mat_piterland, mat_dark_glass, mat_stone, mat_silver_dome, mat_mullion, mat_wood, mat_granite_pave, mat_lamp,
         mat_piterland_sky, mat_pine, mat_foliage, mat_bark, mat_car_silver, mat_car_cobalt, mat_pit_ribbed, mat_warm_cove,
         mat_grass, mat_umbrella, mat_piterland_pillow, mat_atlantic_blue,
         mat_car_tire, mat_car_alloy, mat_car_tail, mat_car_pearl, mat_car_graphite],
        stage=1,
    )

    # --- 4. SPRINT 36 1-TO-1 ATLANTIC CITY (105M ELLIPTICAL TOWER + CREAM MALL + GLASS SAIL + PLAZA, ref_v_08..10!) & TRI VETRA ---
    bm_hero_e = bmesh.new()
    # mats: [0=atlantic_blue, 1=louver, 2=travertine, 3=mullion, 4=warm_cove, 5=granite_pave, 6=grass, 7=cream,
    #        8=pine, 9=birch, 10=bark, 11=car_silver, 12=car_cobalt, 13=lamp, 14=silver_roof, 15=granite_dark,
    #        16=ac_cream, 17=ac_crown, 18=ac_red, 19=ac_green, 20=ac_beacon, 21=asphalt, 22=ac_paint, 23=wood]

    # 4A. ТРК «Атлантик Сити» 3-story warm cream-beige composite mall (way/163856666) + soaring curved glass sail entrance (ref_v_09!)
    ac_retail = bldg_by_id.get("way/163856666")
    if ac_retail:
        ar_pts = _clean_ring(ac_retail.get("outer_xy") or [])
        if len(ar_pts) >= 3:
            # Ground-floor continuous reflective glazed shopfront arcade (Z=-0.4..4.8m)
            _add_polygon_prism(bm_hero_e, ar_pts, -0.4, 4.85, wall_mat_idx=0, top_mat_idx=14)
            # Upper 2 stories in warm cream-beige architectural composite panels (atlantic_podium_cream, Z=4.8..14.0m, ref_v_09!)
            _add_polygon_prism(bm_hero_e, ar_pts, 4.80, 14.0, wall_mat_idx=16, top_mat_idx=14)
            _add_roof_parapet_ring(bm_hero_e, ar_pts, 14.0, height=1.15, thickness=0.72, mat_index=1)
            for z_mf in (4.82, 9.35, 13.85):
                _add_roof_parapet_ring(bm_hero_e, ar_pts, z_mf, height=0.38, thickness=0.76, mat_index=14)
            ring_ar = _ensure_ccw(ar_pts)
            for p0r, p1r in zip(ring_ar, ring_ar[1:] + ring_ar[:1]):
                sl_r = math.hypot(p1r[0] - p0r[0], p1r[1] - p0r[1])
                if sl_r >= 5.0:
                    dx_r, dy_r = (p1r[0] - p0r[0]) / sl_r, (p1r[1] - p0r[1]) / sl_r
                    nx_r, ny_r = dy_r, -dx_r  # outward normal for CCW ring
                    yaw_r = math.atan2(dy_r, dx_r)
                    nm_r = max(2, min(16, int(sl_r // 4.2)))
                    for mi in range(nm_r):
                        tf = (mi + 0.5) / nm_r
                        xm, ym = p0r[0] + (p1r[0] - p0r[0]) * tf, p0r[1] + (p1r[1] - p0r[1]) * tf
                        _add_strut(bm_hero_e, (xm, ym, 0.0), (xm, ym, 4.85), radius=0.18, segments=4, mat_index=3)
                        _add_strut(bm_hero_e, (xm, ym, 4.85), (xm, ym, 14.0), radius=0.12, segments=4, mat_index=1)
                    # Colorful 2nd-floor tenant shopfront signage ribbon along West/SW Savushkina facades (ref_v_09 right!)
                    if nx_r < -0.35 and sl_r >= 22.0:
                        n_signs = max(3, min(10, int(sl_r // 6.2)))
                        sign_mats = (18, 19, 12, 4, 3, 18, 14, 19)
                        for si_b in range(n_signs):
                            tf_s = (si_b + 0.5) / n_signs
                            sx_b = p0r[0] + (p1r[0] - p0r[0]) * tf_s + nx_r * 0.42
                            sy_b = p0r[1] + (p1r[1] - p0r[1]) * tf_s + ny_r * 0.42
                            _add_box_prim(bm_hero_e, (sx_b, sy_b, 8.15), (4.6, 0.34, 2.35), yaw=yaw_r, mat_index=sign_mats[si_b % len(sign_mats)])
                            _add_box_prim(bm_hero_e, (sx_b - nx_r * 0.14, sy_b - ny_r * 0.14, 8.15), (4.9, 0.16, 2.60), yaw=yaw_r, mat_index=3)

            # Iconic SOARING CURVED GLASS SAIL-SHAPED ENTRANCE HALL (ref_v_09 center!)
            # Projects prominently out from the West/SW Savushkina facade at (1382.0, -56.0), rising to 27.5m prow & sweeping back across roof!
            sail_cx, sail_cy = 1383.0, -56.0
            sail_yaw = math.radians(-16.0)  # +U = East into mall roof, -U = West prow facing Savushkina St & Begovaya!
            cs_y, ss_y = math.cos(sail_yaw), math.sin(sail_yaw)

            def _sp(lu, lv, lz):
                return (sail_cx + lu * cs_y - lv * ss_y, sail_cy + lu * ss_y + lv * cs_y, lz)

            # Sweeping curved sail roof & sidewalls: u in [-14m (prow) .. +26m (tail)], width 19m (v in [-9.5 .. +9.5])
            n_su = 14
            u_min_s, u_max_s = -14.0, 26.0
            hw_s = 9.5
            sail_l_top, sail_r_top, sail_l_bot, sail_r_bot = [], [], [], []
            for ui in range(n_su + 1):
                fu = ui / n_su
                lu = u_min_s + (u_max_s - u_min_s) * fu
                # Dramatic asymmetric yacht-spinnaker curve: sharp 27.5m prow curving smoothly down to 14.3m on mall roof!
                z_arch = 14.3 + 13.4 * ((1.0 - fu) ** 1.65)
                hw_u = hw_s * (0.62 + 0.38 * math.sin(math.pi * 0.5 * (0.2 + 0.8 * fu)))
                sail_l_top.append(bm_hero_e.verts.new(_sp(lu, -hw_u, z_arch)))
                sail_r_top.append(bm_hero_e.verts.new(_sp(lu, hw_u, z_arch)))
                z_base_s = 0.0 if lu < 6.0 else 13.9
                sail_l_bot.append(bm_hero_e.verts.new(_sp(lu, -hw_u, z_base_s)))
                sail_r_bot.append(bm_hero_e.verts.new(_sp(lu, hw_u, z_base_s)))
                # Arched brushed-silver structural steel ribs & glass purlins every bay (ref_v_09!)
                _add_strut(bm_hero_e, _sp(lu, -hw_u, z_base_s), _sp(lu, -hw_u, z_arch), radius=0.22, segments=5, mat_index=14)
                _add_strut(bm_hero_e, _sp(lu, hw_u, z_base_s), _sp(lu, hw_u, z_arch), radius=0.22, segments=5, mat_index=14)
                _add_strut(bm_hero_e, _sp(lu, -hw_u, z_arch), _sp(lu, hw_u, z_arch), radius=0.24, segments=5, mat_index=14)
            for ui in range(n_su):
                for quad_v in (
                    (sail_l_top[ui], sail_l_top[ui + 1], sail_r_top[ui + 1], sail_r_top[ui]),
                    (sail_l_bot[ui], sail_l_bot[ui + 1], sail_l_top[ui + 1], sail_l_top[ui]),
                    (sail_r_bot[ui + 1], sail_r_bot[ui], sail_r_top[ui], sail_r_top[ui + 1]),
                ):
                    try:
                        f = bm_hero_e.faces.new(quad_v)
                        f.material_index = 0  # reflective atlantic_curtain_blue glass sail!
                        f.smooth = True
                    except ValueError:
                        pass
            # Glazed front prow curtain wall + warm illuminated interior lobby glow + grand canopy portal
            try:
                f_prow = bm_hero_e.faces.new((sail_l_bot[0], sail_r_bot[0], sail_r_top[0], sail_l_top[0]))
                f_prow.material_index = 0
            except ValueError:
                pass
            # Internal warm-lit atrium lobby core visible through prow glazing + horizontal glass mullions
            _add_box_prim(bm_hero_e, _sp(-11.2, 0.0, 4.6), (4.0, 10.2, 8.8), yaw=sail_yaw, mat_index=4)
            _add_box_prim(bm_hero_e, _sp(-15.5, 0.0, 4.6), (4.8, 12.6, 0.42), yaw=sail_yaw, mat_index=14)
            for zm_s in (4.8, 9.6, 14.4, 19.2, 23.6):
                _add_strut(bm_hero_e, _sp(u_min_s - 0.1, -hw_s * 0.62, zm_s), _sp(u_min_s - 0.1, hw_s * 0.62, zm_s), radius=0.14, segments=4, mat_index=14)

            # Crisp vector-stroke "ATLANTIC CITY" channel-letter fascia signs facing OUTWARD toward Savushkina St (ref_v_09) & Park 300 (r2km_02)!
            _add_3d_sign_letters(bm_hero_e, (1386.0, -28.0, 11.4), "ATLANTIC CITY", math.radians(-71.0), char_h=1.85, char_w=1.18, depth=0.34, mat_back=3, mat_glow=17)
            _add_3d_sign_letters(bm_hero_e, (1395.5, -187.5, 15.8), "ATLANTIC CITY", math.radians(-73.0), char_h=2.05, char_w=1.32, depth=0.36, mat_back=3, mat_glow=17)

            # Detailed Mall Roofline: 3 Longitudinal Arched Glass Skylight Monitors + 12 Brushed-Silver HVAC Chillers & Duct Runs!
            for sky_x, sky_y, sky_l in ((1448.0, 22.0, 46.0), (1432.0, -52.0, 52.0), (1422.0, -172.0, 48.0)):
                sky_yaw = math.radians(74.0)
                _add_box_prim(bm_hero_e, (sky_x, sky_y, 15.4), (sky_l, 11.5, 2.8), yaw=sky_yaw, mat_index=0)
                _add_box_prim(bm_hero_e, (sky_x, sky_y, 16.95), (sky_l + 0.6, 12.2, 0.32), yaw=sky_yaw, mat_index=14)
                for rb_i in range(-3, 4):
                    rb_u = rb_i * (sky_l / 7.0)
                    _add_box_prim(bm_hero_e, (sky_x + rb_u * math.cos(sky_yaw), sky_y + rb_u * math.sin(sky_yaw), 15.5), (0.34, 12.6, 3.1), yaw=sky_yaw, mat_index=14)
            for hx_a, hy_a in (
                (1425.0, -10.0), (1458.0, -18.0), (1462.0, -68.0), (1412.0, -96.0),
                (1450.0, -118.0), (1440.0, -148.0), (1408.0, -142.0), (1432.0, -206.0),
                (1474.0, 44.0), (1434.0, 12.0),
            ):
                _add_box_prim(bm_hero_e, (hx_a, hy_a, 15.1), (6.4, 4.4, 2.2), yaw=math.radians(74.0), mat_index=14)
                _add_disc_prism(bm_hero_e, hx_a - 1.4, hy_a, 1.05, 1.05, 16.2, 16.65, segments=8, mat_side=3, mat_top=3)
                _add_disc_prism(bm_hero_e, hx_a + 1.4, hy_a, 1.05, 1.05, 16.2, 16.65, segments=8, mat_side=3, mat_top=3)
                _add_box_prim(bm_hero_e, (hx_a, hy_a + 3.2, 14.55), (8.5, 1.1, 0.95), yaw=math.radians(74.0), mat_index=1)

            # Lively Landscaped Atlantic City Forecourt Plaza along West/SW Savushkina Apron (killing bare grey void in r2km_02!)
            # Continuous granite forecourt deck + red-terracotta Savushkina sidewalk ribbon + green lawns + lined parking + bus shelter + 16 botanical trees!
            ac_plaza_poly = [
                (1322.0, -238.0), (1388.0, -242.0), (1402.0, -148.0),
                (1372.0, -92.0), (1386.0, -12.0), (1338.0, -12.0), (1324.0, -120.0),
            ]
            _add_polygon_prism(bm_hero_e, ac_plaza_poly, -0.45, 0.22, wall_mat_idx=15, top_mat_idx=5)
            # Red-terracotta Savushkina pedestrian promenade ribbon (ref_v_09 foreground!)
            sav_walk = _resample_polyline([(1328.0, -234.0), (1336.0, -155.0), (1340.0, -82.0), (1346.0, -16.0)], step=14.0)
            _add_extruded_strip(bm_hero_e, sav_walk, 3.2, z_top_fn=lambda x, y: 0.26, z_bot_fn=lambda x, y, zt: 0.14, mat_index=18)
            # Decorative black-iron Savushkina sidewalk fence rail along outer street curb (ref_v_09!)
            for fi_w in range(len(sav_walk) - 1):
                p0f, p1f = sav_walk[fi_w], sav_walk[fi_w + 1]
                _add_strut(bm_hero_e, (p0f[0] - 3.3, p0f[1], 1.10), (p1f[0] - 3.3, p1f[1], 1.10), radius=0.05, segments=4, mat_index=3)
                _add_strut(bm_hero_e, (p0f[0] - 3.3, p0f[1], 0.45), (p1f[0] - 3.3, p1f[1], 0.45), radius=0.04, segments=4, mat_index=3)
                _add_strut(bm_hero_e, (p0f[0] - 3.3, p0f[1], 0.24), (p0f[0] - 3.3, p0f[1], 1.12), radius=0.055, segments=4, mat_index=3)
            # Manicured green forecourt lawn islands w/ granite curbs
            for lwx, lwy, lww, lwd, lwyaw in (
                (1352.0, -24.0, 18.0, 12.0, 0.12),
                (1346.0, -102.0, 16.0, 10.0, 0.14),
                (1344.0, -166.0, 16.0, 14.0, 0.14),
                (1348.0, -220.0, 22.0, 12.0, 0.14),
            ):
                _add_box_prim(bm_hero_e, (lwx, lwy, 0.30), (lww + 0.8, lwd + 0.8, 0.22), yaw=lwyaw, mat_index=15)
                _add_box_prim(bm_hero_e, (lwx, lwy, 0.36), (lww, lwd, 0.16), yaw=lwyaw, mat_index=6)
            # 2 Modern Glazed Steel Bus Stop Shelters (ref_v_09 foreground!)
            for bs_x, bs_y in ((1342.0, -56.0), (1338.0, -188.0)):
                _add_box_prim(bm_hero_e, (bs_x, bs_y, 2.72), (2.4, 8.2, 0.16), yaw=0.08, mat_index=14)
                _add_box_prim(bm_hero_e, (bs_x + 0.95, bs_y, 1.48), (0.08, 7.8, 2.35), yaw=0.08, mat_index=0)
                _add_box_prim(bm_hero_e, (bs_x + 0.45, bs_y, 0.68), (0.55, 5.2, 0.12), yaw=0.08, mat_index=23)
                for bp_y in (-3.8, 0.0, 3.8):
                    _add_strut(bm_hero_e, (bs_x + 0.95, bs_y + bp_y, 0.22), (bs_x + 0.95, bs_y + bp_y, 2.72), radius=0.075, segments=5, mat_index=3)
            # Lined Asphalt Customer Parking Lots + 26 Parked Procedural Cars (ref_v_09!)
            for pk_x, pk_y, pk_w, pk_d, n_cars in (
                (1372.0, -82.0, 18.0, 28.0, 10),
                (1374.0, -190.0, 22.0, 42.0, 16),
            ):
                _add_box_prim(bm_hero_e, (pk_x, pk_y, 0.24), (pk_w, pk_d, 0.08), yaw=0.12, mat_index=21)
                n_rows = 2
                per_row = n_cars // n_rows
                for ci_k in range(n_cars):
                    row_i = ci_k // per_row
                    col_i = ci_k % per_row
                    vx_c = pk_x + (-4.4 if row_i == 0 else 4.4)
                    vy_c = pk_y - (pk_d * 0.42) + col_i * (pk_d * 0.84 / max(1, per_row - 1))
                    # Crisp white parking stall stripe
                    _add_box_prim(bm_hero_e, (vx_c, vy_c + 1.55, 0.29), (4.6, 0.12, 0.02), yaw=0.12, mat_index=22)
                    _add_sculpted_parked_car(
                        bm_hero_e, vx_c, vy_c, 0.28, 0.12 + (math.pi if row_i == 1 else 0.0),
                        mat_body=(11, 12, 34, 35)[ci_k % 4],
                        mat_glass=0, mat_wheel=31, mat_lamp=13,
                        mat_alloy=32, mat_tail=33, mat_trim=3,
                    )
            # 16 Botanical Branching Birch & Pine Trees + 14 Streetlamps across Atlantic City Forecourt Plaza!
            for ti_a, (tx_a, ty_a, tm_a) in enumerate((
                (1346.0, -22.0, "birch"), (1356.0, -18.0, "pine"), (1350.0, -34.0, "birch"),
                (1344.0, -98.0, "birch"), (1352.0, -104.0, "pine"), (1342.0, -148.0, "birch"),
                (1348.0, -162.0, "birch"), (1340.0, -172.0, "pine"), (1346.0, -214.0, "birch"),
                (1356.0, -222.0, "pine"), (1342.0, -226.0, "birch"), (1382.0, -234.0, "birch"),
                (1396.0, -236.0, "pine"), (1352.0, -70.0, "birch"), (1346.0, -44.0, "birch"),
                (1352.0, -132.0, "birch"),
            )):
                _add_organic_foliage_cluster(bm_hero_e, tx_a, ty_a, 0.34, _det_hash(tx_a, ty_a, salt=260 + ti_a), mode=tm_a, mat_pine=8, mat_birch=9, mat_bark=10)
            for li_a in range(14):
                ly_l = -232.0 + li_a * 16.5
                lx_l = 1338.0 + (li_a * 0.7)
                _add_lamp_unit(bm_hero_e, lx_l, ly_l, 0.26, pole_h=5.0, bulb_r=0.28, mat_pole=3, mat_bulb=13)

    # 4A-2. Iconic 105m Elliptical БЦ «Атлантик Сити» Tower (way/109714706, c=(1374.6, -130.9), ref_v_08 & ref_v_10!)
    ac_tower = bldg_by_id.get("way/109714706")
    if ac_tower:
        at_pts = _clean_ring(ac_tower.get("outer_xy") or [])
        obb_at = _oriented_bbox(at_pts) if len(at_pts) >= 3 else None
        if obb_at:
            ac_cx, ac_cy, aux, auy, avx, avy, alu, alv = obb_at
            ac_yaw = math.atan2(auy, aux)
            rx_t = max(19.5, alu * 0.50)
            ry_t = max(14.8, alv * 0.50)
        else:
            ac_cx, ac_cy, ac_yaw, rx_t, ry_t = 1374.6, -130.9, math.radians(-16.0), 22.8, 16.4
        c_at, s_at = math.cos(ac_yaw), math.sin(ac_yaw)

        def _at_pt(lu, lv, lz):
            return (ac_cx + lu * c_at - lv * s_at, ac_cy + lu * s_at + lv * c_at, lz)

        n_eseg = 36
        h_twr = 105.0
        # Smooth 36-segment reflective steel-blue elliptical glass tower shell (atlantic_curtain_blue, Z=-0.4..105.0m)
        ring_bot = [bm_hero_e.verts.new(_at_pt(rx_t * math.cos(2.0 * math.pi * i / n_eseg), ry_t * math.sin(2.0 * math.pi * i / n_eseg), -0.4)) for i in range(n_eseg)]
        ring_top = [bm_hero_e.verts.new(_at_pt(rx_t * math.cos(2.0 * math.pi * i / n_eseg), ry_t * math.sin(2.0 * math.pi * i / n_eseg), h_twr)) for i in range(n_eseg)]
        for i in range(n_eseg):
            inext = (i + 1) % n_eseg
            try:
                ft = bm_hero_e.faces.new((ring_bot[i], ring_bot[inext], ring_top[inext], ring_top[i]))
                ft.material_index = 0
                ft.smooth = True
            except ValueError:
                pass
        try:
            f_roof = bm_hero_e.faces.new(ring_top)
            f_roof.material_index = 14
        except ValueError:
            pass

        # 27 Crisp Silver Horizontal Spandrel Floor Rings + Recessed Dark Mid-Tower Feature Band (Z=36m, ref_v_08!) + Vertical Curtain Mullions
        ell_xy = [_at_pt(rx_t * math.cos(2.0 * math.pi * i / n_eseg), ry_t * math.sin(2.0 * math.pi * i / n_eseg), 0.0)[:2] for i in range(n_eseg)]
        for fl_i in range(1, 27):
            fl_z = fl_i * 3.88
            mat_sp = 3 if fl_i == 9 else 14  # Distinctive recessed dark architectural belt at ~35m (ref_v_08!)
            th_sp = 0.85 if fl_i == 9 else 0.54
            h_sp = 0.82 if fl_i == 9 else 0.36
            _add_roof_parapet_ring(bm_hero_e, ell_xy, fl_z, height=h_sp, thickness=th_sp, mat_index=mat_sp)
        for i in range(0, n_eseg, 2):
            ang_m = 2.0 * math.pi * i / n_eseg
            px_m, py_m, _ = _at_pt((rx_t + 0.14) * math.cos(ang_m), (ry_t + 0.14) * math.sin(ang_m), 0.0)
            _add_strut(bm_hero_e, (px_m, py_m, 0.0), (px_m, py_m, h_twr + 0.6), radius=0.16, segments=4, mat_index=3)

        # Signature Slanted Architectural Vertical-Fin Crown (Z=105.0..118.5m, atlantic_crown_glow: silver day -> 4500K white night, ref_v_08 & ref_v_10!)
        n_fins = 28
        fin_tops = []
        for fi_c in range(n_fins):
            ang_f = 2.0 * math.pi * fi_c / n_fins
            # Dramatic slanted crown slope: peak +13.6m on West/SW corner sloping smoothly to +2.4m on opposite side!
            slope_fac = 0.5 * (1.0 - math.cos(ang_f - 0.35))
            fin_h = 2.4 + 11.2 * (slope_fac ** 1.15)
            fx_c, fy_c, _ = _at_pt((rx_t + 0.18) * math.cos(ang_f), (ry_t + 0.18) * math.sin(ang_f), h_twr)
            fin_tops.append((fx_c, fy_c, h_twr + fin_h))
            _add_box_prim(bm_hero_e, (fx_c, fy_c, h_twr + fin_h * 0.5), (0.68, 0.34, fin_h), yaw=ac_yaw + ang_f, mat_index=17)
        # Sloping brushed-silver crest rail linking all 28 vertical crown fins + 3 red ICAO aviation warning beacons (ref_v_10!)
        for fi_c in range(n_fins):
            p0c, p1c = fin_tops[fi_c], fin_tops[(fi_c + 1) % n_fins]
            _add_strut(bm_hero_e, p0c, p1c, radius=0.18, segments=5, mat_index=14)
        for bk_i in (12, 14, 16):
            bx_c, by_c, bz_c = fin_tops[bk_i % n_fins]
            _add_disc_prism(bm_hero_e, bx_c, by_c, 0.34, 0.34, bz_c + 0.1, bz_c + 0.72, segments=8, mat_side=20, mat_top=20, cap_bot=True)
        # Mechanical roof penthouse core nestled cleanly inside the slanted fin screen
        _add_box_prim(bm_hero_e, (ac_cx, ac_cy, h_twr + 2.6), (rx_t * 0.95, ry_t * 0.85, 5.2), yaw=ac_yaw, mat_index=1)
        _add_box_prim(bm_hero_e, (ac_cx, ac_cy, h_twr + 5.4), (rx_t * 0.98, ry_t * 0.88, 0.36), yaw=ac_yaw, mat_index=14)

    # 4B. SPRINT 38 1-TO-1 PHOTO-GRADE ЖК «ТРИ ВЕТРА» (3 NESTED CRESCENTS «МИСТРАЛЬ» / «БРИЗ» / «НОРТЕ» + STRIPED GARAGE + GABION WATERFRONT, ref_d1_01..03b!)
    # Additional mats appended on bm_hero_e: 24=tv_ivory, 25=tv_sage, 26=tv_greige, 27=tv_gabion, 28=lp_charcoal, 29=terracotta, 30=lp_birch_bark
    tv_cx0, tv_cy0 = 2028.0, -582.0
    # 1) Landscaped Waterfront Park Ground & Terracotta-Brick Park Pathways (`primorsky_terracotta_paver`, ref_d1_01/02!)
    tv_park_poly = [
        (1944.0, -640.0), (2126.0, -634.0), (2132.0, -522.0), (1944.0, -524.0),
    ]
    _add_polygon_prism(bm_hero_e, tv_park_poly, -0.8, 0.36, wall_mat_idx=15, top_mat_idx=6)
    # Curved terracotta-brick pedestrian promenade paths winding across the waterfront lawn & courtyards (ref_d1_01/02!)
    for path_tv, pw_tv in (
        ([(1948.0, -622.0), (1985.0, -631.0), (2028.0, -633.0), (2072.0, -626.0), (2102.0, -616.0)], 3.8),
        ([(1962.0, -618.0), (1992.0, -594.0), (2034.0, -591.0), (2074.0, -592.0)], 2.8),
        ([(1966.0, -590.0), (2004.0, -560.0), (2054.0, -558.0), (2088.0, -562.0)], 2.6),
    ):
        _add_extruded_strip(bm_hero_e, _resample_polyline(path_tv, step=8.0), pw_tv, z_top_fn=lambda x, y: 0.42, z_bot_fn=lambda x, y, zt: 0.30, mat_index=29)

    # 2) 2-Tier Waterfront Stone Gabion Retaining Terraces (`trivetra_gabion_stone`), Stepped Timber Benches, Ring Swings & Gull-Wing Streetlamps (ref_d1_01!)
    gab_pts = _resample_polyline([(1950.0, -634.0), (1992.0, -638.0), (2038.0, -638.0), (2082.0, -632.0)], step=10.0)
    _add_extruded_strip(bm_hero_e, gab_pts, 1.35, z_top_fn=lambda x, y: 1.05, z_bot_fn=lambda x, y, zt: 0.15, mat_index=27)
    _add_extruded_strip(bm_hero_e, [(p[0], p[1] + 2.6) for p in gab_pts], 1.15, z_top_fn=lambda x, y: 0.78, z_bot_fn=lambda x, y, zt: 0.25, mat_index=27)
    # Waterfront brushed-steel promenade railing + stepped timber seating benches (ref_d1_01 foreground!)
    for gi in range(len(gab_pts) - 1):
        p0g, p1g = gab_pts[gi], gab_pts[gi + 1]
        _add_strut(bm_hero_e, (p0g[0], p0g[1] - 1.8, 0.38), (p0g[0], p0g[1] - 1.8, 1.44), radius=0.055, segments=4, mat_index=14)
        _add_strut(bm_hero_e, (p0g[0], p0g[1] - 1.8, 1.42), (p1g[0], p1g[1] - 1.8, 1.42), radius=0.055, segments=4, mat_index=14)
        _add_strut(bm_hero_e, (p0g[0], p0g[1] - 1.8, 0.92), (p1g[0], p1g[1] - 1.8, 0.92), radius=0.035, segments=4, mat_index=14)
        if gi % 2 == 0:
            _add_box_prim(bm_hero_e, (0.5 * (p0g[0] + p1g[0]), 0.5 * (p0g[1] + p1g[1]) + 1.2, 0.86), (3.6, 0.92, 0.42), yaw=0.0, mat_index=23)
    # 2 Iconic Circular Metal Ring Swings (`ref_d1_01` bottom-right!)
    for sw_x, sw_y in ((2046.0, -624.5), (2054.5, -623.0)):
        _add_box_prim(bm_hero_e, (sw_x, sw_y, 0.44), (3.8, 2.4, 0.14), yaw=0.12, mat_index=23)
        n_rg = 16
        r_ring = 1.65
        for rki in range(n_rg):
            a0r = 2.0 * math.pi * rki / n_rg
            a1r = 2.0 * math.pi * ((rki + 1) % n_rg) / n_rg
            _add_strut(bm_hero_e, (sw_x + r_ring * math.cos(a0r), sw_y, 0.48 + r_ring + r_ring * math.sin(a0r)),
                       (sw_x + r_ring * math.cos(a1r), sw_y, 0.48 + r_ring + r_ring * math.sin(a1r)), radius=0.075, segments=5, mat_index=14)
        _add_box_prim(bm_hero_e, (sw_x, sw_y, 1.05), (1.15, 0.52, 0.10), yaw=0.0, mat_index=23)
    # 8 Sculptural Gull-Wing Dark-Steel Streetlamps (`ref_d1_01`!)
    for gx_l, gy_l in (
        (1962.0, -627.0), (1988.0, -631.0), (2016.0, -632.0), (2042.0, -630.0),
        (2068.0, -626.0), (2088.0, -619.0), (1998.0, -593.0), (2054.0, -592.0),
    ):
        _add_strut(bm_hero_e, (gx_l, gy_l, 0.36), (gx_l, gy_l, 5.45), radius=0.11, r_top=0.075, segments=6, mat_index=3)
        # Sculptural twin cantilevered angled V-wing gull arms + tension rods (ref_d1_01!)
        for sg_v in (-1.0, 1.0):
            p_tip = (gx_l + sg_v * 2.35, gy_l + sg_v * 0.45, 6.25 if sg_v > 0 else 5.85)
            _add_strut(bm_hero_e, (gx_l, gy_l, 5.15), p_tip, radius=0.065, r_top=0.045, segments=5, mat_index=3)
            _add_strut(bm_hero_e, (gx_l, gy_l, 4.35), (gx_l + sg_v * 1.45, gy_l + sg_v * 0.28, 5.65), radius=0.032, segments=4, mat_index=3)
            _add_box_prim(bm_hero_e, (p_tip[0], p_tip[1], p_tip[2] - 0.10), (0.58, 0.26, 0.10), yaw=0.18, mat_index=13)

    # 3) Helper to Build Authentic 13-Story Nested Curved Crescent Buildings («Мистраль», «Бриз», «Норте», ref_d1_01..03b!)
    def _build_trivetra_crescent(c_name, x0_c, x1_c, y_mid_c, sag_y, depth_c, h_c, n_bays, has_west_prow, style_mode):
        """Builds a 13-story curved residential crescent w/ 3+5+3 ivory porcelain mega-grid, sage/greige/charcoal accents, recessed panoramic loggias & dark roof penthouses."""
        n_seg_c = n_bays
        z_plinth = 3.55
        fl_h = (h_c - z_plinth) / 12.0  # 13 total stories (plinth + 12 upper)
        # Spine polyline curving smoothly concave toward South waterfront (-Y)
        spine = []
        for si in range(n_seg_c + 1):
            u = si / n_seg_c
            xs = x0_c + (x1_c - x0_c) * u
            ys = y_mid_c + sag_y * (4.0 * u * (1.0 - u))  # Concave curve bowing gently North in center (ref_d1_01/03!)
            spine.append((xs, ys))

        def _seg_frame(idx_s):
            p0s = spine[max(0, idx_s - 1)]
            p1s = spine[min(n_seg_c, idx_s + 1)]
            tx, ty = p1s[0] - p0s[0], p1s[1] - p0s[1]
            tl = max(1e-4, math.hypot(tx, ty))
            nx, ny = -ty / tl, tx / tl  # +normal = North (inland), -normal = South (waterfront!)
            return tx / tl, ty / tl, nx, ny, math.atan2(ty, tx)

        # Recessed panoramic glass core along curved spine (inset 0.65m inside proud porcelain mega-grid!)
        hw_glass = depth_c * 0.5 - 0.65
        hw_outer = depth_c * 0.5
        # Build smooth closed curved ground plinth (dark charcoal-grey, Z=-0.4..3.55m), recessed glass body & dark membrane roof!
        poly_outer_s, poly_outer_n = [], []
        poly_glass_s, poly_glass_n = [], []
        for si in range(n_seg_c + 1):
            tx, ty, nx, ny, _ = _seg_frame(si)
            sx, sy = spine[si]
            poly_outer_s.append((sx - nx * hw_outer, sy - ny * hw_outer))
            poly_outer_n.append((sx + nx * hw_outer, sy + ny * hw_outer))
            poly_glass_s.append((sx - nx * hw_glass, sy - ny * hw_glass))
            poly_glass_n.append((sx + nx * hw_glass, sy + ny * hw_glass))
        # Optional rounded semicircular Western Prow on «Мистраль» (`ref_d1_01/02` left!)
        prow_pts_outer, prow_pts_glass = [], []
        if has_west_prow:
            tx0, ty0, nx0, ny0, _ = _seg_frame(0)
            px0, py0 = spine[0]
            for pk in range(1, 7):
                ap = math.pi * (pk / 7.0)
                dxp = -math.sin(ap) * tx0 + math.cos(ap) * nx0
                dyp = -math.sin(ap) * ty0 + math.cos(ap) * ny0
                prow_pts_outer.append((px0 + dxp * hw_outer, py0 + dyp * hw_outer))
                prow_pts_glass.append((px0 + dxp * hw_glass, py0 + dyp * hw_glass))

        ring_outer = poly_outer_s + list(reversed(poly_outer_n)) + prow_pts_outer
        ring_glass = poly_glass_s + list(reversed(poly_glass_n)) + prow_pts_glass
        # Ground dark plinth (Z=-0.4..3.55m) + recessed reflective panoramic glass shell (Z=3.5..h_c) + dark charcoal roof membrane (ref_d1_03!)
        _add_polygon_prism(bm_hero_e, ring_outer, -0.4, z_plinth, wall_mat_idx=28, top_mat_idx=24)
        _add_polygon_prism(bm_hero_e, ring_glass, z_plinth - 0.1, h_c, wall_mat_idx=0, top_mat_idx=28)
        # Ivory parapet coping ring crowning dark charcoal flat roof (`ref_d1_03`!)
        _add_roof_parapet_ring(bm_hero_e, ring_outer, h_c, height=0.95, thickness=0.72, mat_index=24)

        # Iconic 3 + 5 + 3 Warm Cream-Ivory Porcelain Mega-Grid Super-Beams (`trivetra_ivory_porcelain`, ref_d1_01!)
        # Bold mega-band levels: base (z_plinth), recessed belt under/over fl 4 (z_plinth + 3*fl_h & 4*fl_h), fl 9 (z_plinth + 9*fl_h), top (h_c - 0.55)
        for z_mb, h_mb, th_mb in (
            (z_plinth, 0.72, 0.85),
            (z_plinth + 3.0 * fl_h, 0.88, 0.88),
            (z_plinth + 4.0 * fl_h, 0.78, 0.85),
            (z_plinth + 9.0 * fl_h, 0.92, 0.88),
            (h_c - 0.85, 0.85, 0.88),
        ):
            _add_roof_parapet_ring(bm_hero_e, ring_outer, z_mb, height=h_mb, thickness=th_mb, mat_index=24)

        # Vertical Structural Porcelain Mega-Piers + Sage-Green / Greige / Charcoal Accent Piers + Recessed Loggia Guardrails & Mullions!
        for si in range(n_seg_c + 1):
            tx, ty, nx, ny, syaw = _seg_frame(si)
            sx, sy = spine[si]
            # Alternating vertical pier materials matching real «Мистраль» (ivory + sage lower/prow) vs «Бриз»/«Норте» (greige + charcoal + ivory)!
            for face_sgn in (-1.0, 1.0):
                px_f = sx + face_sgn * (hw_outer - 0.22) * nx
                py_f = sy + face_sgn * (hw_outer - 0.22) * ny
                if style_mode == "mistral":
                    # Iconic ivory mega-piers every 2nd bay + muted seafoam sage-green lower/prow accent piers (ref_d1_01/02!)
                    if si % 2 == 0 or si in (0, n_seg_c):
                        _add_box_prim(bm_hero_e, (px_f, py_f, z_plinth + (h_c - z_plinth) * 0.5), (1.28, 0.85, h_c - z_plinth), yaw=syaw, mat_index=24)
                    else:
                        # Lower 3-story sage-green accent piers + slender upper mullions
                        _add_box_prim(bm_hero_e, (px_f, py_f, z_plinth + 1.5 * fl_h), (1.10, 0.78, 3.0 * fl_h), yaw=syaw, mat_index=25)
                        _add_box_prim(bm_hero_e, (px_f, py_f, z_plinth + 6.5 * fl_h), (0.34, 0.65, 9.0 * fl_h), yaw=syaw, mat_index=3)
                else:
                    # «Бриз» & «Норте»: rich taupe-greige + charcoal-graphite end/core wings + crisp ivory grid piers (ref_d1_02/03!)
                    is_dark_wing = (si <= 2 or si >= n_seg_c - 2 or si in (n_seg_c // 2 - 1, n_seg_c // 2))
                    pier_m = 28 if is_dark_wing else (26 if si % 3 == 1 else 24)
                    pier_w = 1.65 if is_dark_wing else 1.25
                    _add_box_prim(bm_hero_e, (px_f, py_f, z_plinth + (h_c - z_plinth) * 0.5), (pier_w, 0.88, h_c - z_plinth), yaw=syaw, mat_index=pier_m)

            # Horizontal floor slab edge, vertical dark-bronze loggia mullions & balcony guardrails + varied evening warm windows across each bay!
            if si < n_seg_c:
                mx_b = 0.5 * (spine[si][0] + spine[si + 1][0])
                my_b = 0.5 * (spine[si][1] + spine[si + 1][1])
                bay_l = math.hypot(spine[si + 1][0] - spine[si][0], spine[si + 1][1] - spine[si][1])
                for face_sgn in (-1.0, 1.0):
                    for m_off in (-0.24, 0.24):
                        mx_m = mx_b + m_off * bay_l * tx + face_sgn * (hw_glass + 0.14) * nx
                        my_m = my_b + m_off * bay_l * ty + face_sgn * (hw_glass + 0.14) * ny
                        _add_strut(bm_hero_e, (mx_m, my_m, z_plinth), (mx_m, my_m, h_c), radius=0.075, segments=4, mat_index=3)
                for fl_k in range(1, 12):
                    z_fk = z_plinth + fl_k * fl_h
                    for face_sgn in (-1.0, 1.0):
                        bx_g = mx_b + face_sgn * (hw_glass + 0.16) * nx
                        by_g = my_b + face_sgn * (hw_glass + 0.16) * ny
                        _add_box_prim(bm_hero_e, (bx_g, by_g, z_fk + 0.12), (bay_l * 0.88, 0.24, 0.22), yaw=syaw, mat_index=3)
                        _add_box_prim(bm_hero_e, (bx_g, by_g, z_fk + 1.05), (bay_l * 0.86, 0.10, 0.08), yaw=syaw, mat_index=3)
                        # Varied warm evening apartment interior glow accents (f=1380!)
                        if _det_hash(mx_b + fl_k * 3.1, my_b + face_sgn * 5.7, salt=291) > 0.74:
                            _add_box_prim(bm_hero_e, (mx_b + face_sgn * (hw_glass - 0.10) * nx, my_b + face_sgn * (hw_glass - 0.10) * ny, z_fk + fl_h * 0.52),
                                          (bay_l * 0.62, 0.14, fl_h * 0.58), yaw=syaw, mat_index=4)

        # Rounded Western Prow Sage-Green Accent Piers on «Мистраль» (`ref_d1_01/02`!)
        if has_west_prow:
            for pi_w, (wx_p, wy_p) in enumerate(prow_pts_outer):
                pm_w = 25 if pi_w % 2 == 1 else 24
                _add_box_prim(bm_hero_e, (wx_p, wy_p, z_plinth + (h_c - z_plinth) * 0.5), (1.05, 0.95, h_c - z_plinth), yaw=0.4 * pi_w, mat_index=pm_w)

        # White/Silver Rooftop Elevator Penthouses & HVAC Vent Hoods marching along dark roof (`ref_d1_03`!)
        for ph_i in range(4):
            idx_ph = max(1, min(n_seg_c - 1, int((0.15 + 0.23 * ph_i) * n_seg_c)))
            _, _, _, _, pyaw_c = _seg_frame(idx_ph)
            phx, phy = spine[idx_ph]
            _add_box_prim(bm_hero_e, (phx, phy, h_c + 1.65), (7.8, 5.6, 3.3), yaw=pyaw_c, mat_index=24)
            _add_box_prim(bm_hero_e, (phx, phy, h_c + 3.40), (8.2, 6.0, 0.24), yaw=pyaw_c, mat_index=14)
            _add_disc_prism(bm_hero_e, phx + 5.2, phy, 0.85, 0.85, h_c + 0.2, h_c + 1.45, segments=8, mat_side=14, mat_top=3)

    # Build all 3 iconic nested 13-story crescents («Мистраль», «Бриз», «Норте», ref_d1_01..03b!)
    _build_trivetra_crescent("Mistral", 1974.0, 2076.0, -610.0, sag_y=7.5, depth_c=16.4, h_c=42.6, n_bays=14, has_west_prow=True, style_mode="mistral")
    _build_trivetra_crescent("Briz",    1962.0, 2082.0, -576.0, sag_y=8.5, depth_c=16.8, h_c=43.2, n_bays=15, has_west_prow=False, style_mode="briz")
    _build_trivetra_crescent("Norte",   1954.0, 2088.0, -542.0, sag_y=9.0, depth_c=16.8, h_c=43.6, n_bays=16, has_west_prow=False, style_mode="norte")

    # 4) Striped Grey-and-Cream Curved Multi-Level Eastern Parking Garage (`ref_d1_02` right!)
    pg_x, pg_y, pg_h = 2108.0, -590.0, 22.4
    _add_box_prim(bm_hero_e, (pg_x, pg_y, pg_h * 0.5), (28.0, 44.0, pg_h), yaw=0.06, mat_index=24)
    # 7 Crisp Alternating Charcoal-Grey Ventilated Louver Strips & Warm Cream Bands wrapping the entire parking garage (ref_d1_02!)
    for lv_g in range(7):
        z_lg = 2.0 + lv_g * 3.0
        _add_box_prim(bm_hero_e, (pg_x, pg_y, z_lg), (28.5, 44.5, 1.55), yaw=0.06, mat_index=28)
    _add_box_prim(bm_hero_e, (pg_x, pg_y, pg_h + 0.35), (28.4, 44.4, 0.70), yaw=0.06, mat_index=24)
    _add_box_prim(bm_hero_e, (pg_x, pg_y, pg_h + 0.15), (26.6, 42.6, 0.18), yaw=0.06, mat_index=28)

    # 5) 32 Multi-Branch White-Barked Nordic Silver Birches (`nordic_birch_bark` slot 30!) & Baltic Pines + Shrub Drifts + Parked Cars!
    tv_tree_pts = [
        (1956.0, -622.0), (1972.0, -631.0), (1996.0, -633.0), (2024.0, -633.0), (2064.0, -628.0), (2086.0, -622.0),
        (1966.0, -592.0), (1988.0, -592.0), (2012.0, -592.0), (2044.0, -591.0), (2072.0, -592.0), (2088.0, -594.0),
        (1964.0, -560.0), (1992.0, -558.0), (2022.0, -558.0), (2056.0, -558.0), (2084.0, -560.0),
        (1952.0, -534.0), (1996.0, -526.0), (2042.0, -526.0), (2088.0, -528.0), (2120.0, -616.0),
        (1962.0, -612.0), (1984.0, -624.0), (2008.0, -626.0), (2036.0, -624.0), (2076.0, -618.0),
        (1950.0, -582.0), (1950.0, -552.0), (2094.0, -546.0), (2122.0, -562.0), (2122.0, -536.0),
    ]
    for ti_t, (tx_t, ty_t) in enumerate(tv_tree_pts):
        is_p_tv = (ti_t % 4 == 0)
        _add_organic_foliage_cluster(
            bm_hero_e, tx_t, ty_t, 0.38, _det_hash(tx_t, ty_t, salt=250 + ti_t),
            mode="pine" if is_p_tv else "birch",
            mat_pine=8, mat_birch=9, mat_bark=10 if is_p_tv else 30,
        )
        if ti_t % 3 == 0:
            _add_organic_foliage_cluster(bm_hero_e, tx_t + 3.2, ty_t - 1.8, 0.38, _det_hash(tx_t, ty_t, salt=265 + ti_t), mode="shrub", mat_pine=8, mat_birch=9, mat_bark=10)
    for ci in range(14):
        _add_sculpted_parked_car(
            bm_hero_e, 1958.0 + ci * 10.2, -527.0, 0.38, 0.04,
            mat_body=(11, 12, 34, 35)[ci % 4], mat_glass=0, mat_wheel=31, mat_lamp=13,
            mat_alloy=32, mat_tail=33, mat_trim=3,
        )

    obj_hero_e = _finalize_bmesh_obj(
        bm_hero_e,
        "Mesh_SPB_Hero_Atlantic_And_TriVetra",
        "SPB_Hero_Atlantic_And_TriVetra",
        parent_col,
        [mat_atlantic_blue, mat_louver, mat_travertine, mat_mullion, mat_warm_cove, mat_granite_pave, mat_grass, mat_cream,
         mat_pine, mat_foliage, mat_bark, mat_car_silver, mat_car_cobalt, mat_lamp, mat_silver_roof, mat_granite_dark,
         mat_ac_cream, mat_ac_crown, mat_ac_red, mat_ac_green, mat_ac_beacon, mat_asphalt, mat_ac_paint, mat_wood,
         mat_tv_ivory, mat_tv_sage, mat_tv_greige, mat_tv_gabion, mat_lp_charcoal, mat_terracotta, mat_lp_birch_bark,
         mat_car_tire, mat_car_alloy, mat_car_tail, mat_car_pearl, mat_car_graphite],
        stage=1,
    )

    return [o for o in (obj_plaza, obj_arena, obj_pit, obj_hero_e) if o is not None]


# ==============================================================================
# 1C. OSM URBAN TYPOLOGIES: OLGINO COTTAGES vs PRIMORSKY RESIDENTIAL TOWERS
# ==============================================================================

def _add_pitched_hip_roof(bm, cx, cy, z_eave, bw, bd, ridge_h, yaw, mat_roof, mat_cornice=None, mansard_flat=False):
    """
    O(1) direct BMesh St. Petersburg standing-seam pitched hip or mansard roof.
    Overhangs wall footprint by +0.55m with optional cornice band; zero bmesh.ops overhead.
    """
    ca, sa = math.cos(yaw), math.sin(yaw)
    hw = bw * 0.5 + 0.55
    hd = bd * 0.5 + 0.55

    def _pt(lu, lv, lz):
        return bm.verts.new((cx + lu * ca - lv * sa, cy + lu * sa + lv * ca, lz))

    if mat_cornice is not None:
        _add_box_prim(bm, (cx, cy, z_eave - 0.18), (bw + 0.85, bd + 0.85, 0.42), yaw=yaw, mat_index=mat_cornice)

    vb = [_pt(-hw, -hd, z_eave), _pt(hw, -hd, z_eave), _pt(hw, hd, z_eave), _pt(-hw, hd, z_eave)]
    if mansard_flat:
        tw = max(1.8, bw * 0.34)
        td = max(1.6, bd * 0.34)
        vt = [_pt(-tw, -td, z_eave + ridge_h), _pt(tw, -td, z_eave + ridge_h),
              _pt(tw, td, z_eave + ridge_h), _pt(-tw, td, z_eave + ridge_h)]
        for i in range(4):
            ni = (i + 1) % 4
            try:
                f = bm.faces.new((vb[i], vb[ni], vt[ni], vt[i]))
                f.material_index = mat_roof
            except ValueError:
                pass
        try:
            ft = bm.faces.new(vt)
            ft.material_index = mat_roof
        except ValueError:
            pass
    else:
        # True hipped ridge along longer local axis
        if bw >= bd:
            rhw = max(0.8, (bw - bd * 0.72) * 0.5)
            vr0 = _pt(-rhw, 0.0, z_eave + ridge_h)
            vr1 = _pt(rhw, 0.0, z_eave + ridge_h)
            faces = [
                (vb[0], vb[1], vr1, vr0),
                (vb[2], vb[3], vr0, vr1),
                (vb[1], vb[2], vr1),
                (vb[3], vb[0], vr0),
            ]
        else:
            rhd = max(0.8, (bd - bw * 0.72) * 0.5)
            vr0 = _pt(0.0, -rhd, z_eave + ridge_h)
            vr1 = _pt(0.0, rhd, z_eave + ridge_h)
            faces = [
                (vb[1], vb[2], vr1, vr0),
                (vb[3], vb[0], vr0, vr1),
                (vb[0], vb[1], vr0),
                (vb[2], vb[3], vr1),
            ]
        for fv in faces:
            try:
                f = bm.faces.new(fv)
                f.material_index = mat_roof
            except ValueError:
                pass


def _add_spb_modern_tower_block(
    bm, cx, cy, z0, bw, bd, bh, yaw,
    mat_wall, mat_trim, mat_glass, mat_plinth, mat_roof_accent, seed,
    add_balconies=True,
):
    """
    Contemporary St. Petersburg residential/mixed tower (Primorsky, Namyv VO, Komendantsky):
    dark commercial plinth, shaft, projecting glazed balcony/loggia vertical ribs,
    3D roof parapet crown, stepped setback penthouse OR sloped mansard crown & HVAC/mast.
    """
    ca, sa = math.cos(yaw), math.sin(yaw)

    # 1. Ground commercial plinth
    if bh >= 20.0:
        pl_h = 4.6 if bh < 42.0 else 5.8
        _add_box_prim(bm, (cx, cy, z0 + pl_h * 0.5), (bw + 0.70, bd + 0.70, pl_h), yaw=yaw, mat_index=mat_plinth)
        _add_box_prim(bm, (cx, cy, z0 + pl_h + 0.22), (bw + 1.05, bd + 1.05, 0.44), yaw=yaw, mat_index=mat_trim)

    # 2. Main residential tower shaft
    _add_box_prim(bm, (cx, cy, z0 + bh * 0.5), (bw, bd, bh), yaw=yaw, mat_index=mat_wall)

    # 3. 3D Roof parapet coping rim (eliminates flat cardboard silhouette)
    _add_box_prim(bm, (cx, cy, z0 + bh + 0.55), (bw + 0.55, bd + 0.55, 1.10), yaw=yaw, mat_index=mat_trim)
    _add_box_prim(bm, (cx, cy, z0 + bh + 0.92), (max(2.0, bw - 0.8), max(2.0, bd - 0.8), 0.36), yaw=yaw, mat_index=mat_trim)

    # 4. Mid-height horizontal architectural cornice belt on taller towers
    if bh >= 40.0:
        z_belt = z0 + bh * (0.68 if seed > 0.5 else 0.54)
        _add_box_prim(bm, (cx, cy, z_belt), (bw + 0.65, bd + 0.65, 0.48), yaw=yaw, mat_index=mat_trim)

    # 5. Projecting vertical glazed balcony / loggia bays along main facades
    if add_balconies and bh >= 24.0 and bw >= 20.0:
        n_bays = 3 if bw >= 44.0 else 2
        bay_w = min(6.2, bw * 0.19)
        bay_h = max(8.0, bh - 7.5)
        z_bay = z0 + 5.8 + bay_h * 0.5
        for side_v in (-1.0, 1.0):
            for bi in range(n_bays):
                fu = 0.0 if n_bays == 1 else (-0.30 + 0.60 * (bi / (n_bays - 1)))
                lu = fu * bw
                lv = side_v * (bd * 0.5 + 0.46)
                bx = cx + lu * ca - lv * sa
                by = cy + lu * sa + lv * ca
                _add_box_prim(bm, (bx, by, z_bay), (bay_w, 0.92, bay_h), yaw=yaw, mat_index=mat_glass)
                _add_box_prim(bm, (bx, by, z0 + 5.8 + bay_h + 0.25), (bay_w + 0.35, 1.15, 0.50), yaw=yaw, mat_index=mat_trim)

    # 6. Varied Roofline Crown: sloped mansard (~26%), stepped penthouse (~52%), or twin HVAC + mast (~22%)
    z_top = z0 + bh + 1.05
    if seed < 0.26 and bw >= 16.0 and bd >= 11.0:
        _add_pitched_hip_roof(bm, cx, cy, z_top, bw * 0.86, bd * 0.86, 3.4 + 2.2 * seed, yaw, mat_roof_accent, mansard_flat=True)
    elif seed < 0.78 and bw >= 14.0 and bd >= 10.0:
        ph_w = bw * (0.56 + 0.16 * ((seed * 7.3) % 1.0))
        ph_d = bd * (0.60 + 0.14 * ((seed * 5.1) % 1.0))
        ph_h = 3.8 + 3.6 * ((seed * 3.7) % 1.0)
        off_u = (seed - 0.52) * bw * 0.22
        px = cx + off_u * ca
        py = cy + off_u * sa
        _add_box_prim(bm, (px, py, z_top + ph_h * 0.5), (ph_w, ph_d, ph_h), yaw=yaw, mat_index=mat_wall)
        _add_box_prim(bm, (px, py, z_top + ph_h + 0.28), (ph_w + 0.50, ph_d + 0.50, 0.56), yaw=yaw, mat_index=mat_trim)
        _add_box_prim(bm, (px, py, z_top + ph_h + 1.55), (min(6.0, ph_w * 0.38), min(4.4, ph_d * 0.42), 2.1), yaw=yaw, mat_index=mat_trim)
        if bh >= 62.0:
            _add_strut(bm, (px, py, z_top + ph_h + 2.5), (px, py, z_top + ph_h + 9.0), radius=0.14, segments=4, mat_index=mat_trim, r_top=0.04)
    else:
        _add_box_prim(bm, (cx, cy, z_top + 1.45), (min(8.0, bw * 0.32), min(5.4, bd * 0.36), 2.9), yaw=yaw, mat_index=mat_trim)
        if bw >= 34.0:
            hx = cx + bw * 0.26 * ca
            hy = cy + bw * 0.26 * sa
            _add_box_prim(bm, (hx, hy, z_top + 1.05), (5.2, 3.8, 2.1), yaw=yaw, mat_index=mat_trim)


def _build_osm_typology_districts(parent_col, mats, osm_data, z_sampler):
    """
    Splits and upgrades all ~2,594 OSM buildings into authentic regional St. Petersburg typologies:
    - SPB_Olgino_Lakhta_Cottages: strictly 1-2 story (<= 8.8m ridge) pitched-roof Russian dachas/cottages.
    - SPB_Olgino_LowRise_Commercial: 1-2 story retail/utility sheds along Primorskoye Shosse (<= 8.6m).
    - SPB_Primorsky_Residential_District: 16-25 story brick & porcelain-panel slabs/towers with
      vertical glazed balcony bays, roof parapets, dark mechanical penthouses, and clustered night flats.
    """
    mat_cot_wall = _resolve_mat(mats, ["house_clapboard_siding", "cottage_wall_wood"], "Fallback_Cottage_Wall", (0.56, 0.44, 0.30, 1.0), roughness=0.72)
    mat_cot_roof = _resolve_mat(mats, ["cottage_roof_slate"], "Fallback_Cottage_Roof", (0.20, 0.12, 0.09, 1.0), metallic=0.25, roughness=0.45)
    mat_cot_win = _resolve_mat(mats, ["olgino_window_warm", "kz2_curtain_wall"], "Fallback_Olgino_Window", (0.04, 0.07, 0.12, 1.0), metallic=0.25, roughness=0.04, emission_color=(1.0, 0.78, 0.44, 1.0), emission_strength=0.0)
    mat_mullion = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Trim_Dark", (0.12, 0.13, 0.15, 1.0), metallic=0.75, roughness=0.35)
    mat_silver = _resolve_mat(mats, ["aluminum_louver", "brushed_stainless"], "Fallback_Silver_Trim", (0.44, 0.47, 0.51, 1.0), metallic=0.75, roughness=0.32)
    mat_warm_cove = _resolve_mat(mats, ["waterfront_step_cove_led", "plaza_warm_led"], "Fallback_Canopy_LED", (1.0, 0.80, 0.48, 1.0), emission_color=(1.0, 0.74, 0.36, 1.0), emission_strength=0.0)

    mat_brick = _resolve_mat(mats, ["primorsky_brick_warm"], "Fallback_Primorsky_Brick", (0.48, 0.24, 0.16, 1.0), roughness=0.76)
    mat_cream = _resolve_mat(mats, ["primorsky_porcelain_cream"], "Fallback_Primorsky_Cream", (0.66, 0.62, 0.54, 1.0), roughness=0.44)
    mat_grey = _resolve_mat(mats, ["primorsky_porcelain_grey"], "Fallback_Primorsky_Grey", (0.36, 0.39, 0.43, 1.0), roughness=0.44)
    mat_office = _resolve_mat(mats, ["kz2_curtain_wall", "mfb_interior"], "Fallback_Primorsky_Office", (0.05, 0.10, 0.18, 1.0), metallic=0.38, roughness=0.06)
    mat_granite = _resolve_mat(mats, ["waterfront_granite", "promenade_granite"], "Fallback_Plinth_Granite", (0.28, 0.28, 0.29, 1.0), roughness=0.68)
    mat_travertine = _resolve_mat(mats, ["travertine_warm", "east_pavilion_stone"], "Fallback_Krestovsky_Travertine", (0.58, 0.54, 0.47, 1.0), roughness=0.48)
    mat_pav_stone = _resolve_mat(mats, ["east_pavilion_stone", "waterfront_granite"], "Fallback_Foreground_Stone", (0.42, 0.43, 0.45, 1.0), roughness=0.55)
    mat_grass = _resolve_mat(mats, ["terrain_biome_grass", "promenade_lawn"], "Fallback_District_Grass", (0.14, 0.26, 0.10, 1.0), roughness=0.86)
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_District_Asphalt", (0.10, 0.10, 0.11, 1.0), roughness=0.78)
    mat_fence = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_Cottage_Fence", (0.36, 0.24, 0.14, 1.0), roughness=0.72)
    mat_cot_door = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_Cottage_Door", (0.30, 0.19, 0.11, 1.0), roughness=0.66)
    mat_urb_gnd = _resolve_mat(mats, ["urban_ground_distant"], "Mat_SPB_Urban_Ground_Distant", (0.24, 0.24, 0.23, 1.0), roughness=0.88, emission_strength=0.0)
    mat_pine = _resolve_mat(mats, ["baltic_pine_foliage"], "Fallback_District_Pine", (0.06, 0.15, 0.07, 1.0), roughness=0.82)
    mat_birch = _resolve_mat(mats, ["baltic_birch_foliage"], "Fallback_District_Birch", (0.12, 0.24, 0.09, 1.0), roughness=0.78)
    mat_bark = _resolve_mat(mats, ["tree_trunk_bark"], "Fallback_District_Bark", (0.20, 0.14, 0.10, 1.0), roughness=0.90)
    mat_playground = _resolve_mat(mats, ["courtyard_playground_warm", "visitor_wood_slat"], "Fallback_Courtyard_Playground", (0.78, 0.42, 0.14, 1.0), roughness=0.58)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_District_Lamp", (1.0, 0.80, 0.42, 1.0), emission_color=(1.0, 0.72, 0.28, 1.0), emission_strength=12.0)
    mat_car_silver = _resolve_mat(None, [], "Mat_District_Car_Silver", (0.64, 0.67, 0.72, 1.0), metallic=0.78, roughness=0.20)
    mat_car_cobalt = _resolve_mat(None, [], "Mat_District_Car_Cobalt", (0.07, 0.16, 0.38, 1.0), metallic=0.68, roughness=0.20)
    mat_car_pearl = _resolve_mat(None, [], "Mat_District_Car_PearlWhite", (0.76, 0.77, 0.79, 1.0), metallic=0.32, roughness=0.18)
    mat_car_tire = _resolve_mat(mats, ["car_rubber_tire", "mullion"], "Fallback_District_CarTire", (0.04, 0.045, 0.05, 1.0), roughness=0.84)
    mat_car_alloy = _resolve_mat(mats, ["car_alloy_wheel", "brushed_stainless"], "Fallback_District_CarAlloy", (0.68, 0.70, 0.74, 1.0), metallic=0.92, roughness=0.20)
    mat_car_tail = _resolve_mat(mats, ["car_taillight_red", "aviation_red"], "Fallback_District_CarTailRed", (0.68, 0.04, 0.06, 1.0), roughness=0.08, emission_color=(0.82, 0.04, 0.05, 1.0), emission_strength=0.45)
    mat_greenhouse = _resolve_mat(mats, ["begovaya_metro_glass", "kz2_curtain_wall"], "Fallback_Olgino_Greenhouse", (0.72, 0.86, 0.88, 1.0), metallic=0.10, roughness=0.08)
    mat_epdm_red = _resolve_mat(mats, ["courtyard_epdm_red", "yakhtenny_red_bikelane"], "Fallback_Yard_EPDM_Red", (0.64, 0.24, 0.18, 1.0), roughness=0.80)
    mat_epdm_green = _resolve_mat(mats, ["courtyard_epdm_green"], "Fallback_Yard_EPDM_Green", (0.16, 0.40, 0.24, 1.0), roughness=0.80)
    mat_merc_blue_led = _resolve_mat(mats, ["flagpier_blue_led", "gazprom_arena_glow"], "Fallback_Merc_BlueLED", (0.10, 0.44, 1.0, 1.0), roughness=0.22, emission_color=(0.12, 0.48, 1.0, 1.0), emission_strength=5.2)
    mat_road_paint = _resolve_mat(mats, ["road_marking_white"], "Fallback_Yard_LineWhite", (0.90, 0.90, 0.88, 1.0), roughness=0.62)
    mat_skylight_glass = _resolve_mat(mats, ["piterland_etfe_pillow", "begovaya_metro_glass", "kz2_curtain_wall"], "Fallback_Mall_Skylight", (0.76, 0.84, 0.90, 1.0), roughness=0.14)
    mat_roof_green = _resolve_mat(mats, ["spb_roof_zinc_green", "cottage_roof_slate"], "Fallback_SPB_Roof_Green", (0.14, 0.20, 0.18, 1.0), metallic=0.28, roughness=0.48)
    mat_roof_terra = _resolve_mat(mats, ["spb_roof_terracotta_slate", "cottage_roof_slate"], "Fallback_SPB_Roof_Terra", (0.24, 0.16, 0.14, 1.0), metallic=0.22, roughness=0.52)

    bm_cottages = bmesh.new()
    bm_olg_comm = bmesh.new()
    bm_olg_plots = bmesh.new()  # 3D fenced garden plots + lawns + village lanes
    bm_primorsky = bmesh.new()
    bm_prim_drives = bmesh.new()  # 3D courtyard driveways + green lawns around Primorsky complexes

    # Deduplicate overlapping OSM way/* + rel/* building footprints in Primorsky
    seen_footprints = {}
    raw_buildings = osm_data.get("buildings", [])

    # Sort so explicit height/levels entries & relations win deduplication over untagged shells
    def _bldg_priority(b):
        has_h = 1 if (b.get("height_m") is not None or b.get("levels") is not None) else 0
        try:
            hv = float(b.get("height_m") or 0.0)
        except Exception:
            hv = 0.0
        return (-has_h, -hv)

    cottage_count = 0
    comm_count = 0
    primorsky_count = 0

    for b in sorted(raw_buildings, key=_bldg_priority):
        b_id = str(b.get("osm_id") or "")
        if b_id in PENINSULA_KZ2_EXCLUDED_IDS or b_id in HERO_LANDMARK_EXCLUDED_IDS:
            continue

        pts = _clean_ring(b.get("outer_xy") or [])
        if len(pts) < 3:
            continue

        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)

        if _in_peninsula_kz2_zone(cx, cy):
            continue
        # Exclude TPK / Novaya Lakhta TPU / Primorskoye Shosse corridor handled by peninsula_paving
        if -650.0 <= cx <= 80.0 and 100.0 <= cy <= 345.0:
            continue

        b_name = str(b.get("name") or "")
        b_kind = str(b.get("kind") or b.get("building") or "").lower()
        if b_kind in ("construction", "proposed"):
            continue

        # Exclude Gazprom Arena, Metro Zenit surface pavilions + forecourt plaza & Piterland surroundings
        if math.hypot(cx - GAZPROM_ARENA_CENTER[0], cy - GAZPROM_ARENA_CENTER[1]) < 340.0:
            continue
        xs_b = [p[0] for p in pts]
        ys_b = [p[1] for p in pts]
        if max(xs_b) >= 1835.0 and min(xs_b) <= 1935.0 and max(ys_b) >= -1795.0 and min(ys_b) <= -1555.0:
            continue
        if math.hypot(cx - PITERLAND_DOME_CENTER[0], cy - PITERLAND_DOME_CENTER[1]) < 148.0:
            continue
        # Exclude offshore Gulf water area south of Park 300-letiya shoreline
        if 520.0 <= cx <= 1720.0 and cy < -380.0 and (
            math.hypot(cx - 579.7, cy - (-414.0)) < 45.0
            or math.hypot(cx - 833.2, cy - (-696.7)) < 45.0
            or math.hypot(cx - 1447.0, cy - (-914.5)) < 45.0
            or math.hypot(cx - 1671.9, cy - (-825.0)) < 45.0
        ):
            continue

        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        span_x = max(xs) - min(xs)
        span_y = max(ys) - min(ys)
        max_span = max(span_x, span_y)

        # Deduplicate exact coplanar OSM building footprints
        fp_key = (int(round(cx * 0.5)), int(round(cy * 0.5)), int(round(span_x * 0.5)), int(round(span_y * 0.5)))
        if fp_key in seen_footprints:
            continue
        seen_footprints[fp_key] = True

        seed = _det_hash(cx, cy, salt=7)
        z_gnd = _ground_z_at(cx, cy, z_sampler)
        z0 = z_gnd - 0.35

        # --- BRANCH A: OLGINO & HISTORIC LAKHTA VILLAGE (STRICT 1-2 STORY CAP!) ---
        if _is_olgino_or_lakhta_cottage_zone(cx, cy):
            olgino_exc = ((-1486.2, 723.6), (-1695.4, 798.7), (-1755.9, 1525.3))
            is_exc = any(math.hypot(cx - ex, cy - ey) <= 25.0 for ex, ey in olgino_exc)
            is_comm = (
                b_kind in ("retail", "commercial", "industrial", "warehouse", "service", "garages", "office", "school", "fire_station", "water_tower", "dormitory")
                or max_span > 32.0
                or any(w in b_name.lower() for w in ("гарден", "склад", "администрац", "школа", "тк ", "магазин", "аура", "electra", "rumax"))
            )
            if is_comm:
                # Low-rise commercial/utility sheds along Primorskoye Shosse (strictly <= 8.4m unless 3 surveyed exceptions)
                raw_h = b.get("height_m")
                try:
                    h_comm = float(raw_h) if raw_h is not None else (6.6 if max_span > 35.0 else 4.8)
                except Exception:
                    h_comm = 5.4
                h_comm = max(3.6, min(24.0 if is_exc else 8.2, h_comm))
                w_idx = 0 if seed < 0.55 else 1
                if _add_polygon_prism(bm_olg_comm, pts, z0, z0 + h_comm, wall_mat_idx=w_idx, top_mat_idx=2):
                    _add_roof_parapet_ring(bm_olg_comm, pts, z0 + h_comm, height=0.50, thickness=0.40, mat_index=2)
                    if math.hypot(cx, cy) <= 2150.0:
                        obb_oc = _oriented_bbox(pts)
                        if obb_oc:
                            ocx, ocy, oux, ouy, ovx, ovy, olu, olv = obb_oc
                            oyaw = math.atan2(ouy, oux)
                            for sv_o in (-1.0, 1.0):
                                _add_box_prim(bm_olg_comm, (ocx + sv_o * (olv * 0.5 + 0.10) * ovx, ocy + sv_o * (olv * 0.5 + 0.10) * ovy, z0 + min(3.4, h_comm * 0.55)), (min(16.0, olu * 0.65), 0.22, min(2.6, h_comm * 0.52)), yaw=oyaw, mat_index=3)
                                _add_box_prim(bm_olg_comm, (ocx + sv_o * (olv * 0.5 + 0.85) * ovx, ocy + sv_o * (olv * 0.5 + 0.85) * ovy, z0 + min(4.2, h_comm * 0.72)), (min(8.0, olu * 0.35), 1.6, 0.22), yaw=oyaw, mat_index=4)
                            _add_box_prim(bm_olg_comm, (ocx, ocy, z0 + h_comm + 0.75), (min(4.2, olu * 0.28), min(3.0, olv * 0.28), 1.4), yaw=oyaw, mat_index=4)
                    comm_count += 1
            else:
                # Authentic 1-2 story pitched-roof Russian dacha / cottage (ridge strictly <= 8.2m above z0!)
                wall_h = 3.2 + 2.3 * seed  # 3.2m (1-story) to 5.5m (2-story)
                short_s = max(3.0, min(span_x, span_y))
                ridge_h = min(2.4, max(1.20, short_s * 0.27))
                is_near_cot = (math.hypot(cx, cy) <= 2150.0)
                if _add_pitched_cottage(
                    bm_cottages, pts, z0, wall_h, ridge_h,
                    wall_mat_idx=0, roof_mat_idx=1, trim_mat_idx=2, seed=seed,
                    win_mat_idx=3, plinth_mat_idx=4, chimney_mat_idx=5, door_mat_idx=6,
                    is_near_2km=is_near_cot,
                ):
                    cottage_count += 1
                    # 3D Fenced Garden Plot (`участок с забором, газоном и дорожкой`)
                    obb_c = _oriented_bbox(pts)
                    if obb_c:
                        ccx, ccy, cux, cuy, cvx, cvy, clu, clv = obb_c
                        cyaw = math.atan2(cuy, cux)
                        plot_u = min(28.0, clu + 10.5)
                        plot_v = min(26.0, clv + 10.5)
                        # Grass garden lawn pad + stone garden path from street to porch
                        _add_box_prim(bm_olg_plots, (ccx, ccy, z_gnd + 0.03), (plot_u, plot_v, 0.18), yaw=cyaw, mat_index=0)
                        front_s = 1.0 if seed < 0.5 else -1.0
                        _add_box_prim(
                            bm_olg_plots,
                            (ccx + front_s * (clv * 0.5 + 2.7) * cvx, ccy + front_s * (clv * 0.5 + 2.7) * cvy, z_gnd + 0.08),
                            (1.6, max(2.2, (plot_v - clv) * 0.48), 0.14), yaw=cyaw, mat_index=3,
                        )
                        # 3D perimeter fence panels (left, right, back, and split front with gate opening)
                        _add_box_prim(bm_olg_plots, (ccx - (plot_u * 0.5) * cux, ccy - (plot_u * 0.5) * cuy, z_gnd + 0.55), (0.18, plot_v, 1.10), yaw=cyaw, mat_index=1)
                        _add_box_prim(bm_olg_plots, (ccx + (plot_u * 0.5) * cux, ccy + (plot_u * 0.5) * cuy, z_gnd + 0.55), (0.18, plot_v, 1.10), yaw=cyaw, mat_index=1)
                        _add_box_prim(bm_olg_plots, (ccx - front_s * (plot_v * 0.5) * cvx, ccy - front_s * (plot_v * 0.5) * cvy, z_gnd + 0.55), (plot_u, 0.18, 1.10), yaw=cyaw, mat_index=1)
                        wing_w = max(2.0, (plot_u - 3.2) * 0.5)
                        for s_g in (-1.0, 1.0):
                            gx_f = ccx + front_s * (plot_v * 0.5) * cvx + s_g * (1.6 + wing_w * 0.5) * cux
                            gy_f = ccy + front_s * (plot_v * 0.5) * cvy + s_g * (1.6 + wing_w * 0.5) * cuy
                            _add_box_prim(bm_olg_plots, (gx_f, gy_f, z_gnd + 0.55), (wing_w, 0.18, 1.10), yaw=cyaw, mat_index=1)
                        # Corner timber fence posts + gate pillars
                        for su_p in (-0.5, 0.5):
                            for sv_p in (-0.5, 0.5):
                                _add_box_prim(bm_olg_plots, (ccx + su_p * plot_u * cux + sv_p * plot_v * cvx, ccy + su_p * plot_u * cuy + sv_p * plot_v * cvy, z_gnd + 0.65), (0.24, 0.24, 1.32), yaw=cyaw, mat_index=1)
                        # Compact orchard/garden tree (<= 6.5m tall), garden flowerbeds, greenhouse/shed & driveway (R <= 2000m)
                        if is_near_cot:
                            # Raised garden flowerbeds flanking the front walk
                            for fb_s in (-1.0, 1.0):
                                fbx = ccx + fb_s * 2.4 * cux + front_s * (clv * 0.5 + 1.9) * cvx
                                fby = ccy + fb_s * 2.4 * cuy + front_s * (clv * 0.5 + 1.9) * cvy
                                _add_box_prim(bm_olg_plots, (fbx, fby, z_gnd + 0.18), (2.2, 1.15, 0.26), yaw=cyaw, mat_index=1)
                                _add_box_prim(bm_olg_plots, (fbx, fby, z_gnd + 0.34), (1.9, 0.85, 0.16), yaw=cyaw, mat_index=13)
                            # Residential driveway apron + occasional parked family car inside front gate
                            dr_u = (0.30 if seed < 0.6 else -0.30) * plot_u
                            drx = ccx + dr_u * cux + front_s * (plot_v * 0.42) * cvx
                            dry = ccy + dr_u * cuy + front_s * (plot_v * 0.42) * cvy
                            _add_box_prim(bm_olg_plots, (drx, dry, z_gnd + 0.08), (3.1, max(3.6, (plot_v - clv) * 0.45), 0.12), yaw=cyaw, mat_index=2)
                            if _det_hash(ccx, ccy, salt=158) > 0.55:
                                _add_sculpted_parked_car(
                                    bm_olg_plots, drx, dry, z_gnd + 0.10, cyaw + math.pi * 0.5,
                                    mat_body=(8, 9, 17)[int(seed * 3.0) % 3], mat_glass=10, mat_wheel=14, mat_lamp=12,
                                    scale=0.92, mat_alloy=15, mat_tail=16, mat_trim=11,
                                )
                            if seed > 0.35:
                                tx_o = ccx + (0.36 if seed < 0.7 else -0.36) * plot_u * cux - front_s * (0.28 * plot_v) * cvx
                                ty_o = ccy + (0.36 if seed < 0.7 else -0.36) * plot_u * cuy - front_s * (0.28 * plot_v) * cvy
                                _add_strut(bm_olg_plots, (tx_o, ty_o, z_gnd + 0.05), (tx_o, ty_o, z_gnd + 2.3), radius=0.13, segments=5, mat_index=6, r_top=0.065)
                                for gi_t in range(3):
                                    ang_b = seed * 6.28 + gi_t * (2.0 * math.pi / 3.0)
                                    bx_o = tx_o + 0.85 * math.cos(ang_b)
                                    by_o = ty_o + 0.85 * math.sin(ang_b)
                                    _add_strut(bm_olg_plots, (tx_o, ty_o, z_gnd + 1.9), (bx_o, by_o, z_gnd + 3.15), radius=0.06, segments=4, mat_index=6, r_top=0.025)
                                for gi_t in range(9):
                                    ang_t = seed * 6.28 + gi_t * (2.0 * math.pi / 9.0)
                                    r_o = (0.30 if gi_t < 2 else 0.95 + 0.35 * (gi_t % 2))
                                    _add_leaf_bough_spray(
                                        bm_olg_plots,
                                        tx_o + r_o * math.cos(ang_t),
                                        ty_o + r_o * math.sin(ang_t),
                                        z_gnd + (3.85 if gi_t < 2 else 2.85 + 0.42 * (gi_t % 3)),
                                        span=1.05, depth_r=0.92, height_r=0.62,
                                        yaw=ang_t, tilt=-0.18 if gi_t >= 2 else 0.22,
                                        mat_index=5, seed=seed + gi_t * 0.27,
                                    )
                            if _det_hash(ccx, ccy, salt=155) > 0.45:
                                gh_s = -1.0 if seed < 0.7 else 1.0
                                gx_h = ccx + gh_s * (0.32 * plot_u) * cux - front_s * (0.34 * plot_v) * cvx
                                gy_h = ccy + gh_s * (0.32 * plot_u) * cuy - front_s * (0.34 * plot_v) * cvy
                                gh_mat = 7 if _det_hash(ccx, ccy, salt=156) > 0.45 else 1
                                _add_box_prim(bm_olg_plots, (gx_h, gy_h, z_gnd + 0.95), (3.8, 2.2, 1.9), yaw=cyaw, mat_index=gh_mat)
            continue

        # --- BRANCH B: PRIMORSKY RESIDENTIAL & COMMERCIAL DISTRICT (X >= 655) ---
        raw_h = b.get("height_m")
        raw_lvl = b.get("levels")
        h_bldg = None
        if raw_h is not None:
            try:
                h_bldg = float(raw_h)
            except Exception:
                h_bldg = None
        if h_bldg is None and raw_lvl is not None:
            try:
                lv = float(str(raw_lvl).split(";")[0])
                h_bldg = lv * 3.15 + 1.6
            except Exception:
                h_bldg = None

        if h_bldg is None:
            if b_kind in ("service", "garages", "retail", "kiosk", "transportation", "roof") or max_span < 16.0:
                h_bldg = 4.2
            elif b_kind in ("school", "kindergarten"):
                h_bldg = 11.2
            elif cx >= 700.0 and cy >= -360.0 and max_span >= 22.0:
                # Untagged Primorsky residential tower/slab: realistic 16-24 stories (52m - 76m)
                h_bldg = 51.0 + 25.0 * seed
            else:
                h_bldg = 14.5

        # Boost under-tagged 10-12 story Primorsky blocks slightly where real SPCh/Savushkina skyline is 16-25 stories
        if b_kind in ("apartments", "residential", "default") and 33.0 <= h_bldg <= 44.0 and cx >= 950.0 and cy >= -260.0:
            if _det_hash(cx, cy, salt=19) > 0.42:
                h_bldg += 15.0 + 12.0 * seed

        # Deterministic micro-offset prevents coplanar Z-fighting between nested OSM relation parts
        h_bldg = max(3.4, min(115.0, h_bldg)) + (seed - 0.5) * 0.08
        # Clear low utility/corrugated sheds inside Begovaya Metro Plaza & South Metro Avenue
        if (1305.0 <= cx <= 1465.0 and 100.0 <= cy <= 250.0 and h_bldg <= 9.5) or (1335.0 <= cx <= 1430.0 and 30.0 <= cy <= 105.0 and h_bldg <= 9.5):
            continue
        z_top = z0 + h_bldg

        # Material assignment by urban block so neighboring slabs form coherent architectural ensembles
        blk_hash = _det_hash(math.floor(cx / 160.0), math.floor(cy / 160.0), salt=3)
        mix_h = 0.65 * blk_hash + 0.35 * seed
        dist_center = math.hypot(cx, cy)
        is_fg = dist_center < 3200.0
        is_krestovsky_fg = (cx >= 1880.0 and cy <= -950.0)
        is_glass_office = (
            b_kind in ("office", "commercial", "retail")
            or "атлантик" in b_name.lower()
            or "меркурий" in b_name.lower()
            or h_bldg >= 92.0
        )
        # Primorsky mats: [0=brick, 1=cream, 2=grey, 3=office_glass, 4=mullion_roof, 5=granite_plinth, 6=travertine, 7=pav_stone]
        if is_glass_office:
            wall_mat = 3
        elif is_krestovsky_fg and h_bldg < 38.0:
            # Close Krestovsky sports/yacht/pavilion buildings: warm travertine & stone instead of giant window grid
            wall_mat = 6 if seed < 0.65 else 7
        elif is_fg and h_bldg < 18.0:
            wall_mat = 7 if seed < 0.55 else 6
        elif h_bldg < 13.0:
            wall_mat = 1 if seed < 0.6 else 2
        elif mix_h < 0.22:
            wall_mat = 0  # Desaturated Petersburg sand-taupe clinker brick
        elif mix_h < 0.62:
            wall_mat = 1  # Warm pale limestone / ventilated porcelain (with real windows)
        else:
            wall_mat = 2  # Cool concrete grey / slate ventilated porcelain (with real windows)

        is_near_r2km = (dist_center <= 2550.0)
        is_comm_podium = (not is_krestovsky_fg) and (h_bldg < 24.0) and (max_span >= 20.0)
        # Sprint 50: Authentic daylight St. Petersburg light-grey/warm-beige gravel flat roofs (NO pitch-black charcoal roofs!)
        if is_krestovsky_fg:
            top_roof_mat = 7
        elif is_glass_office:
            top_roof_mat = 7 if seed < 0.6 else 2
        elif blk_hash < 0.46:
            top_roof_mat = 7  # Warm pale-grey concrete/gravel flat roof
        elif blk_hash < 0.78:
            top_roof_mat = 6  # Warm sandy-beige travertine/gravel flat roof
        else:
            top_roof_mat = 2  # Cool muted light-slate concrete flat roof
        if not _add_polygon_prism(bm_primorsky, pts, z0, z_top, wall_mat_idx=wall_mat, top_mat_idx=top_roof_mat):
            continue
        primorsky_count += 1

        # Architectural 3D articulation on foreground (h >= 8.5m, r < 3200m) & mid/tall residential buildings (h >= 22m)
        if h_bldg >= (6.5 if is_near_r2km else (8.5 if is_fg else 22.0)):
            # 3D Roof parapet wall + dark coping (eliminates flat cardboard top edges!)
            parapet_mat = 4 if is_krestovsky_fg else wall_mat
            _add_roof_parapet_ring(bm_primorsky, pts, z_top, height=1.05, thickness=0.58, mat_index=parapet_mat)

            # Recessed/projecting vertical glazed balcony/loggia bays & 3D balcony stacks along long facades
            ring = _ensure_ccw(pts)
            n_r = len(ring)
            min_seg_len = 8.5 if is_fg else 20.0
            bay_step = 10.5 if is_fg else 15.5
            for i in range(n_r):
                x0_e, y0_e = ring[i]
                x1_e, y1_e = ring[(i + 1) % n_r]
                seg_l = math.hypot(x1_e - x0_e, y1_e - y0_e)
                if seg_l < min_seg_len:
                    continue
                dx_u = (x1_e - x0_e) / seg_l
                dy_u = (y1_e - y0_e) / seg_l
                # Outward normal for CCW polygon is (dy_u, -dx_u)
                nx_o, ny_o = dy_u, -dx_u
                yaw_e = math.atan2(dy_u, dx_u)
                # Sprint 9 R<=1.65km: 1st/2nd-floor shopfront glazing + vertical mullions + illuminated entry canopies
                if is_near_r2km and (not is_krestovsky_fg) and not (1305.0 <= cx <= 1465.0 and 100.0 <= cy <= 250.0):
                    sf_h = min(7.6, h_bldg * 0.72) if is_comm_podium else 6.4
                    if seg_l >= 10.0:
                        _add_box_prim(bm_primorsky, (0.5 * (x0_e + x1_e) + nx_o * 0.22, 0.5 * (y0_e + y1_e) + ny_o * 0.22, z0 + sf_h * 0.5), (seg_l - 1.2, 0.36, sf_h), yaw=yaw_e, mat_index=3)
                        _add_box_prim(bm_primorsky, (0.5 * (x0_e + x1_e) + nx_o * 0.44, 0.5 * (y0_e + y1_e) + ny_o * 0.44, z0 + sf_h * 0.54), (seg_l - 0.8, 0.16, 0.28), yaw=yaw_e, mat_index=8)
                        n_sfm = max(2, min(14, int(seg_l // 3.8)))
                        for m_i in range(1, n_sfm):
                            tf_m = m_i / n_sfm
                            mx_s = x0_e + (x1_e - x0_e) * tf_m + nx_o * 0.44
                            my_s = y0_e + (y1_e - y0_e) * tf_m + ny_o * 0.44
                            _add_box_prim(bm_primorsky, (mx_s, my_s, z0 + sf_h * 0.5), (0.16, 0.22, sf_h), yaw=yaw_e, mat_index=8)
                        if seg_l >= 16.0:
                            can_w = min(13.0, seg_l * 0.42)
                            cx_c, cy_c = 0.5 * (x0_e + x1_e) + nx_o * 1.45, 0.5 * (y0_e + y1_e) + ny_o * 1.45
                            _add_box_prim(bm_primorsky, (cx_c, cy_c, z0 + min(4.25, sf_h - 0.3)), (can_w, 2.5, 0.28), yaw=yaw_e, mat_index=4)
                            _add_box_prim(bm_primorsky, (cx_c, cy_c, z0 + min(4.06, sf_h - 0.48)), (can_w - 0.6, 2.1, 0.10), yaw=yaw_e, mat_index=9)

                n_bays = max(1, min(8 if is_fg else 6, int(seg_l // bay_step)))
                bay_h = h_bldg - (2.2 if h_bldg < 16.0 else 4.8)
                if bay_h <= 4.2:
                    continue
                bay_w = min(4.2, max(2.8, (seg_l / n_bays) * 0.42))
                for bi in range(n_bays):
                    frac = (bi + 0.5) / n_bays
                    bx = x0_e + (x1_e - x0_e) * frac + nx_o * 0.45
                    by = y0_e + (y1_e - y0_e) * frac + ny_o * 0.45
                    _add_box_prim(
                        bm_primorsky,
                        (bx, by, z0 + (1.4 if h_bldg < 16.0 else 3.2) + bay_h * 0.5),
                        (bay_w, 1.05, bay_h),
                        yaw=yaw_e,
                        mat_index=3,
                    )
                    if is_near_r2km and h_bldg >= 18.0 and (not is_krestovsky_fg):
                        for p_side in (-1.0, 1.0):
                            px_r = bx + p_side * (bay_w * 0.5 + 0.35) * dx_u + nx_o * 0.08
                            py_r = by + p_side * (bay_w * 0.5 + 0.35) * dy_u + ny_o * 0.08
                            _add_box_prim(bm_primorsky, (px_r, py_r, z0 + 3.2 + bay_h * 0.5), (0.62, 1.28, bay_h + 0.6), yaw=yaw_e, mat_index=wall_mat)
                    # Projecting 3D balcony slabs & glass balustrades on close foreground buildings (r < 3200m)
                    if is_fg and seg_l >= 11.5 and h_bldg >= 10.5:
                        balc_step = 3.8 if not is_near_r2km else 6.2
                        z_b = z0 + (6.8 if is_near_r2km else 4.2)
                        balc_cnt = 0
                        while z_b <= z_top - 2.2 and balc_cnt < 9:
                            bx_p = x0_e + (x1_e - x0_e) * frac + nx_o * 1.12
                            by_p = y0_e + (y1_e - y0_e) * frac + ny_o * 1.12
                            _add_box_prim(bm_primorsky, (bx_p, by_p, z_b), (bay_w + 0.45, 1.48, 0.28), yaw=yaw_e, mat_index=7 if is_near_r2km else 5)
                            _add_box_prim(
                                bm_primorsky,
                                (bx_p + nx_o * 0.66, by_p + ny_o * 0.66, z_b + 0.58),
                                (bay_w + 0.38, 0.12, 0.96),
                                yaw=yaw_e,
                                mat_index=3 if is_near_r2km else 4,
                            )
                            if is_near_r2km:
                                _add_box_prim(bm_primorsky, (bx_p + nx_o * 0.66, by_p + ny_o * 0.66, z_b + 1.08), (bay_w + 0.42, 0.18, 0.08), yaw=yaw_e, mat_index=4)
                            z_b += balc_step
                            balc_cnt += 1
                # Extra protruding apartment balconies between loggia bays on R <= 1.65km residential high-rises
                if is_near_r2km and (not is_krestovsky_fg) and h_bldg >= 20.0 and wall_mat in (0, 1, 2) and seg_l >= 15.0:
                    n_ap_b = min(4, max(1, n_bays - 1))
                    for abi in range(n_ap_b):
                        a_frac = (abi + 1.0) / n_bays
                        z_ab = z0 + 7.2
                        ac_cnt = 0
                        while z_ab <= z_top - 3.2 and ac_cnt < 8:
                            abx = x0_e + (x1_e - x0_e) * a_frac + nx_o * 0.85
                            aby = y0_e + (y1_e - y0_e) * a_frac + ny_o * 0.85
                            _add_box_prim(bm_primorsky, (abx, aby, z_ab), (3.1, 1.35, 0.26), yaw=yaw_e, mat_index=7)
                            _add_box_prim(bm_primorsky, (abx + nx_o * 0.58, aby + ny_o * 0.58, z_ab + 0.56), (3.0, 0.10, 0.92), yaw=yaw_e, mat_index=3)
                            _add_box_prim(bm_primorsky, (abx + nx_o * 0.58, aby + ny_o * 0.58, z_ab + 1.05), (3.08, 0.16, 0.08), yaw=yaw_e, mat_index=4)
                            z_ab += 6.4
                            ac_cnt += 1

            # Dark mechanical / elevator rooftop penthouse (dark upper band at night!)
            obb = _oriented_bbox(pts)
            min_pu = 11.0 if is_fg else 16.0
            min_pv = 8.0 if is_fg else 12.0
            if obb and obb[6] >= min_pu and obb[7] >= min_pv:
                pcx, pcy, pux, puy, pvx, pvy, plu, plv = obb
                pyaw = math.atan2(puy, pux)
                n_ph = 2 if plu > 52.0 else 1
                ph_w = min(6.8, plu * 0.36)
                ph_d = min(5.2, plv * 0.40)
                ph_h = 2.4 if h_bldg < 22.0 else 3.3
                for phi in range(n_ph):
                    off_u = 0.0 if n_ph == 1 else (-0.24 + 0.48 * phi) * plu
                    hx = pcx + off_u * pux
                    hy = pcy + off_u * puy
                    _add_box_prim(bm_primorsky, (hx, hy, z_top + ph_h * 0.5), (ph_w, ph_d, ph_h), yaw=pyaw, mat_index=4)
                # Sprint 43: Stepped setback upper crown / mansard roofline ONLY on compact rectangular/convex
                # Primorsky residential footprints (fill_ratio >= 0.72 so U/L/O courtyards are NEVER bridged!)
                poly_area_s43 = 0.5 * abs(sum(
                    pts[ki][0] * pts[(ki + 1) % len(pts)][1] - pts[(ki + 1) % len(pts)][0] * pts[ki][1]
                    for ki in range(len(pts))
                ))
                obb_fill_ratio = poly_area_s43 / max(1.0, plu * plv)
                if h_bldg >= 34.0 and obb_fill_ratio >= 0.72 and not is_krestovsky_fg and not is_glass_office and plu >= 16.0 and plv >= 11.0 and plv <= 34.0:
                    if seed > 0.68:
                        # Classic Petersburg mansard standing-seam accent crown (slate-green or muted iron-oxide)
                        rm_idx = 12 if (_det_hash(pcx, pcy, salt=431) > 0.45) else 13
                        _add_pitched_hip_roof(
                            bm_primorsky, pcx, pcy, z_top + 0.85,
                            plu * 0.82, plv * 0.82, 3.2 + 1.8 * seed, pyaw,
                            mat_roof=rm_idx, mat_cornice=4, mansard_flat=True,
                        )
                    elif seed > 0.24:
                        # Contemporary stepped penthouse volume + recessed glazed corner sky-loggia
                        cr_w = plu * (0.58 + 0.14 * ((seed * 5.3) % 1.0))
                        cr_d = plv * (0.64 + 0.12 * ((seed * 3.9) % 1.0))
                        cr_h = 3.6 + 3.2 * ((seed * 7.1) % 1.0)
                        off_cu = (seed - 0.46) * plu * 0.18
                        crx = pcx + off_cu * pux
                        cry = pcy + off_cu * puy
                        _add_box_prim(bm_primorsky, (crx, cry, z_top + cr_h * 0.5), (cr_w, cr_d, cr_h), yaw=pyaw, mat_index=wall_mat)
                        _add_box_prim(bm_primorsky, (crx, cry, z_top + cr_h + 0.28), (cr_w + 0.55, cr_d + 0.55, 0.56), yaw=pyaw, mat_index=4)
                        _add_box_prim(bm_primorsky, (crx + cr_w * 0.32 * pux, cry + cr_w * 0.32 * puy, z_top + cr_h * 0.52), (min(5.5, cr_w * 0.28), cr_d + 0.35, cr_h * 0.74), yaw=pyaw, mat_index=3)
                # Sprint 36: KILL giant bare flat grey commercial big-box roofs (ТРЦ «Меркурий» way/22997715, way/151836736, way/70829908, way/23772615, ref_v_11!)
                is_mercury_mall = (b_id == "way/22997715")
                is_bigbox_roof = is_mercury_mall or (
                    dist_center <= 2280.0 and h_bldg < 18.5 and plu >= 44.0 and plv >= 28.0
                    and not (1305.0 <= cx <= 1465.0 and 100.0 <= cy <= 250.0)
                )
                if is_bigbox_roof:
                    # 2-3 Long Longitudinal Arched Translucent Glass Clerestory Skylight Trusses spanning the mall roof (ref_v_11!)
                    n_vaults = 3 if plv > 85.0 else (2 if plv > 52.0 else 1)
                    v_len = min(plu * 0.78, 290.0)
                    v_w = min(13.5, (plv * 0.62) / n_vaults)
                    for vi_m in range(n_vaults):
                        v_off = 0.0 if n_vaults == 1 else (-0.28 + 0.56 * (vi_m / max(1, n_vaults - 1))) * plv
                        vcx = pcx + v_off * pvx
                        vcy = pcy + v_off * pvy
                        # Clerestory side glazing walls + arched translucent glass barrel skylight + white/silver portal truss ribs!
                        n_rib = max(4, min(22, int(v_len // 11.0)))
                        n_arc = 5
                        arch_rings = []
                        for ri_s in range(n_rib + 1):
                            u_r = (-0.5 + ri_s / n_rib) * v_len
                            rx_c = vcx + u_r * pux
                            ry_c = vcy + u_r * puy
                            ring_s = []
                            for ai_s in range(n_arc + 1):
                                ang_s = math.pi * (ai_s / n_arc)
                                lv_s = -0.5 * v_w * math.cos(ang_s)
                                lz_s = z_top + 1.85 + 2.35 * math.sin(ang_s)
                                ring_s.append(bm_primorsky.verts.new((rx_c + lv_s * pvx, ry_c + lv_s * pvy, lz_s)))
                            arch_rings.append(ring_s)
                            # Exposed white/silver structural steel portal truss rib every bay (ref_v_11!)
                            for ai_s in range(n_arc):
                                _add_strut(bm_primorsky, ring_s[ai_s].co, ring_s[ai_s + 1].co, radius=0.20, segments=4, mat_index=8)
                            for sd_v in (-0.5 * v_w, 0.5 * v_w):
                                _add_strut(bm_primorsky, (rx_c + sd_v * pvx, ry_c + sd_v * pvy, z_top), (rx_c + sd_v * pvx, ry_c + sd_v * pvy, z_top + 1.90), radius=0.22, segments=4, mat_index=8)
                        for ri_s in range(n_rib):
                            r0_s, r1_s = arch_rings[ri_s], arch_rings[ri_s + 1]
                            for ai_s in range(n_arc):
                                try:
                                    f = bm_primorsky.faces.new((r0_s[ai_s], r0_s[ai_s + 1], r1_s[ai_s + 1], r1_s[ai_s]))
                                    f.material_index = 11  # translucent glass skylight barrel!
                                    f.smooth = True
                                except ValueError:
                                    pass
                        # Clerestory side glass ribbons under arched barrel vault
                        for sd_v in (-0.5 * v_w, 0.5 * v_w):
                            _add_box_prim(bm_primorsky, (vcx + sd_v * pvx, vcy + sd_v * pvy, z_top + 0.92), (v_len, 0.28, 1.84), yaw=pyaw, mat_index=3)
                    # Dense Rooftop HVAC Chiller Banks, Galvanized Ductwork Runs & Elevator Penthouses (eliminating bare roof expanse!)
                    n_hvac_u = max(3, min(10, int(plu // 34.0)))
                    for hui in range(n_hvac_u):
                        fu_h = -0.38 + 0.76 * (hui / max(1, n_hvac_u - 1))
                        for fv_h in (-0.36, 0.36):
                            hvx = pcx + fu_h * plu * pux + fv_h * plv * pvx
                            hvy = pcy + fu_h * plu * puy + fv_h * plv * pvy
                            _add_box_prim(bm_primorsky, (hvx, hvy, z_top + 1.15), (6.4, 3.8, 2.25), yaw=pyaw, mat_index=8)
                            _add_disc_prism(bm_primorsky, hvx - 1.5 * pux, hvy - 1.5 * puy, 0.95, 0.95, z_top + 2.25, z_top + 2.65, segments=8, mat_side=4, mat_top=4)
                            _add_disc_prism(bm_primorsky, hvx + 1.5 * pux, hvy + 1.5 * puy, 0.95, 0.95, z_top + 2.25, z_top + 2.65, segments=8, mat_side=4, mat_top=4)
                    # Continuous galvanized rooftop HVAC duct trunk lines running along perimeter corridors
                    for fv_d in (-0.42, 0.42):
                        dx_r = pcx + fv_d * plv * pvx
                        dy_r = pcy + fv_d * plv * pvy
                        _add_box_prim(bm_primorsky, (dx_r, dy_r, z_top + 0.82), (v_len * 0.92, 1.25, 0.95), yaw=pyaw, mat_index=8)
                    # Bold Blue-Backlit Vector-Stroke "МЕРКУРИЙ" Rooftop Fascia Signs facing OUTWARD toward r2km_04 & Savushkina St (ref_v_11!)
                    if is_mercury_mall:
                        _add_3d_sign_letters(bm_primorsky, (1512.0, 262.0, z_top + 3.2), "МЕРКУРИЙ", math.radians(-30.0), char_h=3.40, char_w=2.25, depth=0.48, mat_back=4, mat_glow=10)
                        _add_3d_sign_letters(bm_primorsky, (1502.0, 388.0, z_top + 3.2), "МЕРКУРИЙ", math.radians(-75.0), char_h=3.20, char_w=2.15, depth=0.46, mat_back=4, mat_glow=10)
                        # Additional rooftop chiller yard & penthouses on the curved South nose (Y~255..295) so ZERO bare nose slab!
                        for nx_m, ny_m in ((1536.0, 268.0), (1516.0, 286.0), (1546.0, 294.0)):
                            _add_box_prim(bm_primorsky, (nx_m, ny_m, z_top + 1.25), (7.5, 4.8, 2.5), yaw=pyaw, mat_index=8)
                            _add_disc_prism(bm_primorsky, nx_m - 1.6, ny_m, 1.05, 1.05, z_top + 2.50, z_top + 2.95, segments=8, mat_side=4, mat_top=4)
                            _add_disc_prism(bm_primorsky, nx_m + 1.6, ny_m, 1.05, 1.05, z_top + 2.50, z_top + 2.95, segments=8, mat_side=4, mat_top=4)
                elif is_near_r2km and is_comm_podium and not (1305.0 <= cx <= 1465.0 and 100.0 <= cy <= 250.0):
                    n_sk = 3 if plu > 70.0 else (2 if plu > 38.0 else 1)
                    for ski in range(n_sk):
                        off_sk = 0.0 if n_sk == 1 else (-0.30 + 0.60 * (ski / max(1, n_sk - 1))) * plu
                        skx = pcx + off_sk * pux
                        sky = pcy + off_sk * puy
                        sk_w = min(18.0, plu * 0.24)
                        sk_d = min(10.0, plv * 0.36)
                        _add_box_prim(bm_primorsky, (skx, sky, z_top + 0.95), (sk_w, sk_d, 1.8), yaw=pyaw, mat_index=3)
                        _add_box_prim(bm_primorsky, (skx, sky, z_top + 1.90), (sk_w + 0.4, sk_d + 0.4, 0.20), yaw=pyaw, mat_index=8)
                    for h_u in (-0.24, 0.24):
                        for h_v in (-0.24, 0.24):
                            hvx = pcx + h_u * plu * pux + h_v * plv * pvx
                            hvy = pcy + h_u * plu * puy + h_v * plv * pvy
                            _add_box_prim(bm_primorsky, (hvx, hvy, z_top + 0.95), (4.6, 3.2, 1.85), yaw=pyaw, mat_index=8)
                            _add_disc_prism(bm_primorsky, hvx, hvy, 0.85, 0.85, z_top + 1.88, z_top + 2.20, segments=8, mat_side=4, mat_top=4)
                if is_near_r2km and h_bldg >= 20.0 and not is_krestovsky_fg:
                    for ant_s in (-1.0, 1.0):
                        ax_t = pcx + ant_s * min(8.0, plu * 0.18) * pux
                        ay_t = pcy + ant_s * min(8.0, plu * 0.18) * puy
                        _add_strut(bm_primorsky, (ax_t, ay_t, z_top + ph_h), (ax_t, ay_t, z_top + ph_h + 5.2), radius=0.12, segments=5, mat_index=8, r_top=0.04)
                # Sprint 8 R<=2km: Rooftop HVAC chillers w/ fan housings, stairwell bulkheads & storefront canopies
                if dist_center <= 2150.0 and h_bldg >= 14.0:
                    for ch_s in (-1.0, 1.0):
                        ch_x = pcx + ch_s * min(14.0, plu * 0.28) * pux + 1.8 * pvx
                        ch_y = pcy + ch_s * min(14.0, plu * 0.28) * puy + 1.8 * pvy
                        _add_box_prim(bm_primorsky, (ch_x, ch_y, z_top + 0.85), (3.2, 2.2, 1.7), yaw=pyaw, mat_index=2)
                        _add_disc_prism(bm_primorsky, ch_x, ch_y, 0.72, 0.72, z_top + 1.70, z_top + 1.98, segments=8, mat_side=4, mat_top=4)
                    if not is_krestovsky_fg and h_bldg >= 18.0 and not (1305.0 <= cx <= 1465.0 and 100.0 <= cy <= 250.0):
                        for sf_s in (-1.0, 1.0):
                            can_x = pcx + sf_s * (plv * 0.5 + 1.35) * pvx
                            can_y = pcy + sf_s * (plv * 0.5 + 1.35) * pvy
                            _add_box_prim(bm_primorsky, (can_x, can_y, z0 + 4.05), (min(18.0, plu * 0.62), 2.5, 0.28), yaw=pyaw, mat_index=4)
                            _add_box_prim(bm_primorsky, (pcx + sf_s * (plv * 0.5 + 0.25) * pvx, pcy + sf_s * (plv * 0.5 + 0.25) * pvy, z0 + 2.0), (min(16.0, plu * 0.56), 0.45, 3.8), yaw=pyaw, mat_index=3)

                # First-line & foreground detailing: stylobate plinth, floor-slab cornice bands & drives
                if ((cx <= 2550.0 and cy <= 1050.0) or is_fg) and h_bldg >= 9.0:
                    if h_bldg >= 16.0:
                        plinth_h = 4.2 if h_bldg < 24.0 else 6.4
                        _add_polygon_prism(bm_primorsky, pts, z0, z0 + plinth_h, wall_mat_idx=5, top_mat_idx=5)
                        _add_roof_parapet_ring(bm_primorsky, pts, z0 + plinth_h, height=0.45, thickness=0.95, mat_index=5)
                    band_step = 4 if (is_krestovsky_fg or h_bldg < 26.0) else (6 if is_near_r2km else 10)
                    band_start = 4 if (is_krestovsky_fg or h_bldg < 26.0) else 12
                    band_mat = 4 if is_krestovsky_fg else wall_mat
                    for z_band in range(band_start, int(h_bldg) - 2, band_step):
                        _add_roof_parapet_ring(bm_primorsky, pts, z0 + float(z_band), height=0.32, thickness=0.78 if is_near_r2km else 0.68, mat_index=band_mat)
                    if h_bldg >= 20.0 and not is_krestovsky_fg:
                        # 3D courtyard asphalt drive & paved sidewalk + green lawn island
                        _add_box_prim(bm_prim_drives, (pcx, pcy, z_gnd + 0.02), (plu + 16.0, plv + 16.0, 0.20), yaw=pyaw, mat_index=0)
                        lx_c = pcx + (plv * 0.5 + 6.2) * pvx
                        ly_c = pcy + (plv * 0.5 + 6.2) * pvy
                        _add_box_prim(bm_prim_drives, (lx_c, ly_c, z_gnd + 0.09), (max(12.0, plu * 0.70), 7.4, 0.16), yaw=pyaw, mat_index=2)
                        # Sprint 36 Living Primorsky Courtyards: terracotta-red & forest-green EPDM playgrounds, fenced mini-football/basketball courts, lined parking w/ cars & botanical trees!
                        if dist_center <= 2280.0 and not (1305.0 <= lx_c <= 1465.0 and 100.0 <= ly_c <= 250.0) and not (600.0 <= lx_c <= 1850.0 and -820.0 <= ly_c <= -200.0):
                            _add_box_prim(bm_prim_drives, (pcx - (plv * 0.5 + 2.2) * pvx, pcy - (plv * 0.5 + 2.2) * pvy, z_gnd + 0.08), (max(10.0, plu * 0.85), 2.4, 0.16), yaw=pyaw, mat_index=1)
                            # 3 Botanical branching courtyard trees framing the green lawn island (ZERO clay blobs!)
                            for t_side in (-1.0, 1.0):
                                tu_o = t_side * min(13.0, plu * 0.28)
                                tx_ct = lx_c + tu_o * pux
                                ty_ct = ly_c + tu_o * puy
                                _add_organic_foliage_cluster(
                                    bm_prim_drives, tx_ct, ty_ct, z_gnd + 0.14,
                                    _det_hash(tx_ct, ty_ct, salt=161),
                                    mode="pine" if (t_side > 0 and seed > 0.5) else "birch",
                                    mat_pine=4, mat_birch=5, mat_bark=6,
                                )
                            # Rubberized EPDM Playground Pad (alternating terracotta-red #A84434 & forest-green #2E6B42) + climbing tower w/ slide + swings!
                            epdm_mat = 13 if (_det_hash(lx_c, ly_c, salt=169) > 0.45) else 14
                            pg_w = min(13.5, max(8.5, plu * 0.34))
                            _add_box_prim(bm_prim_drives, (lx_c, ly_c, z_gnd + 0.17), (pg_w + 0.5, 7.0, 0.12), yaw=pyaw, mat_index=1)
                            _add_box_prim(bm_prim_drives, (lx_c, ly_c, z_gnd + 0.22), (pg_w, 6.4, 0.12), yaw=pyaw, mat_index=epdm_mat)
                            # Multi-level climbing play tower w/ pitched roof canopy & angled slide chute
                            twx, twy = lx_c + 1.8 * pux, ly_c + 1.8 * puy
                            for pg_u in (-1.2, 1.2):
                                for pg_v in (-1.1, 1.1):
                                    _add_strut(bm_prim_drives, (twx + pg_u * pux + pg_v * pvx, twy + pg_u * puy + pg_v * pvy, z_gnd + 0.24),
                                               (twx + pg_u * pux + pg_v * pvx, twy + pg_u * puy + pg_v * pvy, z_gnd + 3.15), radius=0.085, segments=4, mat_index=7)
                            _add_box_prim(bm_prim_drives, (twx, twy, z_gnd + 1.55), (2.6, 2.4, 0.16), yaw=pyaw, mat_index=7)
                            _add_box_prim(bm_prim_drives, (twx, twy, z_gnd + 3.22), (3.0, 2.8, 0.35), yaw=pyaw, mat_index=13 if epdm_mat == 14 else 14)
                            # Sloping slide chute descending from play tower deck
                            _add_strut(bm_prim_drives, (twx + 1.2 * pux, twy + 1.2 * puy, z_gnd + 1.55),
                                       (twx + 3.6 * pux, twy + 3.6 * puy, z_gnd + 0.32), radius=0.34, segments=5, mat_index=7)
                            # Playground A-frame swing set beside climbing tower
                            swx, swy = lx_c - 2.9 * pux, ly_c - 2.9 * puy
                            for as_u in (-1.3, 1.3):
                                for as_v in (-0.85, 0.85):
                                    _add_strut(bm_prim_drives, (swx + as_u * pux + as_v * pvx, swy + as_u * puy + as_v * pvy, z_gnd + 0.24),
                                               (swx + as_u * pux, swy + as_u * puy, z_gnd + 2.55), radius=0.058, segments=4, mat_index=12)
                            _add_strut(bm_prim_drives, (swx - 1.4 * pux, swy - 1.4 * puy, z_gnd + 2.55),
                                       (swx + 1.4 * pux, swy + 1.4 * puy, z_gnd + 2.55), radius=0.068, segments=4, mat_index=7)
                            for seat_u in (-0.52, 0.52):
                                _add_box_prim(bm_prim_drives, (swx + seat_u * pux, swy + seat_u * puy, z_gnd + 0.82), (0.55, 0.36, 0.10), yaw=pyaw, mat_index=7)
                            # Fenced Mini-Football / Basketball Sport Court on larger courtyards (plu >= 44m, ref_v_05/r2km_04!)
                            if plu >= 44.0 and _det_hash(pcx, pcy, salt=173) > 0.35:
                                spx = lx_c + (plv * 0.22 + 9.2) * pvx
                                spy = ly_c + (plv * 0.22 + 9.2) * pvy
                                sc_w, sc_d = 19.0, 11.5
                                sc_mat = 14 if epdm_mat == 13 else 13
                                _add_box_prim(bm_prim_drives, (spx, spy, z_gnd + 0.16), (sc_w + 0.6, sc_d + 0.6, 0.14), yaw=pyaw, mat_index=1)
                                _add_box_prim(bm_prim_drives, (spx, spy, z_gnd + 0.22), (sc_w, sc_d, 0.12), yaw=pyaw, mat_index=sc_mat)
                                # Crisp white painted sports court boundary + center line + penalty box lines
                                _add_box_prim(bm_prim_drives, (spx, spy, z_gnd + 0.29), (0.16, sc_d - 0.8, 0.03), yaw=pyaw, mat_index=15)
                                for s_l in (-1.0, 1.0):
                                    _add_box_prim(bm_prim_drives, (spx + s_l * (sc_d * 0.46) * pvx, spy + s_l * (sc_d * 0.46) * pvy, z_gnd + 0.29), (sc_w - 0.8, 0.14, 0.03), yaw=pyaw, mat_index=15)
                                    _add_box_prim(bm_prim_drives, (spx + s_l * (sc_w * 0.46) * pux, spy + s_l * (sc_w * 0.46) * puy, z_gnd + 0.29), (0.14, sc_d - 0.8, 0.03), yaw=pyaw, mat_index=15)
                                    # Mini-football goal + basketball hoop post at each end
                                    gx_f = spx + s_l * (sc_w * 0.44) * pux
                                    gy_f = spy + s_l * (sc_w * 0.44) * puy
                                    _add_strut(bm_prim_drives, (gx_f - 1.4 * pvx, gy_f - 1.4 * pvy, z_gnd + 0.26), (gx_f - 1.4 * pvx, gy_f - 1.4 * pvy, z_gnd + 2.15), radius=0.06, segments=4, mat_index=15)
                                    _add_strut(bm_prim_drives, (gx_f + 1.4 * pvx, gy_f + 1.4 * pvy, z_gnd + 0.26), (gx_f + 1.4 * pvx, gy_f + 1.4 * pvy, z_gnd + 2.15), radius=0.06, segments=4, mat_index=15)
                                    _add_strut(bm_prim_drives, (gx_f - 1.4 * pvx, gy_f - 1.4 * pvy, z_gnd + 2.15), (gx_f + 1.4 * pvx, gy_f + 1.4 * pvy, z_gnd + 2.15), radius=0.06, segments=4, mat_index=15)
                                    _add_box_prim(bm_prim_drives, (gx_f, gy_f, z_gnd + 3.10), (0.12, 1.65, 1.05), yaw=pyaw, mat_index=15)
                                # 3.2m Dark Steel Mesh Fence Cage Posts & Rails around all 4 sides
                                corners_sc = [
                                    (spx - sc_w * 0.5 * pux - sc_d * 0.5 * pvx, spy - sc_w * 0.5 * puy - sc_d * 0.5 * pvy),
                                    (spx + sc_w * 0.5 * pux - sc_d * 0.5 * pvx, spy + sc_w * 0.5 * puy - sc_d * 0.5 * pvy),
                                    (spx + sc_w * 0.5 * pux + sc_d * 0.5 * pvx, spy + sc_w * 0.5 * puy + sc_d * 0.5 * pvy),
                                    (spx - sc_w * 0.5 * pux + sc_d * 0.5 * pvx, spy - sc_w * 0.5 * puy + sc_d * 0.5 * pvy),
                                ]
                                for ci_f in range(4):
                                    cf0, cf1 = corners_sc[ci_f], corners_sc[(ci_f + 1) % 4]
                                    for zf_r in (1.15, 2.20, 3.25):
                                        _add_strut(bm_prim_drives, (cf0[0], cf0[1], z_gnd + zf_r), (cf1[0], cf1[1], z_gnd + zf_r), radius=0.045, segments=4, mat_index=12)
                                    for pf_k in (0.0, 0.33, 0.67):
                                        px_f = cf0[0] + (cf1[0] - cf0[0]) * pf_k
                                        py_f = cf0[1] + (cf1[1] - cf0[1]) * pf_k
                                        _add_strut(bm_prim_drives, (px_f, py_f, z_gnd + 0.22), (px_f, py_f, z_gnd + 3.28), radius=0.055, segments=4, mat_index=12)
                            _add_lamp_unit(bm_prim_drives, lx_c - 6.2 * pux, ly_c - 3.6 * puy, z_gnd + 0.14, pole_h=4.4, bulb_r=0.26, mat_pole=12, mat_bulb=8)
                            _add_lamp_unit(bm_prim_drives, lx_c + 6.2 * pux, ly_c + 2.8 * puy, z_gnd + 0.14, pole_h=4.4, bulb_r=0.26, mat_pole=12, mat_bulb=8)
                            # Lined Asphalt Perimeter Parking Bays filled w/ 4-5 Parked Procedural Cars!
                            n_pk = 5 if plu >= 52.0 else 3
                            for ci_p in range(n_pk):
                                cu_o = (-0.34 + 0.68 * (ci_p / max(1, n_pk - 1))) * min(38.0, plu * 0.72)
                                cx_k = pcx + cu_o * pux - (plv * 0.5 + 4.8) * pvx
                                cy_k = pcy + cu_o * puy - (plv * 0.5 + 4.8) * pvy
                                _add_box_prim(bm_prim_drives, (cx_k + 1.45 * pux, cy_k + 1.45 * puy, z_gnd + 0.13), (0.12, 4.8, 0.03), yaw=pyaw, mat_index=15)
                                _add_sculpted_parked_car(
                                    bm_prim_drives, cx_k, cy_k, z_gnd + 0.12, pyaw + math.pi * 0.5,
                                    mat_body=(9, 10, 19, 12)[ci_p % 4],
                                    mat_glass=11, mat_wheel=16, mat_lamp=8,
                                    mat_alloy=17, mat_tail=18, mat_trim=12,
                                )

    # Sprint 50: REAL 1-to-1 OpenStreetMap Primorsky Street Network (Primorskiy Prospekt, Savushkina, Turistskaya, Yakhtennaya, Begovaya)
    # Replaces the fake 90-degree green/white checkerboard grid inside X=480..2560 with the EXACT real -16.5 deg St. Petersburg road network!
    # 1) Render EVERY real OSM street & avenue inside Primorsky District (`X=460..2720, Y=-600..+1050`), terrain-following!
    for r_pr in osm_data.get("roads_bridges", []):
        hw_p = str(r_pr.get("highway") or "").lower()
        if hw_p not in ("primary", "trunk", "secondary", "tertiary", "residential", "unclassified", "living_street", "service", "primary_link", "secondary_link", "tertiary_link"):
            continue
        if r_pr.get("bridge") or r_pr.get("railway"):
            continue
        r_pts = r_pr.get("pts_xy") or []
        if len(r_pts) < 2:
            continue
        rcx_p = sum(p[0] for p in r_pts) / len(r_pts)
        rcy_p = sum(p[1] for p in r_pts) / len(r_pts)
        if not (460.0 <= rcx_p <= 2720.0 and -600.0 <= rcy_p <= 1050.0):
            continue
        if _in_peninsula_kz2_zone(rcx_p, rcy_p):
            continue
        # Keep Park 300-letiya interior green lawns free of service roads
        if 640.0 <= rcx_p <= 1760.0 and rcy_p < (-210.0 - 0.295 * (rcx_p - 640.0)):
            continue
        r_simp = _simplify_polyline(r_pts, min_step=5.0)
        if hw_p in ("primary", "trunk", "primary_link"):
            hw_a, hw_s, z_off_r = 9.0, 11.4, 0.14
        elif hw_p in ("secondary", "tertiary", "secondary_link", "tertiary_link"):
            hw_a, hw_s, z_off_r = 6.0, 8.0, 0.13
        elif hw_p in ("residential", "unclassified", "living_street"):
            hw_a, hw_s, z_off_r = 4.0, 5.4, 0.11
        else:
            hw_a, hw_s, z_off_r = 2.6, 0.0, 0.10
        if hw_s > 0.0:
            _add_extruded_strip(
                bm_prim_drives, r_simp, hw_s,
                z_top_fn=lambda x, y: _ground_z_at(x, y, z_sampler) + 0.07,
                z_bot_fn=lambda x, y, zt: zt - 0.28,
                mat_index=1,
            )
        _add_extruded_strip(
            bm_prim_drives, r_simp, hw_a,
            z_top_fn=lambda x, y, _zo=z_off_r: _ground_z_at(x, y, z_sampler) + _zo,
            z_bot_fn=lambda x, y, zt: zt - 0.28,
            mat_index=0,
        )
        # Crisp dashed white centerlines on major St. Petersburg avenues (Primorskiy Prospekt, Savushkina, Turistskaya, Yakhtennaya)
        if hw_p in ("primary", "trunk", "secondary", "tertiary"):
            r_res = _resample_polyline(r_simp, step=18.0)
            for ri_d in range(len(r_res) - 1):
                dp0, dp1 = r_res[ri_d], r_res[ri_d + 1]
                dmx, dmy = 0.5 * (dp0[0] + dp1[0]), 0.5 * (dp0[1] + dp1[1])
                dyaw = math.atan2(dp1[1] - dp0[1], dp1[0] - dp0[0])
                zg_d = _ground_z_at(dmx, dmy, z_sampler)
                if zg_d > 0.05:
                    _add_box_prim(bm_prim_drives, (dmx, dmy, zg_d + z_off_r + 0.02), (6.5, 0.24, 0.02), yaw=dyaw, mat_index=15)

    # 2) Fill former mud triangle between Lakhta Plaza & Park 300-letiya (`X=540..700, Y=-310..-50`) w/ real ГБОУ Школа №683 + lush Smotrovaya park!
    zg_sch = _ground_z_at(618.0, -165.0, z_sampler)
    _add_box_prim(bm_prim_drives, (618.0, -185.0, zg_sch + 0.05), (135.0, 210.0, 0.28), yaw=math.radians(-16.5), mat_index=2)
    # School #683 terracotta sports pitch + courtyard apron
    _add_box_prim(bm_prim_drives, (565.0, -145.0, zg_sch + 0.20), (48.0, 32.0, 0.14), yaw=math.radians(-16.5), mat_index=13)
    # ГБОУ Школа №683 multi-wing warm terracotta/cream building at (635, -138)
    _add_spb_modern_tower_block(bm_primorsky, 635.0, -138.0, zg_sch, 66.0, 22.0, 16.5, math.radians(-16.5), 0, 4, 3, 5, 13, 0.35, add_balconies=False)
    _add_spb_modern_tower_block(bm_primorsky, 622.0, -168.0, zg_sch, 46.0, 18.0, 14.0, math.radians(-16.5), 1, 4, 3, 5, 13, 0.45, add_balconies=False)
    for sm_i in range(42):
        smx = 505.0 + 185.0 * _det_hash(float(sm_i), 17.0, salt=771)
        smy = -375.0 + 295.0 * _det_hash(float(sm_i), 29.0, salt=772)
        if math.hypot(smx - 625.0, smy + 148.0) < 62.0 or smy < -200.0 - 1.05 * (smx - 430.0):
            continue
        _add_organic_foliage_cluster(bm_prim_drives, smx, smy, _ground_z_at(smx, smy, z_sampler) + 0.18, _det_hash(smx, smy, salt=773), mode="pine" if sm_i % 2 == 0 else "birch", mat_pine=4, mat_birch=5, mat_bark=6)

    # Eastern procedural Primorsky district superblocks ONLY (X >= 2580m, strictly outside real OSM footprint!)
    prim_urban_zones = [
        (2580.0, 4280.0, -320.0, 1480.0, 165.0, 155.0),
    ]
    for xs0, xs1, ys0, ys1, stx, sty in prim_urban_zones:
        px_u = xs0
        while px_u <= xs1:
            py_u = ys0
            while py_u <= ys1:
                # Skip Park 300-letiya, coastal water zone & wide ZSD / Planernaya highway corridor + Primorskiy interchange!
                if (620.0 <= px_u <= 1820.0 and py_u < -150.0) or _in_peninsula_kz2_zone(px_u, py_u):
                    py_u += sty
                    continue
                if _dist_to_zsd_north(px_u, py_u) < 105.0 or math.hypot(px_u - ZSD_PRIMORSKIY_INTERCHANGE_XY[0], py_u - ZSD_PRIMORSKIY_INTERCHANGE_XY[1]) < 155.0:
                    py_u += sty
                    continue
                zg_u = _ground_z_at(px_u, py_u, z_sampler)
                if zg_u < 0.05:
                    py_u += sty
                    continue
                # Continuous dark-asphalt block drive pad + light-granite perimeter sidewalk + curbed green courtyard lawn
                _add_box_prim(bm_prim_drives, (px_u, py_u, zg_u + 0.02), (stx - 8.0, sty - 8.0, 0.24), yaw=0.0, mat_index=0)
                _add_box_prim(bm_prim_drives, (px_u, py_u, zg_u + 0.08), (stx - 22.0, sty - 22.0, 0.20), yaw=0.0, mat_index=1)
                _add_box_prim(bm_prim_drives, (px_u, py_u, zg_u + 0.14), (stx - 42.0, sty - 42.0, 0.16), yaw=0.0, mat_index=2)
                # Sprint 44: Living St. Petersburg boulevards, road lane markings, crosswalks, lush trees, playgrounds & parked cars
                # across ALL Primorsky superblocks (X=1020..4180m) — eliminating bare grey residential deserts!
                if 1020.0 <= px_u <= 4180.0 and -260.0 <= py_u <= 1460.0:
                    # Keep clear of ТРЦ «Меркурий» footprint (X=[1470,1626], Y=[228,615]) & Park 300
                    if not (1462.0 <= px_u <= 1632.0 and 220.0 <= py_u <= 622.0):
                        is_near_prim = (px_u <= 2250.0)
                        # 1) Crisp white avenue lane dividers & zebra crosswalks along perimeter streets
                        if px_u <= 3650.0:
                            av_y = py_u - (sty * 0.5 - 2.0)
                            for d_i in range(-3, 4):
                                _add_box_prim(bm_prim_drives, (px_u + d_i * 14.0, av_y, zg_u + 0.155), (5.5, 0.22, 0.02), yaw=0.0, mat_index=15)
                            # Zebra crosswalk bars at corner intersection
                            cx_z = px_u - (stx * 0.5 - 8.0)
                            for zb_i in range(5):
                                _add_box_prim(bm_prim_drives, (cx_z, av_y - 2.8 + zb_i * 1.4, zg_u + 0.158), (3.4, 0.55, 0.02), yaw=0.0, mat_index=15)
                            # Warm avenue streetlamps on block corners
                            _add_lamp_unit(bm_prim_drives, px_u - (stx * 0.5 - 12.0), py_u - (sty * 0.5 - 12.0), zg_u + 0.18, pole_h=6.8, bulb_r=0.34, mat_pole=12, mat_bulb=8)
                            _add_lamp_unit(bm_prim_drives, px_u + (stx * 0.5 - 12.0), py_u + (sty * 0.5 - 12.0), zg_u + 0.18, pole_h=6.8, bulb_r=0.34, mat_pole=12, mat_bulb=8)

                        # 2) Lush boulevard & courtyard branching trees (birch/pine alleys framing every block!)
                        tree_offsets = (
                            ((-36.0, -32.0), (0.0, -34.0), (36.0, -32.0), (-36.0, 32.0), (0.0, 34.0), (36.0, 32.0), (-42.0, 0.0), (42.0, 0.0))
                            if px_u <= 3200.0
                            else ((-34.0, -30.0), (34.0, -30.0), (-34.0, 30.0), (34.0, 30.0))
                        )
                        for ti_u, (du_t, dv_t) in enumerate(tree_offsets):
                            _add_organic_foliage_cluster(
                                bm_prim_drives, px_u + du_t, py_u + dv_t, zg_u + 0.22,
                                _det_hash(px_u + du_t, py_u + dv_t, salt=181 + ti_u),
                                mode="pine" if (ti_u % 3 == 0) else "birch",
                                mat_pine=4, mat_birch=5, mat_bark=6,
                            )

                        # 3) Alternating EPDM Sports Courts & Terracotta Playgrounds inside courtyard lawns
                        if px_u <= 3450.0:
                            sb_mat = 13 if (_det_hash(px_u, py_u, salt=184) > 0.48) else 14
                            _add_box_prim(bm_prim_drives, (px_u, py_u, zg_u + 0.24), (24.0, 14.0, 0.12), yaw=0.0, mat_index=sb_mat)
                            _add_box_prim(bm_prim_drives, (px_u, py_u, zg_u + 0.31), (0.18, 13.0, 0.03), yaw=0.0, mat_index=15)
                            for s_b in (-1.0, 1.0):
                                _add_box_prim(bm_prim_drives, (px_u, py_u + s_b * 6.4, zg_u + 0.31), (22.8, 0.16, 0.03), yaw=0.0, mat_index=15)
                                _add_box_prim(bm_prim_drives, (px_u + s_b * 11.4, py_u, zg_u + 0.31), (0.16, 13.0, 0.03), yaw=0.0, mat_index=15)
                            if is_near_prim:
                                for zf_u in (1.2, 2.3, 3.3):
                                    _add_strut(bm_prim_drives, (px_u - 12.2, py_u - 7.2, zg_u + zf_u), (px_u + 12.2, py_u - 7.2, zg_u + zf_u), radius=0.05, segments=4, mat_index=12)
                                    _add_strut(bm_prim_drives, (px_u - 12.2, py_u + 7.2, zg_u + zf_u), (px_u + 12.2, py_u + 7.2, zg_u + zf_u), radius=0.05, segments=4, mat_index=12)
                                    _add_strut(bm_prim_drives, (px_u - 12.2, py_u - 7.2, zg_u + zf_u), (px_u - 12.2, py_u + 7.2, zg_u + zf_u), radius=0.05, segments=4, mat_index=12)
                                    _add_strut(bm_prim_drives, (px_u + 12.2, py_u - 7.2, zg_u + zf_u), (px_u + 12.2, py_u + 7.2, zg_u + zf_u), radius=0.05, segments=4, mat_index=12)

                        # 4) Lined curb parking rows + avenue cars (sculpted 3D vehicles!)
                        if px_u <= 3450.0:
                            n_cars_u = 6 if px_u <= 2650.0 else 4
                            for ci_u in range(n_cars_u):
                                cx_u = px_u - 25.0 + ci_u * (52.0 / max(1, n_cars_u - 1))
                                cy_u = py_u - (sty * 0.5 - 8.5)
                                _add_box_prim(bm_prim_drives, (cx_u + 1.6, cy_u, zg_u + 0.15), (0.14, 4.8, 0.03), yaw=0.0, mat_index=15)
                                _add_sculpted_parked_car(
                                    bm_prim_drives, cx_u, cy_u, zg_u + 0.14, math.pi * 0.5,
                                    mat_body=(9, 10, 19, 12)[ci_u % 4],
                                    mat_glass=11, mat_wheel=16, mat_lamp=8,
                                    mat_alloy=17, mat_tail=18, mat_trim=12,
                                )
                            # 2 avenue-traveling cars on perimeter street lane so boulevards read as actively flowing!
                            for av_i in range(2):
                                ax_c = px_u - 24.0 + av_i * 44.0 + (_det_hash(px_u, py_u, salt=441 + av_i) - 0.5) * 10.0
                                ay_c = py_u - (sty * 0.5 - 2.0) + (-2.4 if av_i == 0 else +2.4)
                                _add_sculpted_parked_car(
                                    bm_prim_drives, ax_c, ay_c, zg_u + 0.14, 0.0 if av_i == 0 else math.pi,
                                    mat_body=(19, 10, 9, 12)[(av_i + int(abs(px_u))) % 4],
                                    mat_glass=11, mat_wheel=16, mat_lamp=8,
                                    mat_alloy=17, mat_tail=18, mat_trim=12,
                                )
                py_u += sty
            px_u += stx

    # Sprint 48: Real Planernaya Street / Northern ZSD Acoustic Corridor + Primorskiy Prospekt / Savushkina Interchange!
    # Clean wide green sound-buffer corridor & flanking dark-asphalt ground service roads under ZSD (ZERO buildings inside!)
    zsd_corr_pts = _resample_polyline(list(ZSD_NORTH_CORRIDOR_PTS), step=45.0)
    for ci_z in range(len(zsd_corr_pts) - 1):
        p0, p1 = zsd_corr_pts[ci_z], zsd_corr_pts[ci_z + 1]
        mx_z, my_z = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if my_z < -560.0:
            continue
        zg_c = _ground_z_at(mx_z, my_z, z_sampler)
        if zg_c < 0.05:
            continue
        seg_l = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        zyaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        nx_z, ny_z = -math.sin(zyaw), math.cos(zyaw)
        # Wide green acoustic lawn corridor (112m wide) + twin Planernaya service roads (offset +/-32m, 11m wide) + dashed center stripes
        _add_box_prim(bm_prim_drives, (mx_z, my_z, zg_c + 0.04), (seg_l + 6.0, 112.0, 0.22), yaw=zyaw, mat_index=2)
        for s_rd in (-32.0, 32.0):
            rx_c, ry_c = mx_z + nx_z * s_rd, my_z + ny_z * s_rd
            _add_box_prim(bm_prim_drives, (rx_c, ry_c, zg_c + 0.12), (seg_l + 6.0, 11.5, 0.16), yaw=zyaw, mat_index=0)
            _add_box_prim(bm_prim_drives, (rx_c, ry_c, zg_c + 0.21), (seg_l * 0.45, 0.22, 0.02), yaw=zyaw, mat_index=15)
            # Neat sound-buffer birch/pine trees strictly outside the 17m ZSD bridge overhang (offset +/-46m)
            if ci_z % 2 == 0 and my_z < 2100.0:
                tx_z, ty_z = mx_z + nx_z * (s_rd * 1.44), my_z + ny_z * (s_rd * 1.44)
                _add_organic_foliage_cluster(
                    bm_prim_drives, tx_z, ty_z, zg_c + 0.18,
                    _det_hash(tx_z, ty_z, salt=741 + ci_z),
                    mode="pine" if (ci_z % 4 == 0) else "birch",
                    mat_pine=4, mat_birch=5, mat_bark=6,
                )
    # Sprint 49: Real Photo #2 Compact Primorskiy Prospekt / Savushkina ↔ ZSD Interchange (NO 4 giant cartoon donuts!)
    icx, icy = ZSD_PRIMORSKIY_INTERCHANGE_XY
    zg_ic = _ground_z_at(icx, icy, z_sampler)
    # Compact green acoustic embankment pad around interchange
    _add_box_prim(bm_prim_drives, (icx - 10.0, icy - 10.0, zg_ic + 0.05), (245.0, 210.0, 0.22), yaw=math.radians(-6.0), mat_index=2)
    # Continuous E-W Primorskiy Prospekt arterial passing straight under ZSD toward Staraya Derevnya & Bolshaya Nevka
    _add_box_prim(bm_prim_drives, (3450.0, -402.0, zg_ic + 0.14), (1950.0, 24.0, 0.18), yaw=math.radians(-5.2), mat_index=0)
    for d_ic in range(-18, 19):
        _add_box_prim(bm_prim_drives, (3450.0 + d_ic * 50.0, -402.0 - d_ic * 4.5, zg_ic + 0.24), (14.0, 0.28, 0.02), yaw=math.radians(-5.2), mat_index=15)
    # NW diagonal Primorskoye Highway approach curving cleanly into Primorskiy Prospekt right west of ZSD (Photo #2!)
    _add_box_prim(bm_prim_drives, (icx - 84.0, icy + 68.0, zg_ic + 0.14), (170.0, 18.0, 0.18), yaw=math.radians(-38.0), mat_index=0)
    # ONE real compact curved teardrop exit/entry loop tucked west/southwest of ZSD + sleek north slip-ramps (Photo #2!)
    lx_w, ly_w = icx - 66.0, icy - 64.0
    _add_disc_prism(bm_prim_drives, lx_w, ly_w, 42.0, 42.0, zg_ic + 0.08, zg_ic + 0.19, segments=22, mat_side=0, mat_top=0)
    _add_disc_prism(bm_prim_drives, lx_w, ly_w, 31.0, 31.0, zg_ic + 0.14, zg_ic + 0.24, segments=20, mat_side=2, mat_top=2)
    _add_organic_foliage_cluster(bm_prim_drives, lx_w, ly_w, zg_ic + 0.24, _det_hash(lx_w, ly_w, salt=749), mode="birch", mat_pine=4, mat_birch=5, mat_bark=6)
    # Sleek tapered slip-ramp ribbons connecting Primorskiy Prospekt onto ZSD Planernaya corridor
    _add_box_prim(bm_prim_drives, (icx + 28.0, icy + 62.0, zg_ic + 0.14), (118.0, 11.0, 0.16), yaw=math.radians(74.0), mat_index=0)
    _add_box_prim(bm_prim_drives, (icx - 26.0, icy + 56.0, zg_ic + 0.14), (112.0, 11.0, 0.16), yaw=math.radians(76.0), mat_index=0)

    # Sprint 43: Seamless Mid-Far Primorsky District Continuation (X = 2560..4550m, Y = -420..2150m)
    # 5 varied St. Petersburg architectural typologies (twin-tower courtyard, 3-wing U-block, point tower,
    # 3-step terraced cascade slab & low-rise school/civic courtyard) — ZERO bare flat boxes!
    primorsky_ext_blocks = [
        # (x_start, x_end, y_start, y_end, step_x, step_y)
        (2580.0, 4480.0, -360.0, 480.0, 114.0, 110.0),
        (2580.0, 4420.0, 520.0, 2080.0, 124.0, 118.0),
    ]
    for xs0, xs1, ys0, ys1, stx, sty in primorsky_ext_blocks:
        gx = xs0
        while gx <= xs1:
            gy = ys0
            while gy <= ys1:
                h_s = _det_hash(gx, gy, salt=31)
                if h_s > 0.20:
                    jx = gx + (_det_hash(gx, gy, salt=32) - 0.5) * 28.0
                    jy = gy + (_det_hash(gx, gy, salt=33) - 0.5) * 28.0
                    # CRITICAL (Sprint 48): Keep >= 98m center clearance from Northern ZSD / Planernaya corridor
                    # and >= 155m from Primorskiy Prospekt interchange so ZERO buildings EVER intersect ZSD!
                    if (
                        _dist_to_zsd_north(jx, jy) < 98.0
                        or _dist_to_zsd_north(gx, gy) < 92.0
                        or math.hypot(jx - ZSD_PRIMORSKIY_INTERCHANGE_XY[0], jy - ZSD_PRIMORSKIY_INTERCHANGE_XY[1]) < 155.0
                    ):
                        gy += sty
                        continue
                    s_typ = _det_hash(gx, gy, salt=434)
                    s_h = _det_hash(gx, gy, salt=34)
                    s_w = _det_hash(gx, gy, salt=35)
                    s_d = _det_hash(gx, gy, salt=36)
                    byaw = 0.16 + (_det_hash(gx, gy, salt=435) - 0.5) * 0.16 + (math.pi * 0.5 if _det_hash(gx, gy, salt=37) > 0.5 else 0.0)
                    ca_e, sa_e = math.cos(byaw), math.sin(byaw)
                    wm = 1 if h_s < 0.46 else (2 if h_s < 0.76 else 0)
                    roof_acc = 12 if (_det_hash(gx, gy, salt=436) > 0.45) else 13
                    zg_ext = _ground_z_at(jx, jy, z_sampler) - 0.60

                    if s_typ < 0.14:
                        # Type 5: Low-rise school / kindergarten / civic courtyard (breaks uniform high-rise wall!)
                        bh_c = 13.5 + 7.5 * s_h
                        bw_c = 34.0 + 16.0 * s_w
                        bd_c = 14.0 + 5.0 * s_d
                        _add_spb_modern_tower_block(
                            bm_primorsky, jx, jy, zg_ext, bw_c, bd_c, bh_c, byaw,
                            mat_wall=1, mat_trim=4, mat_glass=3, mat_plinth=5, mat_roof_accent=roof_acc, seed=0.18,
                            add_balconies=False,
                        )
                    elif s_typ < 0.34:
                        # Type 3: Slender Landmark Point Tower (62-88m) + low commercial annex
                        bh_t = 62.0 + 26.0 * s_h
                        bw_t = 22.0 + 9.0 * s_w
                        bd_t = 20.0 + 8.0 * s_d
                        _add_spb_modern_tower_block(
                            bm_primorsky, jx, jy, zg_ext, bw_t, bd_t, bh_t, byaw,
                            mat_wall=wm, mat_trim=4, mat_glass=3, mat_plinth=5, mat_roof_accent=roof_acc, seed=s_h,
                            add_balconies=True,
                        )
                    elif s_typ < 0.58:
                        # Type 1: Stepped Twin-Tower Courtyard Ensemble over shared plinth
                        bh1 = 48.0 + 28.0 * s_h
                        bh2 = bh1 * (0.72 + 0.22 * s_w)
                        _add_box_prim(bm_primorsky, (jx, jy, zg_ext + 2.8), (54.0, 26.0, 5.6), yaw=byaw, mat_index=5)
                        t1x, t1y = jx - 15.0 * ca_e, jy - 15.0 * sa_e
                        t2x, t2y = jx + 15.0 * ca_e + 5.0 * sa_e, jy + 15.0 * sa_e - 5.0 * ca_e
                        _add_spb_modern_tower_block(bm_primorsky, t1x, t1y, zg_ext, 23.0, 17.5, bh1, byaw, wm, 4, 3, 5, roof_acc, s_h)
                        _add_spb_modern_tower_block(bm_primorsky, t2x, t2y, zg_ext, 21.0, 16.5, bh2, byaw, (1 if wm == 2 else 2), 4, 3, 5, roof_acc, s_w)
                    elif s_typ < 0.80:
                        # Type 4: 3-Step Cascading Terraced Slab (authentic modern SPb waterfront massing)
                        bh_b = 54.0 + 22.0 * s_h
                        bw_b = 44.0 + 22.0 * s_w
                        bd_b = 15.5 + 5.5 * s_d
                        _add_spb_modern_tower_block(bm_primorsky, jx, jy, zg_ext, bw_b * 0.52, bd_b, bh_b, byaw, wm, 4, 3, 5, roof_acc, s_h)
                        sx1 = jx + bw_b * 0.42 * ca_e
                        sy1 = jy + bw_b * 0.42 * sa_e
                        _add_spb_modern_tower_block(bm_primorsky, sx1, sy1, zg_ext, bw_b * 0.36, bd_b * 0.96, bh_b * 0.76, byaw, wm, 4, 3, 5, roof_acc, s_w, add_balconies=False)
                        sx2 = jx - bw_b * 0.38 * ca_e
                        sy2 = jy - bw_b * 0.38 * sa_e
                        _add_spb_modern_tower_block(bm_primorsky, sx2, sy2, zg_ext, bw_b * 0.28, bd_b * 0.94, bh_b * 0.58, byaw, wm, 4, 3, 5, roof_acc, s_d, add_balconies=False)
                    else:
                        # Type 2: Stepped L/U Perimeter Courtyard Block
                        bh = 42.0 + 28.0 * s_h
                        bw = 42.0 + 24.0 * s_w
                        bd = 15.0 + 6.0 * s_d
                        _add_spb_modern_tower_block(bm_primorsky, jx, jy, zg_ext, bw, bd, bh, byaw, wm, 4, 3, 5, roof_acc, s_h)
                        wx = jx + (bw * 0.36) * ca_e - (bd * 1.15) * sa_e
                        wy = jy + (bw * 0.36) * sa_e + (bd * 1.15) * ca_e
                        bh2 = bh * (0.76 + 0.20 * _det_hash(gx, gy, salt=39))
                        _add_spb_modern_tower_block(bm_primorsky, wx, wy, zg_ext, bd, bw * 0.68, bh2, byaw, wm, 4, 3, 5, roof_acc, s_d, add_balconies=False)
                    primorsky_count += 1
                gy += sty
            gx += stx

    # 3D Olgino & Historic Lakhta Local Village Lanes (from OSM residential/service ways)
    for r in osm_data.get("roads_bridges", []):
        hw = str(r.get("highway") or "").lower()
        if hw not in ("residential", "living_street", "unclassified", "service", "track"):
            continue
        if r.get("bridge") or r.get("railway"):
            continue
        rname = str(r.get("name") or "").lower()
        if "приморск" in rname or "зсд" in rname:
            continue
        r_pts = r.get("pts_xy") or []
        if len(r_pts) < 2:
            continue
        rcx = sum(p[0] for p in r_pts) / len(r_pts)
        rcy = sum(p[1] for p in r_pts) / len(r_pts)
        if not _is_olgino_or_lakhta_cottage_zone(rcx, rcy) or _in_peninsula_kz2_zone(rcx, rcy):
            continue
        hw_w = 2.6 if hw in ("residential", "unclassified") else 1.85
        _add_extruded_strip(
            bm_olg_plots, _simplify_polyline(r_pts, min_step=4.0), hw_w,
            z_top_fn=lambda x, y: _ground_z_at(x, y, z_sampler) + 0.09,
            z_bot_fn=lambda x, y, zt: zt - 0.24,
            mat_index=2,
        )
        # Residential lane parked cars along Olgino / Lakhta village streets (R <= 2150m)
        if hw in ("residential", "unclassified") and len(r_pts) >= 2 and math.hypot(rcx, rcy) <= 2150.0:
            if _det_hash(rcx, rcy, salt=165) > 0.35:
                p0_v, p1_v = r_pts[0], r_pts[1]
                vx_r, vy_r = p1_v[0] - p0_v[0], p1_v[1] - p0_v[1]
                vl_r = max(1e-4, math.hypot(vx_r, vy_r))
                nx_r, ny_r = -vy_r / vl_r, vx_r / vl_r
                mx_r, my_r = 0.5 * (p0_v[0] + p1_v[0]) + nx_r * 2.0, 0.5 * (p0_v[1] + p1_v[1]) + ny_r * 2.0
                _add_sculpted_parked_car(
                    bm_olg_plots, mx_r, my_r, _ground_z_at(mx_r, my_r, z_sampler) + 0.08,
                    math.atan2(vy_r, vx_r), mat_body=(8, 9, 17)[int(_det_hash(mx_r, my_r, salt=166) * 3.0) % 3],
                    mat_glass=10, mat_wheel=14, mat_lamp=12,
                    mat_alloy=15, mat_tail=16, mat_trim=11,
                )

    obj_cot = _finalize_bmesh_obj(
        bm_cottages,
        "Mesh_SPB_Olgino_Lakhta_Cottages",
        "SPB_Olgino_Lakhta_Cottages",
        parent_col,
        [mat_cot_wall, mat_cot_roof, mat_mullion, mat_cot_win, mat_granite, mat_brick, mat_cot_door],
        stage=1,
    )
    if obj_cot:
        obj_cot["cottage_count"] = cottage_count

    obj_olg_plots = _finalize_bmesh_obj(
        bm_olg_plots,
        "Mesh_SPB_Olgino_Village_Plots_And_Lanes",
        "SPB_Olgino_Village_Plots_And_Lanes",
        parent_col,
        [mat_grass, mat_fence, mat_asphalt, mat_granite, mat_pine, mat_birch, mat_bark, mat_greenhouse,
         mat_car_silver, mat_car_cobalt, mat_office, mat_mullion, mat_lamp, mat_playground,
         mat_car_tire, mat_car_alloy, mat_car_tail, mat_car_pearl],
        stage=1,
    )

    obj_comm = _finalize_bmesh_obj(
        bm_olg_comm,
        "Mesh_SPB_Olgino_LowRise_Commercial",
        "SPB_Olgino_LowRise_Commercial",
        parent_col,
        [mat_cream, mat_grey, mat_mullion, mat_office, mat_silver],
        stage=1,
    )
    if obj_comm:
        obj_comm["commercial_count"] = comm_count

    obj_prim = _finalize_bmesh_obj(
        bm_primorsky,
        "Mesh_SPB_Primorsky_Residential_District",
        "SPB_Primorsky_Residential_District",
        parent_col,
        [mat_brick, mat_cream, mat_grey, mat_office, mat_mullion, mat_granite, mat_travertine, mat_pav_stone, mat_silver, mat_warm_cove, mat_merc_blue_led, mat_skylight_glass, mat_roof_green, mat_roof_terra],
        stage=1,
    )
    if obj_prim:
        obj_prim["primorsky_buildings_count"] = primorsky_count

    obj_prim_drives = _finalize_bmesh_obj(
        bm_prim_drives,
        "Mesh_SPB_Primorsky_Courtyards_And_Drives",
        "SPB_Primorsky_Courtyards_And_Drives",
        parent_col,
        [mat_asphalt, mat_granite, mat_grass, mat_urb_gnd, mat_pine, mat_birch, mat_bark, mat_playground,
         mat_lamp, mat_car_silver, mat_car_cobalt, mat_office, mat_mullion, mat_epdm_red, mat_epdm_green, mat_road_paint,
         mat_car_tire, mat_car_alloy, mat_car_tail, mat_car_pearl],
        stage=1,
    )

    return [o for o in (obj_cot, obj_olg_plots, obj_comm, obj_prim, obj_prim_drives) if o is not None]



# ==============================================================================
# 2. GEOMETRY PRIMITIVES FOR PARK 300-LETIYA, BRIDGES & BAY LANDMARKS
# ==============================================================================

def _add_disc_prism(bm, cx, cy, r_bot, r_top, z_bot, z_top, segments=24, mat_side=0, mat_top=None, cap_bot=False):
    if r_bot <= 0.01 or r_top <= 0.01 or z_top <= z_bot + 0.01:
        return
    t_idx = mat_side if mat_top is None else mat_top
    vb = [
        bm.verts.new((cx + r_bot * math.cos(2.0 * math.pi * i / segments),
                      cy + r_bot * math.sin(2.0 * math.pi * i / segments), z_bot))
        for i in range(segments)
    ]
    vt = [
        bm.verts.new((cx + r_top * math.cos(2.0 * math.pi * i / segments),
                      cy + r_top * math.sin(2.0 * math.pi * i / segments), z_top))
        for i in range(segments)
    ]
    for i in range(segments):
        inext = (i + 1) % segments
        try:
            f = bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
            f.material_index = mat_side
        except ValueError:
            pass
    try:
        ft = bm.faces.new(vt)
        ft.material_index = t_idx
    except ValueError:
        pass
    if cap_bot:
        try:
            fb = bm.faces.new(list(reversed(vb)))
            fb.material_index = mat_side
        except ValueError:
            pass


def _resample_polyline(pts, step=12.0):
    if len(pts) < 2:
        return list(pts)
    out = [tuple(pts[0])]
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        seg_l = math.hypot(x1 - x0, y1 - y0)
        if seg_l < 1e-4:
            continue
        n_sub = max(1, int(math.ceil(seg_l / step)))
        for s in range(1, n_sub + 1):
            t = s / n_sub
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    return out


def _add_sloped_beach_ribbon(bm, shore_pts, inland_w=26.0, offshore_w=22.0, z_inland=0.58, z_shore=-0.05, z_offshore=-1.05, mat_index=0, mat_foam=None):
    """Sprint 35: Smooth 5-profile coastal beach strip tapering cleanly underwater at BOTH ends (ZERO sharp rectangular cutoffs!) + optional surf foam ribbon."""
    pts = _resample_polyline(shore_pts, step=8.0)
    n = len(pts)
    if n < 2:
        return
    rows = []
    foam_rows = []
    taper_n = max(3.0, min(6.0, n * 0.22))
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
            dx, dy, ln = 1.0, 0.0, 1.0
        nx_in, ny_in = -dy / ln, dx / ln
        # Ensure normal points inland toward Park 300-letiya center (1260, -480)
        if (1260.0 - x) * nx_in + (-480.0 - y) * ny_in < 0.0:
            nx_in, ny_in = -nx_in, -ny_in

        # Smoothstep end-taper: smoothly sinks width & elevation beneath Z=-0.68m at both beach endpoints!
        u_end = min(i / taper_n, (n - 1 - i) / taper_n, 1.0)
        ef = u_end * u_end * (3.0 - 2.0 * u_end)
        # Gentle organic shoreline cove undulation
        wave_off = (1.65 * math.sin(i * 0.62) + 0.85 * math.cos(i * 1.31)) * ef
        iw = inland_w * (0.22 + 0.78 * ef)
        ow = offshore_w * (0.35 + 0.65 * ef)
        z_sub = -0.68
        z0 = z_sub + (z_inland - z_sub) * ef
        z1 = z_sub + (0.38 - z_sub) * ef
        z2 = z_sub + (0.14 - z_sub) * ef
        z3 = z_sub + (z_shore - z_sub) * ef
        z4 = z_offshore

        sx = x + nx_in * wave_off
        sy = y + ny_in * wave_off
        v_in = bm.verts.new((sx + nx_in * iw, sy + ny_in * iw, z0))
        v_hi = bm.verts.new((sx + nx_in * (iw * 0.52), sy + ny_in * (iw * 0.52), z1))
        v_mid = bm.verts.new((sx + nx_in * (iw * 0.16), sy + ny_in * (iw * 0.16), z2))
        v_sh = bm.verts.new((sx, sy, z3))
        v_off = bm.verts.new((sx - nx_in * ow, sy - ny_in * ow, z4))
        rows.append((v_in, v_hi, v_mid, v_sh, v_off))

        if mat_foam is not None:
            # Delicate wavy surf-foam band hugging the Z=+0.032m waterline (submerges smoothly at tapered ends!)
            zf = -0.18 + (0.032 - (-0.18)) * ef
            fw = 1.45 * (0.25 + 0.75 * ef)
            f_in = bm.verts.new((sx + nx_in * (fw * 0.95), sy + ny_in * (fw * 0.95), zf))
            f_out = bm.verts.new((sx - nx_in * (fw * 1.15), sy - ny_in * (fw * 1.15), zf - 0.015))
            foam_rows.append((f_in, f_out))

    for i in range(n - 1):
        r0 = rows[i]
        r1 = rows[i + 1]
        for k in range(4):
            try:
                f = bm.faces.new((r0[k], r1[k], r1[k + 1], r0[k + 1]))
                f.material_index = mat_index
                f.smooth = True
            except ValueError:
                pass
        if mat_foam is not None:
            fr0, fr1 = foam_rows[i], foam_rows[i + 1]
            try:
                ff = bm.faces.new((fr0[0], fr1[0], fr1[1], fr0[1]))
                ff.material_index = mat_foam
                ff.smooth = True
            except ValueError:
                pass


def _add_waving_flag_banner(
    bm,
    pole_xy,
    z_top,
    length=60.0,
    height=40.0,
    wind_yaw=0.65,
    mat_index=0,
    sleeve_mat_idx=1,
    clip_mat_idx=2,
    mast_r_base=2.00,
    mast_r_top=0.425,
    mast_z0=4.2,
    mast_h=179.5,
):
    """
    Creates a cinema-grade 64x40 double-sided Solidify cloth flag banner (60m x 40m)
    with exact [0, 1]^2 UVMap on both faces, stitched perimeter hem, reinforced hoist
    sleeve, and 8 circular collar rings clamping directly onto the tapered mast
    with zero air gap.
    """
    px, py = pole_xy
    ux, uy = math.cos(wind_yaw), math.sin(wind_yaw)
    vx, vy = -uy, ux
    nx, nz = 64, 40
    z_bot = z_top - height
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.active or bm.loops.layers.uv.new("UVMap")

    def _mast_r_at(z):
        f = max(0.0, min(1.0, (z - mast_z0) / max(1.0, mast_h)))
        return mast_r_base + (mast_r_top - mast_r_base) * f

    r_hoist_top = _mast_r_at(z_top)
    r_hoist_bot = _mast_r_at(z_bot)
    hoist_off = 0.5 * (r_hoist_top + r_hoist_bot) + 0.14  # Clamped directly against mast skin!

    half_thick = 0.045
    grid_f = []
    grid_b = []
    for iz in range(nz + 1):
        fz = iz / nz
        zz = z_bot + fz * height
        r_m = _mast_r_at(zz)
        dist_start = r_m + 0.16
        row_f = []
        row_b = []
        for ix in range(nx + 1):
            fx = ix / nx
            dist = dist_start + fx * length
            amp = (fx ** 1.10) * 4.2
            wave = amp * (
                0.65 * math.sin(fx * 3.2 * math.pi - fz * 1.15)
                + 0.25 * math.sin(fx * 6.4 * math.pi + fz * 1.65)
                + 0.10 * math.sin(fx * 11.2 * math.pi - fz * 2.4)
            )
            flutter = (fx ** 2.2) * 0.72 * math.sin(fx * 14.0 * math.pi + fz * 3.2)
            droop = (fx ** 1.45) * 3.8 + (1.0 - fz) * (fx ** 1.18) * 1.40
            wx = px + dist * ux + (wave + flutter) * vx
            wy = py + dist * uy + (wave + flutter) * vy
            wz = zz - droop
            row_f.append(bm.verts.new((wx + half_thick * vx, wy + half_thick * vy, wz)))
            row_b.append(bm.verts.new((wx - half_thick * vx, wy - half_thick * vy, wz)))
        grid_f.append(row_f)
        grid_b.append(row_b)

    for iz in range(nz):
        v0 = iz / nz
        v1 = (iz + 1) / nz
        for ix in range(nx):
            u0 = ix / nx
            u1 = (ix + 1) / nx
            # Front cloth quad
            try:
                f1 = bm.faces.new((grid_f[iz][ix], grid_f[iz][ix + 1], grid_f[iz + 1][ix + 1], grid_f[iz + 1][ix]))
                f1.material_index = mat_index
                f1.smooth = True
                for loop, uv in zip(f1.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass
            # Back cloth quad (reversed winding for outward normal, mirrored horizontal UV)
            try:
                f2 = bm.faces.new((grid_b[iz][ix + 1], grid_b[iz][ix], grid_b[iz + 1][ix], grid_b[iz + 1][ix + 1]))
                f2.material_index = mat_index
                f2.smooth = True
                for loop, uv in zip(f2.loops, ((u1, v0), (u0, v0), (u0, v1), (u1, v1))):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass

    # Stitched perimeter hem edges (top, bottom, fly) sealing the 9cm Solidify cloth thickness
    for ix in range(nx):
        u0, u1 = ix / nx, (ix + 1) / nx
        for row_idx, v_hem, flip in ((0, 0.0, False), (nz, 1.0, True)):
            try:
                verts_h = (grid_b[row_idx][ix], grid_b[row_idx][ix + 1], grid_f[row_idx][ix + 1], grid_f[row_idx][ix])
                if flip:
                    verts_h = (grid_f[row_idx][ix], grid_f[row_idx][ix + 1], grid_b[row_idx][ix + 1], grid_b[row_idx][ix])
                fh = bm.faces.new(verts_h)
                fh.material_index = mat_index
                for loop, uv in zip(fh.loops, ((u0, v_hem), (u1, v_hem), (u1, v_hem), (u0, v_hem))):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass
    for iz in range(nz):
        v0, v1 = iz / nz, (iz + 1) / nz
        try:
            fh = bm.faces.new((grid_f[iz][nx], grid_b[iz][nx], grid_b[iz + 1][nx], grid_f[iz + 1][nx]))
            fh.material_index = mat_index
            for loop, uv in zip(fh.loops, ((1.0, v0), (1.0, v0), (1.0, v1), (1.0, v1))):
                loop[uv_layer].uv = uv
        except ValueError:
            pass

    # Reinforced white hoist sleeve (`shkatorina`) directly along the mast halyard
    _add_strut(
        bm,
        (px + (r_hoist_bot + 0.14) * ux, py + (r_hoist_bot + 0.14) * uy, z_bot - 0.12),
        (px + (r_hoist_top + 0.14) * ux, py + (r_hoist_top + 0.14) * uy, z_top + 0.12),
        radius=0.18, segments=10, mat_index=sleeve_mat_idx, smooth=True,
    )

    # 8 mast-clamping hoist collar rings & snap-swivel shackles (ZERO air gap!)
    for gi in range(8):
        gf = gi / 7.0
        zg = z_bot + 0.4 + gf * (height - 0.8)
        rm = _mast_r_at(zg)
        # Circular stainless collar ring hugging the tapered mast
        _add_disc_prism(bm, px, py, rm + 0.11, rm + 0.11, zg - 0.16, zg + 0.16, segments=20, mat_side=clip_mat_idx, mat_top=clip_mat_idx)
        # Snap-swivel shackle locking sleeve directly to collar ring
        _add_strut(bm, (px + rm * ux, py + rm * uy, zg), (px + (rm + 0.24) * ux, py + (rm + 0.24) * uy, zg), radius=0.07, segments=5, mat_index=clip_mat_idx)


def _add_craggy_boulder(bm, cx, cy, cz, rx, ry, rz, mat_index=0, seed=0.0):
    """Sprint 35: Angular faceted Baltic granite riprap boulder (flat fracture planes, sharp ridges — ZERO smooth orange potatoes!)."""
    u_seg = 7
    v_rings = 3
    yaw_r = seed * 6.28318
    cyaw, syaw = math.cos(yaw_r), math.sin(yaw_r)

    def _xform(lx, ly, lz):
        return (cx + lx * cyaw - ly * syaw, cy + lx * syaw + ly * cyaw, cz + lz)

    # Flattened granite base + fractured peak vertex
    v_bot = bm.verts.new(_xform(0.0, 0.0, -rz * 0.72))
    v_top = bm.verts.new(_xform(rx * 0.14 * math.sin(seed * 9.3), ry * 0.14 * math.cos(seed * 7.7), rz * (0.86 + 0.22 * math.sin(seed * 5.1))))
    rings = []
    for vi in range(1, v_rings):
        phi = -0.38 * math.pi + 0.82 * math.pi * (vi / v_rings)
        cp = math.cos(phi)
        sp = math.sin(phi)
        ring = []
        for ui in range(u_seg):
            theta = 2.0 * math.pi * (ui / u_seg) + vi * 0.42
            # Sharp angular crystalline cleavage & ridge displacement
            h_v = _det_hash(cx + ui * 3.1 + vi * 7.7, cy + seed * 11.3, salt=341 + ui)
            h_z = _det_hash(cy + ui * 5.3, cx + vi * 4.1 + seed * 8.9, salt=351 + ui)
            wob = 0.72 + 0.56 * h_v
            lx = rx * cp * wob * math.cos(theta)
            ly = ry * cp * wob * math.sin(theta)
            lz = rz * (sp * (0.82 + 0.34 * h_z))
            ring.append(bm.verts.new(_xform(lx, ly, lz)))
        rings.append(ring)

    for ui in range(u_seg):
        un = (ui + 1) % u_seg
        try:
            f = bm.faces.new((v_bot, rings[0][un], rings[0][ui]))
            f.material_index = mat_index
            f.smooth = False
        except ValueError:
            pass
        try:
            f = bm.faces.new((rings[-1][ui], rings[-1][un], v_top))
            f.material_index = mat_index
            f.smooth = False
        except ValueError:
            pass
    for vi in range(len(rings) - 1):
        r0, r1 = rings[vi], rings[vi + 1]
        for ui in range(u_seg):
            un = (ui + 1) % u_seg
            try:
                f = bm.faces.new((r0[ui], r0[un], r1[un], r1[ui]))
                f.material_index = mat_index
                f.smooth = False
            except ValueError:
                pass


def _add_organic_blob(bm, cx, cy, cz, rx, ry, rz, mat_index=0, u_seg=10, v_rings=4, jitter_seed=0.0, smooth=True):
    """O(1) direct BMesh ellipsoid/faceted cluster (zero bmesh.ops overhead)."""
    v_bot = bm.verts.new((cx, cy, cz - rz * (1.0 + 0.14 * math.sin(jitter_seed * 7.1) if jitter_seed else 1.0)))
    v_top = bm.verts.new((cx, cy, cz + rz * (1.0 + 0.14 * math.cos(jitter_seed * 5.3) if jitter_seed else 1.0)))
    rings = []
    for vi in range(1, v_rings):
        phi = -0.5 * math.pi + math.pi * (vi / v_rings)
        cp = math.cos(phi)
        sp = math.sin(phi)
        ring = []
        for ui in range(u_seg):
            theta = 2.0 * math.pi * (ui / u_seg)
            if jitter_seed:
                wob = 1.0 + 0.22 * math.sin(theta * 3.0 + jitter_seed * 6.28 + vi * 1.7) + 0.12 * math.cos(theta * 5.0 - jitter_seed * 9.1)
                dz_j = 0.14 * math.sin(theta * 2.0 + jitter_seed * 4.3 + vi * 2.1)
            else:
                wob = 1.0
                dz_j = 0.0
            ring.append(bm.verts.new((
                cx + rx * cp * wob * math.cos(theta),
                cy + ry * cp * wob * math.sin(theta),
                cz + rz * (sp + dz_j),
            )))
        rings.append(ring)
    r0 = rings[0]
    for ui in range(u_seg):
        un = (ui + 1) % u_seg
        try:
            f = bm.faces.new((v_bot, r0[un], r0[ui]))
            f.material_index = mat_index
            f.smooth = smooth
        except ValueError:
            pass
    for vi in range(len(rings) - 1):
        ra, rb = rings[vi], rings[vi + 1]
        for ui in range(u_seg):
            un = (ui + 1) % u_seg
            try:
                f = bm.faces.new((ra[ui], ra[un], rb[un], rb[ui]))
                f.material_index = mat_index
                f.smooth = smooth
            except ValueError:
                pass
    rlast = rings[-1]
    for ui in range(u_seg):
        un = (ui + 1) % u_seg
        try:
            f = bm.faces.new((rlast[ui], rlast[un], v_top))
            f.material_index = mat_index
            f.smooth = smooth
        except ValueError:
            pass


def _add_lamp_unit(bm, x, y, z_base, pole_h=5.2, bulb_r=0.45, mat_pole=0, mat_bulb=1):
    _add_strut(bm, (x, y, z_base), (x, y, z_base + pole_h), radius=0.14, segments=6, mat_index=mat_pole, r_top=0.09)
    _add_organic_blob(bm, x, y, z_base + pole_h + bulb_r * 0.5, bulb_r, bulb_r, bulb_r * 0.85, mat_index=mat_bulb, u_seg=8, v_rings=3)


def _add_vintage_park_lantern(bm, x, y, z_base, yaw=0.0, pole_h=4.6, mat_pole=0, mat_bulb=1):
    """Cast-iron St. Petersburg vintage park lantern with fluted pedestal, collar, crown cap & warm globe."""
    _add_disc_prism(bm, x, y, 0.34, 0.24, z_base, z_base + 0.65, segments=8, mat_side=mat_pole, mat_top=mat_pole)
    _add_strut(bm, (x, y, z_base + 0.65), (x, y, z_base + pole_h - 0.55), radius=0.13, segments=8, mat_index=mat_pole, r_top=0.075)
    _add_disc_prism(bm, x, y, 0.24, 0.16, z_base + pole_h - 0.62, z_base + pole_h - 0.42, segments=8, mat_side=mat_pole, mat_top=mat_pole)
    _add_disc_prism(bm, x, y, 0.26, 0.32, z_base + pole_h - 0.42, z_base + pole_h + 0.18, segments=8, mat_side=mat_bulb, mat_top=mat_bulb)
    _add_disc_prism(bm, x, y, 0.38, 0.06, z_base + pole_h + 0.18, z_base + pole_h + 0.48, segments=8, mat_side=mat_pole, mat_top=mat_pole)


def _add_spb_3globe_lamp(bm, x, y, z_base, yaw=0.0, pole_h=5.8, mat_iron=0, mat_globe=1):
    """Sprint 39 Authentic St. Petersburg Fluted Cast-Iron 3-Globe Heritage Candelabra Lamppost (ref_d2_01/02/03)."""
    # Stepped octagonal plinth + flared urn-profile fluted cast-iron base
    _add_disc_prism(bm, x, y, 0.36, 0.30, z_base, z_base + 0.24, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    _add_disc_prism(bm, x, y, 0.30, 0.20, z_base + 0.24, z_base + 0.78, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    _add_disc_prism(bm, x, y, 0.24, 0.14, z_base + 0.78, z_base + 1.24, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    # Tapered fluted cast-iron shaft + decorative mid-ring collar
    _add_strut(bm, (x, y, z_base + 1.20), (x, y, z_base + pole_h - 0.55), radius=0.115, segments=8, mat_index=mat_iron, r_top=0.068)
    _add_disc_prism(bm, x, y, 0.15, 0.15, z_base + pole_h * 0.54, z_base + pole_h * 0.57, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    _add_disc_prism(bm, x, y, 0.17, 0.12, z_base + pole_h - 0.62, z_base + pole_h - 0.42, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    # Central top stalk + frosted milk-glass top globe
    _add_strut(bm, (x, y, z_base + pole_h - 0.44), (x, y, z_base + pole_h + 0.08), radius=0.055, segments=6, mat_index=mat_iron, r_top=0.042)
    _add_disc_prism(bm, x, y, 0.16, 0.10, z_base + pole_h - 0.04, z_base + pole_h + 0.08, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    _add_organic_blob(bm, x, y, z_base + pole_h + 0.26, 0.22, 0.22, 0.22, mat_index=mat_globe, u_seg=10, v_rings=5)
    # Twin graceful curved scroll side arms w/ cupped ornamental bells & frosted globes
    tx, ty = math.cos(yaw), math.sin(yaw)
    for sgn in (-1.0, 1.0):
        ax1, ay1 = x + sgn * 0.34 * tx, y + sgn * 0.34 * ty
        ax2, ay2 = x + sgn * 0.64 * tx, y + sgn * 0.64 * ty
        _add_strut(bm, (x, y, z_base + pole_h - 0.50), (ax1, ay1, z_base + pole_h - 0.08), radius=0.036, segments=5, mat_index=mat_iron)
        _add_strut(bm, (ax1, ay1, z_base + pole_h - 0.08), (ax2, ay2, z_base + pole_h - 0.24), radius=0.032, segments=5, mat_index=mat_iron)
        # Ornate cast-iron bell canopy cap over suspended side globe
        _add_disc_prism(bm, ax2, ay2, 0.24, 0.06, z_base + pole_h - 0.32, z_base + pole_h - 0.14, segments=8, mat_side=mat_iron, mat_top=mat_iron)
        _add_organic_blob(bm, ax2, ay2, z_base + pole_h - 0.44, 0.20, 0.20, 0.20, mat_index=mat_globe, u_seg=10, v_rings=5)


def _add_spb_hex_lantern_lamp(bm, x, y, z_base, pole_h=4.7, mat_iron=0, mat_globe=1):
    """Sprint 39 Authentic St. Petersburg Cast-Iron Hexagonal Glass-Lantern Coastal Lamppost (ref_d2_08/09)."""
    # Stepped octagonal flared cast-iron pedestal
    _add_disc_prism(bm, x, y, 0.30, 0.24, z_base, z_base + 0.22, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    _add_disc_prism(bm, x, y, 0.24, 0.14, z_base + 0.22, z_base + 0.84, segments=8, mat_side=mat_iron, mat_top=mat_iron)
    # Tapered fluted cast-iron column & scroll collar
    _add_strut(bm, (x, y, z_base + 0.80), (x, y, z_base + pole_h - 0.68), radius=0.095, segments=8, mat_index=mat_iron, r_top=0.058)
    _add_disc_prism(bm, x, y, 0.14, 0.10, z_base + pole_h - 0.72, z_base + pole_h - 0.56, segments=6, mat_side=mat_iron, mat_top=mat_iron)
    # 6-sided tapered glazed lantern body (inner glowing frosted glass + 6 crisp black iron corner ribs)
    zb_l = z_base + pole_h - 0.56
    zt_l = z_base + pole_h + 0.04
    _add_disc_prism(bm, x, y, 0.15, 0.24, zb_l, zt_l, segments=6, mat_side=mat_globe, mat_top=mat_globe)
    for k in range(6):
        a = 2.0 * math.pi * k / 6.0
        _add_strut(
            bm,
            (x + 0.16 * math.cos(a), y + 0.16 * math.sin(a), zb_l - 0.02),
            (x + 0.255 * math.cos(a), y + 0.255 * math.sin(a), zt_l + 0.02),
            radius=0.018, segments=4, mat_index=mat_iron,
        )
    # Tiered 6-sided cast-iron pagoda canopy hood + spire finial
    _add_disc_prism(bm, x, y, 0.31, 0.16, zt_l, zt_l + 0.16, segments=6, mat_side=mat_iron, mat_top=mat_iron)
    _add_disc_prism(bm, x, y, 0.16, 0.03, zt_l + 0.16, zt_l + 0.34, segments=6, mat_side=mat_iron, mat_top=mat_iron)


def _add_spb_park_bench(bm, x, y, z_base, yaw=0.0, mat_iron=0, mat_wood=1):
    """Sprint 39 Classic St. Petersburg Cast-Iron Scroll-Leg & Slatted Timber Park Bench (ref_d2_02/03)."""
    ca, sa = math.cos(yaw), math.sin(yaw)

    def bp(lx, ly, lz):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z_base + lz)

    # 3 ornate cast-iron side/center leg frames
    for lx in (-0.98, 0.0, 0.98):
        _add_box_prim(bm, bp(lx, 0.0, 0.22), (0.07, 0.62, 0.44), yaw=yaw, mat_index=mat_iron)
        _add_box_prim(bm, bp(lx, -0.26, 0.64), (0.07, 0.08, 0.50), yaw=yaw, mat_index=mat_iron)
        if abs(lx) > 0.5:
            _add_box_prim(bm, bp(lx, 0.02, 0.60), (0.07, 0.56, 0.06), yaw=yaw, mat_index=mat_iron)
    # 4 contoured timber seat slats & 3 timber backrest slats
    for sy in (-0.18, -0.04, 0.10, 0.24):
        _add_box_prim(bm, bp(0.0, sy, 0.45), (2.25, 0.10, 0.042), yaw=yaw, mat_index=mat_wood)
    for sz in (0.62, 0.75, 0.88):
        _add_box_prim(bm, bp(0.0, -0.24 - (sz - 0.62) * 0.22, sz), (2.25, 0.045, 0.10), yaw=yaw, mat_index=mat_wood)


def _add_spb_linden_tree(bm, x, y, zg, seed, mat_leaf=0, mat_bark=1, tall=True):
    """Sprint 39 Towering Mature St. Petersburg Boulevard Linden w/ clear straight trunk & dense feathered canopy (ref_d2_01; ZERO clay spheres!)."""
    s2 = _det_hash(x * 0.67, y * 1.13, salt=411)
    s3 = _det_hash(x * 1.29, y * 0.79, salt=412)
    z_base = zg - 0.15
    th = (13.6 + 3.2 * s2) if tall else (10.2 + 2.4 * s2)
    rad = (4.6 + 1.1 * s3) if tall else (3.4 + 0.9 * s3)
    lean_x = (s2 - 0.5) * 0.55
    lean_y = (s3 - 0.5) * 0.55
    # Tall clear dark-bark trunk rising to 3.6..4.4m pedestrian clearance before forking
    p_fork = (x + lean_x * 0.35, y + lean_y * 0.35, z_base + th * 0.29)
    p_upper = (x + lean_x * 0.75, y + lean_y * 0.75, z_base + th * 0.66)
    _add_strut(bm, (x, y, z_base), p_fork, radius=0.31, segments=6, mat_index=mat_bark, r_top=0.22)
    _add_strut(bm, p_fork, p_upper, radius=0.22, segments=5, mat_index=mat_bark, r_top=0.11)
    # 7 upward-spreading primary limbs + 35 dense scalloped botanical leaf-spray bough clusters
    for li in range(7):
        ang = seed * 6.28 + 2.0 * math.pi * li / 7.0 + (_det_hash(x + li, y, salt=415) - 0.5) * 0.30
        r_l = rad * (0.68 + 0.28 * _det_hash(x, y + li, salt=416))
        z_l = z_base + th * (0.50 + 0.28 * _det_hash(x + li, y + li, salt=417))
        lx = p_fork[0] + r_l * math.cos(ang)
        ly = p_fork[1] + r_l * math.sin(ang)
        _add_strut(bm, p_fork, (lx, ly, z_l), radius=0.13, segments=5, mat_index=mat_bark, r_top=0.045)
        for ti in range(5):
            f_t = 0.42 + 0.16 * ti
            ang_t = ang + (ti - 2.0) * 0.38
            sx = p_fork[0] + (lx - p_fork[0]) * f_t + 0.85 * math.cos(ang_t)
            sy = p_fork[1] + (ly - p_fork[1]) * f_t + 0.85 * math.sin(ang_t)
            sz = z_l + (ti - 1.8) * 1.15
            sp = rad * (0.56 + 0.16 * _det_hash(sx, sy, salt=420 + ti))
            _add_leaf_bough_spray(bm, sx, sy, sz, span=sp, depth_r=sp * 0.92, height_r=sp * 0.72, yaw=ang_t, tilt=0.10 - 0.16 * (ti == 0), mat_index=mat_leaf, seed=seed + li * 0.3 + ti * 0.17)
    # Full sunlit cathedral crown dome top (6 lush apex leaf clusters)
    for ai in range(6):
        aa = seed * 6.28 + ai * (math.pi / 3.0)
        ar = rad * (0.14 if ai == 0 else 0.48)
        _add_leaf_bough_spray(
            bm, x + lean_x + ar * math.cos(aa), y + lean_y + ar * math.sin(aa), z_base + th * (0.90 + 0.06 * (ai == 0)),
            span=rad * 0.66, depth_r=rad * 0.60, height_r=rad * 0.50, yaw=aa, tilt=0.22, mat_index=mat_leaf, seed=seed + 1.9 + ai * 0.25,
        )


def _add_blue_spruce_tree(bm, x, y, zg, seed, mat_spruce=0, mat_bark=1):
    """Sprint 39 Tall Pyramidal St. Petersburg Victory Park Blue Spruce w/ 9 lush overlapping needle whorls (ref_d2_03; ZERO clay spheres!)."""
    s2 = _det_hash(x * 0.81, y * 1.27, salt=431)
    s3 = _det_hash(x * 1.17, y * 0.71, salt=432)
    z_base = zg - 0.15
    th = 12.2 + 4.4 * s2
    r_base = 3.4 + 1.05 * s3
    _add_strut(bm, (x, y, z_base), (x, y, z_base + th * 0.94), radius=0.24, segments=6, mat_index=mat_bark, r_top=0.04)
    whorls = (
        (0.14, 1.04, 7), (0.24, 0.96, 7), (0.35, 0.86, 6), (0.46, 0.74, 6),
        (0.56, 0.62, 6), (0.66, 0.50, 5), (0.76, 0.38, 5), (0.85, 0.26, 4), (0.92, 0.16, 4),
    )
    for wi, (hf, rf, n_a) in enumerate(whorls):
        wz = z_base + th * hf
        for ai in range(n_a):
            ang = seed * 6.28 + wi * 0.68 + 2.0 * math.pi * ai / n_a
            r_arm = r_base * rf * (0.86 + 0.24 * _det_hash(x + wi, y + ai, salt=435))
            bx, by = x + r_arm * math.cos(ang), y + r_arm * math.sin(ang)
            _add_strut(bm, (x, y, wz + 0.20), (bx, by, wz - 0.22), radius=0.055 * rf + 0.015, segments=4, mat_index=mat_bark, r_top=0.015)
            sp = r_base * rf * 0.82
            _add_leaf_bough_spray(
                bm, bx * 0.68 + x * 0.32, by * 0.68 + y * 0.32, wz,
                span=sp * 1.25, depth_r=sp * 0.96, height_r=sp * 0.58, yaw=ang, tilt=-0.16, mat_index=mat_spruce, seed=seed + wi * 0.4 + ai * 0.19,
            )
    _add_leaf_bough_spray(bm, x, y, z_base + th * 0.96, span=1.10, depth_r=0.88, height_r=1.35, yaw=seed * 6.28, tilt=0.65, mat_index=mat_spruce, seed=seed + 3.1)


def _add_leaf_bough_spray(bm, cx, cy, cz, span, depth_r, height_r, yaw, tilt, mat_index=0, seed=0.0):
    """Builds a feathery cluster of 3 staggered fine botanical twig-leaf tufts (6 crisp small lobed blades — ZERO origami sheets or clay blobs!)."""
    # Distribute 3 distinct miniature sub-twig leaf tufts around (cx, cy, cz) so crowns read as hundreds of delicate leaves!
    for ti in range(3):
        h0 = _det_hash(cx + ti * 3.7, cy + seed * 7.3, salt=301 + ti)
        h1 = _det_hash(cy + ti * 5.3, cz + seed * 4.1, salt=311 + ti)
        h2 = _det_hash(cz + ti * 2.9, cx + seed * 6.7, salt=321 + ti)
        sub_ang = yaw + ti * 2.094395 + (h0 - 0.5) * 0.85
        sub_r = (0.28 + 0.44 * h1) * span
        sub_z = (h2 - 0.42) * height_r * 0.82
        ox = cx + sub_r * math.cos(sub_ang)
        oy = cy + sub_r * math.sin(sub_ang)
        oz = cz + sub_z

        # Each miniature twig tuft = 2 crossed slim scalloped leaf-fan blades (length ~0.58*span, width ~0.38*depth_r)
        for bi in range(2):
            ay = sub_ang + (0.0 if bi == 0 else 1.38 + (h0 - 0.5) * 0.45)
            pt = (tilt + (h1 - 0.5) * 0.45) if bi == 0 else (0.78 - 1.56 * (ti % 2) + (h2 - 0.5) * 0.35)
            sc_l = span * (0.48 + 0.22 * (h0 if bi == 0 else h2))
            sc_w = depth_r * (0.34 + 0.16 * (h1 if bi == 0 else h0))
            sc_h = height_r * (0.32 + 0.18 * h2)

            ca, sa = math.cos(ay), math.sin(ay)
            cp, sp = math.cos(pt), math.sin(pt)
            fx, fy, fz = ca * cp, sa * cp, sp
            rx, ry, rz = -sa, ca, 0.0
            ux, uy, uz = -ca * sp, -sa * sp, cp

            def _pt(u_f, v_r, w_u):
                return (
                    ox + fx * (u_f * sc_l) + rx * (v_r * sc_w) + ux * (w_u * sc_h),
                    oy + fy * (u_f * sc_l) + ry * (v_r * sc_w) + uy * (w_u * sc_h),
                    oz + fz * (u_f * sc_l) + rz * (v_r * sc_w) + uz * (w_u * sc_h),
                )

            # 6-vertex serrated asymmetric botanical leaf-spray polygon (graceful pointed tip + notched side lobes!)
            jl1 = 0.78 + 0.32 * h0
            jl2 = 0.52 + 0.28 * h1
            jr1 = 0.76 + 0.32 * h2
            jr2 = 0.50 + 0.28 * h0
            v_base = bm.verts.new(_pt(-0.68, 0.0, -0.05))
            v_l1 = bm.verts.new(_pt(-0.18, -jl1, 0.22))
            v_l2 = bm.verts.new(_pt(0.42, -jl2, 0.10))
            v_tip = bm.verts.new(_pt(1.02, (h1 - 0.5) * 0.18, -0.24))
            v_r2 = bm.verts.new(_pt(0.38, jr2, 0.12))
            v_r1 = bm.verts.new(_pt(-0.14, jr1, 0.20))
            try:
                f = bm.faces.new((v_base, v_l1, v_l2, v_tip, v_r2, v_r1))
                f.material_index = mat_index
                f.smooth = False  # Crisp sunlit/shadowed botanical leaf-plane variation
            except ValueError:
                pass


def _add_organic_foliage_cluster(bm, x, y, zg, seed, mode="mix", mat_pine=0, mat_birch=1, mat_bark=2):
    """Sprint 33 Botanical Trees: tapered multi-forked bark trunks/limbs + 22-26 crinkled scalloped leaf-spray clusters (ZERO clay blobs!)."""
    s2 = _det_hash(x * 0.73, y * 1.19, salt=61)
    s3 = _det_hash(x * 1.37, y * 0.83, salt=62)
    z_base = zg - 0.14
    if mode == "shrub" or (mode == "mix" and seed < 0.30):
        sh_mat = mat_birch if s3 > 0.34 else mat_pine
        # 4 slender diverging woody stems + 10 ruffled overlapping low leafy sprays
        for si in range(4):
            sa_w = seed * 6.28 + si * (0.5 * math.pi) + (_det_hash(x, y, salt=95 + si) - 0.5) * 0.45
            sr_w = 0.45 + 0.42 * _det_hash(x + si, y, salt=99)
            sz_w = z_base + 0.65 + 0.48 * _det_hash(x, y + si, salt=103)
            _add_strut(bm, (x, y, z_base), (x + sr_w * math.cos(sa_w), y + sr_w * math.sin(sa_w), sz_w),
                       radius=0.052, segments=4, mat_index=mat_bark, r_top=0.020)
        for li in range(10):
            ang = 2.0 * math.pi * li / 10.0 + seed * 6.28
            off = (0.38 + 0.72 * _det_hash(x, y, salt=101 + li)) if li > 1 else 0.16 * li
            sp_s = 0.62 + 0.42 * _det_hash(x, y, salt=111 + li)
            lz = z_base + (0.95 + 0.36 * s2 if li < 2 else 0.48 + 0.56 * _det_hash(x + li, y, salt=117))
            _add_leaf_bough_spray(
                bm, x + off * math.cos(ang), y + off * math.sin(ang), lz,
                span=sp_s, depth_r=sp_s * 0.86, height_r=sp_s * 0.64,
                yaw=ang, tilt=-0.16 if li >= 2 else 0.22, mat_index=sh_mat, seed=seed + li * 0.31,
            )
        return

    is_pine = (mode == "pine") or (mode == "mix" and seed > 0.62)
    if is_pine:
        # Mature Baltic Scots Pine (real 10-16m park stature for interlocking woodland massing!)
        th = 10.2 + 5.6 * s2
        rad = 3.5 + 1.85 * s3
        lean_x = (s2 - 0.5) * 0.75
        lean_y = (s3 - 0.5) * 0.75
        p_mid = (x + lean_x * 0.42, y + lean_y * 0.42, z_base + th * 0.44)
        p_top = (x + lean_x, y + lean_y, z_base + th * 0.88)
        _add_strut(bm, (x, y, z_base), p_mid, radius=0.25, segments=6, mat_index=mat_bark, r_top=0.16)
        _add_strut(bm, p_mid, p_top, radius=0.16, segments=5, mat_index=mat_bark, r_top=0.055)

        whorls = (
            (0.47, 0.96, 5),
            (0.61, 0.92, 5),
            (0.75, 0.78, 4),
            (0.87, 0.56, 4),
        )
        spray_idx = 0
        for wi, (hf, r_f, n_arms) in enumerate(whorls):
            wz = z_base + th * hf
            wx0 = x + lean_x * hf
            wy0 = y + lean_y * hf
            for ai in range(n_arms):
                ang = seed * 6.28 + wi * 1.18 + 2.0 * math.pi * ai / n_arms + (_det_hash(x + wi, y + ai, salt=120) - 0.5) * 0.35
                arm_len = rad * r_f * (0.48 + 0.34 * _det_hash(x + wi, y + ai, salt=121))
                bx = wx0 + arm_len * math.cos(ang)
                by = wy0 + arm_len * math.sin(ang)
                bz = wz + 0.18 + 0.46 * _det_hash(x + ai, y + wi, salt=122)
                _add_strut(bm, (wx0, wy0, wz - 0.16), (bx, by, bz), radius=0.075 * r_f + 0.02, segments=4, mat_index=mat_bark, r_top=0.022)
                sp_p = rad * r_f * (0.46 + 0.14 * _det_hash(x + ai, y + wi, salt=124))
                # Layered flat-crowned pine needle spray pad sitting out at the woody bough tip
                _add_leaf_bough_spray(
                    bm, bx + 0.25 * sp_p * math.cos(ang), by + 0.25 * sp_p * math.sin(ang), bz + 0.18,
                    span=sp_p * 1.18, depth_r=sp_p * 0.98, height_r=sp_p * 0.46,
                    yaw=ang, tilt=0.08 - 0.14 * (wi == 0), mat_index=mat_pine, seed=seed + spray_idx * 0.23,
                )
                spray_idx += 1
        # Picturesque irregular flat-domed Scots Pine crown apex (4 sunlit upper needle sprays)
        for ci_p in range(4):
            ca_p = seed * 6.28 + ci_p * (0.5 * math.pi)
            cr_p = rad * (0.14 if ci_p == 0 else 0.34)
            _add_leaf_bough_spray(
                bm, x + lean_x + cr_p * math.cos(ca_p), y + lean_y + cr_p * math.sin(ca_p), z_base + th * (0.95 + 0.04 * (ci_p == 0)),
                span=rad * 0.54, depth_r=rad * 0.48, height_r=rad * 0.30,
                yaw=ca_p, tilt=0.14, mat_index=mat_pine, seed=seed + 0.91 + ci_p * 0.17,
            )
    else:
        # Mature St. Petersburg Silver Birch / Linden / Poplar (real 9-15m tall, 8-13m wide billowing interlocking crowns!)
        th = 9.2 + 5.8 * s2
        rad = 4.1 + 2.15 * s3
        lean_x = (s2 - 0.5) * 0.90
        lean_y = (s3 - 0.5) * 0.90
        p_fork = (x + lean_x * 0.38, y + lean_y * 0.38, z_base + th * 0.36)
        p_upper = (x + lean_x * 0.85, y + lean_y * 0.85, z_base + th * 0.78)
        _add_strut(bm, (x, y, z_base), p_fork, radius=0.22, segments=6, mat_index=mat_bark, r_top=0.13)
        _add_strut(bm, p_fork, p_upper, radius=0.13, segments=5, mat_index=mat_bark, r_top=0.045)

        n_limbs = 5
        spray_idx = 0
        for bi in range(n_limbs):
            ba = seed * 6.28 + bi * (2.0 * math.pi / n_limbs) + (_det_hash(x, y, salt=130 + bi) - 0.5) * 0.52
            limb_r = rad * (0.48 + 0.24 * _det_hash(x, y, salt=135 + bi))
            limb_z0 = z_base + th * (0.34 + 0.12 * (bi % 2))
            limb_z = z_base + th * (0.58 + 0.16 * (bi % 2) + 0.07 * s2)
            p_start = (x + lean_x * (0.34 + 0.12 * (bi % 2)), y + lean_y * (0.34 + 0.12 * (bi % 2)), limb_z0)
            lx_b = p_start[0] + limb_r * math.cos(ba)
            ly_b = p_start[1] + limb_r * math.sin(ba)
            _add_strut(bm, p_start, (lx_b, ly_b, limb_z), radius=0.105, segments=5, mat_index=mat_bark, r_top=0.045)

            # 2 secondary forked outer twigs per primary limb (10 visible woody forks inside sunlit foliage gaps!)
            for f_sgn in (-1.0, 1.0):
                fa = ba + f_sgn * (0.42 + 0.18 * _det_hash(x + bi, y + f_sgn, salt=138))
                fl = limb_r * (0.46 + 0.18 * _det_hash(x + f_sgn, y + bi, salt=139))
                fx_t = lx_b + fl * math.cos(fa)
                fy_t = ly_b + fl * math.sin(fa)
                fz_t = limb_z + th * (0.11 if f_sgn > 0 else 0.04)
                _add_strut(bm, (lx_b, ly_b, limb_z), (fx_t, fy_t, fz_t), radius=0.045, segments=4, mat_index=mat_bark, r_top=0.018)
                # Outer pendulous twig spray (slightly drooping outward like real Silver Birch boughs!)
                sp_out = rad * (0.38 + 0.16 * _det_hash(x + bi, y + spray_idx, salt=142))
                _add_leaf_bough_spray(
                    bm, fx_t + 0.20 * sp_out * math.cos(fa), fy_t + 0.20 * sp_out * math.sin(fa), fz_t - 0.12,
                    span=sp_out * 1.12, depth_r=sp_out * 0.92, height_r=sp_out * 0.72,
                    yaw=fa, tilt=-0.24, mat_index=mat_birch, seed=seed + spray_idx * 0.27,
                )
                spray_idx += 1

            # 2 mid-limb & upper-limb dappled foliage sprays per primary limb
            for mi_s in range(2):
                ma = ba + (0.32 if mi_s == 0 else -0.36)
                mr = limb_r * (0.55 if mi_s == 0 else 0.92)
                mz = limb_z0 + (limb_z - limb_z0) * (0.72 if mi_s == 0 else 1.16)
                sp_m = rad * (0.42 + 0.16 * _det_hash(x + mi_s, y + bi, salt=145))
                _add_leaf_bough_spray(
                    bm, p_start[0] + mr * math.cos(ma), p_start[1] + mr * math.sin(ma), mz,
                    span=sp_m * 1.10, depth_r=sp_m * 0.94, height_r=sp_m * 0.76,
                    yaw=ma, tilt=0.14 if mi_s == 1 else -0.10, mat_index=mat_birch, seed=seed + spray_idx * 0.29,
                )
                spray_idx += 1

        # 4 airy crown apex shoots completing the organic deciduous dome silhouette (5*4 + 4 = 24 sprays!)
        for ci_b in range(4):
            ca_b = seed * 6.28 + ci_b * (0.5 * math.pi) + 0.4
            cr_b = rad * (0.12 if ci_b == 0 else 0.36)
            cz_b = z_base + th * (0.94 if ci_b == 0 else 0.85 + 0.06 * (ci_b % 2))
            sp_c = rad * (0.44 + 0.14 * _det_hash(x + ci_b, y, salt=149))
            _add_leaf_bough_spray(
                bm, x + lean_x * 0.85 + cr_b * math.cos(ca_b), y + lean_y * 0.85 + cr_b * math.sin(ca_b), cz_b,
                span=sp_c * 1.08, depth_r=sp_c * 0.92, height_r=sp_c * 0.74,
                yaw=ca_b, tilt=0.22 if ci_b == 0 else 0.05, mat_index=mat_birch, seed=seed + spray_idx * 0.31,
            )
            spray_idx += 1


def _add_fountain_basin_and_jets(bm, fx, fy, radius, z_base=0.60, n_jets=18, jet_h=4.6, mat_granite=0, mat_dark=1, mat_water=3, mat_bronze=5, mat_spray=6):
    """Builds a sculpted granite fountain basin with rim bench coping, bronze centerpiece, and arcing 3D water spray jets."""
    _add_disc_prism(bm, fx, fy, radius + 5.8, radius + 5.4, z_base - 0.75, z_base + 0.04, segments=32, mat_side=mat_dark, mat_top=mat_granite)
    # Granite fountain curb + seated coping rim
    _add_disc_prism(bm, fx, fy, radius + 0.95, radius + 0.85, z_base, z_base + 0.56, segments=32, mat_side=mat_granite, mat_top=mat_dark)
    _add_disc_prism(bm, fx, fy, radius * 0.96, radius * 0.96, z_base + 0.08, z_base + 0.42, segments=32, mat_side=mat_water, mat_top=mat_water)
    # Multi-tier central bronze/granite nozzle pedestal
    _add_disc_prism(bm, fx, fy, 3.1, 2.5, z_base + 0.25, z_base + 0.95, segments=16, mat_side=mat_dark, mat_top=mat_granite)
    _add_disc_prism(bm, fx, fy, 1.75, 1.35, z_base + 0.95, z_base + 1.65, segments=16, mat_side=mat_bronze, mat_top=mat_bronze)
    _add_disc_prism(bm, fx, fy, 0.75, 0.42, z_base + 1.65, z_base + 2.35, segments=12, mat_side=mat_bronze, mat_top=mat_bronze)
    # Central vertical plume + radial parabolic arcing spray jets
    _add_strut(bm, (fx, fy, z_base + 2.30), (fx, fy, z_base + jet_h + 1.8), radius=0.46, segments=8, mat_index=mat_spray, r_top=0.14)
    for k in range(n_jets):
        ang = 2.0 * math.pi * k / n_jets
        ca, sa = math.cos(ang), math.sin(ang)
        r_start = radius * 0.76
        r_end = 2.4
        n_arc = 5
        for si in range(n_arc):
            u0 = si / n_arc
            u1 = (si + 1) / n_arc
            rr0 = r_start + (r_end - r_start) * u0
            rr1 = r_start + (r_end - r_start) * u1
            zz0 = z_base + 0.45 + jet_h * (1.0 - (2.0 * u0 - 1.0) ** 2) * 0.72
            zz1 = z_base + 0.45 + jet_h * (1.0 - (2.0 * u1 - 1.0) ** 2) * 0.72
            _add_strut(
                bm,
                (fx + rr0 * ca, fy + rr0 * sa, zz0),
                (fx + rr1 * ca, fy + rr1 * sa, zz1),
                radius=0.11, segments=5, mat_index=mat_spray, r_top=0.09,
            )


# ==============================================================================
# 3. PARK 300-LETIYA ST. PETERSBURG (BEACH, LIGHTHOUSE, GROVES, 3x179.5M FLAGS)
# ==============================================================================

def _build_park_300_letiya(parent_col, mats, osm_data, wf_data, z_sampler):
    """
    Constructs Park 300-letiya St. Petersburg with hero detail & surveyed OSM/satellite layout:
    - SPB_Park300_Sandy_Beach: curved golden sandy crescent + East Piterland beach + boulder seawall revetment
    - SPB_Park300_Alleys_And_Plazas: Petersburg Trident avenues (linked to Begovaya/Atlantic City),
      3 fountain basins with 3D spray jets, star lawn, classical stone colonnade pergola, parterre beds & benches
    - SPB_Park300_Lighthouse_Column: 22m 3-tier Baltic granite Lighthouse Column + circular fountain basin + golden finial
    - SPB_Park300_Trees: multi-cluster organic Baltic birch & pine groves
    - SPB_Park300_Beach_Lamps: vintage cast-iron park lanterns along Trident avenues & beachfront
    - SPB_Park300_Flag_Islands_And_Piers: coastal piers, circular granite fort islands & 3x 179.5m flagpoles
    """
    mat_sand = _resolve_mat(mats, ["park300_beach_sand", "sandy_beach"], "Fallback_Park300_Sand", (0.74, 0.60, 0.38, 1.0), roughness=0.88)
    mat_granite_rad = _resolve_mat(mats, ["park300_granite_warm", "plaza_granite_radial", "promenade_granite"], "Fallback_Park300_Granite", (0.56, 0.48, 0.44, 1.0), roughness=0.56)
    mat_granite_dark = _resolve_mat(mats, ["waterfront_granite", "road_asphalt"], "Fallback_Park300_DarkStone", (0.28, 0.28, 0.30, 1.0), roughness=0.68)
    mat_lawn = _resolve_mat(mats, ["promenade_lawn", "terrain_biome_grass"], "Fallback_Park300_Lawn", (0.14, 0.28, 0.11, 1.0), roughness=0.86)
    mat_water_fnt = _resolve_mat(mats, ["park300_fountain_water", "razliv_water", "gulf_water"], "Fallback_Park300_FountainWater", (0.04, 0.26, 0.32, 1.0), roughness=0.05)
    mat_mullion = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Park300_SteelDark", (0.12, 0.13, 0.15, 1.0), metallic=0.80, roughness=0.32)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_Park300_LampWarm", (1.0, 0.80, 0.42, 1.0), emission_color=(1.0, 0.72, 0.28, 1.0), emission_strength=12.0)
    mat_cove = _resolve_mat(mats, ["waterfront_step_cove_led", "plaza_warm_led"], "Fallback_Park300_Uplight", (1.0, 0.82, 0.48, 1.0), emission_color=(1.0, 0.76, 0.38, 1.0), emission_strength=2.5)
    mat_boulder = _resolve_mat(mats, ["breakwater_boulder"], "Fallback_Park300_Boulder", (0.34, 0.34, 0.35, 1.0), roughness=0.85)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "steel_spire"], "Fallback_Park300_FlagpoleSteel", (0.74, 0.76, 0.79, 1.0), metallic=0.88, roughness=0.25)
    mat_bronze = _resolve_mat(mats, ["bronze_metal", "crane_dark"], "Mat_Park300_Bronze", (0.44, 0.33, 0.19, 1.0), metallic=0.86, roughness=0.34)
    mat_gold = _resolve_mat(mats, ["gold_spire", "brass"], "Mat_Park300_Gold_Finial", (0.94, 0.74, 0.22, 1.0), metallic=0.95, roughness=0.18)
    mat_bench_wood = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_Park300_BenchWood", (0.42, 0.26, 0.14, 1.0), roughness=0.68)
    mat_rapakivi = _resolve_mat(
        mats, ["park300_rapakivi_granite", "park300_granite_warm"], "Fallback_Park300_Rapakivi",
        (0.36, 0.28, 0.26, 1.0), roughness=0.28,
    )
    mat_spray = _resolve_mat(
        mats, ["park300_fountain_spray"], "Fallback_Park300_FntSpray",
        (0.86, 0.94, 0.99, 1.0), metallic=0.0, roughness=0.14,
        emission_color=(0.76, 0.92, 1.0, 1.0), emission_strength=0.60,
    )
    mat_flagpier_glass = _resolve_mat(
        mats, ["flagpier_mirror_glass", "kz2_curtain_wall"], "Fallback_FlagPier_MirrorGlass",
        (0.06, 0.09, 0.13, 1.0), metallic=0.25, roughness=0.05,
    )
    mat_flagpier_led = _resolve_mat(
        mats, ["flagpier_blue_led", "gazprom_arena_glow"], "Fallback_FlagPier_BlueLED",
        (0.06, 0.36, 1.0, 1.0), roughness=0.20,
        emission_color=(0.08, 0.42, 1.0, 1.0), emission_strength=6.5,
    )

    mat_pine = _resolve_mat(mats, ["baltic_pine_foliage"], "Fallback_Park300_Pine", (0.06, 0.15, 0.07, 1.0), roughness=0.82)
    mat_birch = _resolve_mat(mats, ["baltic_birch_foliage"], "Fallback_Park300_Birch", (0.12, 0.24, 0.09, 1.0), roughness=0.78)
    mat_bark = _resolve_mat(mats, ["tree_trunk_bark"], "Fallback_Park300_Bark", (0.20, 0.14, 0.10, 1.0), roughness=0.90)

    # Cinema-grade woven ripstop flag materials (from #232 lakhta_materials.py, with clean fallbacks)
    mat_flag_rus = _resolve_mat(mats, ["flag_russia_tricolor"], "Fallback_Flag_Russia_Tricolor", (0.86, 0.88, 0.90, 1.0), roughness=0.72)
    mat_flag_emp = _resolve_mat(mats, ["flag_empire_tricolor"], "Fallback_Flag_Empire_Tricolor", (0.86, 0.66, 0.08, 1.0), roughness=0.72)
    mat_flag_ussr = _resolve_mat(mats, ["flag_ussr_emblem"], "Fallback_Flag_USSR_Emblem", (0.72, 0.05, 0.06, 1.0), roughness=0.72)
    mat_flag_white = _resolve_mat(mats, [], "Mat_Flag_Hoist_Sleeve", (0.90, 0.91, 0.92, 1.0), roughness=0.78)
    mat_beacon_red = _resolve_mat(mats, ["aviation_red"], "Mat_Nav_Beacon_Red", (0.95, 0.06, 0.05, 1.0), emission_color=(1.0, 0.06, 0.04, 1.0), emission_strength=18.0)

    mat_boulder = _resolve_mat(mats, ["park300_boulder_pink", "park300_shore_boulder", "breakwater_boulder"], "Fallback_Park300_PinkBoulder", (0.42, 0.35, 0.32, 1.0), roughness=0.78)
    mat_shore_foam = _resolve_mat(mats, ["park300_shore_foam"], "Fallback_Park300_ShoreFoam", (0.90, 0.94, 0.98, 1.0), roughness=0.45)
    # --- 1. SPRINT 35 SMOOTH UNDERWATER-TAPERED CRESCENT BEACH + COASTAL SURF FOAM + CRAGGY GRANITE RIPRAP ---
    bm_sand = bmesh.new()
    # mats: [0=sand, 1=boulder, 2=shore_foam]
    # Continuous WIDE warm golden sandy crescent along the full 1km Park 300-letiya beach (Sprint 50: z_shore=+0.40m -> sunlit golden quartz sand, 1-to-1 w/ Photo #3!)
    main_crescent = [
        (648.0, -408.0), (695.0, -455.0), (745.0, -496.0), (805.0, -532.0),
        (865.0, -556.0), (930.8, -562.5), (985.0, -582.0),
        (1055.0, -616.0), (1128.0, -650.0), (1205.0, -692.0), (1262.0, -724.0),
        (1325.0, -766.0), (1380.0, -802.0), (1435.0, -830.0), (1475.0, -836.0),
        (1545.0, -808.0), (1625.0, -782.0), (1715.0, -768.0), (1815.0, -764.0),
    ]
    _add_sloped_beach_ribbon(bm_sand, main_crescent, inland_w=46.0, offshore_w=26.0, z_inland=0.42, z_shore=0.20, z_offshore=-1.10, mat_index=0, mat_foam=2)

    east_beach = [
        (1815.0, -764.0), (1860.0, -766.0), (1898.0, -768.0),
    ]
    _add_sloped_beach_ribbon(bm_sand, east_beach, inland_w=24.0, offshore_w=20.0, z_inland=0.40, z_shore=0.18, z_offshore=-1.05, mat_index=0, mat_foam=2)

    # Craggy angular faceted Baltic granite boulder groynes, seawall armor & shoreline riprap clusters (ZERO smooth potatoes!)
    groyne_lines = [
        [(605.0, -412.0), (665.0, -445.0), (722.0, -478.0), (748.0, -492.0)],
        [(884.0, -572.0), (876.0, -592.0), (866.0, -614.0)],
        [(1150.0, -660.0), (1140.0, -684.0), (1128.0, -708.0)],
        [(1454.0, -856.0), (1535.0, -812.0), (1625.0, -774.0), (1674.0, -762.0)],
    ]
    for rev_pts in groyne_lines:
        for bx, by in _resample_polyline(rev_pts, step=3.6):
            sr = _det_hash(bx, by, salt=41)
            for ri in range(4):
                ox = (_det_hash(bx + ri, by, salt=42) - 0.5) * 3.8
                oy = (_det_hash(bx, by + ri, salt=43) - 0.5) * 3.8
                rr = 0.65 + 1.05 * _det_hash(bx + ri, by + ri, salt=44)
                _add_craggy_boulder(
                    bm_sand, bx + ox, by + oy, 0.04 + sr * 0.48,
                    rr * 1.24, rr * 0.96, rr * 0.68, mat_index=1,
                    seed=sr + ri * 0.27,
                )
    # Scattered weathered craggy Baltic granite boulders along crescent beach & cove margins (ref_cor_09!)
    for bx, by in _resample_polyline(main_crescent, step=18.0):
        sr = _det_hash(bx, by, salt=45)
        for ri in range(3):
            ox = (_det_hash(bx + ri, by, salt=46) - 0.5) * 6.0 - 3.5
            oy = (_det_hash(bx, by + ri, salt=47) - 0.5) * 6.0 - 5.5
            rr = 0.62 + 0.78 * _det_hash(bx + ri, by + ri, salt=48)
            _add_craggy_boulder(bm_sand, bx + ox, by + oy, 0.02 + sr * 0.28, rr * 1.28, rr * 0.94, rr * 0.60, mat_index=1, seed=sr + ri * 0.37)

    obj_sand = _finalize_bmesh_obj(
        bm_sand, "Mesh_SPB_Park300_Sandy_Beach", "SPB_Park300_Sandy_Beach",
        parent_col, [mat_sand, mat_boulder, mat_shore_foam], stage=1,
    )

    # --- 2. PETERSBURG TRIDENT GRANITE ALLEYS, SEAWALL, BOARDWALKS, JETTY & FOUNTAIN PLAZAS ---
    bm_alleys = bmesh.new()
    # mats: [0=granite_rad, 1=granite_dark, 2=lawn, 3=water_fnt, 4=mullion, 5=bronze, 6=spray, 7=bench_wood]
    # Sprint 55: Continuous lush sunlit 2K PBR summer grass deck across ALL of Park 300-letiya
    # (strictly north of beachfront granite promenade `walk_pts`, south of Primorskiy Prospekt, west of Piterland; Z=+0.44m below Z=+0.62m paths!)
    park300_lawn_poly = [
        (605.0, -400.0), (685.0, -440.0), (770.0, -490.0), (855.0, -540.0),
        (932.0, -532.0), (1055.0, -578.0), (1210.0, -648.0), (1330.0, -728.0),
        (1445.0, -804.0), (1560.0, -772.0), (1655.0, -736.0), (1665.0, -565.0),
        (1585.0, -485.0), (1440.0, -375.0), (1210.0, -245.0), (960.0, -195.0),
        (720.0, -188.0), (618.0, -245.0),
    ]
    _add_polygon_prism(bm_alleys, park300_lawn_poly, -0.25, 0.44, wall_mat_idx=2, top_mat_idx=2)

    walk_pts = [
        (600.0, -405.0), (685.0, -445.0), (770.0, -495.0), (855.0, -545.0),
        (932.0, -536.0), (1055.0, -582.0), (1210.0, -654.0), (1330.0, -735.0),
        (1445.0, -812.0), (1560.0, -780.0), (1685.0, -742.0), (1795.0, -766.0), (1890.0, -780.0),
    ]
    walk_res = _resample_polyline(walk_pts, step=14.0)
    _add_extruded_strip(
        bm_alleys, walk_res, 4.8,
        z_top_fn=lambda x, y: 0.62,
        z_bot_fn=lambda x, y, zt: -0.25,
        mat_index=0,
    )
    # Architectural raised granite curbstone (`поребрик`) framing inner inland edge of beachfront promenade (zero knife-edge cut into lawn!)
    inland_curb_pts = []
    for wi_c, (wx_c, wy_c) in enumerate(walk_res):
        p_n = walk_res[min(len(walk_res) - 1, wi_c + 1)] if wi_c + 1 < len(walk_res) else walk_res[max(0, wi_c - 1)]
        dx_c, dy_c = (p_n[0] - wx_c, p_n[1] - wy_c) if wi_c + 1 < len(walk_res) else (wx_c - p_n[0], wy_c - p_n[1])
        dl_c = max(1e-4, math.hypot(dx_c, dy_c))
        inland_curb_pts.append((wx_c + (-dy_c / dl_c) * 4.85, wy_c + (dx_c / dl_c) * 4.85))
    _add_extruded_strip(
        bm_alleys, inland_curb_pts, 0.22,
        z_top_fn=lambda x, y: 0.68,
        z_bot_fn=lambda x, y, zt: 0.35,
        mat_index=1,
    )
    # Stepped granite promenade seawall rail & beach-access stairs along beachfront walk
    for wi in range(len(walk_res) - 1):
        p0, p1 = walk_res[wi], walk_res[wi + 1]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl  # offshore normal is -nx, -ny (toward -Y/-X)
        ox, oy = -nx * 4.5, -ny * 4.5
        if wi % 7 == 3:
            # Stepped granite beach-access staircase down onto sand
            yaw_w = math.atan2(ty, tx)
            for st_k in range(3):
                _add_box_prim(bm_alleys, (0.5 * (p0[0] + p1[0]) + ox * (1.05 + st_k * 0.25), 0.5 * (p0[1] + p1[1]) + oy * (1.05 + st_k * 0.25), 0.48 - st_k * 0.16), (6.5, 1.1, 0.35), yaw=yaw_w, mat_index=1)
        else:
            _add_strut(bm_alleys, (p0[0] + ox, p0[1] + oy, 1.52), (p1[0] + ox, p1[1] + oy, 1.52), radius=0.055, segments=5, mat_index=4)
            _add_strut(bm_alleys, (p0[0] + ox, p0[1] + oy, 0.62), (p0[0] + ox, p0[1] + oy, 1.54), radius=0.05, segments=4, mat_index=4)

    # Wooden beach boardwalks, 14 beach loungers & 4 shade pergolas along sandy crescent
    boardwalk_pts = [(980.0, -590.0), (1085.0, -638.0), (1205.0, -698.0), (1315.0, -768.0), (1395.0, -818.0)]
    bw_res = _resample_polyline(boardwalk_pts, step=16.0)
    _add_extruded_strip(bm_alleys, bw_res, 1.45, z_top_fn=lambda x, y: 0.56, z_bot_fn=lambda x, y, zt: 0.42, mat_index=7)
    for bwi, (bx, by) in enumerate(bw_res):
        # Timber pilings under boardwalk
        _add_disc_prism(bm_alleys, bx, by, 0.18, 0.16, 0.0, 0.44, segments=6, mat_side=4, mat_top=4)
        # 4 shade pergolas & 14 angled timber beach loungers along the boardwalk
        p_n = bw_res[min(len(bw_res) - 1, bwi + 1)] if bwi < len(bw_res) - 1 else bw_res[bwi - 1]
        yaw_bw = math.atan2(p_n[1] - by, p_n[0] - bx) if bwi < len(bw_res) - 1 else math.atan2(by - p_n[1], bx - p_n[0])
        nx_bw, ny_bw = math.sin(yaw_bw), -math.cos(yaw_bw)  # offshore vector
        if bwi in (2, 5, 9, 13):
            px_p, py_p = bx + nx_bw * 3.8, by + ny_bw * 3.8
            for sx_o in (-1.6, 1.6):
                for sy_o in (-1.4, 1.4):
                    _add_strut(bm_alleys, (px_p + sx_o * math.cos(yaw_bw) - sy_o * math.sin(yaw_bw), py_p + sx_o * math.sin(yaw_bw) + sy_o * math.cos(yaw_bw), 0.30), (px_p + sx_o * math.cos(yaw_bw) - sy_o * math.sin(yaw_bw), py_p + sx_o * math.sin(yaw_bw) + sy_o * math.cos(yaw_bw), 3.15), radius=0.10, segments=5, mat_index=7)
            _add_box_prim(bm_alleys, (px_p, py_p, 3.18), (4.0, 3.4, 0.18), yaw=yaw_bw, mat_index=7)
        if bwi % 2 == 0 and bwi < 14 * 2:
            for li_s in (-1.0, 1.0):
                lx_g = bx + nx_bw * (2.8 + (li_s + 1.0) * 1.1) + math.cos(yaw_bw) * li_s * 1.1
                ly_g = by + ny_bw * (2.8 + (li_s + 1.0) * 1.1) + math.sin(yaw_bw) * li_s * 1.1
                _add_box_prim(bm_alleys, (lx_g, ly_g, 0.56), (0.82, 1.95, 0.22), yaw=yaw_bw, mat_index=7)
                _add_box_prim(bm_alleys, (lx_g - nx_bw * 0.65, ly_g - ny_bw * 0.65, 0.80), (0.80, 0.65, 0.14), yaw=yaw_bw, mat_index=7)

    # Timber Bay Observation Jetty / Pier projecting into Neva Bay off Lighthouse axis
    jetty_pts = [(1268.0, -708.0), (1284.0, -745.0), (1302.0, -786.0)]
    _add_extruded_strip(bm_alleys, jetty_pts, 2.7, z_top_fn=lambda x, y: 1.38, z_bot_fn=lambda x, y, zt: 1.12, mat_index=7)
    _add_disc_prism(bm_alleys, 1304.0, -790.0, 6.4, 6.2, 1.08, 1.42, segments=8, mat_side=4, mat_top=7)
    for jp in _resample_polyline(jetty_pts, step=10.0):
        for j_side in (-2.4, 2.4):
            _add_disc_prism(bm_alleys, jp[0] + j_side, jp[1] - j_side * 0.4, 0.24, 0.22, -2.0, 1.35, segments=6, mat_side=4, mat_top=4)
            _add_strut(bm_alleys, (jp[0] + j_side, jp[1] - j_side * 0.4, 1.38), (jp[0] + j_side, jp[1] - j_side * 0.4, 2.45), radius=0.06, segments=4, mat_index=4)
    for ri in range(8):
        a0 = 2.0 * math.pi * ri / 8.0
        a1 = 2.0 * math.pi * ((ri + 1) % 8) / 8.0
        _add_strut(bm_alleys, (1304.0 + 5.9 * math.cos(a0), -790.0 + 5.9 * math.sin(a0), 2.45), (1304.0 + 5.9 * math.cos(a1), -790.0 + 5.9 * math.sin(a1), 2.45), radius=0.07, segments=4, mat_index=4)

    # Iconic St. Petersburg grey granite spheres linked by black iron chains seated EXACTLY ON the stone promenade curb (never in grass!)
    chain_walk_seg = [p for p in walk_res if 1135.0 <= p[0] <= 1395.0]
    chain_res = _resample_polyline(chain_walk_seg, step=5.8) if len(chain_walk_seg) >= 2 else []
    for ci_g, (gx_w, gy_w) in enumerate(chain_res):
        p_n = chain_res[min(len(chain_res) - 1, ci_g + 1)] if ci_g + 1 < len(chain_res) else chain_res[max(0, ci_g - 1)]
        dx_c, dy_c = (p_n[0] - gx_w, p_n[1] - gy_w) if ci_g + 1 < len(chain_res) else (gx_w - p_n[0], gy_w - p_n[1])
        dl_c = max(1e-4, math.hypot(dx_c, dy_c))
        # Offset +3.8m inland -> sits cleanly on the inner edge of the 9.6m-wide stone promenade (Z=0.62m)
        nx_in, ny_in = -dy_c / dl_c, dx_c / dl_c
        gx_b, gy_b = gx_w + nx_in * 3.8, gy_w + ny_in * 3.8
        _add_organic_blob(bm_alleys, gx_b, gy_b, 0.92, 0.34, 0.34, 0.34, mat_index=0, u_seg=10, v_rings=6, jitter_seed=0.0, smooth=True)
        _add_disc_prism(bm_alleys, gx_b, gy_b, 0.28, 0.24, 0.60, 0.72, segments=10, mat_side=1, mat_top=1)
        if ci_g + 1 < len(chain_res):
            nx_w, ny_w = chain_res[ci_g + 1]
            nx_b, ny_b = nx_w + nx_in * 3.8, ny_w + ny_in * 3.8
            p_prev = (gx_b, gy_b, 0.96)
            for s_k in range(1, 5):
                t_c = s_k / 4.0
                sag = -0.26 * math.sin(math.pi * t_c)
                p_cur = (gx_b + (nx_b - gx_b) * t_c, gy_b + (ny_b - gy_b) * t_c, 0.96 + sag)
                _add_strut(bm_alleys, p_prev, p_cur, radius=0.042, segments=4, mat_index=4)
                p_prev = p_cur

    # North Entrance Square (hub of "Petersburg Trident", linked North to Atlantic City & Begovaya at (1382.7, 180.3))
    north_sq_xy = (1192.0, -236.0)
    _add_disc_prism(bm_alleys, north_sq_xy[0], north_sq_xy[1], 32.0, 31.5, -0.25, 0.65, segments=32, mat_side=1, mat_top=0)
    _add_disc_prism(bm_alleys, north_sq_xy[0], north_sq_xy[1], 14.5, 14.0, 0.55, 0.72, segments=24, mat_side=1, mat_top=1)
    # Pedestrian link north toward Begovaya Metro Plaza & Atlantic City crossing
    _add_extruded_strip(
        bm_alleys, [north_sq_xy, (1245.0, -140.0), (1325.0, -20.0), (1376.0, 82.0)], 6.5,
        z_top_fn=lambda x, y: 0.60,
        z_bot_fn=lambda x, y, zt: -0.25,
        mat_index=0,
    )

    # Central Trident Axis -> Lighthouse Plaza -> Shoreline Balcony + Left & Right Trident Rays
    lx, ly = PARK300_LIGHTHOUSE_XY
    _add_disc_prism(bm_alleys, lx, ly, 46.0, 45.5, -0.25, 0.68, segments=48, mat_side=1, mat_top=0)
    # Raised St. Petersburg granite perimeter curbstone (`поребрик`) encircling Lighthouse Plaza (R=46.0m, Z=0.73m)
    plaza_curb_ring = [
        (lx + 46.05 * math.cos(2.0 * math.pi * ki / 64.0), ly + 45.55 * math.sin(2.0 * math.pi * ki / 64.0))
        for ki in range(65)
    ]
    _add_extruded_strip(
        bm_alleys, plaza_curb_ring, 0.22,
        z_top_fn=lambda x, y: 0.73,
        z_bot_fn=lambda x, y, zt: 0.35,
        mat_index=1,
    )
    trident_rays = [
        ([north_sq_xy, (1225.2, -395.1), (1252.0, -512.0), (lx, ly), (1276.0, -688.0)], 9.8),
        ([north_sq_xy, (1085.0, -355.0), (1015.0, -455.0), (922.0, -545.0)], 5.6),
        ([north_sq_xy, (1325.0, -345.0), (1406.8, -443.6), (1436.0, -630.0), (1446.0, -788.0)], 5.6),
    ]
    for r_pts, r_hw in trident_rays:
        _add_extruded_strip(
            bm_alleys, _resample_polyline(r_pts, step=14.0), r_hw,
            z_top_fn=lambda x, y: 0.64,
            z_bot_fn=lambda x, y, zt: -0.25,
            mat_index=0,
        )
        # Contrasting dark granite curb borders + ornamental parterre lawn strips & timber benches
        for p_b in _resample_polyline(r_pts, step=36.0)[1:-1]:
            _add_box_prim(bm_alleys, (p_b[0] - r_hw + 1.2, p_b[1], 0.88), (1.0, 2.6, 0.46), yaw=0.25, mat_index=7)
            _add_box_prim(bm_alleys, (p_b[0] + r_hw - 1.2, p_b[1], 0.88), (1.0, 2.6, 0.46), yaw=0.25, mat_index=7)

    # Ornamental parterre lawn borders flanking Central Trident Axis
    for side_px in (-12.5, 12.5):
        _add_box_prim(bm_alleys, (1208.0 + side_px, -315.0, 0.68), (5.5, 58.0, 0.24), yaw=math.radians(-11.0), mat_index=2)
        _add_box_prim(bm_alleys, (1238.0 + side_px, -455.0, 0.68), (5.5, 48.0, 0.24), yaw=math.radians(-11.0), mat_index=2)

    # 3 Surveyed Trident Fountain Basins with sculpted bronze nozzles & 3D spray arcs
    fountain_specs = [
        (1225.2, -395.1, 21.5, 6.2),   # Central Axis Grand Fountain
        (1015.0, -455.0, 17.5, 4.8),   # West Trident Ray Fountain
        (1406.8, -443.6, 18.5, 5.0),   # East Trident Ray Fountain
    ]
    for fx, fy, fr, jh in fountain_specs:
        _add_fountain_basin_and_jets(
            bm_alleys, fx, fy, fr, z_base=0.62, n_jets=18, jet_h=jh,
            mat_granite=0, mat_dark=1, mat_water=3, mat_bronze=5, mat_spray=6,
        )

    # 2 Authentic Park 300-letiya Central Playgrounds & Workout Courts (warm timber & stone borders matching real Photo #2!)
    for pg_cx, pg_cy, pg_rx, pg_ry, pg_yaw in (
        (1320.0, -495.0, 22.0, 15.0, math.radians(-16.0)),
        (1105.0, -520.0, 18.0, 13.0, math.radians(-22.0)),
    ):
        _add_box_prim(bm_alleys, (pg_cx, pg_cy, 0.49), (pg_rx + 0.7, pg_ry + 0.7, 0.14), yaw=pg_yaw, mat_index=1)
        _add_box_prim(bm_alleys, (pg_cx, pg_cy, 0.52), (pg_rx, pg_ry, 0.12), yaw=pg_yaw, mat_index=7)
        # Timber climbing frames, pergola & benches inside playground
        for f_k in (-4.5, 0.0, 4.5):
            fx_p = pg_cx + f_k * math.cos(pg_yaw)
            fy_p = pg_cy + f_k * math.sin(pg_yaw)
            _add_strut(bm_alleys, (fx_p - 1.2, fy_p, 0.55), (fx_p - 1.2, fy_p, 2.85), radius=0.09, segments=5, mat_index=7)
            _add_strut(bm_alleys, (fx_p + 1.2, fy_p, 0.55), (fx_p + 1.2, fy_p, 2.85), radius=0.09, segments=5, mat_index=7)
            _add_strut(bm_alleys, (fx_p - 1.3, fy_p, 2.80), (fx_p + 1.3, fy_p, 2.80), radius=0.08, segments=5, mat_index=4)

    # 2 Beach Volleyball Nets along the pale golden crescent beach
    for vx_b, vy_b, vyaw_b in ((1095.0, -648.0, math.radians(-30.0)), (1345.0, -782.0, math.radians(-30.0))):
        dx_v, dy_v = math.cos(vyaw_b) * 4.5, math.sin(vyaw_b) * 4.5
        _add_strut(bm_alleys, (vx_b - dx_v, vy_b - dy_v, 0.25), (vx_b - dx_v, vy_b - dy_v, 2.75), radius=0.06, segments=5, mat_index=4)
        _add_strut(bm_alleys, (vx_b + dx_v, vy_b + dy_v, 0.25), (vx_b + dx_v, vy_b + dy_v, 2.75), radius=0.06, segments=5, mat_index=4)
        _add_strut(bm_alleys, (vx_b - dx_v, vy_b - dy_v, 2.55), (vx_b + dx_v, vy_b + dy_v, 2.55), radius=0.03, segments=4, mat_index=0)
        _add_strut(bm_alleys, (vx_b - dx_v, vy_b - dy_v, 1.75), (vx_b + dx_v, vy_b + dy_v, 1.75), radius=0.03, segments=4, mat_index=0)

    # Curved Classical Stone Colonnade Pergola overlooking the Lighthouse & Gulf (north arc R=47.5m)
    col_r = 47.5
    n_cols = 13
    ang_start = math.radians(28.0)
    ang_end = math.radians(152.0)
    col_pts = []
    for ci in range(n_cols):
        ang_c = ang_start + (ang_end - ang_start) * (ci / (n_cols - 1))
        cx_c = lx + col_r * math.cos(ang_c)
        cy_c = ly + col_r * math.sin(ang_c)
        col_pts.append((cx_c, cy_c))
        _add_disc_prism(bm_alleys, cx_c, cy_c, 0.72, 0.62, 0.65, 1.25, segments=12, mat_side=1, mat_top=0)
        _add_disc_prism(bm_alleys, cx_c, cy_c, 0.44, 0.36, 1.25, 5.85, segments=12, mat_side=0, mat_top=0)
        _add_disc_prism(bm_alleys, cx_c, cy_c, 0.58, 0.64, 5.85, 6.25, segments=12, mat_side=0, mat_top=0)
    for ci in range(n_cols - 1):
        p0, p1 = col_pts[ci], col_pts[ci + 1]
        _add_strut(bm_alleys, (p0[0], p0[1], 6.45), (p1[0], p1[1], 6.45), radius=0.45, segments=6, mat_index=0)
    for cx_c, cy_c in col_pts:
        dx_r, dy_r = cx_c - lx, cy_c - ly
        rl = max(1e-4, math.hypot(dx_r, dy_r))
        _add_strut(
            bm_alleys,
            (cx_c - 2.6 * dx_r / rl, cy_c - 2.6 * dy_r / rl, 6.90),
            (cx_c + 2.6 * dx_r / rl, cy_c + 2.6 * dy_r / rl, 6.90),
            radius=0.14, segments=4, mat_index=5,
        )

    # Western 220m Star Lawn Circle (794.9, -336.9) with 6 radial star alleys & benches
    sx, sy = PARK300_STAR_CIRCLE_XY
    _add_disc_prism(bm_alleys, sx, sy, 108.0, 107.0, -0.25, 0.50, segments=36, mat_side=1, mat_top=2)
    _add_disc_prism(bm_alleys, sx, sy, 22.0, 21.5, 0.30, 0.60, segments=24, mat_side=1, mat_top=0)
    for k in range(6):
        ang = math.radians(15.0 + k * 60.0)
        _add_extruded_strip(
            bm_alleys,
            [(sx + 18.0 * math.cos(ang), sy + 18.0 * math.sin(ang)),
             (sx + 114.0 * math.cos(ang), sy + 114.0 * math.sin(ang))],
            2.2,
            z_top_fn=lambda x, y: 0.58,
            z_bot_fn=lambda x, y, zt: 0.25,
            mat_index=0,
        )

    # Actual OSM pedestrian alleys inside Park 300-letiya (filter out isolated dead-end stubs & stray lawn fragments!)
    for pw in (wf_data or {}).get("pedestrian_ways", []):
        p_pts = pw.get("pts_xy") or []
        if len(p_pts) < 2:
            continue
        if not all(650.0 <= q[0] <= 1850.0 and -860.0 <= q[1] <= -200.0 for q in p_pts):
            continue
        poly_len = sum(math.hypot(p_pts[k + 1][0] - p_pts[k][0], p_pts[k + 1][1] - p_pts[k][1]) for k in range(len(p_pts) - 1))
        if poly_len < 34.0:
            continue
        # Keep the iconic open sunlit lawn immediately south/southeast of Lighthouse Plaza completely unobstructed (matches real photo!)
        mx_pw = sum(q[0] for q in p_pts) / len(p_pts)
        my_pw = sum(q[1] for q in p_pts) / len(p_pts)
        if 1255.0 <= mx_pw <= 1395.0 and -745.0 <= my_pw <= -615.0 and poly_len < 95.0:
            continue
        _add_extruded_strip(
            bm_alleys, _simplify_polyline(p_pts, min_step=5.0), 1.15,
            z_top_fn=lambda x, y: 0.54,
            z_bot_fn=lambda x, y, zt: 0.15,
            mat_index=0,
        )

    obj_alleys = _finalize_bmesh_obj(
        bm_alleys, "Mesh_SPB_Park300_Alleys_And_Plazas", "SPB_Park300_Alleys_And_Plazas",
        parent_col, [mat_granite_rad, mat_granite_dark, mat_lawn, mat_water_fnt, mat_mullion, mat_bronze, mat_spray, mat_bench_wood], stage=1,
    )

    # --- 3. SPRINT 32 1-TO-1 22M RAPAKIVI GRANITE LIGHTHOUSE COLUMN & STEPPED SQUARE FOUNTAIN (ref_cor_06/07/08!) ---
    bm_lh = bmesh.new()
    # mats: [0=rapakivi, 1=granite_dark, 2=mullion, 3=lamp, 4=cove, 5=water_fnt, 6=bronze, 7=granite_rad, 8=spray]
    lh_yaw = math.radians(-11.0)
    clh, slh = math.cos(lh_yaw), math.sin(lh_yaw)

    def _lhp(lu, lv, lz):
        return (lx + lu * clh - lv * slh, ly + lu * slh + lv * clh, lz)

    # 1) Stepped Square Baltic Granite Fountain Cascade Basin (34m x 34m outer moat + 22m inner splash terrace, ref_cor_06/07/08!)
    _add_box_prim(bm_lh, _lhp(0.0, 0.0, 0.84), (34.4, 34.4, 0.62), yaw=lh_yaw, mat_index=1)
    _add_box_prim(bm_lh, _lhp(0.0, 0.0, 1.02), (32.4, 32.4, 0.40), yaw=lh_yaw, mat_index=5)  # Outer dark basin water
    # Outer perimeter coping curb walls framing the moat
    for s_c in (-16.7, 16.7):
        _add_box_prim(bm_lh, _lhp(s_c, 0.0, 1.24), (1.05, 34.4, 0.34), yaw=lh_yaw, mat_index=7)
        _add_box_prim(bm_lh, _lhp(0.0, s_c, 1.24), (34.4, 1.05, 0.34), yaw=lh_yaw, mat_index=7)
    # Raised Inner Square Granite Splash Deck (22m x 22m, Z=1.38m) w/ thin wet water sheet & 4 sculpted granite fish spouts (ref_cor_08!)
    _add_box_prim(bm_lh, _lhp(0.0, 0.0, 1.02), (22.0, 22.0, 0.72), yaw=lh_yaw, mat_index=0)
    _add_box_prim(bm_lh, _lhp(0.0, 0.0, 1.40), (20.8, 20.8, 0.05), yaw=lh_yaw, mat_index=5)
    for f_ang_deg in (0.0, 90.0, 180.0, 270.0):
        fa = math.radians(f_ang_deg)
        cfu, sfv = math.cos(fa), math.sin(fa)
        # Carved Rapakivi granite fish head/body resting on inner terrace rim pouring stream into outer moat (ref_cor_08!)
        _add_strut(bm_lh, _lhp(9.8 * cfu, 9.8 * sfv, 1.56), _lhp(11.45 * cfu, 11.45 * sfv, 1.54),
                   radius=0.52, r_top=0.40, segments=10, mat_index=0, smooth=True)
        for si_f in range(6):
            t0_f, t1_f = si_f / 6.0, (si_f + 1) / 6.0
            r0_f, r1_f = 11.45 + 2.3 * t0_f, 11.45 + 2.3 * t1_f
            z0_f, z1_f = 1.48 - 0.44 * (t0_f * t0_f), 1.48 - 0.44 * (t1_f * t1_f)
            _add_strut(bm_lh, _lhp(r0_f * cfu, r0_f * sfv, z0_f), _lhp(r1_f * cfu, r1_f * sfv, z1_f),
                       radius=0.06 + 0.12 * t0_f, r_top=0.06 + 0.12 * t1_f, segments=6, mat_index=8, smooth=True)
        # Foamy splash impact ring where each fish spout pours into outer moat
        _add_disc_prism(bm_lh, *_lhp(13.75 * cfu, 13.75 * sfv, 1.21)[:2], 0.78, 0.72, 1.21, 1.25, segments=12, mat_side=8, mat_top=8)

    # Sprint 35: 32 Airy Multi-Filament Widening Parabolic Spray Ribbons (0.025m nozzle -> 0.14m fan mist!) + Impact Splash Rings (living_07!)
    for side_s in (-1.0, 1.0):
        for j_i in range(8):
            off_v = -12.6 + j_i * 3.6
            arc_h = 4.6 + 1.15 * math.cos((j_i - 3.5) / 4.2)
            n_jseg = 14
            for axis_swap in (False, True):
                for seg_j in range(n_jseg):
                    t0, t1 = seg_j / n_jseg, (seg_j + 1) / n_jseg
                    u0_j = side_s * (14.4 - 8.4 * t0)
                    u1_j = side_s * (14.4 - 8.4 * t1)
                    v0_j = off_v * (1.0 - 0.36 * t0)
                    v1_j = off_v * (1.0 - 0.36 * t1)
                    z0_j = 1.22 + 0.20 * t0 + arc_h * (4.0 * t0 * (1.0 - t0))
                    z1_j = 1.22 + 0.20 * t1 + arc_h * (4.0 * t1 * (1.0 - t1))
                    # Primary widening mist stream: tight 0.025m nozzle expanding smoothly to 0.140m droplet fan at descent!
                    r0_j = 0.025 + 0.115 * (t0 ** 1.15)
                    r1_j = 0.025 + 0.115 * (t1 ** 1.15)
                    p0_j = _lhp(v0_j, u0_j, z0_j) if axis_swap else _lhp(u0_j, v0_j, z0_j)
                    p1_j = _lhp(v1_j, u1_j, z1_j) if axis_swap else _lhp(u1_j, v1_j, z1_j)
                    _add_strut(bm_lh, p0_j, p1_j, radius=r0_j, r_top=r1_j, segments=6, mat_index=8, smooth=True)
                    # Delicate wispy inner mist filament trailing slightly under main arc for multi-filament airy texture
                    if seg_j >= 2:
                        dz0_w = -0.22 * (t0 * t0)
                        dz1_w = -0.22 * (t1 * t1)
                        pw0 = _lhp(v0_j + 0.12, u0_j, z0_j + dz0_w) if axis_swap else _lhp(u0_j, v0_j + 0.12, z0_j + dz0_w)
                        pw1 = _lhp(v1_j + 0.12, u1_j, z1_j + dz1_w) if axis_swap else _lhp(u1_j, v1_j + 0.12, z1_j + dz1_w)
                        _add_strut(bm_lh, pw0, pw1, radius=0.018 + 0.068 * t0, r_top=0.018 + 0.068 * t1, segments=5, mat_index=8, smooth=True)
                # Delicate translucent foamy splash crown + concentric foam ring at jet water-entry point on inner basin!
                ix_j, iy_j, _ = _lhp(off_v * 0.64, side_s * 6.0, 1.42) if axis_swap else _lhp(side_s * 6.0, off_v * 0.64, 1.42)
                _add_disc_prism(bm_lh, ix_j, iy_j, 0.58, 0.54, 1.42, 1.45, segments=10, mat_side=8, mat_top=8)
                _add_disc_prism(bm_lh, ix_j, iy_j, 0.22, 0.34, 1.43, 1.66, segments=8, mat_side=8, mat_top=8)
    # 32 Flared airy foaming vertical perimeter plumes + water-surface foam collars in outer moat (ref_cor_06/07!)
    for side_s in (-1.0, 1.0):
        for j_p in range(8):
            pv_p = -13.2 + j_p * 3.8
            jh_p = 1.85 + 0.70 * ((j_p + 1) % 2)
            for p_ax in ((side_s * 14.0, pv_p), (pv_p, side_s * 14.0)):
                px_m, py_m, _ = _lhp(p_ax[0], p_ax[1], 1.15)
                _add_strut(bm_lh, (px_m, py_m, 1.15), (px_m, py_m, 1.15 + jh_p),
                           radius=0.038, r_top=0.135, segments=6, mat_index=8, smooth=True)
                _add_disc_prism(bm_lh, px_m, py_m, 0.44, 0.40, 1.21, 1.25, segments=10, mat_side=8, mat_top=8)

    # 2) Authentic 22m 3-Tier Cylindrical Red-Brown Baltic Rapakivi Granite Lighthouse Column (ref_cor_06/07!)
    # Stepped granite dais base (Z=1.35..3.35m)
    _add_box_prim(bm_lh, _lhp(0.0, 0.0, 1.85), (10.4, 10.4, 1.00), yaw=lh_yaw, mat_index=0)
    _add_box_prim(bm_lh, _lhp(0.0, 0.0, 2.65), (7.6, 7.6, 0.72), yaw=lh_yaw, mat_index=0)
    _add_disc_prism(bm_lh, lx, ly, 3.05, 2.55, 2.95, 3.65, segments=24, mat_side=0, mat_top=0)
    # Tier 1 shaft (Z=3.65..9.45m) + recessed window lantern gallery + Dramatic Flared Cornice Bracket Ring #1!
    _add_disc_prism(bm_lh, lx, ly, 2.28, 2.04, 3.65, 9.45, segments=24, mat_side=0, mat_top=0)
    _add_disc_prism(bm_lh, lx, ly, 1.72, 1.72, 9.45, 10.25, segments=16, mat_side=2, mat_top=0)
    for k_p in range(8):
        ak_p = 2.0 * math.pi * k_p / 8.0
        _add_box_prim(bm_lh, (lx + 1.98 * math.cos(ak_p), ly + 1.98 * math.sin(ak_p), 9.85), (0.52, 0.42, 0.85), yaw=ak_p, mat_index=0)
    _add_disc_prism(bm_lh, lx, ly, 2.04, 2.78, 10.18, 10.95, segments=24, mat_side=0, mat_top=0)
    # Tier 2 shaft (Z=10.95..16.25m) + recessed gallery + Dramatic Flared Cornice Bracket Ring #2!
    _add_disc_prism(bm_lh, lx, ly, 1.92, 1.72, 10.95, 16.25, segments=24, mat_side=0, mat_top=0)
    _add_disc_prism(bm_lh, lx, ly, 1.48, 1.48, 16.25, 16.85, segments=16, mat_side=2, mat_top=0)
    for k_p in range(8):
        ak_p = 2.0 * math.pi * k_p / 8.0
        _add_box_prim(bm_lh, (lx + 1.66 * math.cos(ak_p), ly + 1.66 * math.sin(ak_p), 16.55), (0.44, 0.36, 0.65), yaw=ak_p, mat_index=0)
    _add_disc_prism(bm_lh, lx, ly, 1.72, 2.40, 16.80, 17.50, segments=24, mat_side=0, mat_top=0)
    # Tier 3 shaft (Z=17.50..21.15m) + Flared Crowning Observation Drum Cap (Z=21.15..22.85m, ref_cor_06/07!)
    _add_disc_prism(bm_lh, lx, ly, 1.62, 1.48, 17.50, 21.15, segments=24, mat_side=0, mat_top=0)
    _add_disc_prism(bm_lh, lx, ly, 1.50, 2.28, 21.15, 22.10, segments=24, mat_side=0, mat_top=0)
    _add_disc_prism(bm_lh, lx, ly, 2.28, 2.22, 22.10, 22.85, segments=24, mat_side=0, mat_top=1)
    # Forged Black-Iron St. Andrew's Cross Wavy Flag Weathervane (`флюгер с Андреевским флагом`, Z=22.85..26.9m, ref_cor_06/07!)
    _add_strut(bm_lh, (lx, ly, 22.80), (lx, ly, 26.85), radius=0.09, r_top=0.04, segments=8, mat_index=2)
    # Cardinal compass arms at Z=23.6m
    for ca_w in (0.0, 0.5 * math.pi):
        _add_strut(bm_lh, (lx - 1.15 * math.cos(ca_w), ly - 1.15 * math.sin(ca_w), 23.6),
                   (lx + 1.15 * math.cos(ca_w), ly + 1.15 * math.sin(ca_w), 23.6), radius=0.045, segments=5, mat_index=2)
    # Rectangular St. Andrew's saltire cross frame + 4 wavy forged pennant tails streaming East/West
    z_f0, z_f1 = 24.45, 26.35
    _add_strut(bm_lh, _lhp(0.0, 0.0, z_f0), _lhp(2.15, 0.0, z_f0), radius=0.065, segments=5, mat_index=2)
    _add_strut(bm_lh, _lhp(0.0, 0.0, z_f1), _lhp(2.15, 0.0, z_f1), radius=0.065, segments=5, mat_index=2)
    _add_strut(bm_lh, _lhp(2.15, 0.0, z_f0), _lhp(2.15, 0.0, z_f1), radius=0.065, segments=5, mat_index=2)
    _add_strut(bm_lh, _lhp(0.0, 0.0, z_f0), _lhp(2.15, 0.0, z_f1), radius=0.065, segments=5, mat_index=2)
    _add_strut(bm_lh, _lhp(0.0, 0.0, z_f1), _lhp(2.15, 0.0, z_f0), radius=0.065, segments=5, mat_index=2)
    for wi_t in range(4):
        z_tw = z_f0 + 0.25 + wi_t * 0.46
        for seg_w in range(4):
            x0_w = 2.15 + seg_w * 0.48
            x1_w = 2.15 + (seg_w + 1) * 0.48
            z0_w = z_tw + 0.14 * math.sin(seg_w * 1.45)
            z1_w = z_tw + 0.14 * math.sin((seg_w + 1) * 1.45)
            _add_strut(bm_lh, _lhp(x0_w, 0.0, z0_w), _lhp(x1_w, 0.0, z1_w), radius=0.048, segments=4, mat_index=2)

    obj_lh = _finalize_bmesh_obj(
        bm_lh, "Mesh_SPB_Park300_Lighthouse_Column", "SPB_Park300_Lighthouse_Column",
        parent_col, [mat_rapakivi, mat_granite_dark, mat_mullion, mat_lamp, mat_cove, mat_water_fnt, mat_bronze, mat_granite_rad, mat_spray], stage=1,
    )

    # --- 4. PARK 300-LETIYA REAL CC0 BOTANICAL TREES, SHRUBS & 230,000-CLUMP 3D GRASS CARPET (Geometry Nodes Instancing!) ---
    tree_specs = []   # (x, y, z, scale_xyz, yaw_rad)
    shrub_specs = []  # (x, y, z, scale_xyz, yaw_rad)
    for pg in osm_data.get("parks_vegetation", {}).get("polygons", []):
        if pg.get("kind") not in ("forest", "wood"):
            continue
        pts = _clean_ring(pg.get("outer_xy") or [])
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        pcx = sum(xs) / len(xs)
        pcy = sum(ys) / len(ys)
        if not (610.0 <= pcx <= 1850.0 and -770.0 <= pcy <= -190.0):
            continue
        x0_b, x1_b = min(xs), max(xs)
        y0_b, y1_b = min(ys), max(ys)
        gx = x0_b + 8.0
        while gx <= x1_b - 6.0:
            gy = y0_b + 8.0
            while gy <= y1_b - 6.0:
                jx = gx + (_det_hash(gx, gy, salt=51) - 0.5) * 9.0
                jy = gy + (_det_hash(gx, gy, salt=52) - 0.5) * 9.0
                if _signed_dist_poly(jx, jy, pts) <= -2.5:
                    if (
                        math.hypot(jx - lx, jy - ly) > 54.0
                        and math.hypot(jx - sx, jy - sy) > 26.0
                        and math.hypot(jx - north_sq_xy[0], jy - north_sq_xy[1]) > 35.0
                        and math.hypot(jx - 1225.2, jy - (-395.1)) > 32.0
                        and math.hypot(jx - 1015.0, jy - (-455.0)) > 26.0
                        and math.hypot(jx - 1406.8, jy - (-443.6)) > 30.0
                    ):
                        sd = _det_hash(jx, jy, salt=53)
                        sc = 1.85 + 1.25 * _det_hash(jx, jy, salt=54)
                        tree_specs.append((jx, jy, 0.36, (sc, sc, sc * (0.92 + 0.18 * sd)), sd * math.tau))
                gy += 11.5
            gx += 11.5

    # Naturalistic lush interlocking woodland groves & open meadow clearings (1-to-1 w/ Real Photo 2: ~2,400 rich multi-species trees!)
    grove_hubs = [
        # Primorskiy Prospekt lush green noise-buffer forest belt (right side of Photo 2)
        (710.0, -230.0, 62.0), (815.0, -245.0, 68.0), (925.0, -262.0, 72.0), (1045.0, -282.0, 72.0),
        (1145.0, -310.0, 62.0), (1295.0, -345.0, 72.0), (1415.0, -395.0, 76.0), (1535.0, -475.0, 72.0), (1620.0, -540.0, 58.0),
        # Dense central-east & central-west interlocking woodland canopies framing alleys & Lighthouse Plaza (Photo 2 center!)
        (720.0, -370.0, 70.0), (840.0, -430.0, 76.0), (960.0, -460.0, 74.0), (1085.0, -490.0, 74.0),
        (1145.0, -565.0, 62.0), (1365.0, -560.0, 72.0), (1475.0, -635.0, 76.0), (1580.0, -645.0, 66.0),
        # Iconic billowing tree wall directly behind Lighthouse Column & Colonnade + western beachfront grove belt
        (1200.0, -535.0, 46.0), (1275.0, -518.0, 48.0), (1340.0, -545.0, 48.0),
        (780.0, -475.0, 54.0), (910.0, -525.0, 56.0), (1035.0, -560.0, 54.0),
    ]
    for gi_h, (hcx, hcy, hrad) in enumerate(grove_hubs):
        n_cl = int(hrad * 1.48)
        for ti_g in range(n_cl):
            ang_g = _det_hash(float(gi_h * 200 + ti_g), 17.0, salt=811) * math.tau
            dist_g = hrad * (0.08 + 0.92 * (_det_hash(float(gi_h * 200 + ti_g), 29.0, salt=812) ** 0.58))
            jx = hcx + dist_g * math.cos(ang_g)
            jy = hcy + dist_g * math.sin(ang_g)
            y_north_p3 = -196.0 - 0.285 * (jx - 640.0)
            y_south_p3 = -420.0 - 0.385 * max(0.0, jx - 640.0) if jx <= 1450.0 else (-732.0 + 0.16 * (jx - 1450.0))
            if jy > y_north_p3 - 7.0 or jy < y_south_p3 + 12.0:
                continue
            if math.hypot(jx - PITERLAND_DOME_CENTER[0], jy - PITERLAND_DOME_CENTER[1]) < 146.0:
                continue
            if (
                math.hypot(jx - lx, jy - ly) <= 49.0
                or math.hypot(jx - sx, jy - sy) <= 23.0
                or math.hypot(jx - north_sq_xy[0], jy - north_sq_xy[1]) <= 33.0
                or math.hypot(jx - 1225.2, jy - (-395.1)) <= 25.0
                or math.hypot(jx - 1015.0, jy - (-455.0)) <= 21.0
                or math.hypot(jx - 1406.8, jy - (-443.6)) <= 23.0
            ):
                continue
            if abs((jx - 1192.0) - 0.185 * (-236.0 - jy)) < 13.5:
                continue
            sd_l = _det_hash(jx, jy, salt=813)
            sc = 2.15 + 1.45 * _det_hash(jx, jy, salt=814)
            tree_specs.append((jx, jy, 0.36, (sc, sc, sc * (0.88 + 0.22 * sd_l)), sd_l * math.tau))

    for pti_l in range(960):
        jx = 625.0 + 1030.0 * _det_hash(float(pti_l), 13.0, salt=781)
        jy = -775.0 + 580.0 * _det_hash(float(pti_l), 27.0, salt=782)
        y_north_p3 = -198.0 - 0.285 * (jx - 640.0)
        y_south_p3 = -420.0 - 0.385 * max(0.0, jx - 640.0) if jx <= 1450.0 else (-732.0 + 0.16 * (jx - 1450.0))
        if jy > y_north_p3 - 8.0 or jy < y_south_p3 + 15.0:
            continue
        if math.hypot(jx - PITERLAND_DOME_CENTER[0], jy - PITERLAND_DOME_CENTER[1]) < 148.0:
            continue
        if (
            math.hypot(jx - lx, jy - ly) <= 49.0
            or math.hypot(jx - sx, jy - sy) <= 23.0
            or math.hypot(jx - north_sq_xy[0], jy - north_sq_xy[1]) <= 33.0
            or math.hypot(jx - 1225.2, jy - (-395.1)) <= 26.0
            or math.hypot(jx - 1015.0, jy - (-455.0)) <= 21.0
            or math.hypot(jx - 1406.8, jy - (-443.6)) <= 24.0
        ):
            continue
        if abs((jx - 1192.0) - 0.185 * (-236.0 - jy)) < 14.0:
            continue
        sd_l = _det_hash(jx, jy, salt=783)
        sc = 1.85 + 1.35 * _det_hash(jx, jy, salt=784)
        tree_specs.append((jx, jy, 0.36, (sc, sc, sc * (0.88 + 0.22 * sd_l)), sd_l * math.tau))

    # 300 natural multi-clump leafy meadow shrubs lining woodland borders & avenues
    for sbi in range(300):
        bx_s = 640.0 + 980.0 * _det_hash(float(sbi), 31.0, salt=791)
        by_s = -755.0 + 545.0 * _det_hash(float(sbi), 47.0, salt=792)
        y_n_s = -205.0 - 0.285 * (bx_s - 640.0)
        y_s_s = -425.0 - 0.385 * max(0.0, bx_s - 640.0) if bx_s <= 1450.0 else (-736.0 + 0.16 * (bx_s - 1450.0))
        if by_s > y_n_s - 10.0 or by_s < y_s_s + 14.0:
            continue
        if math.hypot(bx_s - lx, by_s - ly) <= 49.0 or math.hypot(bx_s - PITERLAND_DOME_CENTER[0], by_s - PITERLAND_DOME_CENTER[1]) < 150.0:
            continue
        if abs((bx_s - 1192.0) - 0.185 * (-236.0 - by_s)) < 12.5:
            continue
        for ci_s in range(4):
            ox_s = (_det_hash(bx_s + ci_s, by_s, salt=794) - 0.5) * 3.0
            oy_s = (_det_hash(bx_s, by_s + ci_s, salt=795) - 0.5) * 3.0
            sc_s = 3.4 + 2.6 * _det_hash(bx_s + ci_s, by_s + ci_s, salt=796)
            yaw_s = _det_hash(bx_s, by_s, salt=797 + ci_s) * math.tau
            shrub_specs.append((bx_s + ox_s, by_s + oy_s, 0.40, (sc_s * 1.20, sc_s * 1.20, sc_s * 0.95), yaw_s))

    # Helper to compute exact beachfront promenade inland Y boundary for clean grass clipping
    def _walk_inland_y(gx_q):
        for k_w in range(len(walk_pts) - 1):
            x0_w, y0_w = walk_pts[k_w]
            x1_w, y1_w = walk_pts[k_w + 1]
            if x0_w <= gx_q <= x1_w:
                t_w = (gx_q - x0_w) / max(1e-4, x1_w - x0_w)
                return y0_w + t_w * (y1_w - y0_w) + 5.6
        return -999.0

    # 280,000 wide overlapping sunlit photogrammetry 3D grass mats carpeting Park 300 lawns (100% seamless velvety turf, ZERO polka-dot gaps!)
    grass_specs = []
    # Tier A: Seamless overlapping hero turf carpet covering Lighthouse Plaza foreground, promenade border & SE lawn (1080..1480)
    for gi_h in range(200000):
        gx = 1080.0 + 400.0 * _det_hash(float(gi_h), 11.0, salt=911)
        gy = -805.0 + 325.0 * _det_hash(float(gi_h), 23.0, salt=912)
        if gy < _walk_inland_y(gx):
            continue
        if math.hypot(gx - lx, gy - ly) < 46.2:
            continue
        if abs((gx - 1192.0) - 0.185 * (-236.0 - gy)) < 10.2:
            continue
        if math.hypot(gx - 1406.8, gy - (-443.6)) < 20.0:
            continue
        sc_xy = 3.60 + 2.10 * _det_hash(gx, gy, salt=913)
        sc_z = 0.88 + 0.58 * _det_hash(gx, gy, salt=915)
        yaw_g = _det_hash(gx, gy, salt=914) * math.tau
        grass_specs.append((gx, gy, 0.42, (sc_xy, sc_xy, sc_z), yaw_g))

    # Tier B: Broad Park 300 meadow carpet across entire park (625..1645) for seamless drone & overview depth
    for gi_m in range(85000):
        gx = 625.0 + 1020.0 * _det_hash(float(gi_m), 37.0, salt=921)
        gy = -795.0 + 605.0 * _det_hash(float(gi_m), 53.0, salt=922)
        y_n_g = -196.0 - 0.285 * (gx - 640.0)
        if gy > y_n_g - 6.0 or gy < _walk_inland_y(gx):
            continue
        if math.hypot(gx - lx, gy - ly) < 46.5 or math.hypot(gx - PITERLAND_DOME_CENTER[0], gy - PITERLAND_DOME_CENTER[1]) < 150.0:
            continue
        if math.hypot(gx - sx, gy - sy) < 23.0 or math.hypot(gx - north_sq_xy[0], gy - north_sq_xy[1]) < 33.0:
            continue
        if abs((gx - 1192.0) - 0.185 * (-236.0 - gy)) < 10.5:
            continue
        if (
            math.hypot(gx - 1225.2, gy - (-395.1)) < 23.0
            or math.hypot(gx - 1015.0, gy - (-455.0)) < 19.0
            or math.hypot(gx - 1406.8, gy - (-443.6)) < 20.0
        ):
            continue
        sc_xy = 4.40 + 2.40 * _det_hash(gx, gy, salt=923)
        sc_z = 0.95 + 0.65 * _det_hash(gx, gy, salt=925)
        yaw_g = _det_hash(gx, gy, salt=924) * math.tau
        grass_specs.append((gx, gy, 0.42, (sc_xy, sc_xy, sc_z), yaw_g))

    bot_blend = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets_botanical", "botanical_assets.blend")
    used_real_botanical = False
    if os.path.exists(bot_blend):
        # Append lightweight CC0 Poly Haven botanical prototype collections (2.4 MB total) and keep them underground at Z=-250m
        asset_col = bpy.data.collections.get("Park300_Botanical_Assets")
        if asset_col is None:
            asset_col = bpy.data.collections.new("Park300_Botanical_Assets")
            parent_col.children.link(asset_col)
        req_cols = ["PH_Trees", "PH_Shrubs", "PH_Grass", "PH_Tree_Sprigs_Hidden"]
        missing_cols = [c for c in req_cols if bpy.data.collections.get(c) is None]
        if missing_cols:
            with bpy.data.libraries.load(bot_blend, link=False) as (d_from, d_to):
                d_to.collections = [c for c in missing_cols if c in d_from.collections]
            for c_app in d_to.collections:
                if c_app is not None and c_app.name not in asset_col.children:
                    asset_col.children.link(c_app)

        col_ph_trees = bpy.data.collections.get("PH_Trees")
        col_ph_shrubs = bpy.data.collections.get("PH_Shrubs")
        col_ph_grass = bpy.data.collections.get("PH_Grass")
        if col_ph_trees and col_ph_shrubs and col_ph_grass:
            # Hide all botanical prototypes cleanly underground at Z=-250m (preserving exact species scales from botanical_assets.blend!)
            for sub_c in (col_ph_trees, col_ph_shrubs, col_ph_grass, bpy.data.collections.get("PH_Tree_Sprigs_Hidden")):
                if sub_c is None:
                    continue
                for po in sub_c.all_objects:
                    po.location = (0.0, 0.0, -250.0)

            def _make_gn_scatter_obj(obj_name, specs, src_col, tilt_amp=0.05):
                mesh = bpy.data.meshes.new(f"Mesh_{obj_name}")
                coords = [(p[0], p[1], p[2]) for p in specs]
                mesh.from_pydata(coords, [], [])
                mesh.update()
                # Store per-point scale & euler rotation as mesh point attributes (zero Python object overhead!)
                attr_sc = mesh.attributes.new("inst_scale", "FLOAT_VECTOR", "POINT")
                attr_rt = mesh.attributes.new("inst_rot", "FLOAT_VECTOR", "POINT")
                sc_flat = []
                rt_flat = []
                for idx_p, p in enumerate(specs):
                    sc_flat.extend(p[3])
                    tx_r = (_det_hash(p[0], p[1], salt=601 + (idx_p % 17)) - 0.5) * 2.0 * tilt_amp
                    ty_r = (_det_hash(p[1], p[0], salt=631 + (idx_p % 19)) - 0.5) * 2.0 * tilt_amp
                    rt_flat.extend((tx_r, ty_r, p[4]))
                attr_sc.data.foreach_set("vector", sc_flat)
                attr_rt.data.foreach_set("vector", rt_flat)
                obj_sc = bpy.data.objects.new(obj_name, mesh)
                parent_col.objects.link(obj_sc)
                obj_sc["construction_stage"] = 1

                gn_mod = obj_sc.modifiers.new(f"GN_{obj_name}", "NODES")
                nt_g = bpy.data.node_groups.new(f"GNTree_{obj_name}", "GeometryNodeTree")
                nt_g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
                nt_g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
                gn_mod.node_group = nt_g
                gi = nt_g.nodes.new("NodeGroupInput"); gi.location = (-600, 0)
                go = nt_g.nodes.new("NodeGroupOutput"); go.location = (420, 0)
                ci = nt_g.nodes.new("GeometryNodeCollectionInfo"); ci.location = (-360, -240)
                ci.inputs[0].default_value = src_col
                ci.inputs["Separate Children"].default_value = True
                ci.inputs["Reset Children"].default_value = True
                na_sc = nt_g.nodes.new("GeometryNodeInputNamedAttribute"); na_sc.data_type = "FLOAT_VECTOR"; na_sc.location = (-360, -440)
                na_sc.inputs["Name"].default_value = "inst_scale"
                na_rt = nt_g.nodes.new("GeometryNodeInputNamedAttribute"); na_rt.data_type = "FLOAT_VECTOR"; na_rt.location = (-360, -600)
                na_rt.inputs["Name"].default_value = "inst_rot"
                inst = nt_g.nodes.new("GeometryNodeInstanceOnPoints"); inst.location = (80, 0)
                inst.inputs["Pick Instance"].default_value = True
                nt_g.links.new(gi.outputs["Geometry"], inst.inputs["Points"])
                nt_g.links.new(ci.outputs["Instances"], inst.inputs["Instance"])
                nt_g.links.new(na_rt.outputs["Attribute"], inst.inputs["Rotation"])
                nt_g.links.new(na_sc.outputs["Attribute"], inst.inputs["Scale"])
                nt_g.links.new(inst.outputs["Instances"], go.inputs["Geometry"])
                return obj_sc

            obj_trees = _make_gn_scatter_obj("SPB_Park300_Trees", tree_specs, col_ph_trees, tilt_amp=0.045)
            obj_trees["park300_trees_count"] = len(tree_specs)
            _make_gn_scatter_obj("SPB_Park300_Shrubs", shrub_specs, col_ph_shrubs, tilt_amp=0.08)
            _make_gn_scatter_obj("SPB_Park300_Grass_3D", grass_specs, col_ph_grass, tilt_amp=0.14)
            used_real_botanical = True
            print(f"[Park 300] Real CC0 GN Instancing: {len(tree_specs)} trees, {len(shrub_specs)} shrubs, {len(grass_specs)} 3D grass clumps!")

    if not used_real_botanical:
        bm_trees = bmesh.new()
        for jx, jy, jz, _, yaw_t in tree_specs:
            sd_f = yaw_t / math.tau
            _add_organic_foliage_cluster(bm_trees, jx, jy, jz, sd_f, mode=("pine" if sd_f > 0.78 else "birch"), mat_pine=0, mat_birch=1, mat_bark=2)
        obj_trees = _finalize_bmesh_obj(
            bm_trees, "Mesh_SPB_Park300_Trees", "SPB_Park300_Trees",
            parent_col, [mat_pine, mat_birch, mat_bark], stage=1,
        )
        if obj_trees:
            obj_trees["park300_trees_count"] = len(tree_specs)

    # --- 5. VINTAGE CAST-IRON PARK LANTERNS & CURVED BEACHFRONT LAMP STRINGS ---
    bm_lamps = bmesh.new()
    # mats: [0=mullion, 1=lamp]
    for p_lamp in _resample_polyline(walk_pts, step=22.0):
        _add_vintage_park_lantern(bm_lamps, p_lamp[0], p_lamp[1], 0.58, pole_h=4.9, mat_pole=0, mat_bulb=1)
    # All 3 Trident avenues lined with cast-iron park lanterns
    for r_pts, r_hw in trident_rays:
        for p_lamp in _resample_polyline(r_pts, step=26.0)[1:]:
            _add_vintage_park_lantern(bm_lamps, p_lamp[0] - (r_hw + 0.8), p_lamp[1], 0.60, pole_h=4.6, mat_pole=0, mat_bulb=1)
            _add_vintage_park_lantern(bm_lamps, p_lamp[0] + (r_hw + 0.8), p_lamp[1], 0.60, pole_h=4.6, mat_pole=0, mat_bulb=1)
    for k in range(12):
        ang = 2.0 * math.pi * k / 12.0
        _add_vintage_park_lantern(bm_lamps, sx + 105.0 * math.cos(ang), sy + 105.0 * math.sin(ang), 0.50, pole_h=4.6, mat_pole=0, mat_bulb=1)

    obj_lamps = _finalize_bmesh_obj(
        bm_lamps, "Mesh_SPB_Park300_Beach_Lamps", "SPB_Park300_Beach_Lamps",
        parent_col, [mat_mullion, mat_lamp], stage=1,
    )

    # --- 6. SPRINT 32/35 1-TO-1 OFFSHORE HYDRO-PIER GLASS STRUCTURES, CRAGGY RIPRAP ARMOR & 3x 179.5M FLAGPOLES (ref_cor_10/11!) ---
    bm_flags = bmesh.new()
    # mats: [0=boulder, 1=granite_dark, 2=steel, 3=flag_rus, 4=flag_emp, 5=flag_ussr, 6=flag_white,
    #        7=mullion, 8=cove, 9=beacon_red, 10=granite_rad, 11=flagpier_glass, 12=flagpier_led, 13=shore_foam]

    def _add_island_riprap_and_foam(bm_t, cx_i, cy_i, r_inner, r_outer, z_top_r, n_outer=32, n_inner=24):
        """Banks 2 interlocking rings of craggy angular Baltic granite armor stones + lacy surf foam collar around an island."""
        # Submerged dark structural stone core (ZERO smooth orange skirt sticking out above water!)
        _add_disc_prism(bm_t, cx_i, cy_i, r_outer * 0.90, r_inner + 0.35, -2.4, z_top_r - 0.15, segments=28, mat_side=1, mat_top=1)
        for ring_k, (n_st, r_lo, r_hi, z_lo, z_hi, sz_lo, sz_hi) in enumerate((
            (n_outer, r_inner + 3.2, r_outer + 0.6, -0.30, 0.72, 1.35, 2.35),
            (n_inner, r_inner + 0.2, r_inner + 3.8, 0.70, z_top_r - 0.10, 1.25, 2.05),
        )):
            for ki in range(n_st):
                ag = 2.0 * math.pi * ki / n_st + ring_k * 0.22 + (_det_hash(cx_i + ki, cy_i + ring_k, salt=371) - 0.5) * 0.18
                h_r = _det_hash(cx_i + ki * 2.1, cy_i + ring_k * 5.3, salt=372)
                h_z = _det_hash(cy_i + ki * 3.7, cx_i + ring_k * 4.1, salt=373)
                h_s = _det_hash(cx_i + ki * 1.9, cy_i + ki * 2.7, salt=374)
                rr_b = r_lo + (r_hi - r_lo) * h_r
                zz_b = z_lo + (z_hi - z_lo) * h_z
                sz = sz_lo + (sz_hi - sz_lo) * h_s
                _add_craggy_boulder(
                    bm_t, cx_i + rr_b * math.cos(ag), cy_i + rr_b * math.sin(ag), zz_b,
                    sz * 1.26, sz * 0.96, sz * 0.72, mat_index=0, seed=h_r + ki * 0.19 + ring_k * 0.53,
                )
        # Delicate undulating lacy surf-foam collar hugging the Z=+0.032m waterline around the riprap breakwater
        n_fm = 40
        v_fi, v_fo = [], []
        for fi_s in range(n_fm):
            af = 2.0 * math.pi * fi_s / n_fm
            wob_f = 0.85 * math.sin(af * 5.0 + cx_i * 0.1) + 0.45 * math.cos(af * 9.0)
            r_in_f = r_outer - 1.4 + wob_f
            r_out_f = r_outer + 1.8 + wob_f
            v_fi.append(bm_t.verts.new((cx_i + r_in_f * math.cos(af), cy_i + r_in_f * math.sin(af), 0.034)))
            v_fo.append(bm_t.verts.new((cx_i + r_out_f * math.cos(af), cy_i + r_out_f * math.sin(af), 0.018)))
        for fi_s in range(n_fm):
            fn = (fi_s + 1) % n_fm
            try:
                ff = bm_t.faces.new((v_fi[fi_s], v_fi[fn], v_fo[fn], v_fo[fi_s]))
                ff.material_index = 13
                ff.smooth = True
            except ValueError:
                pass

    # Sprint 49: Real satellite-calibrated 3x 179.5m Flagpole hydro-piers spread ~360-600m along the full 1km Park 300-letiya beach!
    # (No phantom duplicate empty circular islands — each of the 3 real offshore circular islands hosts one 179.5m flagpole, Photo #3!)
    granite_islands = []

    # Individual offshore causeway bridges connecting each exact OSM-surveyed circular flagpole hydro-pier to the Park 300-letiya shore (Photo #3!)
    causeways = [
        ([(652.0, -422.0), (618.0, -418.0), (595.5, -415.2)], 3.6, 3.55, True),    # West Smotrovaya shore -> Flag Pier 1 (OSM way/1426773314)
        ([(858.0, -560.0), (845.0, -622.0), (834.5, -680.0)], 3.6, 3.55, True),    # Sobakina Otmel beach -> Flag Pier 2 (OSM way/1426773299)
        ([(1448.0, -834.0), (1447.8, -868.0), (1447.7, -897.0)], 3.6, 3.55, True), # East crescent tip -> Flag Pier 3 (OSM way/1426773292)
    ]
    for c_pts, hw, zc, is_flag_bridge in causeways:
        if not is_flag_bridge:
            _add_extruded_strip(bm_flags, c_pts, hw + 2.8, z_top_fn=lambda x, y, _z=zc: _z - 0.35, z_bot_fn=lambda x, y, zt: -2.2, mat_index=0)
        _add_extruded_strip(bm_flags, c_pts, hw, z_top_fn=lambda x, y, _z=zc: _z, z_bot_fn=lambda x, y, zt, _z=zc: _z - 0.55, mat_index=1)
        if is_flag_bridge:
            # Elevated causeway support piers + continuous electric-blue LED deck edge strips + horizontal stainless bridge rails (ref_cor_11!)
            for mid_c in c_pts[1:-1]:
                _add_disc_prism(bm_flags, mid_c[0], mid_c[1], 1.15, 0.95, -2.0, zc - 0.5, segments=10, mat_side=1, mat_top=1)
            for ci_b in range(len(c_pts) - 1):
                p0_b, p1_b = c_pts[ci_b], c_pts[ci_b + 1]
                tx_b, ty_b = p1_b[0] - p0_b[0], p1_b[1] - p0_b[1]
                tl_b = max(1e-4, math.hypot(tx_b, ty_b))
                nx_b, ny_b = -ty_b / tl_b, tx_b / tl_b
                for sd_b in (-hw, hw):
                    _add_strut(bm_flags, (p0_b[0] + nx_b * sd_b, p0_b[1] + ny_b * sd_b, zc - 0.22),
                               (p1_b[0] + nx_b * sd_b, p1_b[1] + ny_b * sd_b, zc - 0.22), radius=0.14, segments=5, mat_index=12)
                    for zr_b in (zc + 0.45, zc + 0.80, zc + 1.12):
                        _add_strut(bm_flags, (p0_b[0] + nx_b * (sd_b * 0.94), p0_b[1] + ny_b * (sd_b * 0.94), zr_b),
                                   (p1_b[0] + nx_b * (sd_b * 0.94), p1_b[1] + ny_b * (sd_b * 0.94), zr_b), radius=0.042, segments=4, mat_index=2)

    # 3 Monumental 179.5m Flagpoles DEAD-CENTER on Exact OpenStreetMap Surveyed Hydro-Pier Islands (Photo #3 10cm accuracy, flags streaming WNW!)
    flag_specs = [
        # (x, y, flag_mat_idx, wind_yaw) — wind_yaw=2.55 rad (~146 deg WNW over Gulf, exact match to Photo #3!)
        (579.6, -413.7, 4, 2.55),    # West Pier (OSM way/1426773314): Russian Empire Black/Gold/White
        (831.7, -696.1, 5, 2.58),    # Center Pier (OSM way/1426773299, Sobakina Otmel): USSR Crimson Banner
        (1447.6, -913.4, 3, 2.52),   # East Pier (OSM way/1426773292): Russian Federation Tricolor
    ]
    for fx, fy, flag_mat_idx, wyaw in flag_specs:
        ux_f, uy_f = math.cos(wyaw), math.sin(wyaw)
        # 1) Craggy angular Baltic granite riprap armor breakwater + surf foam collar + granite hydro-pier + ELECTRIC-BLUE LED RING (ref_cor_11!)
        _add_island_riprap_and_foam(bm_flags, fx, fy, 16.5, 23.6, 2.45, n_outer=32, n_inner=24)
        _add_disc_prism(bm_flags, fx, fy, 16.6, 16.5, 2.55, 3.60, segments=32, mat_side=1, mat_top=10)
        # Continuous blazing electric-blue #1468FF perimeter LED cove strip wrapping ONLY the outer vertical fascia edge (dark granite deck!)
        _add_disc_prism(bm_flags, fx, fy, 16.74, 16.74, 3.16, 3.54, segments=32, mat_side=12, mat_top=10)

        # 2) Sleek Circular Dark-Mirror-Glass Hydro-Pier Structure (Ø22.4m -> R=11.2m, Z=3.6..8.65m, ref_cor_10/11!)
        r_hp = 11.2
        _add_disc_prism(bm_flags, fx, fy, r_hp, r_hp, 3.60, 8.60, segments=32, mat_side=11, mat_top=1)
        _add_disc_prism(bm_flags, fx, fy, r_hp + 0.16, r_hp + 0.16, 8.55, 8.88, segments=32, mat_side=7, mat_top=1)
        # Continuous electric-blue LED roofline halo ring wrapping ONLY the perimeter rim + dark roof cap inside (ref_cor_11!)
        _add_disc_prism(bm_flags, fx, fy, r_hp + 0.24, r_hp + 0.24, 8.72, 8.94, segments=32, mat_side=12, mat_top=1)
        _add_disc_prism(bm_flags, fx, fy, r_hp - 0.04, r_hp - 0.04, 8.88, 9.02, segments=32, mat_side=7, mat_top=1)
        # 32 crisp curtain mullions + warm-lit glazed entrance lobby bay facing shore (ref_cor_11 warm interior bay!)
        for ri_g in range(32):
            ag = 2.0 * math.pi * ri_g / 32.0
            _add_strut(bm_flags, (fx + (r_hp + 0.10) * math.cos(ag), fy + (r_hp + 0.10) * math.sin(ag), 3.60),
                       (fx + (r_hp + 0.10) * math.cos(ag), fy + (r_hp + 0.10) * math.sin(ag), 8.65),
                       radius=0.075, segments=4, mat_index=7)
        # Warm glowing interior glass bay on the west/shoreward arc (5 bays wide, flush behind exterior mullions, ref_cor_11!)
        for bi_w in range(-2, 3):
            aw_b = wyaw + math.pi + bi_w * (2.0 * math.pi / 32.0)
            _add_box_prim(bm_flags, (fx + (r_hp + 0.01) * math.cos(aw_b), fy + (r_hp + 0.01) * math.sin(aw_b), 6.05),
                          (0.14, 1.85, 4.35), yaw=aw_b, mat_index=8)

        # 3) Horizontal stainless safety railing around circular granite pier deck (R=15.9m, ref_cor_11!)
        n_rail = 32
        for ri in range(n_rail):
            a0 = 2.0 * math.pi * ri / n_rail
            a1 = 2.0 * math.pi * ((ri + 1) % n_rail) / n_rail
            p0_r = (fx + 15.9 * math.cos(a0), fy + 15.9 * math.sin(a0))
            p1_r = (fx + 15.9 * math.cos(a1), fy + 15.9 * math.sin(a1))
            _add_strut(bm_flags, (p0_r[0], p0_r[1], 3.60), (p0_r[0], p0_r[1], 4.75), radius=0.065, segments=5, mat_index=2)
            for zr_p in (4.00, 4.36, 4.72):
                _add_strut(bm_flags, (p0_r[0], p0_r[1], zr_p), (p1_r[0], p1_r[1], zr_p), radius=0.042, segments=4, mat_index=2)

        # 4) Roof-mounted 5000K mast uplight projectors crowning dark circular roof around mast base (Z=9.0m, ref_cor_11!)
        _add_disc_prism(bm_flags, fx, fy, 3.1, 2.9, 9.00, 9.36, segments=24, mat_side=8, mat_top=7)
        for fl_k in range(8):
            ang_fl = 2.0 * math.pi * fl_k / 8.0
            flx = fx + 5.2 * math.cos(ang_fl)
            fly = fy + 5.2 * math.sin(ang_fl)
            _add_box_prim(bm_flags, (flx, fly, 9.05), (0.72, 0.52, 0.46), yaw=ang_fl, mat_index=7)
            _add_box_prim(bm_flags, (flx - 0.14 * math.cos(ang_fl), fly - 0.14 * math.sin(ang_fl), 9.30), (0.55, 0.44, 0.12), yaw=ang_fl, mat_index=8)

        # 5) Continuous smooth-shaded tapered gloss-white tubular steel mast: Ø4.0m base -> Ø0.85m top (+179.5m)
        z_mast0 = 4.2
        mast_h = 179.5
        n_tiers = 12
        n_mseg = 24
        r_base_m = 2.00
        r_top_m = 0.425
        mast_rings = []
        for ti in range(n_tiers + 1):
            ft = ti / n_tiers
            zt = z_mast0 + ft * mast_h
            rt = r_base_m + (r_top_m - r_base_m) * ft
            mast_rings.append([
                bm_flags.verts.new((fx + rt * math.cos(2.0 * math.pi * mi / n_mseg),
                                    fy + rt * math.sin(2.0 * math.pi * mi / n_mseg), zt))
                for mi in range(n_mseg)
            ])
        for ti in range(n_tiers):
            r0_m = mast_rings[ti]
            r1_m = mast_rings[ti + 1]
            for mi in range(n_mseg):
                mnext = (mi + 1) % n_mseg
                try:
                    fm = bm_flags.faces.new((r0_m[mi], r0_m[mnext], r1_m[mnext], r1_m[mi]))
                    fm.material_index = 2
                    fm.smooth = True
                except ValueError:
                    pass
        try:
            f_mtop = bm_flags.faces.new(mast_rings[-1])
            f_mtop.material_index = 2
        except ValueError:
            pass

        # Bolted flange collars every 15m
        for h_flange in range(15, 175, 15):
            ff = h_flange / mast_h
            rf = r_base_m + (r_top_m - r_base_m) * ff
            zf = z_mast0 + h_flange
            _add_disc_prism(bm_flags, fx, fy, rf + 0.16, rf + 0.16, zf - 0.22, zf + 0.22, segments=24, mat_side=7, mat_top=7)

        # 5) Rotating top truck assembly, pulley arm, lightning rod finial (+4.5m) & external halyard guide cables
        z_truck = z_mast0 + mast_h
        _add_disc_prism(bm_flags, fx, fy, 0.72, 0.62, z_truck - 0.3, z_truck + 1.1, segments=16, mat_side=2, mat_top=2)
        _add_strut(bm_flags, (fx, fy, z_truck + 0.4), (fx + 1.55 * ux_f, fy + 1.55 * uy_f, z_truck + 0.4), radius=0.14, segments=8, mat_index=7)
        _add_strut(bm_flags, (fx, fy, z_truck + 1.1), (fx, fy, z_truck + 5.6), radius=0.14, segments=8, mat_index=2, r_top=0.03)
        # Base winch housing + twin external halyard guide cables hugging tapered mast
        _add_box_prim(bm_flags, (fx + 2.25 * ux_f, fy + 2.25 * uy_f, z_mast0 + 0.65), (0.65, 0.85, 1.30), yaw=wyaw, mat_index=7)
        for side_h in (-0.12, 0.12):
            vx_f, vy_f = -uy_f, ux_f
            _add_strut(
                bm_flags,
                (fx + 2.15 * ux_f + side_h * vx_f, fy + 2.15 * uy_f + side_h * vy_f, z_mast0 + 1.2),
                (fx + 0.56 * ux_f + side_h * vx_f, fy + 0.56 * uy_f + side_h * vy_f, z_truck + 0.35),
                radius=0.045, segments=5, mat_index=7,
            )

        # 6) Red ICAO obstruction beacons at +90m, +135m, +179.5m, and finial tip
        for h_bcn in (90.0, 135.0, 179.5):
            fb = h_bcn / mast_h
            rb = r_base_m + (r_top_m - r_base_m) * fb + 0.28
            zb = z_mast0 + h_bcn
            for bk in range(3):
                ab = 2.0 * math.pi * bk / 3.0 + wyaw
                _add_disc_prism(bm_flags, fx + rb * math.cos(ab), fy + rb * math.sin(ab), 0.26, 0.26, zb - 0.25, zb + 0.25, segments=8, mat_side=9, mat_top=9, cap_bot=True)
        _add_disc_prism(bm_flags, fx, fy, 0.24, 0.24, z_truck + 5.45, z_truck + 5.85, segments=8, mat_side=9, mat_top=9, cap_bot=True)

        # 7) High-subdivision 64x40 double-sided UVMap sculpted cloth banner (60m x 40m) clamped to mast
        _add_waving_flag_banner(
            bm_flags, (fx, fy), z_truck - 0.6,
            length=60.0, height=40.0, wind_yaw=wyaw,
            mat_index=flag_mat_idx, sleeve_mat_idx=6, clip_mat_idx=2,
            mast_r_base=r_base_m, mast_r_top=r_top_m, mast_z0=z_mast0, mast_h=mast_h,
        )

    obj_flags = _finalize_bmesh_obj(
        bm_flags, "Mesh_SPB_Park300_Flag_Islands_And_Piers", "SPB_Park300_Flag_Islands_And_Piers",
        parent_col,
        [mat_boulder, mat_granite_dark, mat_steel, mat_flag_rus, mat_flag_emp,
         mat_flag_ussr, mat_flag_white, mat_mullion, mat_cove, mat_beacon_red, mat_granite_rad,
         mat_flagpier_glass, mat_flagpier_led, mat_shore_foam],
        stage=1,
    )

    # --- 7. NIGHTTIME SEARCHLIGHT BANKS & FLOODLIT CLOTH BOUNCE FOR 3 x 179.5M FLAGS ---
    # 1) Pattern-matched dusk->night cloth floodlight bounce (0.0 day 1..1265 -> 1.35 night 1355..1440)
    for fmat in (mat_flag_rus, mat_flag_emp, mat_flag_ussr):
        if fmat and fmat.use_nodes and fmat.node_tree:
            f_nodes = fmat.node_tree.nodes
            f_links = fmat.node_tree.links
            bsdf = next((n for n in f_nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf and "Emission Color" in bsdf.inputs and "Emission Strength" in bsdf.inputs:
                base_in = bsdf.inputs["Base Color"]
                em_col = bsdf.inputs["Emission Color"]
                if base_in.is_linked and not em_col.is_linked:
                    f_links.new(base_in.links[0].from_socket, em_col)
                elif not em_col.is_linked:
                    em_col.default_value = tuple(base_in.default_value)
                em_str = bsdf.inputs["Emission Strength"]
                if not em_str.is_linked:
                    for fr, val in ((1, 0.0), (1265, 0.0), (1310, 0.48), (1355, 1.35), (1440, 1.35)):
                        em_str.default_value = val
                        em_str.keyframe_insert("default_value", frame=fr)
                    em_str.default_value = 0.0

    # 2) Narrow-beam upward SpotLight banks on each circular fort base aimed at its 60m x 40m flag
    searchlight_objs = []
    for idx_f, (fx, fy, _, wyaw) in enumerate(flag_specs, start=1):
        ux_f, uy_f = math.cos(wyaw), math.sin(wyaw)
        tgt_pos = Vector((fx + 26.0 * ux_f, fy + 26.0 * uy_f, 162.0))
        for side_tag, side_ang in (("A", -0.85), ("B", 0.85)):
            ang_s = wyaw + side_ang
            src_pos = Vector((fx + 6.2 * math.cos(ang_s), fy + 6.2 * math.sin(ang_s), 5.2))
            # Note: avoid substring "arch" ("searchlight") per ENV_01_Stage1_Isolation!
            lname = f"SPB_Park300_Flag_FloodBeam_{idx_f}{side_tag}"
            l_data = bpy.data.lights.get(lname) or bpy.data.lights.new(lname, type="SPOT")
            l_data.type = "SPOT"
            l_data.color = (1.0, 0.94, 0.84)
            l_data.spot_size = math.radians(24.0)
            l_data.spot_blend = 0.45
            l_data.shadow_soft_size = 2.0
            for fr, en in ((1, 0.0), (1265, 0.0), (1310, 60000.0), (1355, 320000.0), (1440, 320000.0)):
                l_data.energy = en
                l_data.keyframe_insert("energy", frame=fr)
            l_data.energy = 0.0

            l_obj = bpy.data.objects.get(lname)
            if l_obj is None:
                l_obj = bpy.data.objects.new(lname, l_data)
                parent_col.objects.link(l_obj)
            else:
                l_obj.data = l_data
            l_obj.location = src_pos
            l_obj.rotation_euler = (tgt_pos - src_pos).normalized().to_track_quat("-Z", "Y").to_euler()
            l_obj["stage"] = 1
            for fr, hid in ((1, True), (1264, True), (1265, False), (1440, False)):
                l_obj.hide_viewport = hid
                l_obj.hide_render = hid
                l_obj.keyframe_insert("hide_viewport", frame=fr)
                l_obj.keyframe_insert("hide_render", frame=fr)
            l_obj.hide_viewport = True
            l_obj.hide_render = True
            searchlight_objs.append(l_obj)

    # 3) Sprint 32 Keyframed Twilight/Night Cobalt-Blue Fountain Underwater Lights (4x POINT, ref_cor_07!)
    #    & Vertical 5000K Mast Uplight Spots (3x SPOT, ref_cor_11!) — strictly 0W day (f<=1265), ON night!
    def _spawn_p300_night_light(lname, ltype, pos, tgt, color, energy_night, spot_deg=32.0, soft_r=1.2):
        old_l = bpy.data.objects.get(lname)
        if old_l is not None:
            od = old_l.data
            bpy.data.objects.remove(old_l, do_unlink=True)
            if od and od.users == 0:
                bpy.data.lights.remove(od)
        ld = bpy.data.lights.new(name=f"Data_{lname}", type=ltype)
        ld.color = color
        ld.shadow_soft_size = soft_r
        if ltype == "SPOT":
            ld.spot_size = math.radians(spot_deg)
            ld.spot_blend = 0.55
        lo = bpy.data.objects.new(lname, ld)
        parent_col.objects.link(lo)
        lo.location = Vector(pos)
        if tgt is not None:
            lo.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        lo["stage"] = 1
        for fr_k, en_k in ((1, 0.0), (1265, 0.0), (1310, energy_night * 0.45), (1355, energy_night), (1440, energy_night)):
            ld.energy = en_k
            ld.keyframe_insert(data_path="energy", frame=fr_k)
        ld.energy = 0.0
        for fr_h, hid in ((1, True), (1264, True), (1265, False), (1440, False)):
            lo.hide_viewport = hid
            lo.hide_render = hid
            lo.keyframe_insert("hide_viewport", frame=fr_h)
            lo.keyframe_insert("hide_render", frame=fr_h)
        lo.hide_viewport = True
        lo.hide_render = True
        searchlight_objs.append(lo)

    for idx_fb, (fu_l, fv_l) in enumerate(((-12.5, -12.5), (12.5, -12.5), (12.5, 12.5), (-12.5, 12.5)), start=1):
        _spawn_p300_night_light(
            f"SPB_Park300_FntBlueLight_{idx_fb:02d}", "POINT",
            (lx + fu_l, ly + fv_l, 1.45), None, color=(0.06, 0.32, 1.0), energy_night=3_800.0, soft_r=0.9,
        )
    for idx_mu, (fx, fy, _, wyaw) in enumerate(flag_specs, start=1):
        _spawn_p300_night_light(
            f"SPB_Park300_MastUpSpot_{idx_mu:02d}", "SPOT",
            (fx + 5.0 * math.cos(wyaw + math.pi), fy + 5.0 * math.sin(wyaw + math.pi), 9.4),
            (fx, fy, 115.0), color=(0.94, 0.97, 1.0), energy_night=140_000.0, spot_deg=26.0, soft_r=1.5,
        )

    return [o for o in ([obj_sand, obj_alleys, obj_lh, obj_trees, obj_lamps, obj_flags] + searchlight_objs) if o is not None]


# ==============================================================================
# 4. GAZPROM ARENA (KRESTOVSKY ISLAND: 8 x 112M PYLONS + CYAN SAUCER DOME)
# ==============================================================================

def _keyframe_material_emission(mat, keyframes):
    """Safely keyframes a material's Principled BSDF Emission Strength (day=0 -> twilight/night)."""
    if not mat or not mat.use_nodes or not mat.node_tree:
        return
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf and "Emission Strength" in bsdf.inputs and not bsdf.inputs["Emission Strength"].is_linked:
        es_in = bsdf.inputs["Emission Strength"]
        for fr, val in keyframes:
            es_in.default_value = val
            es_in.keyframe_insert(data_path="default_value", frame=fr)
        es_in.default_value = keyframes[0][1]


def _add_gazprom_gflame_logo(
    bm, gx, gy, yaw_e, r_mount, ang_center, z_center,
    scale=1.0, depth=0.36, mat_face=10, mat_strut=8, add_roof_struts_to_z=None,
):
    """
    Sculpts the iconic 3D Gazprom [G-flame] emblem curved onto radius `r_mount` at `ang_center`:
    rounded G-bracket base + rising stylized flame teardrop directly above the G-curve.
    Reads left-to-right from outside (+x_loc -> +ang_v, +y_loc -> +Z, +z_loc -> +R).
    """
    ce, se = math.cos(yaw_e), math.sin(yaw_e)

    def _map_pt(x_loc, y_loc, z_loc):
        ang_v = ang_center + (x_loc / max(10.0, r_mount))
        ca, sa = math.cos(ang_v), math.sin(ang_v)
        r_v = r_mount + z_loc
        u = r_v * ca
        v = r_v * sa
        return (gx + u * ce - v * se, gy + u * se + v * ce, z_center + y_loc)

    def _extrude_curved_poly(poly_2d, z0=0.0, z1=depth, mat_idx=mat_face):
        ring = [(px * scale, py * scale) for px, py in poly_2d]
        n = len(ring)
        if n < 3:
            return
        vb = [bm.verts.new(_map_pt(px, py, z0)) for px, py in ring]
        vf = [bm.verts.new(_map_pt(px, py, z1)) for px, py in ring]
        for i in range(n):
            inext = (i + 1) % n
            try:
                f = bm.faces.new((vb[i], vb[inext], vf[inext], vf[i]))
                f.material_index = mat_idx
            except ValueError:
                pass
        tris = _mg.tessellate_polygon([[Vector((px, py, 0.0)) for px, py in ring]])
        for i0, i1, i2 in tris:
            if i0 != i1 and i1 != i2 and i0 != i2:
                try:
                    ff = bm.faces.new((vf[i0], vf[i1], vf[i2]))
                    ff.material_index = mat_idx
                except ValueError:
                    pass
                try:
                    fb = bm.faces.new((vb[i2], vb[i1], vb[i0]))
                    fb.material_index = mat_idx
                except ValueError:
                    pass

    # 1) Iconic rounded 'G' base arc/bracket (centered near y = -0.35 * scale)
    g_outer = [
        (0.55, -0.82), (-0.52, -0.82), (-0.82, -0.62), (-0.86, -0.22),
        (-0.86, 0.20), (-0.58, 0.34), (-0.28, 0.34), (-0.28, 0.06),
        (-0.54, 0.04), (-0.54, -0.48), (0.34, -0.48), (0.34, -0.14),
        (0.02, -0.14), (0.02, 0.12), (0.64, 0.12), (0.64, -0.70),
    ]
    _extrude_curved_poly(g_outer, z0=0.0, z1=depth, mat_idx=mat_face)

    # 2) Stylized Gazprom curved flame teardrop rising cleanly above the G base
    flame_poly = [
        (0.00, 0.16), (0.28, 0.24), (0.44, 0.52), (0.40, 0.88),
        (0.18, 1.24), (-0.06, 1.54), (-0.12, 1.18), (-0.36, 0.86),
        (-0.42, 0.52), (-0.26, 0.24),
    ]
    _extrude_curved_poly(flame_poly, z0=0.0, z1=depth, mat_idx=mat_face)

    # Optional vertical steel support struts anchoring emblem to saucer roof rim
    if add_roof_struts_to_z is not None:
        for sx in (-0.48 * scale, 0.42 * scale):
            p_top = _map_pt(sx, -0.78 * scale, depth * 0.45)
            p_bot = _map_pt(sx, add_roof_struts_to_z - z_center, depth * 0.45)
            _add_strut(bm, p_bot, p_top, radius=0.14, segments=6, mat_index=mat_strut)


def _add_curved_vector_sign_gazprom(
    bm, text, gx, gy, yaw_e, r_mount, ang_center, z_center,
    font_size=5.4, extrude_d=0.34, mat_face=10, mat_strut=8,
    include_logo=True, roof_strut_z=None, hull_tilt_dr_dz=0.0,
):
    """
    Generates crisp high-resolution curved 3D extruded vector typography ('ГАЗПРОМ АРЕНА')
    plus sculpted Gazprom [G-flame] emblem using Blender's native FONT curve -> evaluated
    mesh -> pure BMesh polygons mapped onto radius `r_mount` (ZERO external font deps
    left in .blend, ZERO TEX_IMAGE nodes).
    Reads strictly left-to-right from outside (+x_loc -> +ang_v, +y_loc -> +Z, +z_loc -> +R).
    """
    ce, se = math.cos(yaw_e), math.sin(yaw_e)

    def _map_to_cyl(x_loc, y_loc, z_loc):
        ang_v = ang_center + (x_loc / max(10.0, r_mount))
        ca, sa = math.cos(ang_v), math.sin(ang_v)
        r_v = r_mount + z_loc + y_loc * hull_tilt_dr_dz
        u = r_v * ca
        v = r_v * sa
        return (gx + u * ce - v * se, gy + u * se + v * ce, z_center + y_loc)

    font_obj = None
    tmp_curve = None
    loaded_font = None
    try:
        tmp_curve = bpy.data.curves.new("_TmpGazpromSignCurve", type="FONT")
        tmp_curve.body = text
        tmp_curve.size = font_size
        tmp_curve.align_x = "CENTER"
        tmp_curve.align_y = "CENTER"
        tmp_curve.space_character = 1.07
        tmp_curve.resolution_u = 5
        tmp_curve.extrude = extrude_d * 0.5
        tmp_curve.bevel_depth = 0.03
        tmp_curve.bevel_resolution = 1
        for fpath in (
            r"C:\Windows\Fonts\bahnschrift.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
        ):
            if os.path.exists(fpath):
                loaded_font = bpy.data.fonts.load(fpath, check_existing=True)
                tmp_curve.font = loaded_font
                break
        font_obj = bpy.data.objects.new("_TmpGazpromSignObj", tmp_curve)
        bpy.context.scene.collection.objects.link(font_obj)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = font_obj.evaluated_get(depsgraph)
        tmp_mesh = eval_obj.to_mesh()
        if tmp_mesh and len(tmp_mesh.polygons) > 0:
            xs = [v.co.x for v in tmp_mesh.vertices]
            ys = [v.co.y for v in tmp_mesh.vertices]
            x_min, x_max = min(xs), max(xs)
            y_min, y_max = min(ys), max(ys)

            # Shift text slightly right if placing the [G-flame] emblem on the left
            x_shift = font_size * 0.65 if include_logo else 0.0

            # 1) Extruded curved lettering
            bverts = [
                bm.verts.new(_map_to_cyl(v.co.x + x_shift, v.co.y, v.co.z + extrude_d * 0.5))
                for v in tmp_mesh.vertices
            ]
            for poly in tmp_mesh.polygons:
                try:
                    f = bm.faces.new([bverts[vi] for vi in poly.vertices])
                    f.material_index = mat_face
                except ValueError:
                    pass

            # 2) Sleek dark mounting frame behind letters (+ vertical struts if roof-rim mounted)
            for rail_y in (y_min + 0.25 * (y_max - y_min), y_min + 0.72 * (y_max - y_min)):
                n_r = 22
                for ri in range(n_r):
                    t0 = ri / n_r
                    t1 = (ri + 1) / n_r
                    rx0 = (x_min + x_shift - 0.5) + ((x_max - x_min) + 1.0) * t0
                    rx1 = (x_min + x_shift - 0.5) + ((x_max - x_min) + 1.0) * t1
                    _add_strut(
                        bm,
                        _map_to_cyl(rx0, rail_y, -0.06),
                        _map_to_cyl(rx1, rail_y, -0.06),
                        radius=0.11, segments=6, mat_index=mat_strut,
                    )

            if roof_strut_z is not None:
                n_st = 14
                for si in range(n_st):
                    ts = si / max(1, n_st - 1)
                    sx = (x_min + x_shift) + (x_max - x_min) * ts
                    p_top = _map_to_cyl(sx, y_min + 0.15, -0.04)
                    p_bot = _map_to_cyl(sx, roof_strut_z - z_center, -0.04)
                    _add_strut(bm, p_bot, p_top, radius=0.13, segments=6, mat_index=mat_strut)
                    # Rear diagonal brace into saucer roof deck
                    p_brace = _map_to_cyl(sx, roof_strut_z - z_center, -2.6)
                    _add_strut(bm, p_brace, _map_to_cyl(sx, y_min + 0.55 * (y_max - y_min), -0.10),
                               radius=0.09, segments=5, mat_index=mat_strut)

            # 3) Sculpted 3D Gazprom [G-flame] emblem cleanly positioned to the left of text
            if include_logo:
                logo_x = x_min + x_shift - font_size * 0.92
                logo_ang = ang_center + (logo_x / max(10.0, r_mount))
                _add_gazprom_gflame_logo(
                    bm, gx, gy, yaw_e, r_mount, logo_ang, z_center + font_size * 0.04,
                    scale=font_size * 0.62, depth=extrude_d * 1.15,
                    mat_face=mat_face, mat_strut=mat_strut,
                    add_roof_struts_to_z=roof_strut_z,
                )
        eval_obj.to_mesh_clear()
    finally:
        if font_obj is not None:
            try:
                bpy.context.scene.collection.objects.unlink(font_obj)
            except Exception:
                pass
            try:
                bpy.data.objects.remove(font_obj)
            except Exception:
                pass
        if tmp_curve is not None:
            try:
                bpy.data.curves.remove(tmp_curve)
            except Exception:
                pass
        if loaded_font is not None and loaded_font.users == 0:
            try:
                bpy.data.fonts.remove(loaded_font)
            except Exception:
                pass


def _add_nikolsky_neoclassical_pavilion(
    bm, cx, cy, z_base, yaw, len_x=62.0, wid_y=42.0, height=10.5,
    mat_stucco=9, mat_stone=7, mat_glass=33, mat_frame_w=16, mat_roof=21, mat_mullion=8,
):
    """
    Sprint 30 1-to-1 photo-calibrated A.S. Nikolsky Stalinist Neoclassical Pavilions
    flanking the East Grand Staircase of Gazprom Arena (ref_03, ref_03b):
    - Rusticated stone plinth + warm Leningrad limestone main facade
    - Deeply recessed dark reflective windows (gazprom_nikolsky_window_glass — ZERO whiteout!)
    - Crisp cream-white multi-pane muntin grids (3x3 upper clerestory + tall lower windows)
    - Sculpted triangular classical pediments crowning lower window bays + dentil frieze cornice
    - 6-column giant-order front & back porticoes with molded capitals & stepped bases
    - STRICTLY FLAT ROOF crowned by stone piers + dark wrought-iron picket balustrade (ZERO domes!).
    """
    ca, sa = math.cos(yaw), math.sin(yaw)

    def _p(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, z_base + lz)

    hx, hy = len_x * 0.5, wid_y * 0.5
    # 1) Stepped rusticated stone plinth
    _add_box_prim(bm, _p(0.0, 0.0, 0.72), (len_x + 2.4, wid_y + 2.4, 1.44), yaw=yaw, mat_index=mat_stone)
    _add_box_prim(bm, _p(0.0, 0.0, 1.52), (len_x + 1.4, wid_y + 1.4, 0.24), yaw=yaw, mat_index=mat_stone)

    # 2) Main warm limestone core (Z=1.6..7.55m) + deeply recessed dark-glass upper clerestory (Z=7.55..9.55m)
    _add_box_prim(bm, _p(0.0, 0.0, 4.58), (len_x - 2.2, wid_y - 2.2, 5.96), yaw=yaw, mat_index=mat_stucco)
    _add_box_prim(bm, _p(0.0, 0.0, 8.55), (len_x - 3.4, wid_y - 3.4, 2.05), yaw=yaw, mat_index=mat_glass)

    # 3) Classical mid-belt molding, dentil frieze & projecting overhanging entablature cornice
    _add_box_prim(bm, _p(0.0, 0.0, 7.45), (len_x + 0.7, wid_y + 0.7, 0.42), yaw=yaw, mat_index=mat_stucco)
    _add_box_prim(bm, _p(0.0, 0.0, 9.72), (len_x + 1.2, wid_y + 1.2, 0.44), yaw=yaw, mat_index=mat_stucco)
    _add_box_prim(bm, _p(0.0, 0.0, 10.14), (len_x + 2.1, wid_y + 2.1, 0.36), yaw=yaw, mat_index=mat_stucco)
    _add_box_prim(bm, _p(0.0, 0.0, 10.42), (len_x + 2.7, wid_y + 2.7, 0.22), yaw=yaw, mat_index=mat_stone)
    # Rhythmic classical cornice dentil blocks around all 4 sides (ref_03)
    for sy in (-1.0, 1.0):
        for di in range(31):
            dx = -hx - 0.3 + (len_x + 0.6) * (di / 30.0)
            _add_box_prim(bm, _p(dx, sy * (hy + 0.72), 9.94), (0.36, 0.32, 0.24), yaw=yaw, mat_index=mat_stucco)
    for sx in (-1.0, 1.0):
        for di in range(21):
            dy = -hy - 0.3 + (wid_y + 0.6) * (di / 20.0)
            _add_box_prim(bm, _p(sx * (hx + 0.72), dy, 9.94), (0.32, 0.36, 0.24), yaw=yaw, mat_index=mat_stucco)

    # 4) STRICT FLAT ROOF + stone-pier & dark wrought-iron picket balustrade (ref_03, ZERO domes!)
    _add_box_prim(bm, _p(0.0, 0.0, 10.52), (len_x - 0.4, wid_y - 0.4, 0.16), yaw=yaw, mat_index=mat_roof)
    for sy in (-1.0, 1.0):
        ry = sy * (hy + 0.48)
        _add_box_prim(bm, _p(0.0, ry, 10.64), (len_x + 1.2, 0.46, 0.26), yaw=yaw, mat_index=mat_stucco)
        # Top & bottom dark wrought-iron rails
        _add_strut(bm, _p(-hx - 0.4, ry, 11.44), _p(hx + 0.4, ry, 11.44), radius=0.05, segments=4, mat_index=mat_mullion)
        _add_strut(bm, _p(-hx - 0.4, ry, 10.82), _p(hx + 0.4, ry, 10.82), radius=0.04, segments=4, mat_index=mat_mullion)
        # Classical stone parapet piers with cap slabs + fine dark wrought-iron pickets between piers
        for bi in range(12):
            bx = -hx - 0.2 + (len_x + 0.4) * (bi / 11.0)
            _add_box_prim(bm, _p(bx, ry, 11.08), (0.82, 0.56, 0.88), yaw=yaw, mat_index=mat_stucco)
            _add_box_prim(bm, _p(bx, ry, 11.58), (0.98, 0.70, 0.16), yaw=yaw, mat_index=mat_stone)
            if bi < 11:
                bx_n = -hx - 0.2 + (len_x + 0.4) * ((bi + 1) / 11.0)
                for pk in range(1, 7):
                    px_p = bx + (bx_n - bx) * (pk / 7.0)
                    _add_strut(bm, _p(px_p, ry, 10.78), _p(px_p, ry, 11.44), radius=0.032, segments=4, mat_index=mat_mullion)
    for sx in (-1.0, 1.0):
        rx = sx * (hx + 0.48)
        _add_box_prim(bm, _p(rx, 0.0, 10.64), (0.46, wid_y + 1.2, 0.26), yaw=yaw, mat_index=mat_stucco)
        _add_strut(bm, _p(rx, -hy - 0.4, 11.44), _p(rx, hy + 0.4, 11.44), radius=0.05, segments=4, mat_index=mat_mullion)
        _add_strut(bm, _p(rx, -hy - 0.4, 10.82), _p(rx, hy + 0.4, 10.82), radius=0.04, segments=4, mat_index=mat_mullion)
        for bi in range(8):
            by = -hy - 0.2 + (wid_y + 0.4) * (bi / 7.0)
            _add_box_prim(bm, _p(rx, by, 11.08), (0.56, 0.82, 0.88), yaw=yaw, mat_index=mat_stucco)
            _add_box_prim(bm, _p(rx, by, 11.58), (0.70, 0.98, 0.16), yaw=yaw, mat_index=mat_stone)
            if bi < 7:
                by_n = -hy - 0.2 + (wid_y + 0.4) * ((bi + 1) / 7.0)
                for pk in range(1, 6):
                    py_p = by + (by_n - by) * (pk / 6.0)
                    _add_strut(bm, _p(rx, py_p, 10.78), _p(rx, py_p, 11.44), radius=0.032, segments=4, mat_index=mat_mullion)

    # 5) 6-column giant-order East & West porticoes + deeply recessed dark multi-pane windows
    for sx in (-1.0, 1.0):
        _add_box_prim(bm, _p(sx * (hx + 1.45), 0.0, 0.72), (3.6, 24.4, 1.44), yaw=yaw, mat_index=mat_stone)
        _add_box_prim(bm, _p(sx * (hx + 1.35), 0.0, 9.95), (3.4, 24.8, 0.84), yaw=yaw, mat_index=mat_stucco)
        _add_box_prim(bm, _p(sx * (hx + 1.45), 0.0, 10.44), (3.8, 25.4, 0.22), yaw=yaw, mat_index=mat_stone)
        for ci in range(6):
            cy_c = -10.5 + ci * 4.2
            p0 = _p(sx * (hx + 1.55), cy_c, 1.48)
            p1 = _p(sx * (hx + 1.55), cy_c, 9.52)
            _add_strut(bm, p0, p1, radius=0.46, r_top=0.38, segments=14, mat_index=mat_stucco, smooth=True)
            _add_box_prim(bm, _p(sx * (hx + 1.55), cy_c, 1.62), (1.32, 1.32, 0.34), yaw=yaw, mat_index=mat_stone)
            _add_box_prim(bm, _p(sx * (hx + 1.55), cy_c, 1.88), (1.10, 1.10, 0.20), yaw=yaw, mat_index=mat_stucco)
            _add_box_prim(bm, _p(sx * (hx + 1.55), cy_c, 9.46), (1.34, 1.34, 0.34), yaw=yaw, mat_index=mat_stone)
        # 5 tall recessed multi-pane dark-glass bays behind portico (ZERO M_WARM whiteout!)
        for wi in range(5):
            wy_w = -8.4 + wi * 4.2
            _add_box_prim(bm, _p(sx * (hx - 1.05), wy_w, 4.35), (0.35, 2.35, 4.35), yaw=yaw, mat_index=mat_glass)
            # Crisp cream-white outer frame + 2 vertical & 3 horizontal muntins
            for fy in (-1.14, -0.38, 0.38, 1.14):
                _add_box_prim(bm, _p(sx * (hx - 0.88), wy_w + fy, 4.35), (0.14, 0.11, 4.30), yaw=yaw, mat_index=mat_frame_w)
            for fz in (2.22, 3.60, 4.98, 6.45):
                _add_box_prim(bm, _p(sx * (hx - 0.88), wy_w, fz), (0.14, 2.34, 0.11), yaw=yaw, mat_index=mat_frame_w)
            # Classical lintel pediment hood above portico bays
            _add_box_prim(bm, _p(sx * (hx - 0.78), wy_w, 6.66), (0.36, 2.70, 0.24), yaw=yaw, mat_index=mat_stucco)

    # 6) Long-side classical pilaster bays (11 bays along len_x) + upper 3x3 clerestory & lower pedimented windows
    for sy in (-1.0, 1.0):
        for bi in range(12):
            bx = -hx + 2.2 + (len_x - 4.4) * (bi / 11.0)
            # Lower classical pilaster with molded base & capital
            _add_box_prim(bm, _p(bx, sy * (hy - 0.82), 4.55), (0.98, 0.82, 5.82), yaw=yaw, mat_index=mat_stucco)
            _add_box_prim(bm, _p(bx, sy * (hy - 0.72), 1.78), (1.16, 0.96, 0.32), yaw=yaw, mat_index=mat_stone)
            _add_box_prim(bm, _p(bx, sy * (hy - 0.72), 7.22), (1.16, 0.96, 0.28), yaw=yaw, mat_index=mat_stone)
            # Upper clerestory loggia slender classical column
            _add_strut(
                bm, _p(bx, sy * (hy - 0.72), 7.62), _p(bx, sy * (hy - 0.72), 9.52),
                radius=0.24, r_top=0.20, segments=10, mat_index=mat_stucco, smooth=True,
            )
            if bi < 11:
                wx = -hx + 2.2 + (len_x - 4.4) * ((bi + 0.5) / 11.0)
                # Recessed tall lower window pane (dark reflective glass, ZERO glowing boxes!)
                _add_box_prim(bm, _p(wx, sy * (hy - 1.02), 4.25), (2.78, 0.32, 4.15), yaw=yaw, mat_index=mat_glass)
                # Molded stone window sill & surround pilasters
                _add_box_prim(bm, _p(wx, sy * (hy - 0.76), 2.08), (3.16, 0.56, 0.24), yaw=yaw, mat_index=mat_stone)
                # Crisp cream-white multi-pane muntin grid (2x3 subdivisions, ref_03)
                for mx in (-1.34, -0.45, 0.45, 1.34):
                    _add_box_prim(bm, _p(wx + mx, sy * (hy - 0.86), 4.25), (0.10, 0.14, 4.10), yaw=yaw, mat_index=mat_frame_w)
                for mz in (2.22, 3.55, 4.88, 6.26):
                    _add_box_prim(bm, _p(wx, sy * (hy - 0.86), mz), (2.76, 0.14, 0.10), yaw=yaw, mat_index=mat_frame_w)
                # Sculpted triangular classical pediment hood crowning window bay (ref_03)
                _add_box_prim(bm, _p(wx, sy * (hy - 0.70), 6.46), (3.24, 0.52, 0.22), yaw=yaw, mat_index=mat_stucco)
                _add_strut(bm, _p(wx - 1.60, sy * (hy - 0.62), 6.56), _p(wx, sy * (hy - 0.62), 7.12),
                           radius=0.14, segments=4, mat_index=mat_stucco)
                _add_strut(bm, _p(wx + 1.60, sy * (hy - 0.62), 6.56), _p(wx, sy * (hy - 0.62), 7.12),
                           radius=0.14, segments=4, mat_index=mat_stucco)
                # Upper clerestory crisp white 3x2 muntin grid across recessed dark glass (ref_03)
                for umx in (-0.92, 0.0, 0.92):
                    _add_box_prim(bm, _p(wx + umx, sy * (hy - 1.56), 8.55), (0.09, 0.12, 1.92), yaw=yaw, mat_index=mat_frame_w)
                _add_box_prim(bm, _p(wx, sy * (hy - 1.56), 8.55), (3.30, 0.12, 0.09), yaw=yaw, mat_index=mat_frame_w)


def _add_escalator_glass_tube(
    bm, gx, gy, yaw_e, ang_loc, r_in=117.5, z_in=25.4, r_out=137.5, z_out=14.0,
    width=4.8, arch_h=3.6, mat_glass=6, mat_stone=7, mat_mullion=8,
):
    """
    Sprint 30 upgraded sloping arched blue-glass canopy escalator tubes connecting the outer
    concourse (Z=14m) up into the spaceship hull belly (ref_02b, ref_04b, ref_06):
    smooth 12x10 barrel-vault ribs, longitudinal purlins, interior stepped escalator flight
    with dark handrails, and crisp dark architectural entry portal header.
    """
    ce, se = math.cos(yaw_e), math.sin(yaw_e)
    ca, sa = math.cos(ang_loc), math.sin(ang_loc)

    def _p(r_v, tang_v, z_v):
        u = r_v * ca - tang_v * sa
        v = r_v * sa + tang_v * ca
        return (gx + u * ce - v * se, gy + u * se + v * ce, z_v)

    hw = width * 0.5
    n_len = 12
    n_arc = 10
    rings = []
    for i in range(n_len + 1):
        t = i / n_len
        rv = r_in + (r_out - r_in) * t
        zv = z_in + (z_out - z_in) * t
        ring_v = []
        for j in range(n_arc + 1):
            a_arc = math.pi * (j / n_arc)
            tv = hw * math.cos(a_arc)
            z_off = 1.35 + (arch_h - 1.35) * math.sin(a_arc)
            ring_v.append(bm.verts.new(_p(rv, tv, zv + z_off)))
        rings.append(ring_v)

    # Glass canopy quads
    for i in range(n_len):
        for j in range(n_arc):
            try:
                f = bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]))
                f.material_index = mat_glass
                f.smooth = True
            except ValueError:
                pass

    # Solid concrete lower trough side walls & underside deck
    for side in (-1.0, 1.0):
        pts_b = []
        pts_t = []
        for i in range(n_len + 1):
            t = i / n_len
            rv = r_in + (r_out - r_in) * t
            zv = z_in + (z_out - z_in) * t
            pts_b.append(bm.verts.new(_p(rv, side * hw, zv - 0.55)))
            pts_t.append(bm.verts.new(_p(rv, side * hw, zv + 1.38)))
        for i in range(n_len):
            try:
                q = (pts_b[i], pts_b[i + 1], pts_t[i + 1], pts_t[i]) if side > 0 else (
                    pts_b[i + 1], pts_b[i], pts_t[i], pts_t[i + 1]
                )
                f = bm.faces.new(q)
                f.material_index = mat_stone
            except ValueError:
                pass

    # Visible stepped escalator flight treads & twin dark balustrade handrails inside tube
    n_steps_esc = 14
    for si in range(n_steps_esc):
        t = (si + 0.5) / n_steps_esc
        rv = r_in + (r_out - r_in) * t
        zv = z_in + (z_out - z_in) * t
        _add_box_prim(bm, _p(rv, 0.0, zv + 0.15), (1.45, width - 0.7, 0.42),
                      yaw=yaw_e + ang_loc, mat_index=mat_mullion)
    for hr_t in (-hw + 0.42, 0.0, hw - 0.42):
        _add_strut(bm, _p(r_in, hr_t, z_in + 1.05), _p(r_out, hr_t, z_out + 1.05),
                   radius=0.065, segments=5, mat_index=mat_mullion)

    # Transverse structural dark-steel barrel-vault ribs & 3 longitudinal purlins
    for i in range(0, n_len + 1):
        t = i / n_len
        rv = r_in + (r_out - r_in) * t
        zv = z_in + (z_out - z_in) * t
        for j in range(n_arc):
            a0 = math.pi * (j / n_arc)
            a1 = math.pi * ((j + 1) / n_arc)
            p0 = _p(rv, (hw + 0.07) * math.cos(a0), zv + 1.35 + (arch_h - 1.28) * math.sin(a0))
            p1 = _p(rv, (hw + 0.07) * math.cos(a1), zv + 1.35 + (arch_h - 1.28) * math.sin(a1))
            _add_strut(bm, p0, p1, radius=0.085, segments=5, mat_index=mat_mullion)
    for a_p in (0.25 * math.pi, 0.50 * math.pi, 0.75 * math.pi):
        tv_p = (hw + 0.07) * math.cos(a_p)
        zo_p = 1.35 + (arch_h - 1.28) * math.sin(a_p)
        _add_strut(bm, _p(r_in, tv_p, z_in + zo_p), _p(r_out, tv_p, z_out + zo_p),
                   radius=0.07, segments=5, mat_index=mat_mullion)

    # Crisp dark-steel glazed entry portal header at bottom landing on concourse (ref_04b)
    _add_box_prim(bm, _p(r_out + 0.45, 0.0, z_out + 3.45), (1.8, width + 0.9, 0.55),
                  yaw=yaw_e + ang_loc, mat_index=mat_mullion)
    for side in (-1.0, 1.0):
        _add_box_prim(bm, _p(r_out + 0.45, side * (hw + 0.28), z_out + 1.75), (1.4, 0.42, 3.45),
                      yaw=yaw_e + ang_loc, mat_index=mat_mullion)


def _add_spiral_parking_ramp(
    bm, cx, cy, z_base, r_outer=14.2, r_inner=5.8, height=7.2, turns=1.65,
    mat_asphalt=13, mat_stone=7, mat_mullion=8,
):
    """
    Sprint 30 upgraded smooth circular helical concrete vehicle ramp flanking the West
    multi-level parking decks of Gazprom Arena (ref_01, ref_02, ref_03b):
    48-segment smooth helical dark-asphalt deck, curved concrete outer guardrail + tubular top rail,
    14 slender perimeter columns, and louvered central shaft.
    """
    # Central cylindrical concrete elevator/ventilation core + dark louvered cap
    _add_strut(
        bm, (cx, cy, z_base - 0.3), (cx, cy, z_base + height + 1.5),
        radius=r_inner - 0.35, r_top=r_inner - 0.35, segments=20, mat_index=mat_stone, smooth=True,
    )
    _add_strut(
        bm, (cx, cy, z_base + height + 1.45), (cx, cy, z_base + height + 1.95),
        radius=r_inner - 0.25, r_top=r_inner - 0.25, segments=20, mat_index=mat_mullion, smooth=True,
    )
    # Continuous smooth 48-step helical driving deck + outer concrete guardrail parapet + dark top rail
    n_steps = 48
    prev_in_b = prev_in_t = prev_out_b = prev_out_t = prev_par_t = prev_rail = None
    for i in range(n_steps + 1):
        t = i / n_steps
        ang = t * turns * 2.0 * math.pi
        ca, sa = math.cos(ang), math.sin(ang)
        z_deck = z_base + 0.35 + height * t
        vi_b = bm.verts.new((cx + r_inner * ca, cy + r_inner * sa, z_deck - 0.38))
        vi_t = bm.verts.new((cx + r_inner * ca, cy + r_inner * sa, z_deck))
        vo_b = bm.verts.new((cx + r_outer * ca, cy + r_outer * sa, z_deck - 0.38))
        vo_t = bm.verts.new((cx + r_outer * ca, cy + r_outer * sa, z_deck))
        vp_t = bm.verts.new((cx + r_outer * ca, cy + r_outer * sa, z_deck + 1.05))
        p_rail = (cx + (r_outer + 0.04) * ca, cy + (r_outer + 0.04) * sa, z_deck + 1.24)
        if prev_in_t is not None:
            for q, mi in (
                ((prev_in_t, prev_out_t, vo_t, vi_t), mat_asphalt),
                ((prev_out_b, prev_in_b, vi_b, vo_b), mat_stone),
                ((prev_out_b, vo_b, vp_t, prev_par_t), mat_stone),
            ):
                try:
                    f = bm.faces.new(q)
                    f.material_index = mi
                    f.smooth = True
                except ValueError:
                    pass
            _add_strut(bm, prev_rail, p_rail, radius=0.06, segments=5, mat_index=mat_mullion)
        prev_in_b, prev_in_t, prev_out_b, prev_out_t, prev_par_t, prev_rail = (
            vi_b, vi_t, vo_b, vo_t, vp_t, p_rail,
        )

    # 14 slender perimeter structural columns supporting the helical slab
    for ci in range(14):
        ang = 2.0 * math.pi * ci / 14.0
        px = cx + (r_outer - 0.42) * math.cos(ang)
        py = cy + (r_outer - 0.42) * math.sin(ang)
        _add_strut(
            bm, (px, py, z_base - 0.3), (px, py, z_base + height + 0.85),
            radius=0.30, r_top=0.30, segments=10, mat_index=mat_stone, smooth=True,
        )
    # Smooth 36-segment top circular tubular rim ring tying columns together
    for ci in range(36):
        a0 = 2.0 * math.pi * ci / 36.0
        a1 = 2.0 * math.pi * ((ci + 1) % 36) / 36.0
        _add_strut(
            bm,
            (cx + r_outer * math.cos(a0), cy + r_outer * math.sin(a0), z_base + height + 1.15),
            (cx + r_outer * math.cos(a1), cy + r_outer * math.sin(a1), z_base + height + 1.15),
            radius=0.16, segments=6, mat_index=mat_mullion,
        )


def _build_gazprom_arena(parent_col, mats, osm_data=None, z_sampler=None):
    """
    1-to-1 photo- & OSM-calibrated Kisho Kurokawa 'Gazprom Arena' (Krestovsky Stadium)
    at exact OSM rel/8841754 center GAZPROM_ARENA_CENTER = (2371.5, -1565.4):
      - Local axis: +u = East (-5.5 deg Victory Park), +v = North (+84.5 deg longitudinal pitch/rails).
      - Circular overhanging matte light silver-grey saucer (R=143m, bullnose lip Z=54..56.5m)
        with 144 corrugated radial soffit ribs, concealed cyan-blue night wash, and 24 red rim beacons.
      - Central retractable roof: 2 massive exposed white arched 4-chord Warren box-truss rail girders
        (u = +-46.5m), 2 milky-white barrel-vault retractable wings (open over 88x88m sky window),
        and 2 translucent ice-cyan-blue ribbed semicircular skylight lunettes (East & West).
      - 8 symmetrical (4 East + 4 West, ZERO N/S) smooth white conical needle masts piercing saucer
        collar rings at R=112m, leaning sharply inward (~29.7 deg) to bare needle tips at R=80m, Z=113.8m
        with tiny red ICAO tip beacons (NO box heads); collar at 66% height with 2 stout white roof-only
        backstays anchoring at R=134m (INSIDE saucer lip) + 3 slender white forestays to arched trusses.
      - Spaceship facade: recessed dark blue-grey glazed gallery ribbon (Z=45..52.5m), massive inward-
        tapering brushed titanium-silver hull belly (Z=22.8..45m) with 2 horizontal rows of 56 recessed
        spaceship portholes, 48 bold cylindrical columns, 8 tall blue-glass elevator/stair core towers,
        8 sloping arched glass-canopy escalator tubes, and raised asphalt concourse ring (Z=14m).
      - Corporate [G-flame] ГАЗПРОМ АРЕНА signage: corporate blue proud above NW saucer rim (Z=60.2m)
        plus pure-white glowing lettering on upper smooth silver hull belly (East & WNW, Z=41.6m).
      - Kirov Hill smooth green grass mound radially segmented by 14 white concrete staircases + kiosks
        & 45m East Grand Staircase flanked by 2 TRUE flat-roofed Historic Nikolsky Neoclassical Pavilions;
        South Roll-Out Pitch Bay (83.5x136.8m straight SSW -95.5 deg) with 6 steel tracks; 7 West
        multi-level concrete parking decks + 2 circular helical spiral vehicle ramps (X >= 2115 clear of ZSD);
        and interior 3-tier Zenit blue seating bowl + 105x68m FIFA pitch aligned +84.5 deg.
    """
    gx, gy = GAZPROM_ARENA_CENTER
    z_base = max(0.35, _ground_z_at(gx, gy, z_sampler))
    yaw_e = math.radians(-5.5)
    ce, se = math.cos(yaw_e), math.sin(yaw_e)

    def to_world(u, v, z):
        return (gx + u * ce - v * se, gy + u * se + v * ce, z)

    def p_world(r, ang_loc, z):
        return to_world(r * math.cos(ang_loc), r * math.sin(ang_loc), z)

    # Resolve all Sprint 23 calibrated materials (0 None, 0 TEX_IMAGE, 0 ENV_01 forbidden names)
    mat_cyan = _resolve_mat(
        mats, ("gazprom_arena_glow",), "Arena_Fallback_CyanGlow",
        base_color=(0.06, 0.56, 0.96, 1.0), metallic=0.10, roughness=0.25,
        emission_color=(0.04, 0.58, 1.0, 1.0), emission_strength=3.6,
    )
    mat_hull = _resolve_mat(
        mats, ("gazprom_hull_belly", "metal_light", "steel"), "Arena_Fallback_HullSilver",
        base_color=(0.66, 0.70, 0.75, 1.0), metallic=0.72, roughness=0.34,
    )
    mat_mast = _resolve_mat(
        mats, ("gazprom_mast_steel", "steel_white", "metal_light"), "Arena_Fallback_MastWhite",
        base_color=(0.88, 0.90, 0.93, 1.0), metallic=0.35, roughness=0.28,
    )
    mat_saucer = _resolve_mat(
        mats, ("gazprom_arena_saucer", "metal_light", "concrete_light"), "Arena_Fallback_SaucerMatte",
        base_color=(0.74, 0.77, 0.80, 1.0), metallic=0.28, roughness=0.52,
    )
    mat_etfe = _resolve_mat(
        mats, ("gazprom_etfe_membrane", "piterland_dome", "concrete_light"), "Arena_Fallback_WingWhite",
        base_color=(0.88, 0.91, 0.94, 1.0), metallic=0.04, roughness=0.36,
    )
    mat_lunette = _resolve_mat(
        mats, ("gazprom_lunette_glass", "gazprom_etfe_membrane", "concrete_light"), "Arena_Fallback_LunetteFrost",
        base_color=(0.86, 0.90, 0.94, 1.0), metallic=0.04, roughness=0.34,
    )
    mat_glass = _resolve_mat(
        mats, ("glass_dark_blue", "glass_blue", "glass_curtain", "glass"), "Arena_Fallback_GalleryGlass",
        base_color=(0.09, 0.16, 0.25, 1.0), metallic=0.18, roughness=0.10,
    )
    mat_stone = _resolve_mat(
        mats, ("concrete_light", "stone_light", "plaster_cream"), "Arena_Fallback_Concrete",
        base_color=(0.74, 0.74, 0.72, 1.0), metallic=0.0, roughness=0.72,
    )
    mat_mullion = _resolve_mat(
        mats, ("metal_dark", "mullion_dark", "steel_dark"), "Arena_Fallback_DarkSteel",
        base_color=(0.13, 0.15, 0.18, 1.0), metallic=0.68, roughness=0.38,
    )
    mat_nikolsky = _resolve_mat(
        mats, ("gazprom_nikolsky_stone", "plaster_cream", "stone_light"), "Arena_Fallback_ClassicStucco",
        base_color=(0.84, 0.78, 0.65, 1.0), metallic=0.0, roughness=0.74,
    )
    mat_sign_blue = _resolve_mat(
        mats, ("gazprom_sign_blue", "metal_blue", "gazprom_arena_glow"), "Arena_Fallback_SignBlue",
        base_color=(0.02, 0.36, 0.74, 1.0), metallic=0.32, roughness=0.22,
        emission_color=(0.04, 0.44, 0.92, 1.0), emission_strength=1.8,
    )
    mat_sign_white = _resolve_mat(
        mats, ("gazprom_sign_white_glow", "street_lamp_warm", "metal_light"), "Arena_Fallback_SignWhite",
        base_color=(0.96, 0.97, 0.99, 1.0), metallic=0.20, roughness=0.22,
        emission_color=(0.94, 0.97, 1.0, 1.0), emission_strength=4.2,
    )
    mat_cable = _resolve_mat(
        mats, ("zsd_stay_cable", "steel_white", "metal_light"), "Arena_Fallback_StayCable",
        base_color=(0.86, 0.89, 0.93, 1.0), metallic=0.55, roughness=0.28,
    )
    mat_asphalt = _resolve_mat(
        mats, ("asphalt_road", "granite_dark", "concrete_dark"), "Arena_Fallback_DeckAsphalt",
        base_color=(0.16, 0.17, 0.19, 1.0), metallic=0.0, roughness=0.82,
    )
    mat_grass = _resolve_mat(
        mats, ("promenade_lawn", "park_grass", "grass_lawn", "terrain_grass"), "Arena_Fallback_HillGrass",
        base_color=(0.14, 0.32, 0.11, 1.0), metallic=0.0, roughness=0.88,
    )
    mat_pitch = _resolve_mat(
        mats, ("gazprom_pitch_turf", "park_grass"), "Arena_Fallback_PitchTurf",
        base_color=(0.11, 0.42, 0.12, 1.0), metallic=0.0, roughness=0.82,
    )
    mat_pitch_line = _resolve_mat(
        mats, ("road_marking_white", "concrete_light"), "Arena_Fallback_PitchLine",
        base_color=(0.93, 0.95, 0.94, 1.0), metallic=0.0, roughness=0.55,
    )
    mat_bowl_blue = _resolve_mat(
        mats, ("gazprom_bowl_blue", "glass_blue"), "Arena_Fallback_BowlBlue",
        base_color=(0.06, 0.34, 0.68, 1.0), metallic=0.02, roughness=0.68,
    )
    mat_red_beacon = _resolve_mat(
        mats, ("aviation_red", "beacon_red", "nav_red"), "Arena_Fallback_RedBeacon",
        base_color=(0.95, 0.08, 0.05, 1.0), metallic=0.0, roughness=0.2,
        emission_color=(1.0, 0.08, 0.04, 1.0), emission_strength=14.0,
    )
    mat_warm = _resolve_mat(
        mats, ("street_lamp_warm", "window_warm", "lamp_warm"), "Arena_Fallback_WarmLamp",
        base_color=(1.0, 0.84, 0.56, 1.0), metallic=0.0, roughness=0.25,
        emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=6.0,
    )
    mat_flood_lamp = _resolve_mat(
        mats, ("stadium_floodlight", "street_lamp_warm"), "Arena_Fallback_FloodLamp",
        base_color=(0.95, 0.97, 1.0, 1.0), metallic=0.0, roughness=0.18,
        emission_color=(0.92, 0.96, 1.0, 1.0), emission_strength=12.0,
    )
    mat_roof_dark = _resolve_mat(
        mats, ("roof_slate", "metal_dark", "concrete_dark"), "Arena_Fallback_FlatRoof",
        base_color=(0.24, 0.26, 0.28, 1.0), metallic=0.08, roughness=0.78,
    )
    mat_pine = _resolve_mat(
        mats, ("tree_pine", "foliage_pine", "park_grass"), "Arena_Fallback_TreePine",
        base_color=(0.08, 0.21, 0.09, 1.0), metallic=0.0, roughness=0.86,
    )
    mat_bark = _resolve_mat(
        mats, ("tree_bark", "wood_dark", "metal_dark"), "Arena_Fallback_TreeBark",
        base_color=(0.18, 0.13, 0.09, 1.0), metallic=0.0, roughness=0.90,
    )
    mat_led_ribbon = _resolve_mat(
        mats, ("gazprom_led_ribbon", "gazprom_arena_glow"), "Arena_Fallback_LEDRibbon",
        base_color=(0.04, 0.36, 0.92, 1.0), metallic=0.05, roughness=0.22,
        emission_color=(0.06, 0.44, 1.0, 1.0), emission_strength=3.0,
    )
    mat_jumbotron = _resolve_mat(
        mats, ("gazprom_jumbotron_screen", "gazprom_arena_glow"), "Arena_Fallback_Jumbotron",
        base_color=(0.04, 0.27, 0.66, 1.0), metallic=0.05, roughness=0.18,
        emission_color=(0.08, 0.34, 0.85, 1.0), emission_strength=3.2,
    )
    mat_vip_glass = _resolve_mat(
        mats, ("gazprom_vip_lounge_glass", "glass_dark_blue", "glass"), "Arena_Fallback_VIPGlass",
        base_color=(0.08, 0.12, 0.18, 1.0), metallic=0.15, roughness=0.08,
        emission_color=(1.0, 0.78, 0.44, 1.0), emission_strength=0.6,
    )
    mat_goal_net = _resolve_mat(
        mats, ("gazprom_goal_net", "road_marking_white"), "Arena_Fallback_GoalNet",
        base_color=(0.92, 0.93, 0.94, 1.0), metallic=0.0, roughness=0.72,
    )
    mat_truss_white = _resolve_mat(
        mats, ("gazprom_interior_truss_white", "gazprom_arena_saucer", "concrete_light"),
        "Arena_Fallback_InteriorTruss",
        base_color=(0.84, 0.86, 0.88, 1.0), metallic=0.22, roughness=0.36,
    )
    mat_corner_flag = _resolve_mat(
        mats, ("gazprom_corner_flag",), "Arena_Fallback_CornerFlag",
        base_color=(0.92, 0.96, 0.08, 1.0), metallic=0.0, roughness=0.45,
        emission_color=(0.92, 0.98, 0.08, 1.0), emission_strength=0.45,
    )
    mat_aisle = _resolve_mat(
        mats, ("gazprom_aisle_concrete", "concrete_light"), "Arena_Fallback_AisleConcrete",
        base_color=(0.56, 0.51, 0.43, 1.0), metallic=0.0, roughness=0.78,
    )
    mat_pitch_apron = _resolve_mat(
        mats, ("gazprom_pitch_apron", "park_grass"), "Arena_Fallback_PitchApron",
        base_color=(0.075, 0.24, 0.095, 1.0), metallic=0.0, roughness=0.84,
    )
    mat_dugout = _resolve_mat(
        mats, ("gazprom_dugout_glass", "glass_dark_blue", "glass"), "Arena_Fallback_DugoutPoly",
        base_color=(0.76, 0.84, 0.90, 1.0), metallic=0.04, roughness=0.06,
    )
    if mat_dugout and mat_dugout.name == "Arena_Fallback_DugoutPoly" and mat_dugout.node_tree:
        for _nd in mat_dugout.node_tree.nodes:
            if _nd.type == "BSDF_PRINCIPLED":
                if "Transmission Weight" in _nd.inputs:
                    _nd.inputs["Transmission Weight"].default_value = 0.82
                if "IOR" in _nd.inputs:
                    _nd.inputs["IOR"].default_value = 1.49
    mat_conc_asph = _resolve_mat(
        mats, ("gazprom_podium_asphalt", "asphalt_road", "granite_dark"), "Arena_Fallback_ConcourseAsph",
        base_color=(0.07, 0.075, 0.082, 1.0), metallic=0.0, roughness=0.84,
    )
    mat_nik_glass = _resolve_mat(
        mats, ("gazprom_nikolsky_window_glass", "glass_dark_blue", "glass"), "Arena_Fallback_NikolskyGlass",
        base_color=(0.05, 0.08, 0.11, 1.0), metallic=0.12, roughness=0.06,
    )

    # Material slot index table
    M_CYAN = 0
    M_HULL = 1
    M_MAST = 2
    M_SAUCER = 3
    M_ETFE = 4
    M_LUNETTE = 5
    M_GLASS = 6
    M_STONE = 7
    M_MULLION = 8
    M_NIKOLSKY = 9
    M_SIGN_BLUE = 10
    M_SIGN_WHITE = 11
    M_CABLE = 12
    M_ASPHALT = 13
    M_GRASS = 14
    M_PITCH = 15
    M_LINE = 16
    M_BOWL = 17
    M_RED = 18
    M_WARM = 19
    M_FLOOD = 20
    M_ROOF_DARK = 21
    M_PINE = 22
    M_BARK = 23
    M_LED = 24
    M_VIP = 25
    M_NET = 26
    M_TRUSS = 27
    M_FLAG = 28
    M_AISLE = 29
    M_APRON = 30
    M_DUGOUT = 31
    M_CONC_ASPH = 32
    M_NIK_GLASS = 33

    bm = bmesh.new()

    def _loft_rings(rings, mat_idx, smooth=True, close_ring=True):
        """Lofts a list of equal-length vertex rings into quads."""
        nr = len(rings)
        if nr < 2:
            return
        ns = len(rings[0])
        for ri in range(nr - 1):
            r0 = rings[ri]
            r1 = rings[ri + 1]
            lim = ns if close_ring else (ns - 1)
            for si in range(lim):
                sn = (si + 1) % ns
                try:
                    f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
                    f.material_index = mat_idx
                    if smooth:
                        f.smooth = True
                except ValueError:
                    pass

    def _make_circ_ring(r_val, z_val, n_seg=96):
        return [
            bm.verts.new(p_world(r_val, 2.0 * math.pi * i / n_seg, z_val))
            for i in range(n_seg)
        ]

    # ==========================================================================
    # 1. CIRCULAR OVERHANGING SAUCER ROOF DECK, CORRUGATED SOFFIT & 24 RED BEACONS
    # ==========================================================================
    n_roof = 128
    # Top saucer deck + rounded bullnose lip (R=101.5 -> 143.0 -> 141.4)
    saucer_profile = [
        (101.5, 62.65),
        (107.0, 62.30),
        (114.5, 61.40),
        (123.5, 60.00),
        (132.5, 58.35),
        (139.0, 56.95),
        (141.6, 56.45),
        (142.8, 55.85),
        (143.1, 55.15),
        (142.5, 54.45),
        (141.2, 54.00),
    ]
    saucer_rings = [_make_circ_ring(rv, zv, n_roof) for rv, zv in saucer_profile]
    _loft_rings(saucer_rings, M_SAUCER, smooth=True)

    # Inner saucer collar fascia drop (R=101.5, Z=62.65 -> 58.0) & catwalk ring
    inner_drop = [
        _make_circ_ring(101.5, 62.65, n_roof),
        _make_circ_ring(101.0, 60.40, n_roof),
        _make_circ_ring(101.2, 57.60, n_roof),
        _make_circ_ring(105.0, 56.20, n_roof),
    ]
    _loft_rings(inner_drop, M_MULLION, smooth=True)

    # Concentric raised maintenance walkway rings on fixed saucer deck (ref_01, ref_05)
    for r_walk, z_walk, w_walk in ((136.2, 57.58, 1.35), (118.5, 60.88, 1.25)):
        wk_rings = [
            _make_circ_ring(r_walk - w_walk * 0.5, z_walk, 96),
            _make_circ_ring(r_walk - w_walk * 0.5, z_walk + 0.36, 96),
            _make_circ_ring(r_walk + w_walk * 0.5, z_walk + 0.36, 96),
            _make_circ_ring(r_walk + w_walk * 0.5, z_walk, 96),
        ]
        _loft_rings(wk_rings, M_STONE, smooth=False)

    # 64 crisp radial standing-seam roof ridges across the matte silver saucer deck
    for i in range(64):
        ang = 2.0 * math.pi * i / 64.0
        _add_strut(
            bm, p_world(102.0, ang, 62.72), p_world(140.8, ang, 56.62),
            radius=0.11, segments=4, mat_index=M_STONE,
        )

    # Corrugated overhanging metallic soffit underside (R=131.2..141.2, Z=52.5..54.0)
    soffit_rings = [
        _make_circ_ring(141.2, 54.00, n_roof),
        _make_circ_ring(136.0, 53.30, n_roof),
        _make_circ_ring(131.2, 52.55, n_roof),
    ]
    _loft_rings(soffit_rings, M_HULL, smooth=True)

    # Concealed glowing cyan-blue under-eave wash trough (ref_04 signature rim glow)
    glow_rings = [
        _make_circ_ring(135.4, 53.12, 96),
        _make_circ_ring(132.0, 52.62, 96),
    ]
    _loft_rings(glow_rings, M_CYAN, smooth=True)

    # 144 radial corrugated soffit ceiling ribs underneath the 12m overhanging rim (ref_02b, ref_06)
    for i in range(144):
        ang = 2.0 * math.pi * i / 144.0
        _add_strut(
            bm, p_world(131.4, ang, 52.45), p_world(141.0, ang, 53.90),
            radius=0.14, segments=4, mat_index=M_STONE,
        )

    # 24 tiny red ICAO aviation beacons evenly spaced every 15 deg along outer saucer lip (ref_04)
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        bp = p_world(142.85, ang, 56.55)
        _add_strut(bm, p_world(142.85, ang, 55.90), bp, radius=0.07, segments=5, mat_index=M_MULLION)
        _add_box_prim(bm, bp, (0.58, 0.58, 0.58), yaw=yaw_e + ang, mat_index=M_RED)

    # ==========================================================================
    # 2. CENTRAL ROOF SUPERSTRUCTURE: EXACT CIRCULAR-ARC (R=680m) ARCHED WARREN
    #    BOX-TRUSS RAIL GIRDERS, FIXED N/S SILVER APRONS, DEEP 8m INNER RING
    #    LATTICE TRUSS & 2 TRANSLUCENT ICE-CYAN SEMICIRCULAR SKYLIGHT LUNETTES
    # ==========================================================================
    u_rail = 46.5
    v_truss_max = 114.5
    r_arc = 680.0
    z_rail_crown = 73.20
    z_arc_center = z_rail_crown - r_arc  # -606.80m exact pivot center for animated roof wings!

    def _rail_z_track(v_val):
        # Exact circular vertical arc of radius R_arc = 680.0m matching animated roof wing bogies to 0.000mm
        vc = max(-140.0, min(140.0, v_val))
        return z_arc_center + math.sqrt(r_arc * r_arc - vc * vc)

    def _rail_z_bot(v_val):
        return _rail_z_track(v_val) - 7.15

    def _rail_z_top(v_val):
        return _rail_z_track(v_val) - 0.15

    # 2 massive exposed white arched 4-chord spatial Warren box-truss rail girders (u = +-46.5m)
    n_bays = 26
    truss_hw = 2.65
    for side in (-1.0, 1.0):
        uc = side * u_rail
        u_l = uc - truss_hw
        u_r = uc + truss_hw
        vs = [-v_truss_max + (2.0 * v_truss_max * i / n_bays) for i in range(n_bays + 1)]
        for i in range(n_bays):
            v0, v1 = vs[i], vs[i + 1]
            zb0, zt0 = _rail_z_bot(v0), _rail_z_top(v0)
            zb1, zt1 = _rail_z_bot(v1), _rail_z_top(v1)
            # 4 main longitudinal tubular chords (white interior steel w/ subtle match-night blue uplight)
            _add_strut(bm, to_world(u_l, v0, zb0), to_world(u_l, v1, zb1), radius=0.46, segments=7, mat_index=M_TRUSS, smooth=True)
            _add_strut(bm, to_world(u_r, v0, zb0), to_world(u_r, v1, zb1), radius=0.46, segments=7, mat_index=M_TRUSS, smooth=True)
            _add_strut(bm, to_world(u_l, v0, zt0), to_world(u_l, v1, zt1), radius=0.44, segments=7, mat_index=M_TRUSS, smooth=True)
            _add_strut(bm, to_world(u_r, v0, zt0), to_world(u_r, v1, zt1), radius=0.44, segments=7, mat_index=M_TRUSS, smooth=True)
            # Vertical posts & Warren diagonal webs on both inner & outer truss faces (ref_07, ref_08)
            for ux_f in (u_l, u_r):
                _add_strut(bm, to_world(ux_f, v0, zb0), to_world(ux_f, v0, zt0), radius=0.25, segments=5, mat_index=M_TRUSS)
                if i % 2 == 0:
                    _add_strut(bm, to_world(ux_f, v0, zb0), to_world(ux_f, v1, zt1), radius=0.26, segments=5, mat_index=M_TRUSS)
                else:
                    _add_strut(bm, to_world(ux_f, v0, zt0), to_world(ux_f, v1, zb1), radius=0.26, segments=5, mat_index=M_TRUSS)
            # Top & bottom transverse struts + diagonal horizontal wind-bracing
            _add_strut(bm, to_world(u_l, v0, zb0), to_world(u_r, v0, zb0), radius=0.24, segments=5, mat_index=M_TRUSS)
            _add_strut(bm, to_world(u_l, v0, zt0), to_world(u_r, v0, zt0), radius=0.24, segments=5, mat_index=M_TRUSS)
            _add_strut(bm, to_world(u_l, v0, zb0), to_world(u_r, v1, zb1), radius=0.18, segments=5, mat_index=M_TRUSS)
            # Dark heavy steel circular-arc running rail track beam directly along uc = +-46.5m at Z_rail_track(v)
            _add_strut(bm, to_world(uc, v0, _rail_z_track(v0)), to_world(uc, v1, _rail_z_track(v1)),
                       radius=0.34, segments=6, mat_index=M_MULLION)
            # Steel maintenance catwalk handrails along outer side of arched Warren rail girders (ref_05)
            u_cw = uc + side * (truss_hw + 0.55)
            _add_strut(bm, to_world(u_cw, v0, zt0 + 1.05), to_world(u_cw, v1, zt1 + 1.05),
                       radius=0.055, segments=4, mat_index=M_MULLION)
            _add_strut(bm, to_world(u_cw, v0, zt0), to_world(u_cw, v0, zt0 + 1.05),
                       radius=0.045, segments=4, mat_index=M_MULLION)
        # End transverse diaphragm frames & structural abutment shoes on saucer deck
        for v_end in (-v_truss_max, v_truss_max):
            zbe, zte = _rail_z_bot(v_end), _rail_z_top(v_end)
            _add_strut(bm, to_world(u_l, v_end, zbe), to_world(u_l, v_end, zte), radius=0.38, segments=6, mat_index=M_TRUSS)
            _add_strut(bm, to_world(u_r, v_end, zbe), to_world(u_r, v_end, zte), radius=0.38, segments=6, mat_index=M_TRUSS)
            _add_box_prim(bm, to_world(uc, v_end, zbe + 1.0), (7.6, 5.2, 6.0), yaw=yaw_e, mat_index=M_STONE)

    # Sprint 30 Fixed North & South Luminous Translucent Frosted ETFE End Bays + Open White 3D Steel
    # Warren Space-Frame Gable Trusses (|v| in [55.6..103.5m], u in [-43.7..+43.7m], ref_07/08/10):
    # ZERO solid dark underside slab! Cleanly >= 1.6m BELOW moving wings when wings glide OPEN!
    u_apron_max = u_rail - truss_hw - 0.15  # 43.7m
    n_u_ap = 18
    n_v_ap = 8
    for ap_sign in (-1.0, 1.0):
        v_ap_in = ap_sign * 55.6
        ap_top_rows = []
        for iv in range(n_v_ap + 1):
            tv = iv / n_v_ap
            row_t = []
            for iu in range(n_u_ap + 1):
                tu = -1.0 + 2.0 * (iu / n_u_ap)
                uv = tu * u_apron_max
                v_ap_out = ap_sign * math.sqrt(max(60.0 * 60.0, 103.5 * 103.5 - uv * uv))
                vv = v_ap_in + (v_ap_out - v_ap_in) * tv
                z_tr = _rail_z_track(vv)
                z_top = z_tr - 2.35 + 2.65 * math.cos(tu * math.pi * 0.5)
                row_t.append(bm.verts.new(to_world(uv, vv, z_top)))
            ap_top_rows.append(row_t)
        # Single thin frosted milky-white translucent ETFE canopy (luminous from inside & crisp outside!)
        for iv in range(n_v_ap):
            for iu in range(n_u_ap):
                try:
                    qt = (
                        (ap_top_rows[iv][iu], ap_top_rows[iv][iu + 1], ap_top_rows[iv + 1][iu + 1], ap_top_rows[iv + 1][iu])
                        if ap_sign > 0 else
                        (ap_top_rows[iv][iu + 1], ap_top_rows[iv][iu], ap_top_rows[iv + 1][iu], ap_top_rows[iv + 1][iu + 1])
                    )
                    ft = bm.faces.new(qt)
                    ft.material_index = M_ETFE
                    ft.smooth = True
                except ValueError:
                    pass
        # Exposed 3D White Steel Transverse Arched Warren Space-Frame Gable Truss at |v|=55.6m + 6 inner ribs!
        for iv in (0, 1, 2, 4, 6, n_v_ap):
            tv = iv / n_v_ap
            is_gable = (iv == 0)
            depth_tr = 2.45 if is_gable else 1.25
            r_ch = 0.28 if is_gable else 0.16
            for iu in range(n_u_ap):
                tu0 = -1.0 + 2.0 * (iu / n_u_ap)
                tu1 = -1.0 + 2.0 * ((iu + 1) / n_u_ap)
                u0, u1 = tu0 * u_apron_max, tu1 * u_apron_max
                vo0 = ap_sign * math.sqrt(max(60.0 * 60.0, 103.5 * 103.5 - u0 * u0))
                vo1 = ap_sign * math.sqrt(max(60.0 * 60.0, 103.5 * 103.5 - u1 * u1))
                vv0 = v_ap_in + (vo0 - v_ap_in) * tv
                vv1 = v_ap_in + (vo1 - v_ap_in) * tv
                zt0 = _rail_z_track(vv0) - 2.48 + 2.65 * math.cos(tu0 * math.pi * 0.5)
                zt1 = _rail_z_track(vv1) - 2.48 + 2.65 * math.cos(tu1 * math.pi * 0.5)
                zb0 = zt0 - depth_tr
                zb1 = zt1 - depth_tr
                p0t, p1t = to_world(u0, vv0, zt0), to_world(u1, vv1, zt1)
                p0b, p1b = to_world(u0, vv0, zb0), to_world(u1, vv1, zb1)
                _add_strut(bm, p0t, p1t, radius=r_ch, segments=6, mat_index=M_TRUSS)
                _add_strut(bm, p0b, p1b, radius=r_ch * 0.85, segments=6, mat_index=M_TRUSS)
                if is_gable or (iv in (2, 4, 6)):
                    _add_strut(bm, p0b, p0t, radius=0.12 if is_gable else 0.09, segments=4, mat_index=M_TRUSS)
                    if iu % 2 == 0:
                        _add_strut(bm, p0b, p1t, radius=0.13 if is_gable else 0.09, segments=4, mat_index=M_TRUSS)
                    else:
                        _add_strut(bm, p0t, p1b, radius=0.13 if is_gable else 0.09, segments=4, mat_index=M_TRUSS)
        # 7 longitudinal white tubular steel purlins spanning the fixed N/S ETFE end canopy
        for tu_p in (-0.78, -0.52, -0.26, 0.0, 0.26, 0.52, 0.78):
            uv = tu_p * u_apron_max
            vo = ap_sign * math.sqrt(max(60.0 * 60.0, 103.5 * 103.5 - uv * uv))
            for iv in range(n_v_ap):
                vv0 = v_ap_in + (vo - v_ap_in) * (iv / n_v_ap)
                vv1 = v_ap_in + (vo - v_ap_in) * ((iv + 1) / n_v_ap)
                z0 = _rail_z_track(vv0) - 2.62 + 2.65 * math.cos(tu_p * math.pi * 0.5)
                z1 = _rail_z_track(vv1) - 2.62 + 2.65 * math.cos(tu_p * math.pi * 0.5)
                _add_strut(bm, to_world(uv, vv0, z0), to_world(uv, vv1, z1),
                           radius=0.13, segments=5, mat_index=M_TRUSS)

    # Deep 8.0m White 3D Spatial Inner Ring Warren Lattice Truss encircling upper bowl (Z=52..60m, ref_07b/08)
    n_ring_t = 44
    r_tr_in = 92.0
    r_tr_out = 99.6
    z_tr_lo = 52.2
    z_tr_hi = 59.8
    for i in range(n_ring_t):
        a0 = 2.0 * math.pi * i / n_ring_t
        a1 = 2.0 * math.pi * ((i + 1) % n_ring_t) / n_ring_t
        # 4 continuous perimeter ring chords
        _add_strut(bm, p_world(r_tr_in, a0, z_tr_lo), p_world(r_tr_in, a1, z_tr_lo), radius=0.38, segments=6, mat_index=M_TRUSS)
        _add_strut(bm, p_world(r_tr_in, a0, z_tr_hi), p_world(r_tr_in, a1, z_tr_hi), radius=0.38, segments=6, mat_index=M_TRUSS)
        _add_strut(bm, p_world(r_tr_out, a0, z_tr_lo), p_world(r_tr_out, a1, z_tr_lo), radius=0.36, segments=6, mat_index=M_TRUSS)
        _add_strut(bm, p_world(r_tr_out, a0, z_tr_hi), p_world(r_tr_out, a1, z_tr_hi), radius=0.36, segments=6, mat_index=M_TRUSS)
        # Vertical posts & Warren diagonal lattice webs on inner face (visible from bowl!)
        _add_strut(bm, p_world(r_tr_in, a0, z_tr_lo), p_world(r_tr_in, a0, z_tr_hi), radius=0.22, segments=5, mat_index=M_TRUSS)
        _add_strut(bm, p_world(r_tr_out, a0, z_tr_lo), p_world(r_tr_out, a0, z_tr_hi), radius=0.20, segments=5, mat_index=M_TRUSS)
        _add_strut(bm, p_world(r_tr_in, a0, z_tr_lo), p_world(r_tr_out, a0, z_tr_lo), radius=0.20, segments=5, mat_index=M_TRUSS)
        _add_strut(bm, p_world(r_tr_in, a0, z_tr_hi), p_world(r_tr_out, a0, z_tr_hi), radius=0.20, segments=5, mat_index=M_TRUSS)
        if i % 2 == 0:
            _add_strut(bm, p_world(r_tr_in, a0, z_tr_lo), p_world(r_tr_in, a1, z_tr_hi), radius=0.22, segments=5, mat_index=M_TRUSS)
            _add_strut(bm, p_world(r_tr_in, a0, z_tr_lo), p_world(r_tr_out, a1, z_tr_lo), radius=0.18, segments=5, mat_index=M_TRUSS)
        else:
            _add_strut(bm, p_world(r_tr_in, a0, z_tr_hi), p_world(r_tr_in, a1, z_tr_lo), radius=0.22, segments=5, mat_index=M_TRUSS)
            _add_strut(bm, p_world(r_tr_out, a0, z_tr_lo), p_world(r_tr_in, a1, z_tr_lo), radius=0.18, segments=5, mat_index=M_TRUSS)

    # Sprint 30 bright architectural white acoustic underside ceiling + 44 radial white structural rafters (ref_07b/08)
    int_ceil_rings = [
        _make_circ_ring(99.6, 59.6, 72),
        _make_circ_ring(115.0, 57.5, 72),
        _make_circ_ring(131.0, 52.8, 72),
    ]
    _loft_rings(int_ceil_rings, M_TRUSS, smooth=True)
    for ri_c in range(44):
        ac = 2.0 * math.pi * ri_c / 44.0
        _add_strut(bm, p_world(99.6, ac, 59.1), p_world(129.0, ac, 53.0),
                   radius=0.22, segments=5, mat_index=M_TRUSS)

    # 2 Translucent Ice-Cyan-Blue Ribbed Semicircular Skylight Lunettes (East u>+49.05, West u<-49.05)
    r_inner_col = 101.6
    u_lun_in = u_rail + truss_hw - 0.1  # 49.05m
    v_lun_max = math.sqrt(max(1.0, r_inner_col * r_inner_col - u_lun_in * u_lun_in))  # ~89.0m
    n_v_lun = 24
    n_u_lun = 8
    for side in (-1.0, 1.0):
        lun_rows = []
        for iv in range(n_v_lun + 1):
            tv = -1.0 + 2.0 * (iv / n_v_lun)
            vv = tv * (v_lun_max * 0.992)
            u_outer_abs = math.sqrt(max(u_lun_in * u_lun_in + 0.2, r_inner_col * r_inner_col - vv * vv))
            z_in_l = _rail_z_top(vv) - 0.55
            z_out_l = 62.65
            row_v = []
            for iu in range(n_u_lun + 1):
                tu = iu / n_u_lun  # 0 at outer truss chord -> 1 at saucer collar
                u_abs = u_lun_in + (u_outer_abs - u_lun_in) * tu
                z_v = z_in_l * (1.0 - tu) + z_out_l * tu + 1.35 * math.sin(tu * math.pi)
                row_v.append(bm.verts.new(to_world(side * u_abs, vv, z_v)))
            lun_rows.append(row_v)
        for iv in range(n_v_lun):
            for iu in range(n_u_lun):
                try:
                    q = (
                        (lun_rows[iv][iu], lun_rows[iv][iu + 1], lun_rows[iv + 1][iu + 1], lun_rows[iv + 1][iu])
                        if side > 0 else
                        (lun_rows[iv][iu + 1], lun_rows[iv][iu], lun_rows[iv + 1][iu], lun_rows[iv + 1][iu + 1])
                    )
                    f = bm.faces.new(q)
                    f.material_index = M_LUNETTE
                    f.smooth = True
                except ValueError:
                    pass
        # Crisp curved radial & longitudinal structural mullions framing the ice-blue lunettes
        for iv in range(0, n_v_lun + 1, 2):
            tv = -1.0 + 2.0 * (iv / n_v_lun)
            vv = tv * (v_lun_max * 0.992)
            u_outer_abs = math.sqrt(max(u_lun_in * u_lun_in + 0.2, r_inner_col * r_inner_col - vv * vv))
            z_in_l = _rail_z_top(vv) - 0.45
            z_out_l = 62.76
            for iu in range(n_u_lun):
                tu0 = iu / n_u_lun
                tu1 = (iu + 1) / n_u_lun
                u0 = u_lun_in + (u_outer_abs - u_lun_in) * tu0
                u1 = u_lun_in + (u_outer_abs - u_lun_in) * tu1
                z0 = z_in_l * (1.0 - tu0) + z_out_l * tu0 + 1.35 * math.sin(tu0 * math.pi)
                z1 = z_in_l * (1.0 - tu1) + z_out_l * tu1 + 1.35 * math.sin(tu1 * math.pi)
                _add_strut(bm, to_world(side * u0, vv, z0), to_world(side * u1, vv, z1),
                           radius=0.14, segments=4, mat_index=M_TRUSS)
        for iu in (2, 4, 6):
            tu = iu / n_u_lun
            for iv in range(n_v_lun):
                tv0 = -1.0 + 2.0 * (iv / n_v_lun)
                tv1 = -1.0 + 2.0 * ((iv + 1) / n_v_lun)
                vv0 = tv0 * (v_lun_max * 0.992)
                vv1 = tv1 * (v_lun_max * 0.992)
                uo0 = math.sqrt(max(u_lun_in * u_lun_in + 0.2, r_inner_col * r_inner_col - vv0 * vv0))
                uo1 = math.sqrt(max(u_lun_in * u_lun_in + 0.2, r_inner_col * r_inner_col - vv1 * vv1))
                u0 = u_lun_in + (uo0 - u_lun_in) * tu
                u1 = u_lun_in + (uo1 - u_lun_in) * tu
                z0 = (_rail_z_top(vv0) - 0.45) * (1.0 - tu) + 62.76 * tu + 1.35 * math.sin(tu * math.pi)
                z1 = (_rail_z_top(vv1) - 0.45) * (1.0 - tu) + 62.76 * tu + 1.35 * math.sin(tu * math.pi)
                _add_strut(bm, to_world(side * u0, vv0, z0), to_world(side * u1, vv1, z1),
                           radius=0.12, segments=4, mat_index=M_TRUSS)
    # ==========================================================================
    # 3. 8 SYMMETRICAL INWARD-LEANING WHITE CONICAL NEEDLE MASTS (4 EAST + 4 WEST)
    #    Roof collar rings, 66% cable collar, bare top 34% needle spire + red ICAO tip,
    #    2 stout roof-only white backstays (anchor R=134m INSIDE 143m lip!) + 3 forestays
    # ==========================================================================
    mast_angles_deg = (-57.0, -22.0, 22.0, 57.0, 123.0, 158.0, -158.0, -123.0)
    r_mast_base = 112.0
    z_mast_deck = 61.55
    r_mast_tip = 80.0
    z_mast_tip = 113.8
    t_collar = 0.66  # Top 34% is clean bare tapered white needle spire (ref_02b, ref_05)!

    for deg in mast_angles_deg:
        ang = math.radians(deg)
        p_sub = p_world(r_mast_base + 5.2, ang, 52.2)   # buried cleanly into roof structure
        p_deck = p_world(r_mast_base, ang, z_mast_deck)
        p_tip = p_world(r_mast_tip, ang, z_mast_tip)

        v_sub = Vector(p_sub)
        v_deck = Vector(p_deck)
        v_tip = Vector(p_tip)

        # Single smooth 20-segment tapered conical white steel needle (5 smooth axial sections)
        n_mseg = 5
        for si in range(n_mseg):
            t0 = si / n_mseg
            t1 = (si + 1) / n_mseg
            pa = v_deck.lerp(v_tip, t0)
            pb = v_deck.lerp(v_tip, t1)
            ra = 1.38 * (1.0 - t0) + 0.20 * t0
            rb = 1.38 * (1.0 - t1) + 0.20 * t1
            _add_strut(bm, pa, pb, radius=ra, r_top=rb, segments=20, mat_index=M_MAST, smooth=True)
        # Sub-roof shaft continuation down into deck collar
        _add_strut(bm, v_sub, v_deck, radius=1.52, r_top=1.38, segments=16, mat_index=M_MAST, smooth=True)

        # Tiny clean red ICAO aviation beacon sphere directly on mast tip (ZERO black box head!)
        v_beacon = v_tip + (v_tip - v_deck).normalized() * 0.45
        _add_strut(bm, v_tip, v_beacon, radius=0.22, r_top=0.38, segments=10, mat_index=M_RED, smooth=True)
        _add_strut(bm, v_beacon, v_beacon + (v_tip - v_deck).normalized() * 0.45,
                   radius=0.38, r_top=0.08, segments=10, mat_index=M_RED, smooth=True)

        # Sculpted conical structural collar boot + circular roof aperture ring around mast penetration (ref_05)
        v_axis_u = (v_tip - v_deck).normalized()
        _add_strut(
            bm, v_deck - v_axis_u * 0.8, v_deck + v_axis_u * 2.8,
            radius=2.55, r_top=1.52, segments=18, mat_index=M_SAUCER, smooth=True,
        )
        col_c = Vector(p_deck)
        for ci in range(18):
            a0 = 2.0 * math.pi * ci / 18.0
            a1 = 2.0 * math.pi * ((ci + 1) % 18) / 18.0
            c0 = col_c + Vector((4.1 * math.cos(a0), 4.1 * math.sin(a0), 0.55))
            c1 = col_c + Vector((4.1 * math.cos(a1), 4.1 * math.sin(a1), 0.55))
            _add_strut(bm, c0, c1, radius=0.45, segments=6, mat_index=M_STONE)
            if ci % 2 == 0:
                ld = col_c + Vector((3.3 * math.cos(a0), 3.3 * math.sin(a0), 0.72))
                _add_box_prim(bm, ld, (0.42, 0.42, 0.26), yaw=a0, mat_index=M_CYAN)

        # Heavy machined stay-cable anchor collar sleeve + pinned fork-clevis lug rings at 66% height (ref_05)
        v_col = v_deck.lerp(v_tip, t_collar)
        v_col_lo = v_deck.lerp(v_tip, t_collar - 0.036)
        v_col_hi = v_deck.lerp(v_tip, t_collar + 0.032)
        _add_strut(bm, v_col_lo, v_col_hi, radius=0.96, r_top=0.90, segments=16, mat_index=M_MAST, smooth=True)
        _add_strut(bm, v_col_lo - v_axis_u * 0.22, v_col_lo + v_axis_u * 0.22,
                   radius=1.18, r_top=1.18, segments=16, mat_index=M_MULLION, smooth=True)
        _add_strut(bm, v_col_hi - v_axis_u * 0.22, v_col_hi + v_axis_u * 0.22,
                   radius=1.12, r_top=1.12, segments=16, mat_index=M_MULLION, smooth=True)

        # Twin parallel double-rod backstay tension assemblies fanning +-10.5 deg to saucer roof anchors
        # at R = 134.0m (9m strictly INSIDE the 143m saucer lip — ref_05, ZERO ground cables!)
        for da_deg in (-10.5, 10.5):
            ang_anc = ang + math.radians(da_deg)
            p_anc = Vector(p_world(134.0, ang_anc, 58.05))
            d_bs = (p_anc - v_col).normalized()
            side_bs = d_bs.cross(Vector((0.0, 0.0, 1.0))).normalized()
            # Pinned fork-clevis socket at mast collar & at roof saddle
            _add_strut(bm, v_col + d_bs * 0.75, v_col + d_bs * 2.35,
                       radius=0.38, r_top=0.30, segments=8, mat_index=M_MULLION, smooth=True)
            _add_strut(bm, p_anc - d_bs * 1.9, p_anc - d_bs * 0.2,
                       radius=0.32, r_top=0.40, segments=8, mat_index=M_MULLION, smooth=True)
            # Twin parallel white tension rods per backstay leg
            for off_pair in (-0.22, 0.22):
                _add_strut(
                    bm, v_col + side_bs * off_pair + d_bs * 1.2,
                    p_anc + side_bs * off_pair,
                    radius=0.17, r_top=0.16, segments=8, mat_index=M_CABLE, smooth=True,
                )
            # Robust sloped steel anchor saddle pedestal on saucer deck
            _add_box_prim(bm, p_world(134.2, ang_anc, 58.15), (2.6, 1.7, 1.45),
                          yaw=yaw_e + ang_anc, mat_index=M_STONE)

        # 3 slender white forestays from the 66% collar inward to the nearest arched rail truss
        truss_side = 1.0 if math.cos(ang) >= 0.0 else -1.0
        u_tr_anc = truss_side * (u_rail + truss_hw)
        v_mast_proj = r_mast_base * math.sin(ang)
        if abs(abs(deg) - 90.0) > 45.0:
            # Inner masts (+-22, +-158 deg)
            v_targets = (v_mast_proj - 20.0, v_mast_proj + 4.0, v_mast_proj + 26.0)
        else:
            # Outer masts (+-57, +-123 deg)
            sgn_v = 1.0 if v_mast_proj >= 0.0 else -1.0
            v_targets = (sgn_v * 52.0, sgn_v * 76.0, sgn_v * 98.0)
        for vt in v_targets:
            vt_c = max(-102.0, min(102.0, vt))
            p_tr = to_world(u_tr_anc, vt_c, _rail_z_top(vt_c) - 0.45)
            _add_strut(bm, v_col, p_tr, radius=0.14, segments=6, mat_index=M_CABLE, smooth=True)

    # ==========================================================================
    # 4. SPACESHIP HULL FACADE: RECESSED DARK GLAZED GALLERY RIBBON, INWARD-TAPERING
    #    TITANIUM-SILVER HULL BELLY WITH 2 HORIZONTAL ROWS OF 56 PORTHOLES,
    #    48 BOLD CYLINDRICAL COLUMNS, 8 BLUE-GLASS CORE TOWERS & 8 ESCALATOR TUBES
    # ==========================================================================
    n_hull = 96

    # 4a) Continuous recessed dark blue-grey glazed gallery ribbon (Z=45.0..52.55m, R=131.2m)
    # Sprint 31 surgical cutout across ang in [59.5..125.5 deg] sealed flush by 7F Panoramic Concourse clear glazing!
    gal_rings = [
        _make_circ_ring(131.2, 52.55, n_hull),
        _make_circ_ring(131.2, 45.00, n_hull),
    ]
    for si_g in range(n_hull):
        deg_mid = ((si_g + 0.5) / n_hull) * 360.0
        if 59.5 <= deg_mid <= 125.5:
            continue
        sn_g = (si_g + 1) % n_hull
        try:
            fg_r = bm.faces.new((gal_rings[0][si_g], gal_rings[0][sn_g], gal_rings[1][sn_g], gal_rings[1][si_g]))
            fg_r.material_index = M_GLASS
            fg_r.smooth = True
        except ValueError:
            pass
    # 96 crisp vertical mullions + 3 horizontal transoms across gallery ribbon (skipped in 7F panoramic cutout)
    for i in range(n_hull):
        deg_i = (i / n_hull) * 360.0
        if 59.8 <= deg_i <= 125.2:
            continue
        ang = 2.0 * math.pi * i / n_hull
        _add_strut(bm, p_world(131.45, ang, 45.00), p_world(131.45, ang, 52.55),
                   radius=0.14, segments=4, mat_index=M_MULLION)
    for z_tr in (47.55, 50.05, 52.45):
        tr_r = [
            _make_circ_ring(131.55, z_tr - 0.14, n_hull),
            _make_circ_ring(131.55, z_tr + 0.14, n_hull),
        ]
        for si_t in range(n_hull):
            deg_mid = ((si_t + 0.5) / n_hull) * 360.0
            if 59.5 <= deg_mid <= 125.5:
                continue
            sn_t = (si_t + 1) % n_hull
            try:
                ft_r = bm.faces.new((tr_r[0][si_t], tr_r[0][sn_t], tr_r[1][sn_t], tr_r[1][si_t]))
                ft_r.material_index = M_MULLION
            except ValueError:
                pass

    # 4b) Massive inward-tapering opaque brushed titanium-silver spaceship hull belly (Z=22.4..45.0m)
    hull_profile = [
        (131.2, 45.00),
        (133.4, 44.65),
        (133.6, 43.30),
        (131.6, 40.40),
        (128.4, 36.80),
        (124.6, 32.80),
        (120.4, 28.80),
        (116.2, 25.20),
        (112.8, 22.80),
        (105.0, 22.10),
    ]
    hull_rings = [_make_circ_ring(rv, zv, n_hull) for rv, zv in hull_profile]
    _loft_rings(hull_rings, M_HULL, smooth=True)

    # Subtle crisp aerospace horizontal panel-seam trim lines on hull belly
    for r_seam, z_seam in ((133.58, 44.10), (130.65, 39.25), (125.15, 33.30), (118.65, 27.15)):
        sr = [
            _make_circ_ring(r_seam + 0.10, z_seam - 0.12, n_hull),
            _make_circ_ring(r_seam + 0.10, z_seam + 0.12, n_hull),
        ]
        _loft_rings(sr, M_MULLION, smooth=False)

    # 2 neat horizontal rows of 56 flush-sloped dark spaceship porthole windows (ref_02b, ref_06)
    # Tilted strictly along hull taper (dr/dz = +0.94) so zero horizontal top ledge catches sky glare!
    # Upper smooth silver band Z=39.5..44.4m stays clean for pure-white belly signage!
    n_ports = 56
    for r_p, z_p, w_p, h_p in (
        (127.65, 36.05, 5.1, 2.15),   # Upper porthole row
        (121.45, 29.85, 4.7, 1.95),   # Lower porthole row
    ):
        hh = h_p * 0.5
        hw = w_p * 0.5
        d_ang_f = (hw + 0.24) / r_p
        d_ang_g = hw / r_p
        dr_top = hh * 0.94
        dr_bot = -hh * 0.94
        for pi in range(n_ports):
            ang = 2.0 * math.pi * pi / n_ports
            # Dark charcoal frame surround flush +0.12m proud of hull slope
            v_f0 = bm.verts.new(p_world(r_p + dr_bot + 0.12, ang - d_ang_f, z_p - hh - 0.18))
            v_f1 = bm.verts.new(p_world(r_p + dr_bot + 0.12, ang + d_ang_f, z_p - hh - 0.18))
            v_f2 = bm.verts.new(p_world(r_p + dr_top + 0.12, ang + d_ang_f, z_p + hh + 0.18))
            v_f3 = bm.verts.new(p_world(r_p + dr_top + 0.12, ang - d_ang_f, z_p + hh + 0.18))
            try:
                ff = bm.faces.new((v_f0, v_f1, v_f2, v_f3))
                ff.material_index = M_MULLION
            except ValueError:
                pass
            # Sleek dark glazed porthole pane +0.18m proud of hull slope (zero z-fighting!)
            v_g0 = bm.verts.new(p_world(r_p + dr_bot + 0.18, ang - d_ang_g, z_p - hh))
            v_g1 = bm.verts.new(p_world(r_p + dr_bot + 0.18, ang + d_ang_g, z_p - hh))
            v_g2 = bm.verts.new(p_world(r_p + dr_top + 0.18, ang + d_ang_g, z_p + hh))
            v_g3 = bm.verts.new(p_world(r_p + dr_top + 0.18, ang - d_ang_g, z_p + hh))
            try:
                fg = bm.faces.new((v_g0, v_g1, v_g2, v_g3))
                fg.material_index = M_GLASS
            except ValueError:
                pass

    # 4c) Inner concourse concrete drum core (R=105.5m, Z=14.0..22.4m) with entry glazing bays
    drum_rings = [
        _make_circ_ring(105.5, 22.30, 64),
        _make_circ_ring(105.5, 13.80, 64),
    ]
    _loft_rings(drum_rings, M_STONE, smooth=True)
    for gi in range(32):
        ang = 2.0 * math.pi * gi / 32.0
        _add_box_prim(bm, p_world(106.0, ang, 17.6), (0.6, 7.2, 5.6), yaw=yaw_e + ang, mat_index=M_GLASS)
        _add_box_prim(bm, p_world(106.3, ang, 17.6), (0.25, 0.28, 5.6), yaw=yaw_e + ang, mat_index=M_MULLION)

    # 4d) Perimeter Raised Dark-Charcoal Asphalt Concourse Deck (R=103..148.2m, Z=14.0m, ref_02/03b)
    conc_top = [
        _make_circ_ring(103.0, 14.00, 96),
        _make_circ_ring(148.2, 14.00, 96),
    ]
    _loft_rings(conc_top, M_CONC_ASPH, smooth=False)
    conc_fascia = [
        _make_circ_ring(148.2, 14.00, 96),
        _make_circ_ring(148.2, 15.05, 96),
        _make_circ_ring(149.2, 15.05, 96),
        _make_circ_ring(149.2, 12.60, 96),
    ]
    _loft_rings(conc_fascia, M_STONE, smooth=False)
    # Continuous dark-steel tubular perimeter safety railing crowning concourse parapet
    for ri_p in range(96):
        a0 = 2.0 * math.pi * ri_p / 96.0
        a1 = 2.0 * math.pi * ((ri_p + 1) % 96) / 96.0
        _add_strut(bm, p_world(148.65, a0, 15.98), p_world(148.65, a1, 15.98), radius=0.055, segments=4, mat_index=M_MULLION)
        _add_strut(bm, p_world(148.65, a0, 15.52), p_world(148.65, a1, 15.52), radius=0.038, segments=4, mat_index=M_MULLION)
        _add_strut(bm, p_world(148.65, a0, 15.02), p_world(148.65, a0, 15.98), radius=0.045, segments=4, mat_index=M_MULLION)
    # 48 warm pedestrian concourse lamp standards around R=145.8m
    for li in range(48):
        ang = 2.0 * math.pi * li / 48.0
        _add_strut(bm, p_world(145.8, ang, 14.0), p_world(145.8, ang, 18.8),
                   radius=0.11, segments=6, mat_index=M_MULLION)
        _add_box_prim(bm, p_world(145.8, ang, 19.0), (0.48, 0.48, 0.42), yaw=yaw_e + ang, mat_index=M_WARM)

    # 4e) 48 Bold Cylindrical Support Columns rising from concourse into sloping hull belly (ref_02b, ref_06)
    for ci in range(48):
        ang = 2.0 * math.pi * ci / 48.0
        _add_strut(
            bm, p_world(122.2, ang, 13.8), p_world(122.2, ang, 31.6),
            radius=0.92, r_top=0.88, segments=12, mat_index=M_STONE, smooth=True,
        )
        # Molded concrete column capital collar where shaft enters hull
        _add_strut(
            bm, p_world(122.2, ang, 30.8), p_world(122.2, ang, 32.0),
            radius=1.18, r_top=1.18, segments=12, mat_index=M_STONE, smooth=True,
        )
    # Inner ring of 24 heavy piers beneath lower hull soffit (R=112.5m)
    for ci in range(24):
        ang = 2.0 * math.pi * ci / 24.0
        _add_strut(
            bm, p_world(112.5, ang, 13.8), p_world(112.5, ang, 23.4),
            radius=1.05, r_top=1.05, segments=10, mat_index=M_STONE, smooth=True,
        )

    # 4f) 8 Tall Rectangular Blue-Glass Elevator/Stair Core Towers + 8 Sloping Arched Escalator Tubes
    core_angles_deg = (22.5, 67.5, 112.5, 157.5, -157.5, -112.5, -67.5, -22.5)
    for idx_c, deg in enumerate(core_angles_deg):
        ang = math.radians(deg)
        # Tall glazed elevator/stair core tower (11.5m tang x 7.5m radial, Z=14..38.5m)
        _add_box_prim(bm, p_world(129.8, ang, 26.2), (7.6, 11.4, 24.6), yaw=yaw_e + ang, mat_index=M_GLASS)
        # Concrete structural side cheeks & top cornice cap
        for side_t in (-5.7, 5.7):
            u_c = 129.8 * math.cos(ang) - side_t * math.sin(ang)
            v_c = 129.8 * math.sin(ang) + side_t * math.cos(ang)
            _add_box_prim(bm, to_world(u_c, v_c, 26.2), (7.9, 0.95, 24.8), yaw=yaw_e + ang, mat_index=M_STONE)
        _add_box_prim(bm, p_world(129.8, ang, 38.6), (8.2, 12.2, 0.9), yaw=yaw_e + ang, mat_index=M_STONE)
        # Horizontal floor spandrel bands & vertical mullions on outer glazed face
        for z_sp in (18.2, 22.4, 26.6, 30.8, 35.0):
            _add_box_prim(bm, p_world(133.65, ang, z_sp), (0.35, 11.6, 0.42), yaw=yaw_e + ang, mat_index=M_MULLION)
        for mt in (-3.6, -1.2, 1.2, 3.6):
            u_m = 133.65 * math.cos(ang) - mt * math.sin(ang)
            v_m = 133.65 * math.sin(ang) + mt * math.cos(ang)
            _add_box_prim(bm, to_world(u_m, v_m, 26.2), (0.28, 0.24, 24.4), yaw=yaw_e + ang, mat_index=M_MULLION)

        # Paired sloping arched blue-glass canopy escalator tube adjacent to each core tower
        esc_ang = ang + math.radians(8.5 if (idx_c % 2 == 0) else -8.5)
        _add_escalator_glass_tube(
            bm, gx, gy, yaw_e, esc_ang,
            r_in=117.5, z_in=25.4, r_out=137.8, z_out=14.0,
            width=4.8, arch_h=3.6,
            mat_glass=M_GLASS, mat_stone=M_STONE, mat_mullion=M_MULLION,
        )

    # ==========================================================================
    # 5. CORPORATE [G-flame] ГАЗПРОМ АРЕНА SIGNAGE (ref_04b, ref_06)
    #    (1) Giant corporate blue proud ABOVE West saucer rim (ang=180 deg, Z=60.35m)
    #        centered cleanly in the wide 23 deg unobstructed bay between +158/-158 masts!
    #    (2) Pure-white glowing lettering on upper smooth silver hull belly (East 0 deg
    #        & Lakhta-facing NW +102 deg — zero cable overlap, zero vertical doubling!)
    # ==========================================================================
    # 5a) Large corporate blue roof-rim sign proud ABOVE West saucer lip (ref_02b, ref_06)
    _add_curved_vector_sign_gazprom(
        bm, "ГАЗПРОМ АРЕНА", gx, gy, yaw_e,
        r_mount=142.3, ang_center=math.radians(180.0), z_center=60.35,
        font_size=5.6, extrude_d=0.42, mat_face=M_SIGN_BLUE, mat_strut=M_MULLION,
        include_logo=True, roof_strut_z=56.25, hull_tilt_dr_dz=0.0,
    )
    # 5b) Pure-white glowing belly signage on upper smooth silver hull (East 0 deg & NW +102 deg)
    for ang_deg_b in (0.0, 102.0):
        _add_curved_vector_sign_gazprom(
            bm, "ГАЗПРОМ АРЕНА", gx, gy, yaw_e,
            r_mount=132.75, ang_center=math.radians(ang_deg_b), z_center=41.65,
            font_size=5.0, extrude_d=0.34, mat_face=M_SIGN_WHITE, mat_strut=M_MULLION,
            include_logo=True, roof_strut_z=None, hull_tilt_dr_dz=0.68,
        )

    # ==========================================================================
    # 6. KIROV HILL GREEN GRASS MOUND, 45m EAST GRAND STAIRCASE, 11 RADIAL WHITE
    #    CONCRETE STAIRCASES + STAIR-HEAD UTILITY KIOSKS (ref_01, ref_02, ref_05)
    # ==========================================================================
    # Smooth conical green grass mound (R=148.8..188.0m, Z=13.9..z_base+0.15m)
    # Cleanly open across the South Roll-Out Pitch Bay slot ang_loc in [-112 deg, -68 deg]
    n_hill_ang = 128
    hill_r_steps = [
        (148.8, 13.85),
        (154.5, 11.75),
        (161.5, 9.25),
        (169.0, 6.55),
        (176.5, 3.85),
        (183.0, 1.70),
        (188.5, z_base + 0.20),
    ]
    hill_rings = [[bm.verts.new(p_world(rv, 2.0 * math.pi * i / n_hill_ang, zv))
                   for i in range(n_hill_ang)] for rv, zv in hill_r_steps]
    for ri in range(len(hill_rings) - 1):
        for si in range(n_hill_ang):
            ang_mid_deg = ((si + 0.5) / n_hill_ang) * 360.0
            if ang_mid_deg > 180.0:
                ang_mid_deg -= 360.0
            if -111.0 <= ang_mid_deg <= -69.0:
                continue  # Leave clean South Roll-Out Pitch Bay slot open!
            sn = (si + 1) % n_hill_ang
            try:
                f = bm.faces.new((hill_rings[ri][si], hill_rings[ri][sn],
                                  hill_rings[ri + 1][sn], hill_rings[ri + 1][si]))
                f.material_index = M_GRASS
                f.smooth = True
            except ValueError:
                pass
    # 2 crisp light-grey concrete terraced horizontal retaining curbs on Kirov Hill slope (ref_03b)
    for r_ter, z_ter in ((161.5, 9.40), (176.5, 4.05)):
        for si in range(n_hill_ang):
            ang_mid_deg = ((si + 0.5) / n_hill_ang) * 360.0
            if ang_mid_deg > 180.0:
                ang_mid_deg -= 360.0
            if (-112.0 <= ang_mid_deg <= -68.0) or (-14.5 <= ang_mid_deg <= 14.5):
                continue
            a0 = 2.0 * math.pi * si / n_hill_ang
            a1 = 2.0 * math.pi * ((si + 1) % n_hill_ang) / n_hill_ang
            _add_strut(bm, p_world(r_ter, a0, z_ter), p_world(r_ter, a1, z_ter),
                       radius=0.44, segments=4, mat_index=M_STONE)

    # Outer white-concrete ring curb around base of Kirov Hill
    for si in range(n_hill_ang):
        ang_mid_deg = ((si + 0.5) / n_hill_ang) * 360.0
        if ang_mid_deg > 180.0:
            ang_mid_deg -= 360.0
        if -111.0 <= ang_mid_deg <= -69.0:
            continue
        a0 = 2.0 * math.pi * si / n_hill_ang
        a1 = 2.0 * math.pi * ((si + 1) % n_hill_ang) / n_hill_ang
        _add_strut(bm, p_world(188.8, a0, z_base + 0.40), p_world(188.8, a1, z_base + 0.40),
                   radius=0.55, segments=4, mat_index=M_STONE)

    def _add_hill_staircase(ang_deg, width=11.5, n_flights=15, add_kiosk=True, is_grand=False):
        ang = math.radians(ang_deg)
        r0, r1 = 148.2, 190.2
        z0, z1 = 14.0, max(0.72, z_base + 0.34)
        dr = (r1 - r0) / n_flights
        dz = (z0 - z1) / n_flights
        # Proud concrete sub-slab (+0.75m above grass slope -> ZERO grass bleed!)
        for fi in range(n_flights):
            rf = r0 + (fi + 0.5) * dr
            zf_top = z0 - fi * dz
            step_h = dz + 1.15
            _add_box_prim(
                bm, p_world(rf, ang, zf_top - step_h * 0.5 + 0.35),
                (dr + 0.55, width, step_h), yaw=yaw_e + ang, mat_index=M_STONE,
            )
        # Flanking sculptural stepped white-concrete cheek balustrades
        hw_s = width * 0.5 + (1.25 if is_grand else 0.55)
        w_cheek = 2.4 if is_grand else 1.05
        for side_s in (-1.0, 1.0):
            for fi in range(0, n_flights, 2):
                rf = r0 + (fi + 1.0) * dr
                zf = z0 - fi * dz + 0.65
                u_s = rf * math.cos(ang) - (side_s * hw_s) * math.sin(ang)
                v_s = rf * math.sin(ang) + (side_s * hw_s) * math.cos(ang)
                _add_box_prim(bm, to_world(u_s, v_s, zf), (dr * 2.15, w_cheek, 1.65),
                              yaw=yaw_e + ang, mat_index=M_STONE)
        # Handrail dividers along staircase
        rail_offsets = (-11.0, 0.0, 11.0) if is_grand else (0.0,)
        for ro in rail_offsets:
            u0 = r0 * math.cos(ang) - ro * math.sin(ang)
            v0 = r0 * math.sin(ang) + ro * math.cos(ang)
            u1 = r1 * math.cos(ang) - ro * math.sin(ang)
            v1 = r1 * math.sin(ang) + ro * math.cos(ang)
            _add_strut(bm, to_world(u0, v0, z0 + 1.15), to_world(u1, v1, z1 + 1.15),
                       radius=0.11, segments=5, mat_index=M_MULLION)
        # Compact rectangular concrete ventilation/stair kiosk embedded cleanly into Kirov Hill slope (ref_02, ref_05)
        if add_kiosk:
            rk = r1 - 5.8
            zk = z_base + 2.45
            u_k = rk * math.cos(ang) - (width * 0.5 + 5.6) * math.sin(ang)
            v_k = rk * math.sin(ang) + (width * 0.5 + 5.6) * math.cos(ang)
            _add_box_prim(bm, to_world(u_k, v_k, zk), (7.6, 9.4, 4.4), yaw=yaw_e + ang, mat_index=M_STONE)
            _add_box_prim(bm, to_world(u_k, v_k, zk + 2.28), (7.9, 9.7, 0.24), yaw=yaw_e + ang, mat_index=M_ROOF_DARK)
            # Crisp dark horizontal louvered ventilation grille on outer face
            u_kg = (rk + 3.82) * math.cos(ang) - (width * 0.5 + 5.6) * math.sin(ang)
            v_kg = (rk + 3.82) * math.sin(ang) + (width * 0.5 + 5.6) * math.cos(ang)
            _add_box_prim(bm, to_world(u_kg, v_kg, zk + 0.25), (0.28, 7.2, 2.3), yaw=yaw_e + ang, mat_index=M_MULLION)
            for lv_z in (-0.55, 0.0, 0.55, 1.10):
                _add_box_prim(bm, to_world(u_kg + 0.14 * math.cos(ang), v_kg + 0.14 * math.sin(ang), zk + lv_z),
                              (0.14, 7.0, 0.12), yaw=yaw_e + ang, mat_index=M_STONE)

    # Monumental 45m East Grand Staircase (ang_loc = 0 deg facing Victory Park)
    # Note: Kirov Square banded granite plaza apron at foot of stairs is owned by SPB_Krestovsky_Ground_Surfacing!
    _add_hill_staircase(0.0, width=45.0, n_flights=20, add_kiosk=False, is_grand=True)

    # 11 radial white-concrete staircases evenly segmenting Kirov Hill (cleanly clear of Nikolsky Pavilions & Pitch Bay!)
    radial_stair_angles = (
        42.0, 68.0, 94.0, 120.0, 146.0, 172.0,
        -164.0, -138.0, -118.0, -60.0, -40.0,
    )
    for idx_s, s_deg in enumerate(radial_stair_angles):
        _add_hill_staircase(s_deg, width=11.4, n_flights=15, add_kiosk=(idx_s % 2 == 0), is_grand=False)

    # ==========================================================================
    # 7. TWO TRUE HISTORIC NIKOLSKY NEOCLASSICAL PAVILIONS (ref_01, ref_03, ref_03b)
    #    Flanking East Grand Staircase cleanly outside Kirov Hill (STRICTLY FLAT ROOF, ZERO DOMES!)
    # ==========================================================================
    for u_p, v_p in ((208.0, 74.0), (208.0, -74.0)):
        pw = to_world(u_p, v_p, z_base)
        zb_n = max(0.68, _ground_z_at(pw[0], pw[1], z_sampler))
        _add_nikolsky_neoclassical_pavilion(
            bm, pw[0], pw[1], zb_n, yaw=yaw_e,
            len_x=56.0, wid_y=36.0, height=10.5,
            mat_stucco=M_NIKOLSKY, mat_stone=M_STONE, mat_glass=M_NIK_GLASS,
            mat_frame_w=M_LINE, mat_roof=M_ROOF_DARK, mat_mullion=M_MULLION,
        )

    # ==========================================================================
    # 8. SOUTH ROLL-OUT PITCH BAY (OSM 2345.7, -1787.9 | 83.5x136.8m straight SSW -95.5 deg)
    #    Deep concrete retaining walls, portal abutments, dual-tone turf tray & 6 steel rail tracks
    # ==========================================================================
    bay_w = 83.5
    bay_hw = bay_w * 0.5
    v_bay_in = -148.0
    v_bay_out = -288.0
    v_bay_mid = 0.5 * (v_bay_in + v_bay_out)
    bay_len = abs(v_bay_out - v_bay_in)

    # Concrete roll-out basin slab + exterior service apron
    _add_box_prim(bm, to_world(0.0, v_bay_mid, z_base + 0.18), (bay_w + 18.0, bay_len + 12.0, 0.45),
                  yaw=yaw_e, mat_index=M_STONE)
    _add_box_prim(bm, to_world(0.0, v_bay_out - 14.0, z_base + 0.12), (bay_w + 32.0, 22.0, 0.30),
                  yaw=yaw_e, mat_index=M_CONC_ASPH)

    # Exterior roll-out pitch tray: deeper emerald apron border + mowed FIFA turf + crisp FIFA lines
    _add_box_prim(bm, to_world(0.0, v_bay_mid - 4.0, z_base + 0.44), (77.0, 118.0, 0.20),
                  yaw=yaw_e, mat_index=M_APRON)
    _add_box_prim(bm, to_world(0.0, v_bay_mid - 4.0, z_base + 0.52), (69.6, 106.6, 0.16),
                  yaw=yaw_e, mat_index=M_PITCH)
    for sx in (-34.0, 34.0):
        _add_box_prim(bm, to_world(sx, v_bay_mid - 4.0, z_base + 0.63), (0.30, 105.0, 0.04),
                      yaw=yaw_e, mat_index=M_LINE)
    for vy_l in (v_bay_mid - 56.5, v_bay_mid - 4.0, v_bay_mid + 48.5):
        _add_box_prim(bm, to_world(0.0, vy_l, z_base + 0.63), (68.0, 0.30, 0.04),
                      yaw=yaw_e, mat_index=M_LINE)
    for ci_r in range(28):
        a0 = 2.0 * math.pi * ci_r / 28.0
        a1 = 2.0 * math.pi * ((ci_r + 1) % 28) / 28.0
        _add_strut(bm, to_world(9.15 * math.cos(a0), v_bay_mid - 4.0 + 9.15 * math.sin(a0), z_base + 0.63),
                   to_world(9.15 * math.cos(a1), v_bay_mid - 4.0 + 9.15 * math.sin(a1), z_base + 0.63),
                   radius=0.14, segments=4, mat_index=M_LINE)

    # 6 continuous heavy steel roll-out rail tracks running into South stadium portal
    for u_tr in (-35.0, -21.0, -7.0, 7.0, 21.0, 35.0):
        _add_strut(bm, to_world(u_tr, -110.0, z_base + 0.56), to_world(u_tr, v_bay_out + 2.0, z_base + 0.56),
                   radius=0.22, segments=4, mat_index=M_MULLION)

    # Deep stepped concrete retaining side walls & monumental portal abutments framing Kirov Hill cut
    for side in (-1.0, 1.0):
        _add_box_prim(bm, to_world(side * (bay_hw + 2.2), v_bay_mid - 16.0, z_base + 2.1),
                      (4.4, bay_len - 28.0, 4.2), yaw=yaw_e, mat_index=M_STONE)
        _add_box_prim(bm, to_world(side * (bay_hw + 3.2), -174.0, 7.2),
                      (6.4, 54.0, 14.2), yaw=yaw_e, mat_index=M_STONE)
        _add_box_prim(bm, to_world(side * (bay_hw + 4.8), -149.0, 8.8),
                      (9.6, 12.0, 17.2), yaw=yaw_e, mat_index=M_STONE)
        for vi in range(4):
            vy_m = -195.0 - vi * 30.0
            _add_strut(bm, to_world(side * (bay_hw + 6.5), vy_m, z_base + 0.3),
                       to_world(side * (bay_hw + 6.5), vy_m, z_base + 14.5),
                       radius=0.18, segments=6, mat_index=M_MULLION)
            _add_box_prim(bm, to_world(side * (bay_hw + 6.5), vy_m, z_base + 14.8),
                          (1.2, 1.2, 0.55), yaw=yaw_e, mat_index=M_WARM)
    _add_box_prim(bm, to_world(0.0, v_bay_out - 1.5, z_base + 1.8), (bay_w + 8.8, 3.2, 3.6),
                  yaw=yaw_e, mat_index=M_STONE)

    # ==========================================================================
    # 9. WEST MULTI-LEVEL OPEN-DECK ARCHITECTURAL CONCRETE PARKING CRESCENT
    #    (7 SLEEK OPEN-BAY DECKS + 2 HELICAL SPIRAL RAMPS — ref_03b, ref_06, X >= 2118!)
    # ==========================================================================
    parking_angles_deg = (114.0, 132.0, 154.0, 174.0, -168.0, -148.0, -128.0)
    r_park = 228.0
    h_park = 6.6
    for p_deg in parking_angles_deg:
        ang = math.radians(p_deg)
        ca_p, sa_p = math.cos(ang), math.sin(ang)
        p_ctr = p_world(r_park, ang, z_base)
        if p_ctr[0] < 2124.0:
            r_eff = r_park - (2124.0 - p_ctr[0])
        else:
            r_eff = r_park
        zb_p = max(0.74, _ground_z_at(p_ctr[0], p_ctr[1], z_sampler) + 0.12)

        def _pk(dr_l, dt_l, dz_l):
            u_l = (r_eff + dr_l) * ca_p - dt_l * sa_p
            v_l = (r_eff + dr_l) * sa_p + dt_l * ca_p
            return to_world(u_l, v_l, zb_p + dz_l)

        # Deeply recessed inner dark shadow core so outer 4.4m car-deck bays stay genuinely OPEN & hollow (ref_06)
        _add_box_prim(bm, _pk(0.0, 0.0, h_park * 0.5), (19.6, 25.4, h_park - 0.55),
                      yaw=yaw_e + ang, mat_index=M_MULLION)
        # 3 thin architectural grey concrete horizontal deck fascia bands (h=0.46m)
        for dz_sl in (0.24, 3.42, h_park):
            _add_box_prim(bm, _pk(0.0, 0.0, dz_sl), (28.6, 34.6, 0.46),
                          yaw=yaw_e + ang, mat_index=M_STONE)
        # Dark charcoal asphalt car-deck floors on mid-level & rooftop deck (gazprom_podium_asphalt)
        _add_box_prim(bm, _pk(0.0, 0.0, 3.68), (27.8, 33.8, 0.08), yaw=yaw_e + ang, mat_index=M_CONC_ASPH)
        _add_box_prim(bm, _pk(0.0, 0.0, h_park + 0.26), (27.8, 33.8, 0.08), yaw=yaw_e + ang, mat_index=M_CONC_ASPH)

        # Slender cylindrical perimeter support columns framing the open car-deck bays (ref_06)
        for sr_c in (-13.6, 13.6):
            for ci_p in range(-3, 4):
                ct = ci_p * 5.2
                _add_strut(bm, _pk(sr_c, ct, 0.25), _pk(sr_c, ct, h_park + 0.10),
                           radius=0.30, r_top=0.30, segments=8, mat_index=M_STONE, smooth=True)
        for st_c in (-16.6, 16.6):
            for ci_r in (-2, -1, 0, 1, 2):
                cr = ci_r * 5.6
                _add_strut(bm, _pk(cr, st_c, 0.25), _pk(cr, st_c, h_park + 0.10),
                           radius=0.30, r_top=0.30, segments=8, mat_index=M_STONE, smooth=True)

        # Visible cool-white linear interior ceiling LED strips inside open car-deck soffits (ref_06!)
        for dz_led in (3.14, h_park - 0.28):
            for sr_led in (-11.4, 11.4):
                _add_box_prim(bm, _pk(sr_led, 0.0, dz_led), (0.35, 29.0, 0.14),
                              yaw=yaw_e + ang, mat_index=M_FLOOD)

        # Continuous slim steel safety wire railing around rooftop deck perimeter (Z=h_park+0.3..1.3m)
        for dz_r in (h_park + 0.72, h_park + 1.24):
            for sr_r in (-14.05, 14.05):
                _add_strut(bm, _pk(sr_r, -17.05, dz_r), _pk(sr_r, 17.05, dz_r),
                           radius=0.045, segments=4, mat_index=M_MULLION)
            for st_r in (-17.05, 17.05):
                _add_strut(bm, _pk(-14.05, st_r, dz_r), _pk(14.05, st_r, dz_r),
                           radius=0.045, segments=4, mat_index=M_MULLION)
        for sr_r in (-14.05, 14.05):
            for pi_r in range(-5, 6):
                _add_strut(bm, _pk(sr_r, pi_r * 3.3, h_park + 0.24), _pk(sr_r, pi_r * 3.3, h_park + 1.28),
                           radius=0.04, segments=4, mat_index=M_MULLION)

        # Fine, accurately scaled 2.6m x 5.0m white rooftop parking stalls (aligned 1-to-1 w/ parked cars at row_r=+-7.2, st_t=k*2.6!)
        z_mk = h_park + 0.33
        for row_r, curb_r in ((-7.2, -9.7), (7.2, 9.7)):
            # Longitudinal wheel-stop line along outer edge of each stall row
            _add_box_prim(bm, _pk(curb_r, 0.0, z_mk), (0.14, 23.6, 0.03), yaw=yaw_e + ang, mat_index=M_LINE)
            # 10 fine stall dividers -> 9 stalls (2.6m x 5.0m) centered at -10.4, -7.8, -5.2, -2.6, 0, +2.6, +5.2, +7.8, +10.4
            for st_i in range(-5, 5):
                st_t = (st_i + 0.5) * 2.6
                _add_box_prim(bm, _pk(row_r, st_t, z_mk), (5.0, 0.12, 0.03), yaw=yaw_e + ang, mat_index=M_LINE)
        # Central driving-lane dashed divider + 2 slender rooftop lamp standards at outer ends (clear of all cars!)
        for dl_t in (-10.0, -5.0, 0.0, 5.0, 10.0):
            _add_box_prim(bm, _pk(0.0, dl_t, z_mk), (0.14, 2.4, 0.03), yaw=yaw_e + ang, mat_index=M_LINE)
        for lp_t in (-14.8, 14.8):
            _add_strut(bm, _pk(0.0, lp_t, h_park + 0.28), _pk(0.0, lp_t, h_park + 5.1),
                       radius=0.08, segments=5, mat_index=M_MULLION)
            _add_box_prim(bm, _pk(0.0, lp_t, h_park + 5.18), (0.85, 0.32, 0.18),
                          yaw=yaw_e + ang, mat_index=M_FLOOD)

    # 2 Iconic Circular Helical Spiral Vehicle Ramps cleanly tucked BETWEEN parking bays (+143/-158 deg, >=11m clear!)
    for ramp_deg in (143.0, -158.0):
        ang_r = math.radians(ramp_deg)
        rp = p_world(236.0, ang_r, z_base)
        r_r_eff = 236.0 - max(0.0, 2132.0 - rp[0])
        rp = p_world(r_r_eff, ang_r, z_base)
        zb_r = max(0.74, _ground_z_at(rp[0], rp[1], z_sampler) + 0.12)
        _add_spiral_parking_ramp(
            bm, rp[0], rp[1], zb_r,
            r_outer=12.0, r_inner=4.8, height=7.2, turns=1.65,
            mat_asphalt=M_ASPHALT, mat_stone=M_STONE, mat_mullion=M_MULLION,
        )

    # ==========================================================================
    # 10. TRUE PHOTO-CALIBRATED STADIUM INTERIOR (ref_07, ref_07b, ref_08, ref_10)
    #     Rounded-rectangle 3D stepped seating bowl, concrete aisles & vomitories,
    #     2-level VIP skybox ring + 360 deg glowing LED fascia & pitch LED boards,
    #     detailed 105x68m FIFA pitch w/ translucent goals, dugouts & corner flags,
    #     8 corner columns, 4 corner Jumbotron housings, 8 PA arrays & 28 floodlights
    # ==========================================================================
    z_pitch = 14.0

    # --- 10a) Detailed 105x68m FIFA Pitch + deeper emerald synthetic pitch apron (ref_07) ---
    _add_box_prim(bm, to_world(0.0, 0.0, z_pitch - 0.50), (96.0, 134.0, 0.70), yaw=yaw_e, mat_index=M_STONE)
    _add_box_prim(bm, to_world(0.0, 0.0, z_pitch - 0.06), (82.0, 120.0, 0.16), yaw=yaw_e, mat_index=M_APRON)
    _add_box_prim(bm, to_world(0.0, 0.0, z_pitch + 0.04), (69.6, 106.6, 0.16), yaw=yaw_e, mat_index=M_PITCH)

    zl = z_pitch + 0.145
    # Crisp white FIFA touchlines, goal lines & halfway line
    for ux in (-34.0, 34.0):
        _add_box_prim(bm, to_world(ux, 0.0, zl), (0.28, 105.0, 0.03), yaw=yaw_e, mat_index=M_LINE)
    for vy in (-52.5, 0.0, 52.5):
        _add_box_prim(bm, to_world(0.0, vy, zl), (68.0, 0.28, 0.03), yaw=yaw_e, mat_index=M_LINE)
    # Center circle (R=9.15m) + center spot
    _add_box_prim(bm, to_world(0.0, 0.0, zl), (0.65, 0.65, 0.03), yaw=yaw_e, mat_index=M_LINE)
    for ci in range(36):
        a0 = 2.0 * math.pi * ci / 36.0
        a1 = 2.0 * math.pi * ((ci + 1) % 36) / 36.0
        _add_strut(bm, to_world(9.15 * math.cos(a0), 9.15 * math.sin(a0), zl),
                   to_world(9.15 * math.cos(a1), 9.15 * math.sin(a1), zl),
                   radius=0.14, segments=4, mat_index=M_LINE)
    # Penalty boxes (40.32x16.5m), 6-yard boxes (18.32x5.5m), penalty spots, penalty arcs & FIFA goals w/ nets
    for sg in (-1.0, 1.0):
        y_gl = sg * 52.5
        y_pen = sg * (52.5 - 16.5)
        y_six = sg * (52.5 - 5.5)
        y_spot = sg * (52.5 - 11.0)
        _add_box_prim(bm, to_world(0.0, y_pen, zl), (40.32, 0.26, 0.03), yaw=yaw_e, mat_index=M_LINE)
        _add_box_prim(bm, to_world(0.0, y_six, zl), (18.32, 0.24, 0.03), yaw=yaw_e, mat_index=M_LINE)
        _add_box_prim(bm, to_world(0.0, y_spot, zl), (0.55, 0.55, 0.03), yaw=yaw_e, mat_index=M_LINE)
        for ux in (-20.16, 20.16):
            _add_box_prim(bm, to_world(ux, 0.5 * (y_gl + y_pen), zl), (0.26, 16.5, 0.03), yaw=yaw_e, mat_index=M_LINE)
        for ux in (-9.16, 9.16):
            _add_box_prim(bm, to_world(ux, 0.5 * (y_gl + y_six), zl), (0.24, 5.5, 0.03), yaw=yaw_e, mat_index=M_LINE)
        # Penalty arc (R=9.15m centered at penalty spot, outside 16.5m box)
        n_arc_p = 14
        arc_span = math.acos(5.5 / 9.15)
        for ai in range(n_arc_p):
            t0 = -arc_span + 2.0 * arc_span * (ai / n_arc_p)
            t1 = -arc_span + 2.0 * arc_span * ((ai + 1) / n_arc_p)
            p0 = to_world(9.15 * math.sin(t0), y_spot - sg * 9.15 * math.cos(t0), zl)
            p1 = to_world(9.15 * math.sin(t1), y_spot - sg * 9.15 * math.cos(t1), zl)
            _add_strut(bm, p0, p1, radius=0.13, segments=4, mat_index=M_LINE)

        # Detailed 3D tubular white FIFA goal (7.32m x 2.44m x 2.2m) + translucent white goal mesh net!
        g_hw = 3.66
        g_h = 2.44
        y_bk = y_gl + sg * 2.15
        y_bk_top = y_gl + sg * 1.35
        _add_strut(bm, to_world(-g_hw, y_gl, zl), to_world(-g_hw, y_gl, zl + g_h), radius=0.09, segments=6, mat_index=M_LINE)
        _add_strut(bm, to_world(g_hw, y_gl, zl), to_world(g_hw, y_gl, zl + g_h), radius=0.09, segments=6, mat_index=M_LINE)
        _add_strut(bm, to_world(-g_hw, y_gl, zl + g_h), to_world(g_hw, y_gl, zl + g_h), radius=0.09, segments=6, mat_index=M_LINE)
        _add_strut(bm, to_world(-g_hw, y_gl, zl), to_world(-g_hw, y_bk, zl), radius=0.06, segments=5, mat_index=M_LINE)
        _add_strut(bm, to_world(g_hw, y_gl, zl), to_world(g_hw, y_bk, zl), radius=0.06, segments=5, mat_index=M_LINE)
        _add_strut(bm, to_world(-g_hw, y_bk, zl), to_world(g_hw, y_bk, zl), radius=0.06, segments=5, mat_index=M_LINE)
        _add_strut(bm, to_world(-g_hw, y_gl, zl + g_h), to_world(-g_hw, y_bk_top, zl + g_h), radius=0.06, segments=5, mat_index=M_LINE)
        _add_strut(bm, to_world(g_hw, y_gl, zl + g_h), to_world(g_hw, y_bk_top, zl + g_h), radius=0.06, segments=5, mat_index=M_LINE)
        _add_strut(bm, to_world(-g_hw, y_bk_top, zl + g_h), to_world(g_hw, y_bk_top, zl + g_h), radius=0.06, segments=5, mat_index=M_LINE)
        _add_strut(bm, to_world(-g_hw, y_bk, zl), to_world(-g_hw, y_bk_top, zl + g_h), radius=0.06, segments=5, mat_index=M_LINE)
        _add_strut(bm, to_world(g_hw, y_bk, zl), to_world(g_hw, y_bk_top, zl + g_h), radius=0.06, segments=5, mat_index=M_LINE)
        vn_flb = bm.verts.new(to_world(-g_hw, y_gl, zl + 0.04))
        vn_frb = bm.verts.new(to_world(g_hw, y_gl, zl + 0.04))
        vn_flt = bm.verts.new(to_world(-g_hw, y_gl, zl + g_h))
        vn_frt = bm.verts.new(to_world(g_hw, y_gl, zl + g_h))
        vn_blb = bm.verts.new(to_world(-g_hw, y_bk, zl + 0.04))
        vn_brb = bm.verts.new(to_world(g_hw, y_bk, zl + 0.04))
        vn_blt = bm.verts.new(to_world(-g_hw, y_bk_top, zl + g_h))
        vn_brt = bm.verts.new(to_world(g_hw, y_bk_top, zl + g_h))
        for nq in (
            (vn_flt, vn_frt, vn_brt, vn_blt),
            (vn_blb, vn_brb, vn_brt, vn_blt),
            (vn_flb, vn_blb, vn_blt, vn_flt),
            (vn_frb, vn_frt, vn_brt, vn_brb),
        ):
            try:
                fn = bm.faces.new(nq)
                fn.material_index = M_NET
            except ValueError:
                pass

    # 4 Neon-yellow FIFA corner flags (ref_07b)
    for cx_f in (-34.0, 34.0):
        for cy_f in (-52.5, 52.5):
            _add_strut(bm, to_world(cx_f, cy_f, zl), to_world(cx_f, cy_f, zl + 1.55),
                       radius=0.035, segments=5, mat_index=M_FLAG)
            _add_box_prim(bm, to_world(cx_f + (0.22 if cx_f < 0 else -0.22), cy_f, zl + 1.38),
                          (0.45, 0.04, 0.34), yaw=yaw_e, mat_index=M_FLAG)

    # 2 Sleek Curved Transparent Polycarbonate West Touchline Team Dugouts (u=-37.8m, v=+-14.8m, ref_07)
    # Tinted clear polycarbonate curved shell (M_DUGOUT) + 7 curved dark steel ribs + 12 3D Zenit blue bucket seats!
    for dv in (-14.8, 14.8):
        dug_len = 11.4
        n_dv = 6
        n_da = 7
        dug_rows = []
        for iv_d in range(n_dv + 1):
            vv_d = dv - dug_len * 0.5 + dug_len * (iv_d / n_dv)
            row_d = []
            for ia_d in range(n_da + 1):
                # Quarter-ellipse arch rising smoothly from rear ground (-38.9, z+0.05) over to front brow (-36.8, z+1.98)
                th = (ia_d / n_da) * (0.68 * math.pi)
                uu_d = -38.85 + 2.05 * (1.0 - math.cos(th))
                zz_d = z_pitch + 0.08 + 1.92 * math.sin(min(th, 0.5 * math.pi)) + (0.0 if th <= 0.5 * math.pi else -0.22 * (th - 0.5 * math.pi))
                row_d.append(bm.verts.new(to_world(uu_d, vv_d, zz_d)))
            dug_rows.append(row_d)
        for iv_d in range(n_dv):
            for ia_d in range(n_da):
                try:
                    fd = bm.faces.new((dug_rows[iv_d][ia_d], dug_rows[iv_d + 1][ia_d],
                                       dug_rows[iv_d + 1][ia_d + 1], dug_rows[iv_d][ia_d + 1]))
                    fd.material_index = M_DUGOUT
                    fd.smooth = True
                except ValueError:
                    pass
        # 7 slim curved dark-steel structural ribs framing the polycarbonate dugout hood
        for iv_d in range(n_dv + 1):
            vv_d = dv - dug_len * 0.5 + dug_len * (iv_d / n_dv)
            for ia_d in range(n_da):
                th0 = (ia_d / n_da) * (0.68 * math.pi)
                th1 = ((ia_d + 1) / n_da) * (0.68 * math.pi)
                p0_d = to_world(-38.85 + 2.05 * (1.0 - math.cos(th0)), vv_d,
                                z_pitch + 0.08 + 1.92 * math.sin(min(th0, 0.5 * math.pi)))
                p1_d = to_world(-38.85 + 2.05 * (1.0 - math.cos(th1)), vv_d,
                                z_pitch + 0.08 + 1.92 * math.sin(min(th1, 0.5 * math.pi)))
                _add_strut(bm, p0_d, p1_d, radius=0.048, segments=4, mat_index=M_MULLION)
        # Dark non-slip floor mat + 12 contoured 3D Zenit-blue team bucket seats inside dugout
        _add_box_prim(bm, to_world(-37.9, dv, z_pitch + 0.08), (2.1, dug_len, 0.08), yaw=yaw_e, mat_index=M_MULLION)
        for si_d in range(12):
            sv_s = dv - 4.95 + si_d * 0.90
            _add_box_prim(bm, to_world(-38.15, sv_s, z_pitch + 0.48), (0.52, 0.56, 0.14), yaw=yaw_e, mat_index=M_BOWL)
            _add_box_prim(bm, to_world(-38.38, sv_s, z_pitch + 0.88), (0.14, 0.54, 0.78), yaw=yaw_e, mat_index=M_BOWL)
            _add_strut(bm, to_world(-38.18, sv_s, z_pitch + 0.10), to_world(-38.18, sv_s, z_pitch + 0.44),
                       radius=0.045, segments=4, mat_index=M_MULLION)

    # 360 deg continuous pitch-side glowing LED ad boards (h=1.05m) w/ dark rear metal housing (ref_07, ref_10)
    # Sprint 31 surgical cutout across West midfield (u=-39.2, v in [-3.15..+3.15]) for Player Exit Tunnel!
    led_u = 39.2
    led_v = 57.8
    led_chamf = 6.2
    led_segs = [
        ((led_u, -led_v + led_chamf), (led_u, led_v - led_chamf)),
        ((led_u, led_v - led_chamf), (led_u - led_chamf, led_v)),
        ((led_u - led_chamf, led_v), (-led_u + led_chamf, led_v)),
        ((-led_u + led_chamf, led_v), (-led_u, led_v - led_chamf)),
        ((-led_u, led_v - led_chamf), (-led_u, 3.15)),
        ((-led_u, -3.15), (-led_u, -led_v + led_chamf)),
        ((-led_u, -led_v + led_chamf), (-led_u + led_chamf, -led_v)),
        ((-led_u + led_chamf, -led_v), (led_u - led_chamf, -led_v)),
        ((led_u - led_chamf, -led_v), (led_u, -led_v + led_chamf)),
    ]
    for (p0u, p0v), (p1u, p1v) in led_segs:
        v0b = bm.verts.new(to_world(p0u, p0v, z_pitch + 0.05))
        v1b = bm.verts.new(to_world(p1u, p1v, z_pitch + 0.05))
        v1t = bm.verts.new(to_world(p1u, p1v, z_pitch + 1.10))
        v0t = bm.verts.new(to_world(p0u, p0v, z_pitch + 1.10))
        try:
            f_led = bm.faces.new((v0b, v1b, v1t, v0t))
            f_led.material_index = M_LED
        except ValueError:
            pass
        # Dark metal rear casing + top slim rim offset +0.24m outward behind LED face
        du_l, dv_l = p1u - p0u, p1v - p0v
        ll_l = max(1e-4, math.hypot(du_l, dv_l))
        nx_l, ny_l = dv_l / ll_l, -du_l / ll_l
        rb0 = bm.verts.new(to_world(p0u + nx_l * 0.24, p0v + ny_l * 0.24, z_pitch + 0.05))
        rb1 = bm.verts.new(to_world(p1u + nx_l * 0.24, p1v + ny_l * 0.24, z_pitch + 0.05))
        rt1 = bm.verts.new(to_world(p1u + nx_l * 0.24, p1v + ny_l * 0.24, z_pitch + 1.10))
        rt0 = bm.verts.new(to_world(p0u + nx_l * 0.24, p0v + ny_l * 0.24, z_pitch + 1.10))
        for qb_l in ((rb1, rb0, rt0, rt1), (v0t, v1t, rt1, rt0)):
            try:
                fb_l = bm.faces.new(qb_l)
                fb_l.material_index = M_MULLION
            except ValueError:
                pass

    # Signature Angled Dark Trapezoidal Corner Field-Access Tunnel Hoods (ref_07 — ZERO boxy grey cubes!)
    for su, sv in ((1.0, 1.0), (-1.0, 1.0)):
        ang_t = math.atan2(sv, su)
        # Sleek angled dark-charcoal trapezoidal steel tunnel canopy tucked smoothly into corner apron
        _add_box_prim(bm, to_world(su * (led_u + 1.2), sv * (led_v + 1.2), z_pitch + 1.85),
                      (6.8, 7.6, 3.55), yaw=yaw_e + ang_t, mat_index=M_MULLION)
        _add_box_prim(bm, to_world(su * (led_u + 0.2), sv * (led_v + 0.2), z_pitch + 3.68),
                      (5.4, 8.2, 0.32), yaw=yaw_e + ang_t, mat_index=M_AISLE)
        # Recessed inner dark tunnel throat + side wing curbs
        _add_box_prim(bm, to_world(su * (led_u - 0.5), sv * (led_v - 0.5), z_pitch + 1.55),
                      (2.8, 5.4, 3.05), yaw=yaw_e + ang_t, mat_index=M_MULLION)

    # --- 10b) Rounded-Rectangle 3D Stepped Seating Bowl, Concrete Aisles & Vomitories ---
    def _rounded_rect_ring_pts(n_seg, hw_u, hl_v, r_c):
        """Returns n_seg uniformly arc-length spaced (u, v, nx, ny) points around a rounded rectangle."""
        rc = min(r_c, hw_u - 0.5, hl_v - 0.5)
        su_len = max(0.1, 2.0 * (hw_u - rc))
        sv_len = max(0.1, 2.0 * (hl_v - rc))
        arc_len = 0.5 * math.pi * rc
        seg_lens = [sv_len, arc_len, su_len, arc_len, sv_len, arc_len, su_len, arc_len]
        total_len = sum(seg_lens)
        cum = [0.0]
        for sl in seg_lens:
            cum.append(cum[-1] + sl)
        pts = []
        for i in range(n_seg):
            s = (i / n_seg) * total_len
            k = 0
            while k < 7 and s >= cum[k + 1]:
                k += 1
            t = (s - cum[k]) / max(1e-6, seg_lens[k])
            if k == 0:
                u, v, nx, ny = hw_u, -(hl_v - rc) + sv_len * t, 1.0, 0.0
            elif k == 1:
                a = t * 0.5 * math.pi
                u = (hw_u - rc) + rc * math.cos(a)
                v = (hl_v - rc) + rc * math.sin(a)
                nx, ny = math.cos(a), math.sin(a)
            elif k == 2:
                u, v, nx, ny = (hw_u - rc) - su_len * t, hl_v, 0.0, 1.0
            elif k == 3:
                a = 0.5 * math.pi + t * 0.5 * math.pi
                u = -(hw_u - rc) + rc * math.cos(a)
                v = (hl_v - rc) + rc * math.sin(a)
                nx, ny = math.cos(a), math.sin(a)
            elif k == 4:
                u, v, nx, ny = -hw_u, (hl_v - rc) - sv_len * t, -1.0, 0.0
            elif k == 5:
                a = math.pi + t * 0.5 * math.pi
                u = -(hw_u - rc) + rc * math.cos(a)
                v = -(hl_v - rc) + rc * math.sin(a)
                nx, ny = math.cos(a), math.sin(a)
            elif k == 6:
                u, v, nx, ny = -(hw_u - rc) + su_len * t, -hl_v, 0.0, -1.0
            else:
                a = 1.5 * math.pi + t * 0.5 * math.pi
                u = (hw_u - rc) + rc * math.cos(a)
                v = -(hl_v - rc) + rc * math.sin(a)
                nx, ny = math.cos(a), math.sin(a)
            pts.append((u, v, nx, ny))
        return pts

    def _make_rr_ring(n_seg, hw_u, hl_v, r_c, z_val):
        return [bm.verts.new(to_world(u, v, z_val)) for u, v, _, _ in _rounded_rect_ring_pts(n_seg, hw_u, hl_v, r_c)]

    n_bowl = 88

    def _loft_rings_filtered(rings, ring_uvs, mat_idx, smooth=True, skip_fn=None):
        nr = len(rings)
        if nr < 2:
            return
        ns = len(rings[0])
        for ri in range(nr - 1):
            r0, r1 = rings[ri], rings[ri + 1]
            uv0, uv1 = ring_uvs[ri], ring_uvs[ri + 1]
            for si in range(ns):
                sn = (si + 1) % ns
                if skip_fn is not None:
                    um = 0.25 * (uv0[si][0] + uv0[sn][0] + uv1[si][0] + uv1[sn][0])
                    vm = 0.25 * (uv0[si][1] + uv0[sn][1] + uv1[si][1] + uv1[sn][1])
                    if skip_fn(ri, um, vm):
                        continue
                try:
                    f = bm.faces.new((r0[si], r0[sn], r1[sn], r1[si]))
                    f.material_index = mat_idx
                    if smooth:
                        f.smooth = True
                except ValueError:
                    pass

    def _make_rr_ring_uv(n_seg, hw_u, hl_v, r_c, z_val):
        pts_rr = _rounded_rect_ring_pts(n_seg, hw_u, hl_v, r_c)
        return ([bm.verts.new(to_world(u, v, z_val)) for u, v, _, _ in pts_rr],
                [(u, v) for u, v, _, _ in pts_rr])

    # Sprint 31 surgical player-tunnel portal predicate (West midfield u < -36, v in [-5.8..+5.8] so no 4.4m quad edge pokes into +-3.8m tunnel!)
    def _skip_player_portal(_ri, um, vm):
        return (um < -36.0 and -5.8 <= vm <= 5.8)

    # Front concrete retaining wall around pitch apron (Z=14.0..15.6m, open at West midfield Player Tunnel!)
    rw0, ruv0 = _make_rr_ring_uv(n_bowl, 41.8, 60.8, 12.5, z_pitch)
    rw1, ruv1 = _make_rr_ring_uv(n_bowl, 41.8, 60.8, 12.5, 15.60)
    rw2, ruv2 = _make_rr_ring_uv(n_bowl, 42.6, 61.6, 13.0, 15.60)
    _loft_rings_filtered([rw0, rw1, rw2], [ruv0, ruv1, ruv2], M_STONE, smooth=False, skip_fn=_skip_player_portal)

    # LOWER SEATING TIER: 22 real 3D stepped seating riser treads (Z=15.6..28.4m, lowest 8 rows open for Player Tunnel!)
    n_rows_lo = 22
    lo_rings = []
    lo_uvs = []
    for ri in range(n_rows_lo):
        t0 = ri / n_rows_lo
        t1 = (ri + 1) / n_rows_lo
        hw0 = 42.6 + (64.2 - 42.6) * t0
        hl0 = 61.6 + (80.2 - 61.6) * t0
        rc0 = 13.0 + (25.0 - 13.0) * t0
        hw1 = 42.6 + (64.2 - 42.6) * t1
        hl1 = 61.6 + (80.2 - 61.6) * t1
        rc1 = 13.0 + (25.0 - 13.0) * t1
        z_tread = 15.60 + (28.40 - 15.60) * t0
        z_next = 15.60 + (28.40 - 15.60) * t1
        if ri == 0:
            r_a, uv_a = _make_rr_ring_uv(n_bowl, hw0, hl0, rc0, z_tread)
            lo_rings.append(r_a)
            lo_uvs.append(uv_a)
        r_b, uv_b = _make_rr_ring_uv(n_bowl, hw1, hl1, rc1, z_tread)
        r_c, uv_c = _make_rr_ring_uv(n_bowl, hw1, hl1, rc1, z_next)
        lo_rings.extend((r_b, r_c))
        lo_uvs.extend((uv_b, uv_c))
    _loft_rings_filtered(
        lo_rings, lo_uvs, M_BOWL, smooth=False,
        skip_fn=lambda ri_f, um, vm: (ri_f < 17 and um < -36.0 and -5.8 <= vm <= 5.8),
    )

    # 3D sculpted Zenit-blue foreground seat-back crest ribs along lower tier + frameless glass front balustrade (ref_07)
    for ri_s in range(0, n_rows_lo, 2):
        ts = (ri_s + 0.72) / n_rows_lo
        hws = 42.6 + (64.2 - 42.6) * ts
        hls = 61.6 + (80.2 - 61.6) * ts
        rcs = 13.0 + (25.0 - 13.0) * ts
        zs = 15.60 + (28.40 - 15.60) * ts
        s0, suv0 = _make_rr_ring_uv(n_bowl, hws, hls, rcs, zs - 0.05)
        s1, suv1 = _make_rr_ring_uv(n_bowl, hws, hls, rcs, zs + 0.34)
        s2, suv2 = _make_rr_ring_uv(n_bowl, hws + 0.14, hls + 0.14, rcs + 0.12, zs + 0.34)
        _loft_rings_filtered(
            [s0, s1, s2], [suv0, suv1, suv2], M_BOWL, smooth=False,
            skip_fn=(_skip_player_portal if ri_s < 9 else None),
        )
    # Continuous frameless glass front-row terrace balustrade + slim dark top handrail (open at West Player Tunnel!)
    fb0, fuv0 = _make_rr_ring_uv(n_bowl, 42.1, 61.1, 12.7, 15.60)
    fb1, fuv1 = _make_rr_ring_uv(n_bowl, 42.1, 61.1, 12.7, 16.58)
    _loft_rings_filtered([fb0, fb1], [fuv0, fuv1], M_DUGOUT, smooth=True, skip_fn=_skip_player_portal)
    front_rail_pts = _rounded_rect_ring_pts(n_bowl, 42.1, 61.1, 12.7)
    for fi_r in range(n_bowl):
        u0, v0, _, _ = front_rail_pts[fi_r]
        u1, v1, _, _ = front_rail_pts[(fi_r + 1) % n_bowl]
        if 0.5 * (u0 + u1) < -36.0 and -5.8 <= 0.5 * (v0 + v1) <= 5.8:
            continue
        _add_strut(bm, to_world(u0, v0, 16.62), to_world(u1, v1, 16.62), radius=0.048, segments=4, mat_index=M_MULLION)
        if fi_r % 2 == 0:
            _add_strut(bm, to_world(u0, v0, 15.58), to_world(u0, v0, 16.62), radius=0.042, segments=4, mat_index=M_MULLION)

    # 36 warm sandy-beige concrete stepped radial stair aisles (1 flush step per seating riser!) + slim dark handrails (ref_07)
    p_lo_in = _rounded_rect_ring_pts(36, 42.8, 61.8, 13.2)
    p_lo_out = _rounded_rect_ring_pts(36, 63.8, 79.8, 24.8)
    for ai in range(36):
        u0, v0, _, _ = p_lo_in[ai]
        u1, v1, _, _ = p_lo_out[ai]
        if u0 < -36.0 and -5.8 <= v0 <= 5.8:
            continue  # Keep West midfield Player Exit Tunnel 100% clear of protruding aisle steps!
        du_a, dv_a = u1 - u0, v1 - v0
        al_a = max(0.1, math.hypot(du_a, dv_a))
        ang_a = math.atan2(dv_a, du_a)
        n_st_a = n_rows_lo
        for si_a in range(n_st_a):
            ts_a = (si_a + 0.5) / n_st_a
            z_st = 15.60 + (28.40 - 15.60) * (si_a / n_st_a) + 0.10
            _add_box_prim(bm, to_world(u0 + du_a * ts_a, v0 + dv_a * ts_a, z_st),
                          (al_a / n_st_a + 0.14, 1.24, 0.36), yaw=yaw_e + ang_a, mat_index=M_AISLE)
        # Slim dark-steel central stair handrail
        _add_strut(bm, to_world(u0, v0, 16.55), to_world(u1, v1, 29.25),
                   radius=0.045, segments=4, mat_index=M_MULLION)

    # 24 FLUSH RECESSED DARK VOMITORY PORTALS (Lower Tier — ZERO protruding grey Lego boxes! ref_07/08)
    p_vom_lo = _rounded_rect_ring_pts(24, 54.4, 71.8, 19.8)
    for vi in range(24):
        uv, vv, nxv, nyv = p_vom_lo[vi]
        ang_v = math.atan2(nyv, nxv)
        # Flush recessed dark entrance throat tucked smoothly into the seating tier slope
        _add_box_prim(bm, to_world(uv + nxv * 0.95, vv + nyv * 0.95, 22.30),
                      (1.25, 3.25, 2.20), yaw=yaw_e + ang_v, mat_index=M_MULLION)
        # Razor-flush thin sandy-beige concrete coping lintel tucked cleanly against riser slope
        _add_box_prim(bm, to_world(uv + nxv * 1.15, vv + nyv * 1.15, 23.48),
                      (0.85, 3.55, 0.18), yaw=yaw_e + ang_v, mat_index=M_AISLE)
        # Slim dark tubular safety guardrails flanking portal sides
        txv, tyv = -nyv, nxv
        for sg_v in (-1.70, 1.70):
            _add_strut(bm, to_world(uv + nxv * 0.15 + txv * sg_v, vv + nyv * 0.15 + tyv * sg_v, 22.15),
                       to_world(uv + nxv * 1.55 + txv * sg_v, vv + nyv * 1.55 + tyv * sg_v, 23.65),
                       radius=0.042, segments=4, mat_index=M_MULLION)

    # --- 10c) 2-Level Panoramic VIP Skybox Ring & Glowing 360 deg LED Fascia Ribbon (Z=28.4..35.0m) ---
    _loft_rings([
        _make_rr_ring(n_bowl, 64.2, 80.2, 25.0, 28.40),
        _make_rr_ring(n_bowl, 64.2, 80.2, 25.0, 29.78),
    ], M_LED, smooth=True)
    _loft_rings([
        _make_rr_ring(n_bowl, 64.2, 80.2, 25.0, 29.78),
        _make_rr_ring(n_bowl, 66.2, 82.0, 26.5, 29.78),
    ], M_STONE, smooth=False)
    # Sprint 31 surgical cutout in East-stand VIP skin (u>50, v in [-7.2..+7.2]) for furnished Hero VIP Skybox!
    def _skip_vip_hero(_ri, um, vm):
        return (um > 50.0 and -7.2 <= vm <= 7.2)

    vp0, vpuv0 = _make_rr_ring_uv(n_bowl, 66.2, 82.0, 26.5, 29.78)
    vp1, vpuv1 = _make_rr_ring_uv(n_bowl, 66.2, 82.0, 26.5, 34.45)
    _loft_rings_filtered([vp0, vp1], [vpuv0, vpuv1], M_VIP, smooth=True, skip_fn=_skip_vip_hero)
    vm0, vmuv0 = _make_rr_ring_uv(n_bowl, 65.4, 81.2, 26.0, 32.00)
    vm1, vmuv1 = _make_rr_ring_uv(n_bowl, 65.4, 81.2, 26.0, 32.35)
    _loft_rings_filtered([vm0, vm1], [vmuv0, vmuv1], M_STONE, smooth=False, skip_fn=_skip_vip_hero)
    _loft_rings([
        _make_rr_ring(n_bowl, 65.0, 80.8, 25.8, 34.45),
        _make_rr_ring(n_bowl, 65.0, 80.8, 25.8, 35.10),
        _make_rr_ring(n_bowl, 66.5, 82.2, 27.0, 35.10),
    ], M_STONE, smooth=False)
    vip_pts = _rounded_rect_ring_pts(88, 66.0, 81.8, 26.4)
    for uv, vv, _, _ in vip_pts:
        if uv > 50.0 and -7.2 <= vv <= 7.2:
            continue
        _add_strut(bm, to_world(uv, vv, 29.78), to_world(uv, vv, 34.45),
                   radius=0.11, segments=4, mat_index=M_MULLION)

    # --- 10d) UPPER SEATING TIER: 24 steeper 3D stepped seating riser treads (Z=35.1..51.5m) ---
    n_rows_hi = 24
    hi_rings = []
    for ri in range(n_rows_hi):
        t0 = ri / n_rows_hi
        t1 = (ri + 1) / n_rows_hi
        hw0 = 66.5 + (94.5 - 66.5) * t0
        hl0 = 82.2 + (100.5 - 82.2) * t0
        rc0 = 27.0 + (44.0 - 27.0) * t0
        hw1 = 66.5 + (94.5 - 66.5) * t1
        hl1 = 82.2 + (100.5 - 82.2) * t1
        rc1 = 27.0 + (44.0 - 27.0) * t1
        z_tread = 35.10 + (51.50 - 35.10) * t0
        z_next = 35.10 + (51.50 - 35.10) * t1
        if ri == 0:
            hi_rings.append(_make_rr_ring(n_bowl, hw0, hl0, rc0, z_tread))
        hi_rings.append(_make_rr_ring(n_bowl, hw1, hl1, rc1, z_tread))
        hi_rings.append(_make_rr_ring(n_bowl, hw1, hl1, rc1, z_next))
    _loft_rings(hi_rings, M_BOWL, smooth=False)

    # Continuous frameless glass & tubular steel safety balustrade along Upper Tier front lip (Z=35.1..36.15m)
    _loft_rings([
        _make_rr_ring(n_bowl, 66.2, 81.9, 26.8, 35.10),
        _make_rr_ring(n_bowl, 66.2, 81.9, 26.8, 36.05),
    ], M_DUGOUT, smooth=True)
    hi_rail_pts = _rounded_rect_ring_pts(n_bowl, 66.2, 81.9, 26.8)
    for fi_r in range(n_bowl):
        u0, v0, _, _ = hi_rail_pts[fi_r]
        u1, v1, _, _ = hi_rail_pts[(fi_r + 1) % n_bowl]
        _add_strut(bm, to_world(u0, v0, 36.10), to_world(u1, v1, 36.10), radius=0.05, segments=4, mat_index=M_MULLION)

    # 3D sculpted Zenit-blue seat-back crest ribs along upper tier (ref_07/08)
    for ri_s in range(0, n_rows_hi, 3):
        ts = (ri_s + 0.72) / n_rows_hi
        hws = 66.5 + (94.5 - 66.5) * ts
        hls = 82.2 + (100.5 - 82.2) * ts
        rcs = 27.0 + (44.0 - 27.0) * ts
        zs = 35.10 + (51.50 - 35.10) * ts
        _loft_rings([
            _make_rr_ring(n_bowl, hws, hls, rcs, zs - 0.05),
            _make_rr_ring(n_bowl, hws, hls, rcs, zs + 0.36),
            _make_rr_ring(n_bowl, hws + 0.14, hls + 0.14, rcs + 0.12, zs + 0.36),
        ], M_BOWL, smooth=False)

    # 40 warm sandy-beige concrete stepped radial stair aisles (1 flush step per riser!) + slim dark central handrails
    p_hi_in = _rounded_rect_ring_pts(40, 66.8, 82.5, 27.2)
    p_hi_out = _rounded_rect_ring_pts(40, 94.0, 100.0, 43.8)
    for ai in range(40):
        u0, v0, _, _ = p_hi_in[ai]
        u1, v1, _, _ = p_hi_out[ai]
        du_a, dv_a = u1 - u0, v1 - v0
        al_a = max(0.1, math.hypot(du_a, dv_a))
        ang_a = math.atan2(dv_a, du_a)
        n_st_a = n_rows_hi
        for si_a in range(n_st_a):
            ts_a = (si_a + 0.5) / n_st_a
            z_st = 35.10 + (51.50 - 35.10) * (si_a / n_st_a) + 0.10
            _add_box_prim(bm, to_world(u0 + du_a * ts_a, v0 + dv_a * ts_a, z_st),
                          (al_a / n_st_a + 0.14, 1.22, 0.38), yaw=yaw_e + ang_a, mat_index=M_AISLE)
        _add_strut(bm, to_world(u0, v0, 36.15), to_world(u1, v1, 52.35),
                   radius=0.045, segments=4, mat_index=M_MULLION)

    # 24 FLUSH RECESSED DARK VOMITORY PORTALS (Upper Tier — ZERO protruding grey Lego boxes!)
    p_vom_hi = _rounded_rect_ring_pts(24, 79.4, 91.3, 35.8)
    for vi in range(24):
        uv, vv, nxv, nyv = p_vom_hi[vi]
        ang_v = math.atan2(nyv, nxv)
        _add_box_prim(bm, to_world(uv + nxv * 0.95, vv + nyv * 0.95, 42.85),
                      (1.25, 3.25, 2.25), yaw=yaw_e + ang_v, mat_index=M_MULLION)
        _add_box_prim(bm, to_world(uv + nxv * 1.15, vv + nyv * 1.15, 44.08),
                      (0.85, 3.55, 0.18), yaw=yaw_e + ang_v, mat_index=M_AISLE)
        txv, tyv = -nyv, nxv
        for sg_v in (-1.70, 1.70):
            _add_strut(bm, to_world(uv + nxv * 0.15 + txv * sg_v, vv + nyv * 0.15 + tyv * sg_v, 42.65),
                       to_world(uv + nxv * 1.55 + txv * sg_v, vv + nyv * 1.55 + tyv * sg_v, 44.25),
                       radius=0.042, segments=4, mat_index=M_MULLION)

    # Upper concourse walkway & rear dark enclosure wall up to fixed saucer ceiling (Z=51.5..58.2m)
    _loft_rings([
        _make_rr_ring(n_bowl, 94.5, 100.5, 44.0, 51.50),
        _make_rr_ring(n_bowl, 98.5, 104.0, 46.5, 51.50),
        _make_rr_ring(n_bowl, 98.5, 104.0, 46.5, 58.20),
    ], M_MULLION, smooth=False)

    # 8 Thick Cylindrical Structural Corner Support Columns behind upper tier (ref_07b)
    for ang_col_deg in (32.0, 58.0, 122.0, 148.0, -148.0, -122.0, -58.0, -32.0):
        ang_c = math.radians(ang_col_deg)
        _add_strut(bm, p_world(99.0, ang_c, 48.0), p_world(99.0, ang_c, 60.0),
                   radius=1.45, r_top=1.45, segments=12, mat_index=M_STONE, smooth=True)

    # --- 10e) FOUR (4) Corner-Suspended HD Jumbotron Housings & Hangers (ref_07, ref_08, ref_10) ---
    jumbotron_corners = (
        (56.5, 62.5),
        (-56.5, 62.5),
        (-56.5, -62.5),
        (56.5, -62.5),
    )
    z_jumbo = 50.8
    for ju, jv in jumbotron_corners:
        ang_in = math.atan2(-jv, -ju)
        _add_box_prim(bm, to_world(ju, jv, z_jumbo), (1.35, 17.6, 7.8),
                      yaw=yaw_e + ang_in, mat_index=M_MULLION)
        tang_u = -math.sin(ang_in)
        tang_v = math.cos(ang_in)
        for ho in (-6.8, -2.2, 2.2, 6.8):
            hu = ju + tang_u * ho
            hv = jv + tang_v * ho
            _add_strut(bm, to_world(hu, hv, z_jumbo + 3.85), to_world(hu, hv, 59.5),
                       radius=0.16, segments=6, mat_index=M_TRUSS)

    # --- 10f) 8 Curved Black Banana PA Line-Array Speaker Clusters & 28 Broadcast LED Floodlight Pods ---
    for pa_side in (-1.0, 1.0):
        for pa_v in (-56.0, -20.0, 20.0, 56.0):
            u_pa = pa_side * (u_rail - 2.6)
            z_pa_top = _rail_z_bot(pa_v)
            for ki in range(6):
                tk = ki / 5.0
                z_k = z_pa_top - 0.65 - tk * 3.85
                u_k = u_pa - pa_side * (0.45 * tk * tk)
                _add_box_prim(bm, to_world(u_k, pa_v, z_k), (1.15, 1.85, 0.58),
                              yaw=yaw_e, mat_index=M_MULLION)

    # 16 Multi-lamp Broadcast LED floodlight pod housings along inner ring catwalk (R=91.5m, Z=52.0m, ref_10)
    for fi in range(16):
        ang = 2.0 * math.pi * fi / 16.0
        _add_box_prim(bm, p_world(91.9, ang, 52.15), (1.25, 4.1, 1.15), yaw=yaw_e + ang, mat_index=M_MULLION)
        _add_box_prim(bm, p_world(91.2, ang, 51.95), (0.38, 3.7, 0.88), yaw=yaw_e + ang, mat_index=M_FLOOD)
    # 12 Multi-lamp Broadcast LED floodlight pod housings along underside of the 2 arched rail trusses (u = +-44.2m)
    for fl_side in (-1.0, 1.0):
        for fl_v in (-72.0, -44.0, -16.0, 16.0, 44.0, 72.0):
            zf_b = _rail_z_bot(fl_v)
            _add_box_prim(bm, to_world(fl_side * (u_rail - 2.1), fl_v, zf_b - 0.45),
                          (1.55, 3.9, 0.72), yaw=yaw_e, mat_index=M_MULLION)
            _add_box_prim(bm, to_world(fl_side * (u_rail - 2.4), fl_v, zf_b - 0.78),
                          (1.15, 3.5, 0.32), yaw=yaw_e, mat_index=M_FLOOD)

    # ==========================================================================
    # 11. VICTORY PARK EAST APPROACH TREES (STRICTLY OUTSIDE KIROV HILL R >= 220m)
    # ==========================================================================
    east_tree_pts = (
        (218.0, 98.0, 12.5), (234.0, 112.0, 14.0), (248.0, 104.0, 11.5),
        (222.0, 134.0, 13.0), (255.0, 128.0, 15.0), (214.0, -98.0, 12.0),
        (232.0, -116.0, 13.8), (246.0, -106.0, 11.8), (220.0, -138.0, 13.2),
        (254.0, -132.0, 14.5), (205.0, 158.0, 13.5), (205.0, -158.0, 13.0),
    )
    for tu, tv, th in east_tree_pts:
        tw = to_world(tu, tv, z_base)
        zb_t = max(0.68, _ground_z_at(tw[0], tw[1], z_sampler))
        seed_t = _det_hash(tu, tv, salt=289)
        _add_organic_foliage_cluster(
            bm, tw[0], tw[1], zb_t, seed_t,
            mode="pine" if seed_t > 0.45 else "birch",
            mat_pine=M_PINE, mat_birch=M_PINE, mat_bark=M_BARK,
        )

    arena_obj = _finalize_bmesh_obj(
        bm, "Mesh_SPB_Gazprom_Arena", "SPB_Gazprom_Arena",
        parent_col,
        [
            mat_cyan, mat_hull, mat_mast, mat_saucer, mat_etfe, mat_lunette,
            mat_glass, mat_stone, mat_mullion, mat_nikolsky, mat_sign_blue, mat_sign_white,
            mat_cable, mat_asphalt, mat_grass, mat_pitch, mat_pitch_line, mat_bowl_blue,
            mat_red_beacon, mat_warm, mat_flood_lamp, mat_roof_dark, mat_pine, mat_bark,
            mat_led_ribbon, mat_vip_glass, mat_goal_net, mat_truss_white, mat_corner_flag,
            mat_aisle, mat_pitch_apron, mat_dugout, mat_conc_asph, mat_nik_glass,
        ],
        stage=1,
    )

    # 12. Mechanically Animated Circular-Arc Retractable Roof Wings (Open <-> Close!)
    wing_n_obj, wing_s_obj = _build_gazprom_retractable_roof_wings(
        parent_col, gx, gy, yaw_e, r_arc, z_rail_crown, u_rail,
        mat_etfe=mat_etfe, mat_truss_white=mat_truss_white, mat_mullion=mat_mullion,
    )

    # 13. Four Corner HD Jumbotron Display Panels (exact [0..1] Generated split-panel mapping)
    jumbo_objs = _build_gazprom_corner_jumbotrons(
        parent_col, gx, gy, yaw_e, jumbotron_corners, z_jumbo, mat_jumbotron=mat_jumbotron,
    )

    # 14. Eight Keyframed Interior Cycles AREA Broadcast Pitch Floodlights (day fill -> night match)
    light_objs = _build_gazprom_interior_pitch_lights(parent_col, gx, gy, yaw_e)

    return {
        "arena": arena_obj,
        "roof_wings": [wing_n_obj, wing_s_obj],
        "jumbotrons": jumbo_objs,
        "pitch_lights": light_objs,
        "objects": [o for o in ([arena_obj, wing_n_obj, wing_s_obj] + jumbo_objs + light_objs) if o is not None],
    }


def _set_action_bezier_clamped(anim_data):
    """Sets BEZIER + AUTO_CLAMPED on all keyframes (Blender 5.3 layered Action API + legacy fallback)."""
    if not anim_data or not anim_data.action:
        return
    act = anim_data.action
    fcurves = []
    if hasattr(act, "layers") and len(act.layers) > 0:
        for layer in act.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    fcurves.extend(getattr(cb, "fcurves", []))
    elif hasattr(act, "fcurves"):
        fcurves.extend(act.fcurves)
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def _build_gazprom_retractable_roof_wings(
    parent_col, gx, gy, yaw_e, r_arc, z_rail_crown, u_rail,
    mat_etfe, mat_truss_white, mat_mullion,
):
    """
    Creates the 2 mechanically animated circular-arc retractable roof wings:
      - SPB_Gazprom_Arena_RoofWing_North (local alpha in [+0.04/r_arc .. +56.0/r_arc])
      - SPB_Gazprom_Arena_RoofWing_South (local alpha in [-56.0/r_arc .. -0.04/r_arc])
    Both have their Object origin at exact circular rail-arc center (gx, gy, z_rail_crown - r_arc)
    and execute PURE rigid-body rotation around local X (rail perpendicular axis) so every
    motorized bogie tracks the u = +-46.5m circular rail track to 0.000mm across f=1..1440:
      - f=1..320:     CLOSED (gap = 0.08m flush seal at crown v=0, ref_08/ref_09)
      - f=320..520:   OPENING (0 -> 1)
      - f=520..960:   FULLY OPEN (clear opening ~101.0m over pitch, ref_01/ref_07)
      - f=960..1160:  CLOSING (1 -> 0, mid-closing ~50.5m at f=1060)
      - f=1160..1260: FULLY CLOSED (gap = 0.08m flush seal, verified at f=1220)
      - f=1260..1380: OPENING AGAIN (0 -> 1, open at f=1380..1440 for night match)
    """
    z_pivot = z_rail_crown - r_arc
    alpha_gap = 0.04 / r_arc
    alpha_max = 56.0 / r_arc
    theta_open = 50.5 / r_arc
    u_wing_half = u_rail

    def _build_single_wing(obj_name, mesh_name, sign_v):
        bm = bmesh.new()
        n_u = 24
        n_v = 11

        def _wing_pt(tu, alpha_val, r_off=0.0):
            u = tu * u_wing_half
            r_surf = r_arc + 0.65 + 6.50 * math.cos(tu * math.pi * 0.5) + r_off
            return (u, r_surf * math.sin(alpha_val), r_surf * math.cos(alpha_val))

        alphas = [sign_v * (alpha_gap + (alpha_max - alpha_gap) * (iv / n_v)) for iv in range(n_v + 1)]

        # 1) Translucent milky-white ribbed ETFE barrel-vault canopy
        rows = []
        for alpha_v in alphas:
            row = []
            for iu in range(n_u + 1):
                tu = -1.0 + 2.0 * (iu / n_u)
                row.append(bm.verts.new(_wing_pt(tu, alpha_v, 0.0)))
            rows.append(row)
        for iv in range(n_v):
            for iu in range(n_u):
                try:
                    q = (
                        (rows[iv][iu], rows[iv][iu + 1], rows[iv + 1][iu + 1], rows[iv + 1][iu])
                        if sign_v > 0 else
                        (rows[iv][iu + 1], rows[iv][iu], rows[iv + 1][iu], rows[iv + 1][iu + 1])
                    )
                    f = bm.faces.new(q)
                    f.material_index = 0
                    f.smooth = True
                except ValueError:
                    pass

        # 2) 11 full-span curved 3D white tubular steel transverse arch lattice ribs (ref_08 & ref_09!)
        for iv, alpha_v in enumerate(alphas):
            is_end = (iv == 0 or iv == n_v)
            r_top_rib = 0.24 if is_end else 0.16
            r_bot_rib = 0.20 if is_end else 0.14
            a_rib = sign_v * max(alpha_gap + 0.26 / r_arc, min(alpha_max - 0.26 / r_arc, abs(alpha_v)))
            for iu in range(n_u):
                tu0 = -1.0 + 2.0 * (iu / n_u)
                tu1 = -1.0 + 2.0 * ((iu + 1) / n_u)
                p0_t = _wing_pt(tu0, a_rib, -0.10)
                p1_t = _wing_pt(tu1, a_rib, -0.10)
                p0_b = _wing_pt(tu0, a_rib, -1.55)
                p1_b = _wing_pt(tu1, a_rib, -1.55)
                _add_strut(bm, p0_t, p1_t, radius=r_top_rib, segments=5, mat_index=1)
                _add_strut(bm, p0_b, p1_b, radius=r_bot_rib, segments=5, mat_index=1)
                _add_strut(bm, _wing_pt(tu0, a_rib, 0.10), _wing_pt(tu1, a_rib, 0.10),
                           radius=0.12 if not is_end else 0.20, segments=4, mat_index=1)
                if iu % 2 == 0:
                    _add_strut(bm, p0_b, p0_t, radius=0.11, segments=4, mat_index=1)
                    _add_strut(bm, p0_b, p1_t, radius=0.10, segments=4, mat_index=1)
                else:
                    _add_strut(bm, p0_t, p1_b, radius=0.10, segments=4, mat_index=1)

        # 3) 9 curved longitudinal white tubular steel purlins spanning all 11 bays
        for tu_p in (-0.84, -0.64, -0.44, -0.22, 0.0, 0.22, 0.44, 0.64, 0.84):
            for iv in range(n_v):
                a0 = sign_v * max(alpha_gap + 0.15 / r_arc, abs(alphas[iv]))
                a1 = sign_v * min(alpha_max - 0.15 / r_arc, abs(alphas[iv + 1]))
                _add_strut(bm, _wing_pt(tu_p, a0, -0.22), _wing_pt(tu_p, a1, -0.22),
                           radius=0.12, segments=4, mat_index=1)

        # 4) Weather-seal inner crown lip (dark rubber gasket at v=+-0.04m) & outer gable seal skirt
        for iu in range(n_u):
            tu0 = -1.0 + 2.0 * (iu / n_u)
            tu1 = -1.0 + 2.0 * ((iu + 1) / n_u)
            v0t = bm.verts.new(_wing_pt(tu0, alphas[0], 0.14))
            v1t = bm.verts.new(_wing_pt(tu1, alphas[0], 0.14))
            v1b = bm.verts.new(_wing_pt(tu1, alphas[0], -1.62))
            v0b = bm.verts.new(_wing_pt(tu0, alphas[0], -1.62))
            try:
                fg = bm.faces.new((v0t, v1t, v1b, v0b) if sign_v > 0 else (v1t, v0t, v0b, v1b))
                fg.material_index = 2
            except ValueError:
                pass
            # Outer closed-state curved translucent gable curtain sealing flush to fixed N/S apron (0 sky gap!)
            v0ot = bm.verts.new(_wing_pt(tu0, alphas[-1], 0.10))
            v1ot = bm.verts.new(_wing_pt(tu1, alphas[-1], 0.10))
            r_curt0 = r_arc - 1.85 + 2.65 * math.cos(tu0 * math.pi * 0.5)
            r_curt1 = r_arc - 1.85 + 2.65 * math.cos(tu1 * math.pi * 0.5)
            v1ob = bm.verts.new((tu1 * u_wing_half, r_curt1 * math.sin(alphas[-1]), r_curt1 * math.cos(alphas[-1])))
            v0ob = bm.verts.new((tu0 * u_wing_half, r_curt0 * math.sin(alphas[-1]), r_curt0 * math.cos(alphas[-1])))
            try:
                fo = bm.faces.new((v0ot, v1ot, v1ob, v0ob) if sign_v < 0 else (v1ot, v0ot, v0ob, v1ob))
                fo.material_index = 0  # translucent milky-white ETFE curtain matching barrel dome
            except ValueError:
                pass

        # 5) Motorized steel rail bogie carriages along u = +-46.5m riding directly ON TOP of r = r_arc
        for side_u in (-1.0, 1.0):
            u_b = side_u * u_wing_half
            for iv in range(n_v):
                a0 = sign_v * max(alpha_gap + 0.35 / r_arc, abs(alphas[iv]))
                a1 = sign_v * min(alpha_max - 0.35 / r_arc, abs(alphas[iv + 1]))
                _add_strut(bm, (u_b, (r_arc + 0.65) * math.sin(a0), (r_arc + 0.65) * math.cos(a0)),
                           (u_b, (r_arc + 0.65) * math.sin(a1), (r_arc + 0.65) * math.cos(a1)),
                           radius=0.38, segments=6, mat_index=2)
            for v_bog in (5.0, 20.0, 36.0, 51.0):
                a_bog = sign_v * (v_bog / r_arc)
                yb = (r_arc + 0.25) * math.sin(a_bog)
                zb = (r_arc + 0.25) * math.cos(a_bog)
                _add_box_prim(bm, (u_b, yb, zb), (1.35, 3.4, 0.85), yaw=0.0, mat_index=2)

        wing_obj = _finalize_bmesh_obj(
            bm, mesh_name, obj_name, parent_col,
            [mat_etfe, mat_truss_white, mat_mullion],
            stage=1,
        )
        wing_obj.location = (gx, gy, z_pivot)
        wing_obj.rotation_mode = "XYZ"
        wing_obj.rotation_euler = (0.0, 0.0, yaw_e)

        rx_open = -sign_v * theta_open
        key_schedule = (
            (1, 0.0),
            (320, 0.0),
            (520, rx_open),
            (960, rx_open),
            (1160, 0.0),
            (1260, 0.0),
            (1380, rx_open),
            (1440, rx_open),
        )
        for fr, rx_val in key_schedule:
            wing_obj.rotation_euler[0] = rx_val
            wing_obj.keyframe_insert(data_path="rotation_euler", index=0, frame=fr)
        wing_obj.rotation_euler[0] = 0.0
        _set_action_bezier_clamped(wing_obj.animation_data)
        return wing_obj

    wing_n = _build_single_wing(
        "SPB_Gazprom_Arena_RoofWing_North", "Mesh_SPB_Gazprom_Arena_RoofWing_North", +1.0,
    )
    wing_s = _build_single_wing(
        "SPB_Gazprom_Arena_RoofWing_South", "Mesh_SPB_Gazprom_Arena_RoofWing_South", -1.0,
    )
    return wing_n, wing_s


def _build_gazprom_corner_jumbotrons(parent_col, gx, gy, yaw_e, corners_uv, z_jumbo, mat_jumbotron):
    """
    Creates the 4 corner-suspended HD Jumbotron LED display panels (16.8m x 7.1m) as clean
    local-aligned meshes so mat_jumbotron's Generated [0..1] split-panel broadcast graphic
    maps razor-sharp edge-to-edge on all 4 diagonal screens (ref_07, ref_08, ref_10).
    """
    ce, se = math.cos(yaw_e), math.sin(yaw_e)
    objs = []
    for idx, (ju, jv) in enumerate(corners_uv, start=1):
        ang_in = math.atan2(-jv, -ju)
        su = ju + 0.72 * math.cos(ang_in)
        sv = jv + 0.72 * math.sin(ang_in)
        wx = gx + su * ce - sv * se
        wy = gy + su * se + sv * ce

        bm = bmesh.new()
        hw = 8.40
        hh = 3.55
        v0 = bm.verts.new((-hw, 0.0, -hh))
        v1 = bm.verts.new((hw, 0.0, -hh))
        v2 = bm.verts.new((hw, 0.0, hh))
        v3 = bm.verts.new((-hw, 0.0, hh))
        f = bm.faces.new((v0, v1, v2, v3))
        f.material_index = 0

        obj_name = f"SPB_Gazprom_Arena_Jumbotron_{idx:02d}"
        mesh_name = f"Mesh_{obj_name}"
        j_obj = _finalize_bmesh_obj(bm, mesh_name, obj_name, parent_col, [mat_jumbotron], stage=1)
        j_obj.location = (wx, wy, z_jumbo)
        j_obj.rotation_mode = "XYZ"
        j_obj.rotation_euler = (0.0, 0.0, yaw_e + ang_in - 0.5 * math.pi)
        objs.append(j_obj)
    return objs


def _build_gazprom_interior_pitch_lights(parent_col, gx, gy, yaw_e):
    """
    Creates 8 interior Cycles AREA broadcast stadium pitch floodlights (SPB_Gazprom_Arena_PitchLight_01..08,
    stage=1) aimed down at the FIFA pitch & Zenit bowl, keyframed smoothly from gentle daylight/closed-roof
    fill (f=1..1265) to vibrant match-day night illumination (f=1310..1440, matching ref_10!).
    """
    ce, se = math.cos(yaw_e), math.sin(yaw_e)

    def _tw(u, v, z):
        return Vector((gx + u * ce - v * se, gy + u * se + v * ce, z))

    light_specs = (
        (-42.0, -32.0, 60.5, -10.0, -18.0),
        (-42.0,  32.0, 60.5, -10.0,  18.0),
        ( 42.0, -32.0, 60.5,  10.0, -18.0),
        ( 42.0,  32.0, 60.5,  10.0,  18.0),
        (-68.0,   0.0, 52.0, -18.0,   0.0),
        ( 68.0,   0.0, 52.0,  18.0,   0.0),
        (  0.0, -76.0, 52.0,   0.0, -28.0),
        (  0.0,  76.0, 52.0,   0.0,  28.0),
    )
    lights = []
    for idx, (lu, lv, lz, tu, tv) in enumerate(light_specs, start=1):
        lname = f"SPB_Gazprom_Arena_PitchLight_{idx:02d}"
        old = bpy.data.objects.get(lname)
        if old is not None:
            old_data = old.data
            bpy.data.objects.remove(old, do_unlink=True)
            if old_data and old_data.users == 0:
                bpy.data.lights.remove(old_data)
        ldata = bpy.data.lights.new(name=f"Data_{lname}", type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = 14.0
        ldata.size_y = 5.0
        ldata.color = (0.94, 0.97, 1.0)
        ldata.energy = 2_200.0
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(108.0)

        lobj = bpy.data.objects.new(lname, ldata)
        parent_col.objects.link(lobj)
        pos = _tw(lu, lv, lz)
        tgt = _tw(tu, tv, 14.0)
        lobj.location = pos
        lobj.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        lobj["stage"] = 1

        for fr, en in (
            (1, 2_200.0),
            (1265, 2_200.0),
            (1310, 7_500.0),
            (1355, 13_500.0),
            (1440, 13_500.0),
        ):
            ldata.energy = en
            ldata.keyframe_insert(data_path="energy", frame=fr)
        ldata.energy = 2_200.0
        _set_action_bezier_clamped(ldata.animation_data)
        lights.append(lobj)

    def _spawn_arena_light(lname, ltype, pos, tgt, color, keyframes,
                           spot_deg=76.0, spot_blend=0.58, soft_r=1.4):
        old_l = bpy.data.objects.get(lname)
        if old_l is not None:
            old_d = old_l.data
            bpy.data.objects.remove(old_l, do_unlink=True)
            if old_d and old_d.users == 0:
                bpy.data.lights.remove(old_d)
        ld = bpy.data.lights.new(name=f"Data_{lname}", type=ltype)
        ld.color = color
        ld.shadow_soft_size = soft_r
        if ltype == "SPOT":
            ld.spot_size = math.radians(spot_deg)
            ld.spot_blend = spot_blend
        lo = bpy.data.objects.new(lname, ld)
        parent_col.objects.link(lo)
        lo.location = pos
        if tgt is not None:
            lo.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
        lo["stage"] = 1
        for fr_k, en_k in keyframes:
            ld.energy = en_k
            ld.keyframe_insert(data_path="energy", frame=fr_k)
        ld.energy = keyframes[0][1]
        _set_action_bezier_clamped(ld.animation_data)
        lights.append(lo)

    # 2) 8 Interior Royal-Blue Roof Truss Uplights washing the white arched Warren steel trusses at night (ref_10!)
    for idx_t in range(8):
        ang_t = 2.0 * math.pi * (idx_t + 0.5) / 8.0
        pos_t = _tw(86.0 * math.cos(ang_t), 86.0 * math.sin(ang_t), 51.2)
        tgt_t = _tw(46.0 * math.cos(ang_t), 56.0 * math.sin(ang_t), 69.5)
        _spawn_arena_light(
            f"SPB_Gazprom_Arena_TrussBlueLight_{idx_t + 1:02d}", "SPOT", pos_t, tgt_t,
            color=(0.015, 0.16, 1.0),
            keyframes=((1, 0.0), (1265, 0.0), (1310, 18_000.0), (1355, 42_000.0), (1440, 42_000.0)),
            spot_deg=82.0, spot_blend=0.68, soft_r=1.8,
        )

    # 3) 16 Exterior Grazing Royal-Blue SPOT Uplights raking UP the metallic hull cassettes & corrugated soffit (ref_04/04b!)
    for idx_h in range(16):
        ang_h = 2.0 * math.pi * idx_h / 16.0
        pos_h = _tw(141.2 * math.cos(ang_h), 141.2 * math.sin(ang_h), 15.4)
        tgt_h = _tw(126.5 * math.cos(ang_h), 126.5 * math.sin(ang_h), 44.5)
        _spawn_arena_light(
            f"SPB_Gazprom_Arena_HullBlueSpot_{idx_h + 1:02d}", "SPOT", pos_h, tgt_h,
            color=(0.010, 0.17, 1.0),
            keyframes=((1, 0.0), (1265, 0.0), (1310, 42_000.0), (1355, 95_000.0), (1440, 95_000.0)),
            spot_deg=92.0, spot_blend=0.72, soft_r=2.2,
        )

    # 4) 8 Exterior Needle Mast Royal-Blue SPOT Uplights grazing up all 8 white conical spires (ref_04!)
    mast_angles_l = (-57.0, -22.0, 22.0, 57.0, 123.0, 158.0, -158.0, -123.0)
    for idx_m, m_deg in enumerate(mast_angles_l, start=1):
        ang_m = math.radians(m_deg)
        pos_m = _tw(115.2 * math.cos(ang_m), 115.2 * math.sin(ang_m), 62.5)
        tgt_m = _tw(86.0 * math.cos(ang_m), 86.0 * math.sin(ang_m), 104.0)
        _spawn_arena_light(
            f"SPB_Gazprom_Arena_MastBlueSpot_{idx_m:02d}", "SPOT", pos_m, tgt_m,
            color=(0.04, 0.34, 1.0),
            keyframes=((1, 0.0), (1265, 0.0), (1310, 28_000.0), (1355, 65_000.0), (1440, 65_000.0)),
            spot_deg=40.0, spot_blend=0.55, soft_r=1.0,
        )

    # 5) 12 Warm-Gold 2700K Concourse & Kirov Approach POINT Lamps contrasting the royal-blue hull (ref_04/04b!)
    warm_pts = [
        (146.5 * math.cos(2.0 * math.pi * k / 8.0), 146.5 * math.sin(2.0 * math.pi * k / 8.0), 18.2)
        for k in range(8)
    ] + [
        (194.0, 38.0, 6.8), (194.0, -38.0, 6.8),
        (238.0, 52.0, 6.8), (238.0, -52.0, 6.8),
    ]
    for idx_w, (wu, wv, wz) in enumerate(warm_pts, start=1):
        _spawn_arena_light(
            f"SPB_Gazprom_Arena_WarmLamp_{idx_w:02d}", "POINT", _tw(wu, wv, wz), None,
            color=(1.0, 0.66, 0.28),
            keyframes=((1, 0.0), (1265, 0.0), (1310, 3_500.0), (1355, 8_200.0), (1440, 8_200.0)),
            soft_r=0.85,
        )

    return lights

def _build_krestovsky_ground_surfacing(parent_col, mats, z_sampler=None):
    """
    Sprint 25 — Flagship 3D Real Ground Surfacing for Krestovsky Island around Gazprom Arena
    (`SPB_Krestovsky_Ground_Surfacing`, calibrated against ref_00, ref_03b & ref_02b; 0 TEX_IMAGE, 0 None):
      1. Grand Banded Granite Kirov Square & Victory Park Central Alley (`Батарейная дорога`,
         u=+186..+448m, v=-116..+116m): light/dark granite plaza, 6 curbed manicured green parterre
         lawns w/ clipped hedges, central octagonal Kirov Monument Plaza (u=+286m, v=0), boulevard
         lamps & Victory Park woodland tree borders (0 trees on stairs/pavilions/plaza).
      2. Concentric Ring Dark SMA Asphalt Boulevards (`Футбольная аллея` & `Северная/Южная дорога`)
         w/ raised granite curbs & white lane dashes, continuous West Crescent dark-asphalt circulation
         apron under all 7 parking bays + 2 spiral ramps (X>=2110m clear of ZSD) w/ curbed green
         landscaped divider islands, and paved Yakhtenny Bridge South Arrival Plaza.
      3. Continuous Krestovsky Armored Concrete/Sheet-Pile Seawall Embankment (`Z=-1.8..+1.85m`)
         w/ vertical buttress ribs, granite coping, 14m waterfront granite walkway, safety railing,
         boulder riprap toe, lamps, and Metro «Зенит» / «Флагшток» waterfront apron.
    """
    gx, gy = GAZPROM_ARENA_CENTER
    z_base = max(0.35, _ground_z_at(gx, gy, z_sampler))
    z_surf = max(0.72, z_base + 0.34)  # Cleanly above 5km z16 / 32km regional terrain (<=0.36m) -> ZERO poke-through!
    yaw_e = math.radians(-5.5)
    ce, se = math.cos(yaw_e), math.sin(yaw_e)

    def to_world(u, v, z):
        return (gx + u * ce - v * se, gy + u * se + v * ce, z)

    def p_world(r, ang_loc, z):
        return to_world(r * math.cos(ang_loc), r * math.sin(ang_loc), z)

    mat_gran_lt = _resolve_mat(
        mats, ("promenade_granite", "lakhta_plaza_granite_radial", "park300_granite_warm", "granite_light", "concrete_light"),
        "Krestovsky_Fallback_GraniteLight", base_color=(0.64, 0.62, 0.59, 1.0), roughness=0.58,
    )
    mat_gran_dk = _resolve_mat(
        mats, ("lakhta_waterfront_granite", "granite_dark", "seawall_granite"),
        "Krestovsky_Fallback_GraniteDark", base_color=(0.24, 0.24, 0.25, 1.0), roughness=0.54,
    )
    mat_asphalt = _resolve_mat(
        mats, ("road_asphalt", "asphalt_road", "asphalt"),
        "Krestovsky_Fallback_Asphalt", base_color=(0.14, 0.15, 0.17, 1.0), roughness=0.72,
    )
    mat_lawn = _resolve_mat(
        mats, ("promenade_lawn", "park_grass", "grass_lawn"),
        "Krestovsky_Fallback_Turf", base_color=(0.14, 0.34, 0.11, 1.0), roughness=0.86,
    )
    mat_hedge = _resolve_mat(
        mats, ("baltic_pine_foliage", "tree_pine", "park_grass"),
        "Krestovsky_Fallback_Hedge", base_color=(0.05, 0.16, 0.05, 1.0), roughness=0.84,
    )
    mat_concrete = _resolve_mat(
        mats, ("concrete_light", "stone_light"),
        "Krestovsky_Fallback_Concrete", base_color=(0.68, 0.68, 0.66, 1.0), roughness=0.72,
    )
    mat_line = _resolve_mat(
        mats, ("road_marking_white", "concrete_light"),
        "Krestovsky_Fallback_RoadLine", base_color=(0.93, 0.94, 0.92, 1.0), roughness=0.52,
    )
    mat_iron = _resolve_mat(
        mats, ("metal_dark", "mullion_dark", "mullion"),
        "Krestovsky_Fallback_Iron", base_color=(0.12, 0.13, 0.15, 1.0), metallic=0.72, roughness=0.36,
    )
    mat_lamp = _resolve_mat(
        mats, ("street_lamp_warm", "window_warm"),
        "Krestovsky_Fallback_Lamp", base_color=(1.0, 0.84, 0.56, 1.0), roughness=0.22,
        emission_color=(1.0, 0.78, 0.42, 1.0), emission_strength=8.0,
    )
    mat_bronze = _resolve_mat(
        mats, ("bronze_dark", "metal_dark"),
        "Krestovsky_Fallback_Bronze", base_color=(0.24, 0.19, 0.13, 1.0), metallic=0.84, roughness=0.34,
    )
    mat_pine = _resolve_mat(
        mats, ("baltic_pine_foliage", "tree_pine"),
        "Krestovsky_Fallback_Pine", base_color=(0.05, 0.15, 0.05, 1.0), roughness=0.82,
    )
    mat_birch = _resolve_mat(
        mats, ("baltic_birch_foliage", "tree_birch"),
        "Krestovsky_Fallback_Birch", base_color=(0.11, 0.27, 0.06, 1.0), roughness=0.76,
    )
    mat_bark = _resolve_mat(
        mats, ("tree_trunk_bark", "tree_bark"),
        "Krestovsky_Fallback_Bark", base_color=(0.20, 0.14, 0.10, 1.0), roughness=0.88,
    )
    mat_kirov_bronze = _resolve_mat(
        mats, ("gazprom_kirov_bronze", "bronze_dark", "metal_dark"),
        "Krestovsky_Fallback_KirovBronze", base_color=(0.08, 0.07, 0.055, 1.0), metallic=0.86, roughness=0.34,
    )
    mat_kirov_granite = _resolve_mat(
        mats, ("gazprom_kirov_granite", "lakhta_waterfront_granite", "granite_dark"),
        "Krestovsky_Fallback_KirovGranite", base_color=(0.14, 0.145, 0.155, 1.0), metallic=0.04, roughness=0.22,
    )
    # Sprint 39 (Block D2) Victory Park & Krestovsky Coastal Seawall PBR Materials (0 TEX_IMAGE, ENV_01-clean fallbacks!)
    mat_fnt_gran = _resolve_mat(
        mats, ("victory_fountain_granite", "park300_rapakivi_granite", "station_granite_red"),
        "Krestovsky_Fallback_FntGranite", base_color=(0.28, 0.16, 0.14, 1.0), roughness=0.32,
    )
    mat_pond_w = _resolve_mat(
        mats, ("victory_pond_water", "park300_fountain_water", "gulf_water"),
        "Krestovsky_Fallback_PondWater", base_color=(0.04, 0.07, 0.06, 1.0), roughness=0.03,
    )
    mat_larsen = _resolve_mat(
        mats, ("krestovsky_larsen_oxide", "bronze_dark"),
        "Krestovsky_Fallback_LarsenOxide", base_color=(0.26, 0.07, 0.05, 1.0), metallic=0.55, roughness=0.56,
    )
    mat_sw_conc = _resolve_mat(
        mats, ("krestovsky_seawall_concrete", "concrete_slab", "concrete_light"),
        "Krestovsky_Fallback_SeawallConc", base_color=(0.36, 0.37, 0.34, 1.0), roughness=0.68,
    )
    mat_h_iron = _resolve_mat(
        mats, ("krestovsky_heritage_iron", "metal_dark", "mullion_dark"),
        "Krestovsky_Fallback_HeritageIron", base_color=(0.03, 0.035, 0.042, 1.0), metallic=0.82, roughness=0.34,
    )
    mat_l_globe = _resolve_mat(
        mats, ("krestovsky_lamp_globe", "street_lamp_warm"),
        "Krestovsky_Fallback_LampGlobe", base_color=(0.88, 0.84, 0.72, 1.0), roughness=0.22,
        emission_color=(1.0, 0.80, 0.45, 1.0), emission_strength=0.60,
    )
    mat_spray = _resolve_mat(
        mats, ("park300_fountain_spray",),
        "Krestovsky_Fallback_FntSpray", base_color=(0.86, 0.94, 0.99, 1.0), roughness=0.14,
        emission_color=(0.80, 0.92, 1.0, 1.0), emission_strength=0.45,
    )
    mat_pale_asph = _resolve_mat(
        mats, ("road_asphalt", "krestovsky_seawall_concrete", "concrete_slab"),
        "Krestovsky_Fallback_PaleAsph", base_color=(0.24, 0.25, 0.27, 1.0), roughness=0.78,
    )
    mat_wood = _resolve_mat(
        mats, ("visitor_wood_slat", "cottage_wall_wood"),
        "Krestovsky_Fallback_Timber", base_color=(0.32, 0.20, 0.10, 1.0), roughness=0.68,
    )
    mat_sign_blue = _resolve_mat(
        mats, ("metro_spb_logo_blue", "gazprom_sign_blue"),
        "Krestovsky_Fallback_SignBlue", base_color=(0.04, 0.22, 0.62, 1.0), roughness=0.30,
    )
    mat_steel = _resolve_mat(
        mats, ("stainless_steel", "lakhta_plaza_light_grey_porcelain"),
        "Krestovsky_Fallback_NozzleSteel", base_color=(0.62, 0.64, 0.67, 1.0), metallic=0.82, roughness=0.26,
    )
    mat_white_stone = _resolve_mat(
        mats, ("victory_rotunda_plaster", "concrete_light"),
        "Krestovsky_Fallback_WhiteStone", base_color=(0.68, 0.67, 0.63, 1.0), roughness=0.52,
    )

    M_GL = 0
    M_GD = 1
    M_ASPH = 2
    M_LAWN = 3
    M_HEDGE = 4
    M_CONC = 5
    M_LINE = 6
    M_IRON = 7
    M_LAMP = 8
    M_BRONZE = 9
    M_PINE = 10
    M_BIRCH = 11
    M_BARK = 12
    M_KBRONZE = 13
    M_KGRAN = 14
    M_FNT_GRAN = 15
    M_POND_W = 16
    M_LARSEN = 17
    M_SW_CONC = 18
    M_H_IRON = 19
    M_L_GLOBE = 20
    M_SPRAY = 21
    M_PALE_ASPH = 22
    M_WOOD = 23
    M_SIGN_BLUE = 24
    M_STEEL = 25
    M_WHITE_STONE = 26

    bm = bmesh.new()

    def _add_arc_ribbon(r_in, r_out, deg0, deg1, n_seg, z_top, z_bot, mat_idx, x_clamp_min=None, r_out_end_taper=None):
        """Sweeps a clean annular ground/road ribbon around Arena center with optional West X clamp & end taper."""
        rings_in_t, rings_out_t = [], []
        rings_in_b, rings_out_b = [], []
        for i in range(n_seg + 1):
            frac = i / n_seg
            a = math.radians(deg0 + (deg1 - deg0) * frac)
            ro_cur = r_out
            if r_out_end_taper is not None and frac > 0.78:
                u_t = (frac - 0.78) / 0.22
                s_t = 0.5 - 0.5 * math.cos(math.pi * u_t)
                ro_cur = r_out + (r_out_end_taper - r_out) * s_t
            pi = p_world(r_in, a, z_top)
            po = p_world(ro_cur, a, z_top)
            if x_clamp_min is not None:
                if pi[0] < x_clamp_min:
                    pi = (x_clamp_min, pi[1], z_top)
                if po[0] < x_clamp_min:
                    po = (x_clamp_min, po[1], z_top)
            rings_in_t.append(bm.verts.new(pi))
            rings_out_t.append(bm.verts.new(po))
            rings_in_b.append(bm.verts.new((pi[0], pi[1], z_bot)))
            rings_out_b.append(bm.verts.new((po[0], po[1], z_bot)))
        for i in range(n_seg):
            for q in (
                (rings_in_t[i], rings_out_t[i], rings_out_t[i + 1], rings_in_t[i + 1]),
                (rings_out_b[i], rings_out_b[i + 1], rings_out_t[i + 1], rings_out_t[i]),
                (rings_in_t[i], rings_in_t[i + 1], rings_in_b[i + 1], rings_in_b[i]),
            ):
                try:
                    f = bm.faces.new(q)
                    f.material_index = mat_idx
                except ValueError:
                    pass

    # ==========================================================================
    # 1. GRAND BANDED GRANITE KIROV SQUARE & VICTORY PARK CENTRAL ALLEY
    #    (`Батарейная дорога`, u=+178..+448m, v=-118..+118m — arena_04, arena_02a)
    # ==========================================================================
    # Base light-granite ceremonial plaza cleanly meeting 45m East Grand Staircase & both Nikolsky Pavilions
    # Thick skirt down to -0.86m, top cleanly at z_surf + 0.02 (~0.74m -> ZERO terrain poke-through!)
    _add_box_prim(bm, to_world(314.0, 0.0, z_surf - 0.78), (270.0, 232.0, 1.60), yaw=yaw_e, mat_index=M_GL)
    # Geometric dark-granite ceremonial paving bands across Kirov Square & Central Alley
    for u_band in range(198, 444, 24):
        _add_box_prim(bm, to_world(float(u_band), 0.0, z_surf + 0.05), (2.2, 224.0, 0.04), yaw=yaw_e, mat_index=M_GD)
    for v_band in (-69.0, -16.0, 0.0, 16.0, 69.0):
        bw_v = 3.2 if abs(v_band) < 1.0 else 1.8
        _add_box_prim(bm, to_world(320.0, v_band, z_surf + 0.055), (252.0, bw_v, 0.04), yaw=yaw_e, mat_index=M_GD)

    # 6 Curbed Manicured Green Parterre Lawn Rectangles w/ raised granite curbs (h=0.26m) & clipped low hedges
    parterre_u_ranges = ((240.0, 272.0), (302.0, 350.0), (362.0, 434.0))
    for u0, u1 in parterre_u_ranges:
        uc = 0.5 * (u0 + u1)
        ul = u1 - u0
        for vsgn in (-1.0, 1.0):
            vc = vsgn * 42.0
            vw = 44.0
            # Raised light-granite perimeter curb frame (h=0.26m above granite plaza)
            _add_box_prim(bm, to_world(uc, vc, z_surf + 0.14), (ul + 1.8, vw + 1.8, 0.28), yaw=yaw_e, mat_index=M_GL)
            # Manicured Baltic mowed turf parterre lawn inside curb
            _add_box_prim(bm, to_world(uc, vc, z_surf + 0.20), (ul, vw, 0.20), yaw=yaw_e, mat_index=M_LAWN)
            # Crisp clipped dark-green boxwood hedge border inset 1.4m inside curb
            for su in (-1.0, 1.0):
                _add_box_prim(bm, to_world(uc + su * (ul * 0.5 - 1.4), vc, z_surf + 0.55),
                              (0.95, vw - 2.6, 0.62), yaw=yaw_e, mat_index=M_HEDGE)
            for sv in (-1.0, 1.0):
                _add_box_prim(bm, to_world(uc, vc + sv * (vw * 0.5 - 1.4), z_surf + 0.55),
                              (ul - 2.6, 0.95, 0.62), yaw=yaw_e, mat_index=M_HEDGE)

    # Central Octagonal Kirov Monument Plaza (u=+286m, v=0) w/ 3-stepped dais, bronze-granite monument & 8 lamps
    km_x, km_y, _ = to_world(286.0, 0.0, z_surf)
    _add_disc_prism(bm, km_x, km_y, 19.5, 19.5, z_surf - 0.1, z_surf + 0.18, segments=8, mat_side=M_GD, mat_top=M_GD)
    _add_disc_prism(bm, km_x, km_y, 14.5, 14.5, z_surf + 0.18, z_surf + 0.42, segments=8, mat_side=M_GL, mat_top=M_GL)
    _add_disc_prism(bm, km_x, km_y, 8.0, 7.6, z_surf + 0.42, z_surf + 0.72, segments=8, mat_side=M_GD, mat_top=M_GD)
    # Sprint 30 Authentic 1950 Leningrad S.M. Kirov Monument (V.B. Pinchuk):
    # Classical stepped Baltic dark-granite pedestal + sculpted patinated bronze standing figure facing East (+u)!
    def _km_p(du_k, dv_k, dz_k):
        return (km_x + du_k * ce - dv_k * se, km_y + du_k * se + dv_k * ce, z_surf + dz_k)

    # 1) Classical stepped polished dark Baltic granite pedestal (Z = 0.72 .. 6.85m)
    _add_box_prim(bm, _km_p(0.0, 0.0, 1.08), (5.4, 5.4, 0.72), yaw=yaw_e, mat_index=M_KGRAN)
    _add_box_prim(bm, _km_p(0.0, 0.0, 1.72), (4.5, 4.5, 0.56), yaw=yaw_e, mat_index=M_KGRAN)
    _add_box_prim(bm, _km_p(0.0, 0.0, 2.22), (3.7, 3.5, 0.44), yaw=yaw_e, mat_index=M_KGRAN)
    # Tall slightly-tapered monolithic granite shaft (3.1x2.9m -> 2.55x2.35m)
    _add_box_prim(bm, _km_p(0.0, 0.0, 3.55), (3.05, 2.85, 2.24), yaw=yaw_e, mat_index=M_KGRAN)
    _add_box_prim(bm, _km_p(0.0, 0.0, 5.38), (2.68, 2.48, 1.48), yaw=yaw_e, mat_index=M_KGRAN)
    # Recessed bronze dedication plaque on East front face (+u)
    _add_box_prim(bm, _km_p(1.56, 0.0, 4.15), (0.14, 1.85, 1.35), yaw=yaw_e, mat_index=M_KBRONZE)
    # Molded overhanging granite cornice cap + upper bronze statue plinth
    _add_box_prim(bm, _km_p(0.0, 0.0, 6.32), (3.18, 2.98, 0.44), yaw=yaw_e, mat_index=M_KGRAN)
    _add_box_prim(bm, _km_p(0.0, 0.0, 6.72), (2.25, 2.05, 0.36), yaw=yaw_e, mat_index=M_KGRAN)

    # 2) Multi-part Sculpted Patinated Bronze Standing Statue of S.M. Kirov (Z = 6.90 .. 12.15m, facing +u East!)
    _add_box_prim(bm, _km_p(0.0, 0.0, 7.04), (1.72, 1.48, 0.28), yaw=yaw_e, mat_index=M_KBRONZE)
    # Striding bronze boots & legs (left leg slightly forward in dynamic orator stance)
    _add_strut(bm, _km_p(0.22, 0.28, 7.16), _km_p(0.14, 0.24, 8.38), radius=0.22, r_top=0.20, segments=10, mat_index=M_KBRONZE, smooth=True)
    _add_strut(bm, _km_p(-0.18, -0.26, 7.16), _km_p(-0.10, -0.22, 8.38), radius=0.22, r_top=0.20, segments=10, mat_index=M_KBRONZE, smooth=True)
    # Flaring sculpted greatcoat hem, waist & broad chest/shoulders
    _add_strut(bm, _km_p(-0.04, 0.0, 8.12), _km_p(-0.02, 0.0, 9.42), radius=0.72, r_top=0.52, segments=14, mat_index=M_KBRONZE, smooth=True)
    _add_strut(bm, _km_p(-0.02, 0.0, 9.35), _km_p(0.04, 0.0, 10.78), radius=0.52, r_top=0.66, segments=14, mat_index=M_KBRONZE, smooth=True)
    # Sculpted shoulder mantle & flowing rear greatcoat drape
    _add_box_prim(bm, _km_p(0.02, 0.0, 10.62), (0.82, 1.46, 0.56), yaw=yaw_e, mat_index=M_KBRONZE)
    _add_strut(bm, _km_p(-0.32, 0.0, 8.05), _km_p(-0.24, 0.0, 10.35), radius=0.58, r_top=0.38, segments=10, mat_index=M_KBRONZE, smooth=True)
    # Left arm bent across chest holding greatcoat lapel/cap
    _add_strut(bm, _km_p(0.02, 0.68, 10.58), _km_p(0.18, 0.72, 9.75), radius=0.20, r_top=0.17, segments=8, mat_index=M_KBRONZE, smooth=True)
    _add_strut(bm, _km_p(0.18, 0.72, 9.75), _km_p(0.42, 0.28, 9.95), radius=0.16, r_top=0.13, segments=8, mat_index=M_KBRONZE, smooth=True)
    # Right arm extended forward & out to the side in Kirov's famous energetic orator gesture pointing East!
    _add_strut(bm, _km_p(0.06, -0.68, 10.60), _km_p(0.62, -1.08, 10.92), radius=0.19, r_top=0.16, segments=8, mat_index=M_KBRONZE, smooth=True)
    _add_strut(bm, _km_p(0.62, -1.08, 10.92), _km_p(1.22, -1.36, 11.32), radius=0.15, r_top=0.10, segments=8, mat_index=M_KBRONZE, smooth=True)
    # Upturned greatcoat collar, neck & sculpted bronze head facing East
    _add_strut(bm, _km_p(0.05, 0.0, 10.82), _km_p(0.08, 0.0, 11.18), radius=0.28, r_top=0.22, segments=10, mat_index=M_KBRONZE, smooth=True)
    _add_strut(bm, _km_p(0.09, 0.0, 11.15), _km_p(0.11, 0.0, 11.62), radius=0.26, r_top=0.32, segments=12, mat_index=M_KBRONZE, smooth=True)
    _add_strut(bm, _km_p(0.11, 0.0, 11.62), _km_p(0.10, 0.0, 12.04), radius=0.32, r_top=0.16, segments=12, mat_index=M_KBRONZE, smooth=True)
    # Sprint 39 Authentic St. Petersburg 3-Globe Heritage Candelabra Lamps, Park Benches & Stone Planters around Kirov Plaza (ref_d2_02!)
    for li in range(8):
        ang_l = yaw_e + 2.0 * math.pi * li / 8.0 + math.pi / 8.0
        lx = km_x + 17.5 * math.cos(ang_l)
        ly = km_y + 17.5 * math.sin(ang_l)
        _add_spb_3globe_lamp(bm, lx, ly, z_surf + 0.18, yaw=ang_l + math.pi * 0.5, pole_h=6.0, mat_iron=M_H_IRON, mat_globe=M_L_GLOBE)
        if li % 2 == 0:
            bx_k = km_x + 15.8 * math.cos(ang_l)
            by_k = km_y + 15.8 * math.sin(ang_l)
            _add_spb_park_bench(bm, bx_k, by_k, z_surf + 0.18, yaw=ang_l + math.pi * 0.5, mat_iron=M_H_IRON, mat_wood=M_WOOD)
            _add_box_prim(bm, (km_x + 16.4 * math.cos(ang_l + 0.22), km_y + 16.4 * math.sin(ang_l + 0.22), z_surf + 0.44), (0.85, 0.85, 0.52), yaw=ang_l, mat_index=M_WHITE_STONE)

    # Outer Kirov Square Heritage 3-Globe Lamps (v = +-67.5m, u = 236..436m)
    for u_lp in range(236, 440, 32):
        if 268 <= u_lp <= 304:
            continue
        for v_lp in (-67.5, 67.5):
            lx, ly, _ = to_world(float(u_lp), v_lp, z_surf)
            _add_spb_3globe_lamp(bm, lx, ly, z_surf + 0.08, yaw=yaw_e, pole_h=5.8, mat_iron=M_H_IRON, mat_globe=M_L_GLOBE)

    # ==========================================================================
    # 1B. SPRINT 39 (BLOCK D2) БАТАРЕЙНАЯ ДОРОГА / ЦЕНТРАЛЬНАЯ АЛЛЕЯ &
    #     ФОНТАННАЯ ПЛОЩАДЬ (ref_d2_01, ref_d2_02, ref_d2_03; strictly |v| <= 75m!)
    # ==========================================================================
    # Full manicured Victory Park turf bed extending smoothly east from Kirov Square (u=+444..+660m, |v|<=72m)
    _add_box_prim(bm, to_world(552.0, 0.0, z_surf - 0.78), (218.0, 144.0, 1.62), yaw=yaw_e, mat_index=M_LAWN)

    # 1) Sun-Faded Pale-Grey Asphalt Promenade (`Батарейная дорога`, |v| <= 12.2m) w/ Crisp White Bike-Lane Stripe (ref_d2_01!)
    #    West segment (u=+308..+520m) meets Fountain Plaza R=42m cleanly; East segment continues (u=+600..+658m)
    for u0_a, u1_a in ((308.0, 520.0), (600.0, 658.0)):
        uc_a = 0.5 * (u0_a + u1_a)
        ul_a = u1_a - u0_a
        # Pale sun-faded weathered asphalt carriageway cleanly proud of Kirov granite & park turf (z_top = z_surf + 0.12m)
        _add_box_prim(bm, to_world(uc_a, 0.0, z_surf - 0.16), (ul_a, 24.4, 0.56), yaw=yaw_e, mat_index=M_PALE_ASPH)
        # Raised light-granite promenade curbs flanking both sides (|v| = 12.55m)
        for vsgn in (-1.0, 1.0):
            _add_box_prim(bm, to_world(uc_a, vsgn * 12.55, z_surf + 0.12), (ul_a, 0.70, 0.24), yaw=yaw_e, mat_index=M_GL)
            # Clipped dark-green Victory Park boxwood hedges bordering the promenade (|v| = 14.3m, ref_d2_01!)
            _add_box_prim(bm, to_world(uc_a, vsgn * 14.35, z_surf + 0.56), (ul_a - 2.0, 1.25, 0.96), yaw=yaw_e, mat_index=M_HEDGE)
        # Crisp white painted bike-lane stripe along right/north side (v = +7.4m solid + v = +9.8m dashed ticks, ref_d2_01!)
        _add_box_prim(bm, to_world(uc_a, 7.4, z_surf + 0.132), (ul_a - 1.5, 0.20, 0.025), yaw=yaw_e, mat_index=M_LINE)
        u_dk = u0_a + 3.0
        while u_dk < u1_a - 3.0:
            _add_box_prim(bm, to_world(u_dk, 9.8, z_surf + 0.132), (2.4, 0.14, 0.025), yaw=yaw_e, mat_index=M_LINE)
            u_dk += 6.0

    # Ornate Fluted Cast-Iron 3-Globe Heritage Lampposts & Timber-Slatted Park Benches lining Batareynaya Alley (ref_d2_01/02!)
    alley_lamp_us = list(range(314, 514, 24)) + [608, 632, 652]
    for u_lp in alley_lamp_us:
        for vsgn in (-1.0, 1.0):
            lx, ly, _ = to_world(float(u_lp), vsgn * 13.35, z_surf)
            _add_spb_3globe_lamp(bm, lx, ly, z_surf + 0.12, yaw=yaw_e + math.pi * 0.5, pole_h=5.8, mat_iron=M_H_IRON, mat_globe=M_L_GLOBE)
            # Park bench tucked between lampposts facing inward toward the promenade
            if u_lp < 502 or (608 <= u_lp <= 632):
                bx_a, by_a, _ = to_world(float(u_lp) + 12.0, vsgn * 12.95, z_surf)
                _add_spb_park_bench(bm, bx_a, by_a, z_surf + 0.12, yaw=yaw_e + (math.pi if vsgn > 0 else 0.0), mat_iron=M_H_IRON, mat_wood=M_WOOD)

    # Towering Twin Double Rows of Mature Branching St. Petersburg Lindens forming the Iconic Green Cathedral Tunnel (ref_d2_01!)
    # Strictly inside |v| <= 70m (ZERO clay spheres, ZERO encroachment on |v| >= 85m Victory Park ponds!)
    for u0_t, u1_t in ((314.0, 512.0), (608.0, 654.0)):
        u_cur = u0_t
        idx_lt = 0
        while u_cur <= u1_t:
            for vsgn in (-1.0, 1.0):
                # Row 1 (Inner Cathedral Tunnel Row, |v| = 17.6m)
                tx1, ty1, _ = to_world(u_cur, vsgn * 17.6, z_surf)
                _add_spb_linden_tree(bm, tx1, ty1, z_surf + 0.08, _det_hash(u_cur, vsgn * 17.6, salt=451 + idx_lt), mat_leaf=M_BIRCH, mat_bark=M_BARK, tall=True)
                # Row 2 (Outer Staggered Canopy Row, |v| = 27.6m)
                u_r2 = u_cur + (6.8 if (idx_lt % 2 == 0) else 2.2)
                if u_r2 <= u1_t:
                    tx2, ty2, _ = to_world(u_r2, vsgn * 27.6, z_surf)
                    _add_spb_linden_tree(bm, tx2, ty2, z_surf + 0.08, _det_hash(u_r2, vsgn * 27.6, salt=461 + idx_lt), mat_leaf=M_BIRCH, mat_bark=M_BARK, tall=True)
                # Victory Park woodland backing belt (|v| in [42..68m], strictly <= 70m!)
                if idx_lt % 2 == 0 and u_cur >= 446.0:
                    for v_bk in (45.0, 62.0):
                        tx3, ty3, _ = to_world(u_cur + (v_bk - 50.0) * 0.25, vsgn * v_bk, z_surf)
                        sd3 = _det_hash(u_cur, vsgn * v_bk, salt=471)
                        if sd3 > 0.55:
                            _add_blue_spruce_tree(bm, tx3, ty3, z_surf + 0.06, sd3, mat_spruce=M_PINE, mat_bark=M_BARK)
                        else:
                            _add_spb_linden_tree(bm, tx3, ty3, z_surf + 0.06, sd3, mat_leaf=M_BIRCH, mat_bark=M_BARK, tall=False)
            u_cur += 14.0
            idx_lt += 1

    # 2) ФОНТАННАЯ ПЛОЩАДЬ — Central Circular Fountain Plaza (u = +560.0m, v = 0.0m, R = 42m, ref_d2_03!)
    fc_x, fc_y, _ = to_world(560.0, 0.0, z_surf)
    # Broad circular sun-faded paved plaza (R = 42.0m) w/ inlaid concentric granite paving rings
    _add_disc_prism(bm, fc_x, fc_y, 42.0, 42.0, z_surf - 0.30, z_surf + 0.13, segments=48, mat_side=M_GL, mat_top=M_PALE_ASPH)
    for r_ring, rw_ring, m_ring in ((23.0, 0.75, M_GL), (34.8, 0.90, M_GD), (41.2, 0.85, M_GL)):
        for si_r in range(48):
            a0_r = 2.0 * math.pi * si_r / 48.0
            a1_r = 2.0 * math.pi * (si_r + 1) / 48.0
            am_r = 0.5 * (a0_r + a1_r)
            seg_r = 2.0 * r_ring * math.sin(math.pi / 48.0) + 0.06
            _add_box_prim(bm, (fc_x + r_ring * math.cos(am_r), fc_y + r_ring * math.sin(am_r), z_surf + 0.136), (seg_r, rw_ring, 0.024), yaw=am_r + math.pi * 0.5, mat_index=m_ring)
    # Raised granite perimeter plaza curb (R = 42.2..43.0m) w/ clean open approach portals at W/E/N/S
    for si_c in range(48):
        a_loc = 2.0 * math.pi * (si_c + 0.5) / 48.0
        # Leave clean open portals along Batareynaya Alley (0 & pi) and transverse Victory Park paths (+-pi/2)
        if any(abs(math.atan2(math.sin(a_loc - pa), math.cos(a_loc - pa))) < 0.28 for pa in (0.0, math.pi, 0.5 * math.pi, -0.5 * math.pi)):
            continue
        aw_c = yaw_e + a_loc
        seg_c = 2.0 * 42.5 * math.sin(math.pi / 48.0) + 0.08
        _add_box_prim(bm, (fc_x + 42.5 * math.cos(aw_c), fc_y + 42.5 * math.sin(aw_c), z_surf + 0.18), (seg_c, 0.85, 0.24), yaw=aw_c + math.pi * 0.5, mat_index=M_GL)
    # Short North/South transverse radial asphalt walkways leaving Fountain Plaza cleanly toward Victory Park ponds (|v|<=70m)
    for vsgn in (-1.0, 1.0):
        _add_box_prim(bm, to_world(560.0, vsgn * 56.0, z_surf - 0.16), (11.5, 29.0, 0.56), yaw=yaw_e, mat_index=M_PALE_ASPH)

    # 28m-Diameter Warm Red-Brown Karelian Granite Circular Fountain Basin (`victory_fountain_granite`, R = 14.0m, ref_d2_03!)
    _add_disc_prism(bm, fc_x, fc_y, 14.75, 14.65, z_surf + 0.06, z_surf + 0.34, segments=48, mat_side=M_FNT_GRAN, mat_top=M_FNT_GRAN)
    # Hollow honed Karelian granite basin wall (R_in=13.15m .. R_out=13.98m, Z=z_surf+0.34..+1.16m) + rounded coping lip
    n_fnt = 48
    for i_f in range(n_fnt):
        a0_f = 2.0 * math.pi * i_f / n_fnt
        a1_f = 2.0 * math.pi * (i_f + 1) / n_fnt
        am_f = 0.5 * (a0_f + a1_f)
        seg_f = 2.0 * 13.65 * math.sin(math.pi / n_fnt) + 0.08
        _add_box_prim(bm, (fc_x + 13.56 * math.cos(am_f), fc_y + 13.56 * math.sin(am_f), z_surf + 0.75), (seg_f, 0.84, 0.84), yaw=am_f + math.pi * 0.5, mat_index=M_FNT_GRAN)
        _add_box_prim(bm, (fc_x + 13.62 * math.cos(am_f), fc_y + 13.62 * math.sin(am_f), z_surf + 1.22), (seg_f + 0.04, 1.08, 0.18), yaw=am_f + math.pi * 0.5, mat_index=M_FNT_GRAN)
    # Calm mirror-reflective fountain basin pool (`victory_pond_water`, Z = z_surf + 0.96m)
    _add_disc_prism(bm, fc_x, fc_y, 13.24, 13.24, z_surf + 0.36, z_surf + 0.96, segments=48, mat_side=M_POND_W, mat_top=M_POND_W)

    # Radial Stainless-Steel Finned Central Nozzle Drum (`ref_d2_03`)
    _add_disc_prism(bm, fc_x, fc_y, 2.25, 1.85, z_surf + 0.82, z_surf + 1.98, segments=16, mat_side=M_STEEL, mat_top=M_STEEL)
    for fi_n in range(24):
        an_f = 2.0 * math.pi * fi_n / 24.0
        _add_box_prim(
            bm,
            (fc_x + 2.45 * math.cos(an_f), fc_y + 2.45 * math.sin(an_f), z_surf + 1.48),
            (2.10, 0.14, 1.18), yaw=an_f, mat_index=M_STEEL,
        )

    # Airy Translucent Droplet Central Plume + Arched Perimeter Water Spray Rings (`park300_fountain_spray`, ZERO solid opaque white cones!)
    # a) Soaring central multi-filament plume (16 staggered slim water filaments + 52 feathery translucent mist-droplet wisps reaching h=15.8m!)
    for ji in range(16):
        aj = 2.0 * math.pi * ji / 16.0
        rj = 0.22 if ji < 4 else (0.72 if ji < 10 else 1.28)
        hj = (15.6 - 0.5 * (ji % 3)) if ji < 4 else ((13.4 - 0.9 * (ji % 3)) if ji < 10 else (10.2 - 0.8 * (ji % 3)))
        jx0, jy0 = fc_x + rj * math.cos(aj), fc_y + rj * math.sin(aj)
        # 4-stage widening slender translucent filament jet
        for st_j in range(4):
            f0, f1 = st_j / 4.0, (st_j + 1) / 4.0
            r_lo = 0.045 + 0.075 * f0
            r_hi = 0.045 + 0.085 * f1
            _add_strut(
                bm,
                (jx0 + 0.12 * f0 * math.cos(aj), jy0 + 0.12 * f0 * math.sin(aj), z_surf + 1.95 + hj * f0),
                (jx0 + 0.18 * f1 * math.cos(aj), jy0 + 0.18 * f1 * math.sin(aj), z_surf + 1.95 + hj * f1),
                radius=r_lo, r_top=r_hi, segments=5, mat_index=M_SPRAY,
            )
    # Feathery wispy sunlit mist-droplet plumes around central column (tapering into crisp airy spire tip like ref_d2_03!)
    for mi in range(52):
        frac_m = mi / 51.0
        z_m = z_surf + 2.4 + frac_m * 13.6
        r_env = 1.65 * (1.0 - 0.72 * (frac_m ** 1.25))
        a_m = mi * 2.399963  # golden angle for organic airy spiral distribution
        rm_pos = r_env * (0.25 + 0.70 * _det_hash(mi, 1.7, salt=481))
        sp_m = 0.72 + 0.78 * (1.0 - 0.65 * frac_m)
        _add_leaf_bough_spray(
            bm, fc_x + rm_pos * math.cos(a_m), fc_y + rm_pos * math.sin(a_m), z_m,
            span=sp_m, depth_r=sp_m * 0.75, height_r=sp_m * 1.45,
            yaw=a_m, tilt=0.68, mat_index=M_SPRAY, seed=mi * 0.37,
        )
    # b) 32 Graceful Parabolic Arched Outward Spray Jets + 32 Peripheral Vertical Crown Jets + Splash Mist Ring (ref_d2_03!)
    for ki in range(32):
        ak = 2.0 * math.pi * ki / 32.0
        ca_k, sa_k = math.cos(ak), math.sin(ak)
        r_start = 3.15
        r_end = 9.4 + 1.45 * (ki % 3) * 0.5
        h_peak = 3.6 + 1.25 * ((ki + 1) % 3) * 0.5
        n_arc = 7
        for si_a in range(n_arc):
            t0, t1 = si_a / n_arc, (si_a + 1) / n_arc
            rr0 = r_start + (r_end - r_start) * t0
            rr1 = r_start + (r_end - r_start) * t1
            zz0 = z_surf + 1.02 + 4.0 * h_peak * t0 * (1.0 - t0) + 0.85 * (1.0 - t0)
            zz1 = z_surf + 1.02 + 4.0 * h_peak * t1 * (1.0 - t1) + 0.85 * (1.0 - t1)
            _add_strut(
                bm,
                (fc_x + rr0 * ca_k, fc_y + rr0 * sa_k, zz0),
                (fc_x + rr1 * ca_k, fc_y + rr1 * sa_k, zz1),
                radius=0.042 + 0.028 * t0, r_top=0.042 + 0.032 * t1, segments=4, mat_index=M_SPRAY,
            )
        # Peripheral vertical crown jet + airy mist crest at outer ring (R = 10.9m)
        ak2 = ak + math.pi / 32.0
        r_cr = 10.85
        h_cr = 2.6 + 2.3 * ((ki * 5) % 4) / 3.0
        cx_k, cy_k = fc_x + r_cr * math.cos(ak2), fc_y + r_cr * math.sin(ak2)
        _add_strut(bm, (cx_k, cy_k, z_surf + 0.96), (cx_k, cy_k, z_surf + 0.96 + h_cr), radius=0.045, r_top=0.082, segments=4, mat_index=M_SPRAY)
        if ki % 2 == 0:
            _add_leaf_bough_spray(bm, cx_k, cy_k, z_surf + 0.96 + h_cr * 0.86, span=0.68, depth_r=0.58, height_r=0.95, yaw=ak2, tilt=0.55, mat_index=M_SPRAY, seed=ki * 0.41)
            _add_leaf_bough_spray(bm, fc_x + r_end * ca_k, fc_y + r_end * sa_k, z_surf + 1.15, span=0.72, depth_r=0.65, height_r=0.38, yaw=ak, tilt=0.15, mat_index=M_SPRAY, seed=ki * 0.53)

    # Blue Circular Russian Bike-Lane Signpost (4.4.1, ref_d2_03 left!) + 12 Heritage 3-Globe Lamps & 12 Park Benches around Fountain Plaza
    sg_x, sg_y, _ = to_world(523.5, 11.2, z_surf)
    _add_strut(bm, (sg_x, sg_y, z_surf + 0.12), (sg_x, sg_y, z_surf + 2.95), radius=0.042, segments=6, mat_index=M_STEEL)
    # True 16-segment circular blue bike-lane disc facing West down Batareynaya Alley (ref_d2_03!)
    r_sg_out, r_sg_in = 0.40, 0.35
    v_f_w = [bm.verts.new((sg_x - 0.03 * ce - r_sg_out * math.cos(2.0 * math.pi * k / 16.0) * se, sg_y - 0.03 * se + r_sg_out * math.cos(2.0 * math.pi * k / 16.0) * ce, z_surf + 2.72 + r_sg_out * math.sin(2.0 * math.pi * k / 16.0))) for k in range(16)]
    v_b_w = [bm.verts.new((sg_x + 0.03 * ce - r_sg_out * math.cos(2.0 * math.pi * k / 16.0) * se, sg_y + 0.03 * se + r_sg_out * math.cos(2.0 * math.pi * k / 16.0) * ce, z_surf + 2.72 + r_sg_out * math.sin(2.0 * math.pi * k / 16.0))) for k in range(16)]
    v_f_b = [bm.verts.new((sg_x - 0.042 * ce - r_sg_in * math.cos(2.0 * math.pi * k / 16.0) * se, sg_y - 0.042 * se + r_sg_in * math.cos(2.0 * math.pi * k / 16.0) * ce, z_surf + 2.72 + r_sg_in * math.sin(2.0 * math.pi * k / 16.0))) for k in range(16)]
    try:
        bm.faces.new(v_f_w).material_index = M_LINE
        bm.faces.new(list(reversed(v_b_w))).material_index = M_STEEL
        bm.faces.new(v_f_b).material_index = M_SIGN_BLUE
    except ValueError:
        pass
    for k in range(16):
        kn = (k + 1) % 16
        try:
            bm.faces.new((v_f_w[k], v_f_w[kn], v_b_w[kn], v_b_w[k])).material_index = M_LINE
        except ValueError:
            pass
    # Crisp white bicycle silhouette on the blue 4.4.1 sign face
    _add_box_prim(bm, (sg_x - 0.052 * ce, sg_y - 0.052 * se, z_surf + 2.73), (0.015, 0.36, 0.05), yaw=yaw_e, mat_index=M_LINE)
    for w_off in (-0.14, 0.14):
        _add_box_prim(bm, (sg_x - 0.052 * ce - w_off * se, sg_y - 0.052 * se + w_off * ce, z_surf + 2.63), (0.015, 0.14, 0.14), yaw=yaw_e, mat_index=M_LINE)
    for fi_l in range(16):
        a_loc = 2.0 * math.pi * fi_l / 16.0 + math.pi / 16.0
        if any(abs(math.atan2(math.sin(a_loc - pa), math.cos(a_loc - pa))) < 0.24 for pa in (0.0, math.pi, 0.5 * math.pi, -0.5 * math.pi)):
            continue
        aw_l = yaw_e + a_loc
        _add_spb_3globe_lamp(bm, fc_x + 37.2 * math.cos(aw_l), fc_y + 37.2 * math.sin(aw_l), z_surf + 0.13, yaw=aw_l + math.pi * 0.5, pole_h=5.8, mat_iron=M_H_IRON, mat_globe=M_L_GLOBE)
        _add_spb_park_bench(bm, fc_x + 34.4 * math.cos(aw_l), fc_y + 34.4 * math.sin(aw_l), z_surf + 0.13, yaw=aw_l + math.pi * 0.5, mat_iron=M_H_IRON, mat_wood=M_WOOD)

    # Lush Evergreen Blue Spruces & Mature Lindens Ringing Fountain Plaza (strictly R=47..67m & |v|<=70m, ref_d2_03!)
    for ti_f in range(36):
        a_loc = 2.0 * math.pi * ti_f / 36.0
        if any(abs(math.atan2(math.sin(a_loc - pa), math.cos(a_loc - pa))) < 0.22 for pa in (0.0, math.pi, 0.5 * math.pi, -0.5 * math.pi)):
            continue
        r_tf = 47.5 + 16.5 * _det_hash(ti_f, 3.1, salt=491)
        du_tf, dv_tf = r_tf * math.cos(a_loc), r_tf * math.sin(a_loc)
        if abs(dv_tf) > 69.5:
            continue  # Strictly stay inside our |v| <= 75m corridor!
        tx_f, ty_f, _ = to_world(560.0 + du_tf, dv_tf, z_surf)
        sd_f = _det_hash(tx_f, ty_f, salt=492)
        if ti_f % 2 == 0:
            _add_blue_spruce_tree(bm, tx_f, ty_f, z_surf + 0.06, sd_f, mat_spruce=M_PINE, mat_bark=M_BARK)
        else:
            _add_spb_linden_tree(bm, tx_f, ty_f, z_surf + 0.06, sd_f, mat_leaf=M_BIRCH, mat_bark=M_BARK, tall=True)

    # Kirov Square Flanking Woodland Border strictly inside our |v| <= 74m corridor (u in [+252..+432m], ZERO overlap w/ ponds!)
    for u_tr in range(252, 434, 18):
        for vsgn in (-1.0, 1.0):
            tx, ty, _ = to_world(float(u_tr), vsgn * 72.5, z_surf)
            zb_t = max(z_surf, _ground_z_at(tx, ty, z_sampler))
            sd_k = _det_hash(u_tr, vsgn * 72.5, salt=301)
            if sd_k > 0.50:
                _add_blue_spruce_tree(bm, tx, ty, zb_t, sd_k, mat_spruce=M_PINE, mat_bark=M_BARK)
            else:
                _add_spb_linden_tree(bm, tx, ty, zb_t, sd_k, mat_leaf=M_BIRCH, mat_bark=M_BARK, tall=False)

    # ==========================================================================
    # 2. CONCENTRIC RING DARK SMA ASPHALT BOULEVARDS (`Футбольная аллея` &
    #    `Северная/Южная дорога`), WEST 7-BAY CIRCULATION APRON & YAKHTENNY PLAZA
    # ==========================================================================
    # 2a) Inner Perimeter Dark SMA Asphalt Ring Boulevard (`Футбольная аллея`, R=188.5..205.5m)
    for deg0, deg1, n_s in ((24.0, 248.0, 56), (-68.0, -24.0, 14)):
        # Raised light-granite inner & outer curbs + dark SMA asphalt carriageway
        _add_arc_ribbon(188.0, 189.4, deg0, deg1, n_s, z_surf + 0.24, z_surf - 0.45, M_GL)
        _add_arc_ribbon(189.4, 204.8, deg0, deg1, n_s, z_surf + 0.08, z_surf - 0.45, M_ASPH)
        _add_arc_ribbon(204.8, 206.2, deg0, deg1, n_s, z_surf + 0.24, z_surf - 0.45, M_GL)
        # Crisp white dashed center lane stripe along R=197.1m
        for di in range(0, n_s, 2):
            a_m = math.radians(deg0 + (deg1 - deg0) * ((di + 0.5) / n_s))
            _add_box_prim(bm, p_world(197.1, a_m, z_surf + 0.11), (0.28, 4.2, 0.03),
                          yaw=yaw_e + a_m, mat_index=M_LINE)

    # 2b) Continuous West Crescent Dark SMA Asphalt Circulation Apron beneath all 7 parking bays & 2 spiral ramps
    #     Smoothly tapers on South end into Южная дорога (removing sharp jutting corner near South Pitch Bay!)
    _add_arc_ribbon(205.5, 266.0, 98.0, 242.0, 44, z_surf + 0.04, -0.85, M_ASPH, x_clamp_min=2108.0, r_out_end_taper=224.0)

    # 2c) Seamless Outer Ring Boulevard (`Северная/Южная дорога`, R=266..283m wrapping N, W & S around South Pitch Bay!)
    for deg0, deg1, n_s in ((62.0, 244.0, 52), (-68.0, -32.0, 14)):
        _add_arc_ribbon(265.2, 266.6, deg0, deg1, n_s, z_surf + 0.22, -0.85, M_GL, x_clamp_min=2092.0)
        _add_arc_ribbon(266.6, 281.8, deg0, deg1, n_s, z_surf + 0.08, -0.85, M_ASPH, x_clamp_min=2092.0)
        _add_arc_ribbon(281.8, 283.2, deg0, deg1, n_s, z_surf + 0.22, -0.85, M_GL, x_clamp_min=2092.0)
        for di in range(0, n_s, 2):
            a_m = math.radians(deg0 + (deg1 - deg0) * ((di + 0.5) / n_s))
            pm = p_world(274.2, a_m, z_surf + 0.11)
            if pm[0] >= 2096.0:
                _add_box_prim(bm, pm, (0.28, 4.6, 0.03), yaw=yaw_e + a_m, mat_index=M_LINE)
            if di % 4 == 0:
                pl = p_world(282.4, a_m, z_surf + 0.22)
                if pl[0] >= 2096.0:
                    _add_lamp_unit(bm, pl[0], pl[1], z_surf + 0.22, pole_h=6.8, bulb_r=0.32, mat_pole=M_IRON, mat_bulb=M_LAMP)

    # Curbed manicured green landscaped divider islands along West circulation apron (ref_00, ref_03b)
    for isl_deg in (106.0, 123.0, 164.0, 184.0, -138.0):
        ang_i = math.radians(isl_deg)
        pi_c = p_world(255.0, ang_i, z_surf)
        if pi_c[0] < 2116.0:
            continue
        _add_box_prim(bm, (pi_c[0], pi_c[1], z_surf + 0.16), (9.5, 22.0, 0.28), yaw=yaw_e + ang_i, mat_index=M_GL)
        _add_box_prim(bm, (pi_c[0], pi_c[1], z_surf + 0.22), (8.0, 20.4, 0.20), yaw=yaw_e + ang_i, mat_index=M_LAWN)

    # Smooth curved South Ring Road Bypass connecting deg=244 (-116) cleanly around South Roll-Out Pitch Bay to deg=-68
    south_bypass = [
        p_world(274.2, math.radians(-116.0), 0.0)[:2],
        to_world(-110.0, -276.0, 0.0)[:2],
        to_world(-86.0, -298.0, 0.0)[:2],
        to_world(-48.0, -308.0, 0.0)[:2],
        to_world(0.0, -310.0, 0.0)[:2],
        to_world(48.0, -308.0, 0.0)[:2],
        to_world(86.0, -298.0, 0.0)[:2],
        to_world(110.0, -276.0, 0.0)[:2],
        p_world(274.2, math.radians(-68.0), 0.0)[:2],
    ]
    south_bypass = _resample_polyline(south_bypass, step=12.0)
    _add_extruded_strip(bm, south_bypass, 9.0, z_top_fn=lambda x, y: z_surf + 0.20, z_bot_fn=lambda x, y, zt: -0.85, mat_index=M_GL, cap_ends=False)
    _add_extruded_strip(bm, south_bypass, 7.6, z_top_fn=lambda x, y: z_surf + 0.22, z_bot_fn=lambda x, y, zt: -0.80, mat_index=M_ASPH, cap_ends=False)

    # 2d) Paved Granite & Asphalt Yakhtenny Bridge South Arrival Plaza on Krestovsky North Bank
    #     Landing (2141.5, -1256.5) -> (2195.7, -1318.8); centered cleanly at (2218, -1312) w/ deep skirt to -0.85m
    yx_c, yy_c = 2218.0, -1312.0
    yaw_y = math.atan2(-62.3, 54.2)  # aligned cleanly with Yakhtenny Bridge south deck!
    cy_y, sy_y = math.cos(yaw_y), math.sin(yaw_y)
    _add_box_prim(bm, (yx_c, yy_c, z_surf - 0.78), (138.0, 96.0, 1.60), yaw=yaw_y, mat_index=M_GL)
    _add_box_prim(bm, (yx_c, yy_c, z_surf + 0.06), (136.0, 26.0, 0.05), yaw=yaw_y, mat_index=M_ASPH)
    # 4 curbed manicured green flanking lawns & warm plaza streetlamps framing Yakhtenny arrival
    for lu_y in (-34.0, 34.0):
        for lv_y in (-30.0, 30.0):
            wx = yx_c + lu_y * cy_y - lv_y * sy_y
            wy = yy_c + lu_y * sy_y + lv_y * cy_y
            _add_box_prim(bm, (wx, wy, z_surf + 0.16), (48.0, 24.0, 0.28), yaw=yaw_y, mat_index=M_GL)
            _add_box_prim(bm, (wx, wy, z_surf + 0.22), (46.2, 22.2, 0.20), yaw=yaw_y, mat_index=M_LAWN)
    for lu_l in (-54.0, -20.0, 14.0, 48.0):
        for lv_l in (-15.0, 15.0):
            lx = yx_c + lu_l * cy_y - lv_l * sy_y
            ly = yy_c + lu_l * sy_y + lv_l * cy_y
            _add_lamp_unit(bm, lx, ly, z_surf + 0.08, pole_h=5.6, bulb_r=0.30, mat_pole=M_IRON, mat_bulb=M_LAMP)

    # Metro «Зенит» / «Флагшток» Paved Waterfront Apron between ZSD & Yakhtenny Bridge
    _add_box_prim(bm, (2058.0, -1262.0, z_surf - 0.78), (132.0, 76.0, 1.60), yaw=math.radians(-18.0), mat_index=M_GL)
    _add_box_prim(bm, (2058.0, -1262.0, z_surf + 0.06), (118.0, 22.0, 0.05), yaw=math.radians(-18.0), mat_index=M_GD)

    # Sprint 27: Flat Dark Weathered SMA Asphalt Forecourt Plaza for Metro «Зенит» North & South Surface Pavilions
    # Exact Z_top = 0.720m across X in [1835..1935], Y in [-1795..-1555] (matches mref_05b_zenit_pavilion.jpg!)
    z_zenit_top = 0.720
    _add_box_prim(bm, (1885.0, -1675.0, z_zenit_top - 0.78), (100.0, 240.0, 1.56), yaw=0.0, mat_index=M_ASPH)
    # Subtle light-granite perimeter edge curbs framing the asphalt forecourt (outside pavilion touchdown zone)
    for x_cb in (1835.4, 1934.6):
        _add_box_prim(bm, (x_cb, -1675.0, z_zenit_top + 0.04), (0.72, 240.0, 0.14), yaw=0.0, mat_index=M_GL)
    for y_cb in (-1794.6, -1555.4):
        _add_box_prim(bm, (1885.0, y_cb, z_zenit_top + 0.04), (100.0, 0.72, 0.14), yaw=0.0, mat_index=M_GL)
    # Flush circular cast-iron utility manhole lids across forecourt apron (mref_05b detail)
    for mx_lid, my_lid in (
        (1852.0, -1605.0), (1868.0, -1622.0), (1856.0, -1648.0), (1874.0, -1664.0),
        (1850.0, -1688.0), (1866.0, -1705.0), (1854.0, -1732.0), (1872.0, -1754.0),
        (1916.0, -1615.0), (1920.0, -1655.0), (1918.0, -1695.0), (1920.0, -1740.0),
    ):
        _add_disc_prism(bm, mx_lid, my_lid, 0.44, 0.44, z_zenit_top - 0.02, z_zenit_top + 0.012, segments=14, mat_side=M_IRON, mat_top=M_IRON)
    # Slim waterfront perimeter plaza lamp poles along west curb (clear of pavilion facades)
    for y_zl in range(-1775, -1570, 42):
        _add_lamp_unit(bm, 1838.5, float(y_zl), z_zenit_top + 0.04, pole_h=6.0, bulb_r=0.28, mat_pole=M_IRON, mat_bulb=M_LAMP)

    # ==========================================================================
    # 3. KRESTOVSKY ARMORED CONCRETE/SHEET-PILE SEAWALL EMBANKMENT (ref_02b, ref_00)
    #    Continuous vertical ribbed quay wall (Z=-1.8..+1.85m), granite coping, 14m
    #    waterfront granite deck, safety railing, boulder riprap toe & waterfront lamps
    # ==========================================================================
    # Surveyed western + northern Krestovsky Island shoreline polyline (snapped to live z_sampler when present!)
    raw_shore_angles = list(range(-138, -182, -6)) + list(range(174, 58, -6))
    shore_pts = []
    if z_sampler is not None:
        for deg in raw_shore_angles:
            a = math.radians(deg)
            hit_r = None
            for r in range(280, 620, 6):
                px = gx + r * math.cos(a)
                py = gy + r * math.sin(a)
                if _terrain_z_at(px, py, z_sampler) <= 0.04:
                    hit_r = max(295.0, float(r) - 6.0)
                    break
            if hit_r is not None:
                sx = gx + hit_r * math.cos(a)
                sy = gy + hit_r * math.sin(a)
                # Keep northern Krestovsky seawall cleanly on the true north bank (Y <= -1220m east of ZSD,
                # never protruding north into Neva Bay channel under Yakhtenny Bridge & ZSD cable-stayed span!)
                if sx >= 1985.0 and sy > -1220.0:
                    sy = -1220.0
                shore_pts.append((sx, sy))
        # 2 passes of gentle Chaikin/moving-average smoothing for clean architectural seawall curves
        for _ in range(2):
            if len(shore_pts) >= 5:
                sm = [shore_pts[0]]
                for i in range(1, len(shore_pts) - 1):
                    sm.append((
                        0.25 * shore_pts[i - 1][0] + 0.50 * shore_pts[i][0] + 0.25 * shore_pts[i + 1][0],
                        0.25 * shore_pts[i - 1][1] + 0.50 * shore_pts[i][1] + 0.25 * shore_pts[i + 1][1],
                    ))
                sm.append(shore_pts[-1])
                shore_pts = sm
    if len(shore_pts) < 6:
        shore_pts = [
            (1965.0, -1935.0), (1895.0, -1845.0), (1835.0, -1720.0), (1792.0, -1580.0),
            (1796.0, -1440.0), (1838.0, -1310.0), (1908.0, -1228.0), (2005.0, -1220.0),
            (2118.0, -1220.0), (2245.0, -1220.0), (2385.0, -1220.0), (2535.0, -1222.0),
            (2675.0, -1235.0),
        ]

    # Sprint 39 (Block D2) 1-to-1 Western & Northern Krestovsky Coastal Seawall Embankment (ref_d2_08, ref_d2_09!):
    #   - Ribbed red-oxide Larsen steel sheet-piling (`krestovsky_larsen_oxide`, Z=-1.80..+0.62m) w/ vertical corrugated flutes
    #   - 1.05m weathered precast concrete seawall parapet (`krestovsky_seawall_concrete`, Z=+0.58..+2.05m above Z=+1.00m path)
    #     w/ beveled coping & vertical expansion-joint reveals (NO inaccurate metal pipe railing!)
    #   - Seamless curved dark-grey asphalt coastal jogging/bike promenade (5.6m wide, Z=+1.00m) + inboard curb + green coastal lawn
    #   - Classic St. Petersburg black cast-iron hexagonal glass-lantern coastal lampposts (`krestovsky_heritage_iron` + `krestovsky_lamp_globe`)
    #   - Young coastal Scots pine belt (`ref_d2_08`) framing the curved western/NW embankment toward Yakhtenny Bridge & Piterland!
    shore_pts = _resample_polyline(shore_pts, step=14.0)
    n_sh = len(shore_pts)
    # Build smooth inward-offset polylines for seamless continuous mitered parapet, coping, asphalt path, curb & coastal turf ribbons
    wall_pts, path_pts, curb_pts, lawn_pts = [], [], [], []
    for i in range(n_sh):
        p_cur = shore_pts[i]
        p_prev = shore_pts[max(0, i - 1)]
        p_next = shore_pts[min(n_sh - 1, i + 1)]
        tx_v, ty_v = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl_v = max(1e-4, math.hypot(tx_v, ty_v))
        nx_v, ny_v = -ty_v / tl_v, tx_v / tl_v
        if (gx - p_cur[0]) * nx_v + (gy - p_cur[1]) * ny_v < 0.0:
            nx_v, ny_v = -nx_v, -ny_v
        wall_pts.append((p_cur[0] + nx_v * 0.14, p_cur[1] + ny_v * 0.14))
        path_pts.append((p_cur[0] + nx_v * 3.50, p_cur[1] + ny_v * 3.50))
        curb_pts.append((p_cur[0] + nx_v * 6.46, p_cur[1] + ny_v * 6.46))
        lawn_pts.append((p_cur[0] + nx_v * 12.92, p_cur[1] + ny_v * 12.92))

    # Sprint 41 Cosmetic Fix (blockd2_04): seamless continuous mitered 1.05m precast concrete seawall parapet + beveled coping cap
    # (shared corner vertices across bends -> ZERO vertical shadow slit on coping joints; procedural expansion joints from shader!)
    _add_extruded_strip(bm, wall_pts, 0.56, z_top_fn=lambda x, y: 2.04, z_bot_fn=lambda x, y, zt: 0.56, mat_index=M_SW_CONC, cap_ends=True)
    _add_extruded_strip(bm, wall_pts, 0.51, z_top_fn=lambda x, y: 2.11, z_bot_fn=lambda x, y, zt: 2.01, mat_index=M_SW_CONC, cap_ends=True)
    # Continuous curved dark-grey coastal jogging/bike promenade (5.6m wide, half_w=2.80, Z_top=+1.00m) + inboard curb + coastal lawn strip
    _add_extruded_strip(bm, path_pts, 2.80, z_top_fn=lambda x, y: 1.00, z_bot_fn=lambda x, y, zt: -1.10, mat_index=M_ASPH, cap_ends=True)
    _add_extruded_strip(bm, curb_pts, 0.16, z_top_fn=lambda x, y: 1.10, z_bot_fn=lambda x, y, zt: 0.60, mat_index=M_SW_CONC, cap_ends=True)
    _add_extruded_strip(bm, lawn_pts, 6.30, z_top_fn=lambda x, y: 1.03, z_bot_fn=lambda x, y, zt: -1.05, mat_index=M_LAWN, cap_ends=True)

    for i in range(n_sh - 1):
        p0, p1 = shore_pts[i], shore_pts[i + 1]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        seg_l = math.hypot(tx, ty)
        if seg_l < 1.0:
            continue
        yaw_s = math.atan2(ty, tx)
        nx, ny = -ty / seg_l, tx / seg_l
        mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if (gx - mx) * nx + (gy - my) * ny < 0.0:
            nx, ny = -nx, -ny

        # 1) Ribbed Red-Oxide Larsen Steel Sheet-Piling along the waterline (`krestovsky_larsen_oxide`, Z=-1.80..+0.64m, ref_d2_08!)
        _add_box_prim(bm, (mx - nx * 0.48, my - ny * 0.48, -0.58), (seg_l + 0.55, 1.45, 2.44), yaw=yaw_s, mat_index=M_LARSEN)
        n_flutes = max(6, int(round(seg_l / 1.15)))
        for fi_l in range(n_flutes):
            tf = (fi_l + 0.5) / n_flutes
            fx = p0[0] + tx * tf - nx * 1.24
            fy = p0[1] + ty * tf - ny * 1.24
            _add_box_prim(bm, (fx, fy, -0.58), (0.48, 0.24, 2.40), yaw=yaw_s, mat_index=M_LARSEN)

        # 2) Classic St. Petersburg Cast-Iron Hexagonal Glass-Lantern Coastal Lampposts (`ref_d2_09`!) every ~22m on coastal lawn edge
        if i % 2 == 0:
            _add_spb_hex_lantern_lamp(bm, mx + nx * 7.6, my + ny * 7.6, 1.02, pole_h=4.6, mat_iron=M_H_IRON, mat_globe=M_L_GLOBE)

        # 4) Young Coastal Scots Pine Belt (`ref_d2_08`) framing western & NW seawall (keeping NE Yakhtenny Bridge sightline open like ref_d2_09!)
        if mx < 2115.0:
            sd_p = _det_hash(mx, my, salt=511 + i)
            _add_organic_foliage_cluster(
                bm, mx + nx * (11.2 + 2.4 * sd_p), my + ny * (11.2 + 2.4 * sd_p), 1.02,
                sd_p, mode="pine", mat_pine=M_PINE, mat_birch=M_BIRCH, mat_bark=M_BARK,
            )
            if i % 2 == 1:
                sd_p2 = _det_hash(mx + 3.1, my - 2.7, salt=521 + i)
                _add_organic_foliage_cluster(
                    bm, mx + nx * (15.0 + 2.2 * sd_p2), my + ny * (15.0 + 2.2 * sd_p2), 1.00,
                    sd_p2, mode="pine", mat_pine=M_PINE, mat_birch=M_BIRCH, mat_bark=M_BARK,
                )

    obj = _finalize_bmesh_obj(
        bm, "Mesh_SPB_Krestovsky_Ground_Surfacing", "SPB_Krestovsky_Ground_Surfacing",
        parent_col,
        [
            mat_gran_lt, mat_gran_dk, mat_asphalt, mat_lawn, mat_hedge,
            mat_concrete, mat_line, mat_iron, mat_lamp, mat_bronze,
            mat_pine, mat_birch, mat_bark, mat_kirov_bronze, mat_kirov_granite,
            mat_fnt_gran, mat_pond_w, mat_larsen, mat_sw_conc, mat_h_iron,
            mat_l_globe, mat_spray, mat_pale_asph, mat_wood, mat_sign_blue,
            mat_steel, mat_white_stone,
        ],
        stage=1,
    )
    return obj


# ==============================================================================
# 5. ZSD (WHSD) MARINE VIADUCT, CABLE-STAYED BRIDGES & YAKHTENNY BRIDGE
# ==============================================================================

def _add_trapezoidal_girder(bm, pts, hw_top, hw_bot, z_top_fn, depth=2.8, mat_index=0):
    """Sweeps a closed trapezoidal aerodynamic steel-composite box girder along a 2D polyline."""
    n = len(pts)
    if n < 2:
        return
    rings = []
    for i in range(n):
        x, y = pts[i]
        if i == 0:
            tx, ty = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            tx, ty = x - pts[n - 2][0], y - pts[n - 2][1]
        else:
            tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        zt = float(z_top_fn(x, y))
        zb = zt - depth
        zm = zt - depth * 0.28
        # 6-point aerodynamic wind-fairing profile: top-L, nose-L, bot-L, bot-R, nose-R, top-R
        prof = (
            (x - nx * hw_top * 0.92, y - ny * hw_top * 0.92, zt),
            (x - nx * hw_top, y - ny * hw_top, zm),
            (x - nx * hw_bot, y - ny * hw_bot, zb),
            (x + nx * hw_bot, y + ny * hw_bot, zb),
            (x + nx * hw_top, y + ny * hw_top, zm),
            (x + nx * hw_top * 0.92, y + ny * hw_top * 0.92, zt),
        )
        rings.append([bm.verts.new(c) for c in prof])
    for i in range(n - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(6):
            kn = (k + 1) % 6
            try:
                f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
                f.material_index = mat_index
            except ValueError:
                pass
    try:
        bm.faces.new(list(reversed(rings[0]))).material_index = mat_index
        bm.faces.new(rings[-1]).material_index = mat_index
    except ValueError:
        pass


def _build_zsd_and_yakhtenny_bridges(parent_col, mats, osm_data, z_sampler):
    """
    Constructs Neva Bay signature bridge engineering with hero architectural detail:
    - SPB_ZSD_Marine_Viaduct: 34m wide aerodynamic trapezoidal box-girder deck, acoustic wind screens,
      flared twin-column marine piers & crossheads
    - SPB_ZSD_Cable_Bridges: Petrovsky & Korabelny 124-125m inward-tilted (12 deg drawbridge wing)
      fluted split-leg pylons (`zsd_concrete_pylon`), icebreaker pile-caps, crossbeams/collars,
      beacons, anchor sockets & dense HDPE stay-cable fans (`zsd_stay_cable`)
    - SPB_ZSD_Nav_And_Street_Lights: warm streetlamp necklace + 3-green / 1-red / 3-green channel beacons
    - SPB_Yakhtenny_Bridge: V-shaped concrete piers on pile-caps, arched trapezoidal steel box girder,
      2 semicircular cantilevered observation belvederes, terracotta cycle lane, glass balustrades,
      warm golden LED handrail strips (`yakhtenny_gold_rail`) & arched bridge lamp masts
    """
    mat_concrete = _resolve_mat(mats, ["zsd_concrete_pylon", "east_pavilion_stone", "tunnel_concrete"], "Mat_ZSD_Bridge_Concrete", (0.56, 0.58, 0.61, 1.0), metallic=0.0, roughness=0.66, emission_strength=0.0)
    mat_asphalt = _resolve_mat(mats, ["road_asphalt"], "Fallback_ZSD_Asphalt", (0.09, 0.095, 0.105, 1.0), roughness=0.78)
    mat_cable = _resolve_mat(mats, ["zsd_stay_cable", "brushed_stainless"], "Mat_ZSD_Stay_Cable_Steel", (0.86, 0.88, 0.90, 1.0), metallic=0.45, roughness=0.28, emission_strength=0.0)
    mat_steel = _resolve_mat(mats, ["brushed_stainless", "steel_spire"], "Fallback_Bridge_Steel", (0.72, 0.75, 0.78, 1.0), metallic=0.84, roughness=0.26)
    mat_mullion = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_ZSD_DarkSteel", (0.14, 0.15, 0.17, 1.0), metallic=0.76, roughness=0.35)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_ZSD_LampWarm", (1.0, 0.80, 0.42, 1.0), emission_color=(1.0, 0.72, 0.28, 1.0), emission_strength=12.0)
    mat_nav_green = _resolve_mat(mats, ["exit_sign_green"], "Mat_Nav_Channel_Green", (0.04, 0.92, 0.32, 1.0), emission_color=(0.06, 1.0, 0.36, 1.0), emission_strength=22.0)
    mat_nav_red = _resolve_mat(mats, ["aviation_red"], "Mat_Nav_Channel_Red", (0.96, 0.06, 0.05, 1.0), emission_color=(1.0, 0.06, 0.04, 1.0), emission_strength=24.0)
    mat_yakh_rail = _resolve_mat(mats, ["yakhtenny_gold_rail", "waterfront_step_cove_led", "street_lamp_warm"], "Fallback_Yakhtenny_GoldRail", (1.0, 0.78, 0.36, 1.0), emission_color=(1.0, 0.74, 0.32, 1.0), emission_strength=4.5)
    mat_glass_rail = _resolve_mat(mats, ["kz2_curtain_wall", "begovaya_metro_glass"], "Fallback_Yakhtenny_Glass", (0.08, 0.16, 0.24, 1.0), metallic=0.25, roughness=0.08)
    mat_cycle_lane = _resolve_mat(mats, ["yakhtenny_red_bikelane"], "Fallback_Yakh_RedBike", (0.48, 0.20, 0.19, 1.0), roughness=0.78, emission_strength=0.0)
    mat_road_paint = _resolve_mat(mats, ["crosswalk_white_paint"], "Mat_ZSD_Road_Paint", (0.90, 0.90, 0.88, 1.0), roughness=0.55, emission_strength=0.0)
    mat_gantry_blue = _resolve_mat(None, [], "Mat_ZSD_Gantry_Blue", (0.04, 0.18, 0.50, 1.0), roughness=0.40, emission_strength=0.0)
    mat_car_cobalt = _resolve_mat(None, [], "Mat_ZSD_Car_Cobalt", (0.07, 0.16, 0.38, 1.0), metallic=0.68, roughness=0.20)
    mat_car_silver = _resolve_mat(None, [], "Mat_ZSD_Car_Silver", (0.64, 0.67, 0.71, 1.0), metallic=0.78, roughness=0.20)
    mat_car_dark = _resolve_mat(None, [], "Mat_ZSD_Car_Dark", (0.12, 0.13, 0.15, 1.0), metallic=0.65, roughness=0.24)
    mat_car_tire = _resolve_mat(mats, ["car_rubber_tire", "mullion"], "Fallback_ZSD_CarTire", (0.04, 0.045, 0.05, 1.0), roughness=0.84)
    mat_car_alloy = _resolve_mat(mats, ["car_alloy_wheel", "brushed_stainless"], "Fallback_ZSD_CarAlloy", (0.68, 0.70, 0.74, 1.0), metallic=0.92, roughness=0.20)
    mat_car_tail = _resolve_mat(mats, ["car_taillight_red", "aviation_red"], "Fallback_ZSD_CarTailRed", (0.68, 0.04, 0.06, 1.0), roughness=0.08, emission_color=(0.82, 0.04, 0.05, 1.0), emission_strength=0.45)
    mat_bronze = _resolve_mat(mats, ["bronze_metal", "crane_dark"], "Mat_Yakhtenny_Bronze", (0.46, 0.34, 0.19, 1.0), metallic=0.86, roughness=0.34)
    mat_bench_wood = _resolve_mat(mats, ["visitor_wood_slat", "cottage_wall_wood"], "Fallback_Yakhtenny_Wood", (0.42, 0.26, 0.14, 1.0), roughness=0.68)

    # Extract exact OSM ZSD carriageways or use surveyed polyline
    roads_by_id = {str(r.get("osm_id")): r for r in osm_data.get("roads_bridges", []) if r.get("osm_id")}
    zsd_west = (
        (roads_by_id.get("way/589047648") or {}).get("pts_xy")
        or [
            (2647.4, -689.6), (2509.2, -776.8), (2279.2, -899.8), (2176.4, -968.9),
            (2086.9, -1057.2), (2011.7, -1176.0), (1974.8, -1262.1), (1946.5, -1470.2),
            (1979.2, -1641.0), (2068.5, -1859.1), (2105.5, -1999.9),
        ]
    )
    zsd_west_s = (roads_by_id.get("way/589047643") or {}).get("pts_xy") or [(2105.5, -1999.9), (2149.8, -2578.9)]
    zsd_far_south = [(2149.8, -2578.9), (2105.0, -3150.0), (1975.0, -3900.0), (1880.0, -4550.0), (1740.0, -5450.0)]
    # Smooth clothoid C1-tangent northern ZSD continuation from canonical ZSD_NORTH_CORRIDOR_PTS (single source of truth!)
    zsd_far_north = list(ZSD_NORTH_CORRIDOR_PTS)
    zsd_north_resamp = _resample_polyline(zsd_far_north, step=34.0)
    zsd_main_resamp = _resample_polyline(list(zsd_west) + list(zsd_west_s)[1:] + zsd_far_south[1:], step=34.0)
    n_off_zsd = len(zsd_north_resamp) - 1
    zsd_spine = zsd_north_resamp[:-1] + zsd_main_resamp

    def _zsd_deck_z(x, y):
        d_pet = math.hypot(x - 2036.0, y - (-1165.0))
        d_kor = math.hypot(x - 1905.0, y - (-4315.0))
        crest_pet = 2.8 * math.exp(-(d_pet / 260.0) ** 2)
        crest_kor = 8.8 * math.exp(-(d_kor / 360.0) ** 2)
        # Gentle northern overland viaduct transition above Primorsky/Savushkina rooftops (24.5m -> 17.5m)
        north_t = max(0.0, min(1.0, (y - (-420.0)) / 1400.0))
        base_z = 24.5 - 7.0 * (0.5 - 0.5 * math.cos(math.pi * north_t))
        return base_z + crest_pet + crest_kor

    bm_viaduct = bmesh.new()
    # mats: [0=concrete, 1=asphalt, 2=mullion, 3=glass_screen, 4=steel, 5=road_paint, 6=gantry_blue, 7=car_cobalt, 8=car_silver, 9=car_dark, 10=lamp]
    # 34m wide aerodynamic trapezoidal steel-composite box girder deck (hw_top=17m, hw_bot=10.8m)
    _add_trapezoidal_girder(bm_viaduct, zsd_spine, 17.0, 10.8, _zsd_deck_z, depth=3.2, mat_index=0)
    _add_extruded_strip(
        bm_viaduct, zsd_spine, 14.4,
        z_top_fn=lambda x, y: _zsd_deck_z(x, y) + 0.14,
        z_bot_fn=lambda x, y, zt: zt - 0.16,
        mat_index=1,
    )
    # Central jersey barrier + double steel W-beam crash barriers (outer + median) & dashed road lane markings
    _add_extruded_strip(bm_viaduct, zsd_spine, 0.55, z_top_fn=lambda x, y: _zsd_deck_z(x, y) + 1.15, z_bot_fn=lambda x, y, zt: _zsd_deck_z(x, y), mat_index=0)
    for idx in range(len(zsd_spine) - 1):
        p0, p1 = zsd_spine[idx], zsd_spine[idx + 1]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        yaw_s = math.atan2(ty, tx)
        z0d, z1d = _zsd_deck_z(p0[0], p0[1]), _zsd_deck_z(p1[0], p1[1])
        zm_d = 0.5 * (z0d + z1d)
        # Double W-beam highway crash barriers flanking both shoulders & central median
        for side in (-14.7, -1.0, 1.0, 14.7):
            _add_strut(bm_viaduct, (p0[0] + nx * side, p0[1] + ny * side, z0d + 0.58), (p1[0] + nx * side, p1[1] + ny * side, z1d + 0.58), radius=0.11, segments=4, mat_index=4)
            _add_strut(bm_viaduct, (p0[0] + nx * side, p0[1] + ny * side, z0d + 0.92), (p1[0] + nx * side, p1[1] + ny * side, z1d + 0.92), radius=0.10, segments=4, mat_index=4)
            _add_strut(bm_viaduct, (p0[0] + nx * side, p0[1] + ny * side, z0d), (p0[0] + nx * side, p0[1] + ny * side, z0d + 0.98), radius=0.07, segments=4, mat_index=2)
        for side in (-16.2, 16.2):
            _add_strut(bm_viaduct, (p0[0] + nx * side, p0[1] + ny * side, z0d + 1.2), (p1[0] + nx * side, p1[1] + ny * side, z1d + 1.2), radius=0.14, segments=4, mat_index=2)
            _add_strut(bm_viaduct, (p0[0] + nx * side, p0[1] + ny * side, z0d), (p0[0] + nx * side, p0[1] + ny * side, z0d + 2.8), radius=0.16, segments=5, mat_index=2)
        # Solid edge lines + dashed road lane markings (`crosswalk_white_paint`)
        for side_e in (-13.6, 13.6):
            _add_box_prim(bm_viaduct, (0.5 * (p0[0] + p1[0]) + nx * side_e, 0.5 * (p0[1] + p1[1]) + ny * side_e, zm_d + 0.16), (tl * 0.98, 0.22, 0.04), yaw=yaw_s, mat_index=5)
        for dash_f in (0.22, 0.72):
            dx_m = p0[0] + (p1[0] - p0[0]) * dash_f
            dy_m = p0[1] + (p1[1] - p0[1]) * dash_f
            dz_m = z0d + (z1d - z0d) * dash_f
            for lane_s in (-9.4, -5.2, 5.2, 9.4):
                _add_box_prim(bm_viaduct, (dx_m + nx * lane_s, dy_m + ny * lane_s, dz_m + 0.16), (5.5, 0.20, 0.04), yaw=yaw_s, mat_index=5)

    # 3 Overhead ZSD Highway Portal Sign Gantries ("ЗСД")
    for g_idx in (max(4, n_off_zsd - 8), 7 + n_off_zsd, 46 + n_off_zsd):
        if g_idx < len(zsd_spine) - 1:
            px, py = zsd_spine[g_idx]
            p_n = zsd_spine[g_idx + 1]
            tx, ty = p_n[0] - px, p_n[1] - py
            tl = max(1e-4, math.hypot(tx, ty))
            nx, ny = -ty / tl, tx / tl
            yaw_g = math.atan2(ty, tx)
            zd = _zsd_deck_z(px, py)
            for side_g in (-15.4, 15.4):
                _add_strut(bm_viaduct, (px + nx * side_g, py + ny * side_g, zd), (px + nx * side_g, py + ny * side_g, zd + 8.6), radius=0.35, segments=6, mat_index=4)
            _add_strut(bm_viaduct, (px - nx * 15.4, py - ny * 15.4, zd + 7.6), (px + nx * 15.4, py + ny * 15.4, zd + 7.6), radius=0.28, segments=6, mat_index=4)
            _add_strut(bm_viaduct, (px - nx * 15.4, py - ny * 15.4, zd + 8.6), (px + nx * 15.4, py + ny * 15.4, zd + 8.6), radius=0.28, segments=6, mat_index=4)
            for s_off in (-7.2, 7.2):
                _add_box_prim(bm_viaduct, (px + nx * s_off, py + ny * s_off, zd + 8.1), (0.35, 9.2, 2.5), yaw=yaw_g, mat_index=6)
                # Crisp white highway lettering bars & lane arrow ("ЗСД")
                _add_box_prim(bm_viaduct, (px + nx * s_off - tx / tl * 0.22, py + ny * s_off - ty / tl * 0.22, zd + 8.4), (0.10, 5.4, 0.55), yaw=yaw_g, mat_index=5)
                _add_box_prim(bm_viaduct, (px + nx * s_off + tx / tl * 0.22, py + ny * s_off + ty / tl * 0.22, zd + 8.4), (0.10, 5.4, 0.55), yaw=yaw_g, mat_index=5)

    # 20 Sleek Cars/SUVs crossing ZSD marine & northern viaducts
    car_slots = (
        (max(2, n_off_zsd - 28), -7.4, 8), (max(3, n_off_zsd - 20), 3.3, 7),
        (max(4, n_off_zsd - 13), -3.3, 9), (max(5, n_off_zsd - 7), 7.4, 8),
        (max(6, n_off_zsd - 3), -11.4, 7), (n_off_zsd + 2, 7.4, 9),
        (5 + n_off_zsd, -7.4, 7), (9 + n_off_zsd, 3.3, 8), (12 + n_off_zsd, -3.3, 9), (15 + n_off_zsd, 7.4, 7), (19 + n_off_zsd, -11.4, 8),
        (22 + n_off_zsd, 11.4, 9), (25 + n_off_zsd, -7.4, 8), (28 + n_off_zsd, 3.3, 7), (31 + n_off_zsd, -3.3, 9), (34 + n_off_zsd, 7.4, 8),
        (37 + n_off_zsd, -11.4, 7), (41 + n_off_zsd, 3.3, 8), (45 + n_off_zsd, -7.4, 9), (50 + n_off_zsd, 7.4, 7),
    )
    for c_idx, c_lane, c_mat in car_slots:
        if c_idx < len(zsd_spine) - 1:
            p0, p1 = zsd_spine[c_idx], zsd_spine[c_idx + 1]
            tx, ty = p1[0] - p0[0], p1[1] - p0[1]
            tl = max(1e-4, math.hypot(tx, ty))
            ux_c, uy_c = tx / tl, ty / tl
            nx_c, ny_c = -uy_c, ux_c
            dir_s = 1.0 if c_lane > 0 else -1.0
            yaw_c = math.atan2(uy_c * dir_s, ux_c * dir_s)
            cx_v = 0.5 * (p0[0] + p1[0]) + nx_c * c_lane
            cy_v = 0.5 * (p0[1] + p1[1]) + ny_c * c_lane
            cz_v = _zsd_deck_z(cx_v, cy_v) + 0.16
            # Sprint 41 Sculpted 3D Sedan/Crossover crossing ZSD marine viaduct (ZERO LEGO boxes!)
            _add_sculpted_parked_car(
                bm_viaduct, cx_v, cy_v, cz_v, yaw_c,
                mat_body=c_mat, mat_glass=3, mat_wheel=11, mat_lamp=10,
                mat_alloy=12, mat_tail=13, mat_trim=2,
            )

    # Flared twin-column concrete viaduct piers + hammerhead crossbeams on stepped pile-caps
    for idx in range(0, len(zsd_spine), 2):
        px, py = zsd_spine[idx]
        if math.hypot(px - 2036.0, py - (-1165.0)) < 122.0:
            continue
        if math.hypot(px - 1905.0, py - (-4315.0)) < 158.0:
            continue
        zd = _zsd_deck_z(px, py)
        p_prev = zsd_spine[max(0, idx - 1)]
        p_next = zsd_spine[min(len(zsd_spine) - 1, idx + 1)]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        _add_disc_prism(bm_viaduct, px, py, 12.0, 11.4, -3.2, 0.8, segments=8, mat_side=0, mat_top=0)
        for side in (-7.4, 7.4):
            _add_disc_prism(bm_viaduct, px + nx * side, py + ny * side, 2.35, 1.85, 0.6, zd - 4.2, segments=10, mat_side=0, mat_top=0)
        _add_strut(bm_viaduct, (px - nx * 11.5, py - ny * 11.5, zd - 3.6), (px + nx * 11.5, py + ny * 11.5, zd - 3.6), radius=1.45, segments=8, mat_index=0)

    obj_viaduct = _finalize_bmesh_obj(
        bm_viaduct, "Mesh_SPB_ZSD_Marine_Viaduct", "SPB_ZSD_Marine_Viaduct",
        parent_col,
        [mat_concrete, mat_asphalt, mat_mullion, mat_glass_rail, mat_steel, mat_road_paint, mat_gantry_blue,
         mat_car_cobalt, mat_car_silver, mat_car_dark, mat_lamp, mat_car_tire, mat_car_alloy, mat_car_tail],
        stage=1,
    )

    # --- 2. ZSD 124-125M DRAWBRIDGE-WING CABLE-STAYED PYLONS & HDPE STAY-CABLE FANS ---
    bm_cables = bmesh.new()
    # mats: [0=concrete, 1=cable_hdpe, 2=mullion, 3=steel, 4=nav_red]

    def _add_zsd_pylon_and_stays(px, py, lean_sign, top_z, dir_x, dir_y, n_stays=16):
        """
        True 124-125m inward-tilted (12 deg drawbridge-wing silhouette!) split-leg concrete pylons
        straddling the 34m box girder on stepped hexagonal icebreaker pile-caps.
        """
        nx, ny = -dir_y, dir_x
        zd = _zsd_deck_z(px, py)
        # 12 deg drawbridge-wing longitudinal lean (~26m horizontal sweep over 122m rise)
        lean_dist = top_z * math.tan(math.radians(12.0)) * lean_sign
        top_x = px + dir_x * lean_dist
        top_y = py + dir_y * lean_dist

        # Stepped concrete caisson & hexagonal icebreaker marine pile-caps
        for side in (-19.5, 19.5):
            _add_disc_prism(bm_cables, px + nx * side, py + ny * side, 9.2, 8.2, -3.5, 2.4, segments=6, mat_side=0, mat_top=0)
            _add_disc_prism(bm_cables, px + nx * side, py + ny * side, 6.8, 6.2, 2.4, 4.2, segments=6, mat_side=0, mat_top=0)
        # Central submerged tie caisson
        _add_strut(bm_cables, (px - nx * 19.5, py - ny * 19.5, 1.0), (px + nx * 19.5, py + ny * 19.5, 1.0), radius=3.4, segments=6, mat_index=0)

        # Tapered fluted 10-seg split-leg concrete towers converging laterally (19.5m -> 4.6m) & leaning 12 deg
        for side in (-1.0, 1.0):
            p_b = (px + nx * side * 19.5, py + ny * side * 19.5, 3.8)
            p_m = (px + (top_x - px) * 0.42 + nx * side * 14.5, py + (top_y - py) * 0.42 + ny * side * 14.5, zd + 34.0)
            p_u = (px + (top_x - px) * 0.78 + nx * side * 7.8, py + (top_y - py) * 0.78 + ny * side * 7.8, top_z - 22.0)
            p_t = (top_x + nx * side * 4.4, top_y + ny * side * 4.4, top_z)
            _add_strut(bm_cables, p_b, p_m, radius=3.15, segments=10, mat_index=0, r_top=2.55)
            _add_strut(bm_cables, p_m, p_u, radius=2.55, segments=10, mat_index=0, r_top=1.95)
            _add_strut(bm_cables, p_u, p_t, radius=1.95, segments=10, mat_index=0, r_top=1.42)
            # Fluted architectural vertical spine ribs along outer faces of pylon legs
            _add_strut(bm_cables, (p_b[0] + nx * side * 2.5, p_b[1] + ny * side * 2.5, 4.2), (p_t[0] + nx * side * 1.1, p_t[1] + ny * side * 1.1, top_z - 1.0), radius=0.68, segments=6, mat_index=2, r_top=0.38)
            # Chamfered pylon spire crown + red aviation obstruction beacon
            _add_disc_prism(bm_cables, p_t[0], p_t[1], 1.55, 0.72, top_z - 0.2, top_z + 3.2, segments=10, mat_side=3, mat_top=3)
            _add_disc_prism(bm_cables, p_t[0], p_t[1], 0.35, 0.35, top_z + 3.2, top_z + 3.9, segments=8, mat_side=4, mat_top=4)

        # Lower deck portal crossbeam, middle portal beam & upper structural steel anchor collar
        _add_strut(bm_cables, (px - nx * 18.5, py - ny * 18.5, zd - 3.2), (px + nx * 18.5, py + ny * 18.5, zd - 3.2), radius=2.1, segments=8, mat_index=0)
        p_mx = px + (top_x - px) * 0.42
        p_my = py + (top_y - py) * 0.42
        _add_strut(bm_cables, (p_mx - nx * 14.5, p_my - ny * 14.5, zd + 34.0), (p_mx + nx * 14.5, p_my + ny * 14.5, zd + 34.0), radius=1.65, segments=8, mat_index=0)
        p_ux = px + (top_x - px) * 0.80
        p_uy = py + (top_y - py) * 0.80
        _add_strut(bm_cables, (p_ux - nx * 7.8, p_uy - ny * 7.8, top_z - 20.0), (p_ux + nx * 7.8, p_uy + ny * 7.8, top_z - 20.0), radius=1.75, segments=8, mat_index=3)
        _add_strut(bm_cables, (top_x - nx * 4.4, top_y - ny * 4.4, top_z - 3.5), (top_x + nx * 4.4, top_y + ny * 4.4, top_z - 3.5), radius=1.65, segments=8, mat_index=3)

        # Dense twin-plane HDPE stay-cable fans with cylindrical deck dampers & pylon anchor sockets
        for sign_s in (-1.0, 1.0):
            for k in range(1, n_stays + 1):
                s_dist = 18.0 + k * 7.2
                ax = px + sign_s * dir_x * s_dist
                ay = py + sign_s * dir_y * s_dist
                az = _zsd_deck_z(ax, ay) + 0.35
                anchor_z = top_z - 4.5 - (n_stays - k) * 2.2
                anchor_frac = max(0.35, min(1.0, (anchor_z - 3.8) / max(1.0, top_z - 3.8)))
                tx_a = px + (top_x - px) * anchor_frac
                ty_a = py + (top_y - py) * anchor_frac
                lat_p = 19.5 - anchor_frac * (19.5 - 4.4)
                for side_c in (-1.0, 1.0):
                    p_anc_pyl = (tx_a + nx * side_c * lat_p, ty_a + ny * side_c * lat_p, anchor_z)
                    p_anc_dck = (ax + nx * side_c * 16.0, ay + ny * side_c * 16.0, az)
                    # Cylindrical steel anchor sleeve + damper collar at deck & saddle collar at pylon
                    _add_disc_prism(bm_cables, p_anc_dck[0], p_anc_dck[1], 0.44, 0.34, az - 0.4, az + 2.4, segments=8, mat_side=3, mat_top=3)
                    _add_disc_prism(bm_cables, p_anc_pyl[0], p_anc_pyl[1], 0.52, 0.44, anchor_z - 0.4, anchor_z + 0.5, segments=6, mat_side=3, mat_top=3)
                    _add_strut(bm_cables, p_anc_pyl, p_anc_dck, radius=0.16, segments=8, mat_index=1)

    dx_p = ZSD_PYLON_S[0] - ZSD_PYLON_N[0]
    dy_p = ZSD_PYLON_S[1] - ZSD_PYLON_N[1]
    lp = math.hypot(dx_p, dy_p)
    ux_p, uy_p = dx_p / lp, dy_p / lp
    # Petrovsky Fairway twin 124.5m inward-tilted drawbridge-wing pylons
    _add_zsd_pylon_and_stays(ZSD_PYLON_N[0], ZSD_PYLON_N[1], -1.0, 124.5, ux_p, uy_p, n_stays=16)
    _add_zsd_pylon_and_stays(ZSD_PYLON_S[0], ZSD_PYLON_S[1], +1.0, 124.5, ux_p, uy_p, n_stays=16)
    # Korabelny Fairway twin 125.0m inward-tilted drawbridge-wing pylons
    _add_zsd_pylon_and_stays(1940.0, -4150.0, -1.0, 125.0, -0.22, -0.975, n_stays=12)
    _add_zsd_pylon_and_stays(1870.0, -4480.0, +1.0, 125.0, -0.22, -0.975, n_stays=12)

    obj_cables = _finalize_bmesh_obj(
        bm_cables, "Mesh_SPB_ZSD_Cable_Bridges", "SPB_ZSD_Cable_Bridges",
        parent_col, [mat_concrete, mat_cable, mat_mullion, mat_steel, mat_nav_red], stage=1,
    )

    # --- 3. SPRINT 32 SIGNATURE CURVED WHITE BOOMERANG Y-ARM ZSD HIGHWAY LIGHT POLES (ref_cor_15!) + NAV LIGHTS ---
    bm_lights = bmesh.new()
    # mats: [0=mullion, 1=lamp, 2=nav_green, 3=nav_red, 4=concrete_white]
    for idx in range(len(zsd_spine)):
        px, py = zsd_spine[idx]
        p_prev = zsd_spine[max(0, idx - 1)]
        p_next = zsd_spine[min(len(zsd_spine) - 1, idx + 1)]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        zd = _zsd_deck_z(px, py)
        # Signature curved white boomerang Y-shaped twin-arm highway mast rising from central median (ref_cor_15!)
        _add_strut(bm_lights, (px, py, zd + 1.0), (px, py, zd + 7.2), radius=0.22, r_top=0.16, segments=6, mat_index=4)
        for side_arm in (-1.0, 1.0):
            p_mid_a = (px + nx * side_arm * 2.4, py + ny * side_arm * 2.4, zd + 9.4)
            p_tip_a = (px + nx * side_arm * 5.6, py + ny * side_arm * 5.6, zd + 10.6)
            _add_strut(bm_lights, (px, py, zd + 7.0), p_mid_a, radius=0.15, r_top=0.11, segments=6, mat_index=4)
            _add_strut(bm_lights, p_mid_a, p_tip_a, radius=0.11, r_top=0.075, segments=6, mat_index=4)
            _add_box_prim(bm_lights, (p_tip_a[0], p_tip_a[1], p_tip_a[2] - 0.18), (0.95, 0.42, 0.20),
                          yaw=math.atan2(ty, tx), mat_index=1)

    mid_x = 0.5 * (ZSD_PYLON_N[0] + ZSD_PYLON_S[0])
    mid_y = 0.5 * (ZSD_PYLON_N[1] + ZSD_PYLON_S[1])
    zd_mid = _zsd_deck_z(mid_x, mid_y)
    nx_p, ny_p = -uy_p, ux_p
    for face_off in (-16.8, 16.8):
        bx = mid_x + nx_p * face_off
        by = mid_y + ny_p * face_off
        _add_disc_prism(bm_lights, bx, by, 1.35, 1.35, zd_mid - 2.5, zd_mid - 0.5, segments=10, mat_side=3, mat_top=3, cap_bot=True)
        for chan_s in (-46.0, 46.0):
            gx_m = mid_x + ux_p * chan_s + nx_p * face_off
            gy_m = mid_y + uy_p * chan_s + ny_p * face_off
            _add_strut(bm_lights, (gx_m, gy_m, zd_mid - 4.5), (gx_m, gy_m, zd_mid + 1.5), radius=0.32, segments=5, mat_index=0)
            for gz_off in (-3.6, -1.6, 0.4):
                _add_disc_prism(bm_lights, gx_m, gy_m, 1.05, 1.05, zd_mid + gz_off - 0.55, zd_mid + gz_off + 0.55, segments=8, mat_side=2, mat_top=2, cap_bot=True)

    obj_lights = _finalize_bmesh_obj(
        bm_lights, "Mesh_SPB_ZSD_Nav_And_Street_Lights", "SPB_ZSD_Nav_And_Street_Lights",
        parent_col, [mat_mullion, mat_lamp, mat_nav_green, mat_nav_red, mat_concrete], stage=1,
    )

    # Sprint 32 Keyframed Night Architectural SPOT Uplights on Both Petrovsky Fairway 124.5m Leaning Pylons (ref_cor_11/14!)
    zsd_night_spots = []
    for pidx, (pyl_xy, l_sgn) in enumerate(((ZSD_PYLON_N, -1.0), (ZSD_PYLON_S, +1.0)), start=1):
        zd_p = _zsd_deck_z(pyl_xy[0], pyl_xy[1])
        lean_d = 124.5 * math.tan(math.radians(12.0)) * l_sgn
        t_x, t_y = pyl_xy[0] + ux_p * lean_d * 0.68, pyl_xy[1] + uy_p * lean_d * 0.68
        for sidx, (sd_n, l_col, l_en) in enumerate((
            (-16.0, (0.04, 0.34, 1.0), 210_000.0),   # Electric royal-blue pylon & cable wash (ref_cor_11!)
            ( 16.0, (0.92, 0.94, 1.0), 160_000.0),   # Crisp cool-white architectural pylon accent (ref_cor_14!)
        ), start=1):
            lname = f"SPB_ZSD_PylonNightSpot_{(pidx - 1) * 2 + sidx:02d}"
            old_z = bpy.data.objects.get(lname)
            if old_z is not None:
                odz = old_z.data
                bpy.data.objects.remove(old_z, do_unlink=True)
                if odz and odz.users == 0:
                    bpy.data.lights.remove(odz)
            ldz = bpy.data.lights.new(name=f"Data_{lname}", type="SPOT")
            ldz.color = l_col
            ldz.spot_size = math.radians(52.0)
            ldz.spot_blend = 0.58
            ldz.shadow_soft_size = 2.5
            loz = bpy.data.objects.new(lname, ldz)
            parent_col.objects.link(loz)
            sp_pos = Vector((pyl_xy[0] + nx_p * sd_n, pyl_xy[1] + ny_p * sd_n, zd_p + 2.2))
            sp_tgt = Vector((t_x, t_y, 92.0))
            loz.location = sp_pos
            loz.rotation_euler = (sp_tgt - sp_pos).to_track_quat("-Z", "Y").to_euler()
            loz["stage"] = 1
            for fr_k, en_k in ((1, 0.0), (1265, 0.0), (1310, l_en * 0.45), (1355, l_en), (1440, l_en)):
                ldz.energy = en_k
                ldz.keyframe_insert(data_path="energy", frame=fr_k)
            ldz.energy = 0.0
            for fr_h, hid in ((1, True), (1264, True), (1265, False), (1440, False)):
                loz.hide_viewport = hid
                loz.hide_render = hid
                loz.keyframe_insert("hide_viewport", frame=fr_h)
                loz.keyframe_insert("hide_render", frame=fr_h)
            loz.hide_viewport = True
            loz.hide_render = True
            zsd_night_spots.append(loz)

    # --- 4. YAKHTENNY BRIDGE (PARK 300 -> KRESTOVSKY ISLAND HERO DETAIL) ---
    bm_yakh = bmesh.new()
    # mats: [0=concrete, 1=asphalt, 2=mullion, 3=lamp, 4=yakh_gold_rail, 5=glass_rail, 6=steel, 7=cycle_lane]
    yakh_raw = (
        (roads_by_id.get("way/419266626") or {}).get("pts_xy")
        or [(1890.8, -741.9), (1916.4, -876.7), (1958.5, -978.2), (2018.8, -1110.6), (2064.1, -1167.0), (2141.5, -1256.5)]
    )
    yakh_tail = (roads_by_id.get("way/639145129") or {}).get("pts_xy") or [(2141.5, -1256.5), (2195.7, -1318.8)]
    yakh_pts = _resample_polyline(list(yakh_raw) + list(yakh_tail)[1:], step=16.0)

    cum_d = [0.0]
    for i in range(1, len(yakh_pts)):
        cum_d.append(cum_d[-1] + math.hypot(yakh_pts[i][0] - yakh_pts[i - 1][0], yakh_pts[i][1] - yakh_pts[i - 1][1]))
    tot_y_len = max(1.0, cum_d[-1])

    y_z_map = {}
    for pt, d in zip(yakh_pts, cum_d):
        u = d / tot_y_len
        y_z_map[(round(pt[0], 2), round(pt[1], 2))] = 3.2 + 1.3 * u + 13.7 * math.sin(math.pi * u) ** 1.15

    def _yakh_z(x, y):
        return y_z_map.get((round(x, 2), round(y, 2)), 10.5)

    # Arched continuous trapezoidal steel box girder + asphalt pedestrian deck & terracotta cycle track
    _add_trapezoidal_girder(bm_yakh, yakh_pts, 7.6, 4.4, _yakh_z, depth=1.70, mat_index=0)
    _add_extruded_strip(bm_yakh, yakh_pts, 6.4, z_top_fn=lambda x, y: _yakh_z(x, y) + 0.12, z_bot_fn=lambda x, y, zt: zt - 0.14, mat_index=1)
    # Sprint 32 1-to-1 Yakhtenny Bridge Deck (ref_cor_16!):
    # Authentic 3.5m wide terracotta-red dedicated bike lane (`yakhtenny_red_bikelane`) + continuous white stripes + precast concrete Jersey barriers!
    cycle_pts = []
    jersey_pts = []
    ped_stripe_pts = []
    yakh_off_z = {}
    for idx, p in enumerate(yakh_pts):
        p_prev = yakh_pts[max(0, idx - 1)]
        p_next = yakh_pts[min(len(yakh_pts) - 1, idx + 1)]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx_c, ny_c = -ty / tl, tx / tl
        zc_p = _yakh_z(p[0], p[1])
        cp = (p[0] + nx_c * -4.2, p[1] + ny_c * -4.2)
        jp = (p[0] + nx_c * -2.2, p[1] + ny_c * -2.2)
        pp = (p[0] + nx_c * 1.9, p[1] + ny_c * 1.9)
        cycle_pts.append(cp)
        jersey_pts.append(jp)
        ped_stripe_pts.append(pp)
        yakh_off_z[(round(cp[0], 2), round(cp[1], 2))] = zc_p
        yakh_off_z[(round(jp[0], 2), round(jp[1], 2))] = zc_p
        yakh_off_z[(round(pp[0], 2), round(pp[1], 2))] = zc_p

    def _yakh_off_z_fn(x, y):
        return yakh_off_z.get((round(x, 2), round(y, 2)), 10.5)

    # 3.5m wide terracotta-red bike lane hugging the curved deck cleanly at +0.165m above datum (+0.045m proud of grey asphalt)
    _add_extruded_strip(bm_yakh, cycle_pts, 1.75, z_top_fn=lambda x, y: _yakh_off_z_fn(x, y) + 0.165, z_bot_fn=lambda x, y, zt: zt - 0.08, mat_index=7)
    # Continuous crisp white center stripes following the exact curved bridge elevation (ZERO sloping box poke-through!)
    _add_extruded_strip(bm_yakh, cycle_pts, 0.075, z_top_fn=lambda x, y: _yakh_off_z_fn(x, y) + 0.190, z_bot_fn=lambda x, y, zt: zt - 0.03, mat_index=10)
    _add_extruded_strip(bm_yakh, ped_stripe_pts, 0.065, z_top_fn=lambda x, y: _yakh_off_z_fn(x, y) + 0.148, z_bot_fn=lambda x, y, zt: zt - 0.03, mat_index=10)
    # Chamfered Precast Concrete Jersey Divider Barrier (stepped base + tapered upper wall) separating bike lane & pedestrian deck (ref_cor_16!)
    _add_extruded_strip(bm_yakh, jersey_pts, 0.28, z_top_fn=lambda x, y: _yakh_off_z_fn(x, y) + 0.40, z_bot_fn=lambda x, y, zt: _yakh_off_z_fn(x, y) + 0.10, mat_index=0)
    _add_extruded_strip(bm_yakh, jersey_pts, 0.15, z_top_fn=lambda x, y: _yakh_off_z_fn(x, y) + 0.90, z_bot_fn=lambda x, y, zt: _yakh_off_z_fn(x, y) + 0.38, mat_index=0)

    # Galvanized horizontal pipe parapets, precast concrete outer curb walls & golden LED handrail
    for idx in range(len(yakh_pts) - 1):
        p0, p1 = yakh_pts[idx], yakh_pts[idx + 1]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        yaw_s = math.atan2(ty, tx)
        z0_y, z1_y = _yakh_z(p0[0], p0[1]), _yakh_z(p1[0], p1[1])
        z_m = 0.5 * (z0_y + z1_y)
        for side in (-7.1, 7.1):
            # Precast outer curb barrier (H=0.58m) + 3 horizontal galvanized pipe rails + warm golden LED top rail
            _add_box_prim(bm_yakh, (0.5 * (p0[0] + p1[0]) + nx * (side * 0.96), 0.5 * (p0[1] + p1[1]) + ny * (side * 0.96), z_m + 0.34), (tl * 0.99, 0.38, 0.58), yaw=yaw_s, mat_index=0)
            _add_strut(bm_yakh, (p0[0] + nx * side, p0[1] + ny * side, z0_y + 1.24), (p1[0] + nx * side, p1[1] + ny * side, z1_y + 1.24), radius=0.072, segments=6, mat_index=4)
            _add_strut(bm_yakh, (p0[0] + nx * side, p0[1] + ny * side, z0_y + 0.94), (p1[0] + nx * side, p1[1] + ny * side, z1_y + 0.94), radius=0.042, segments=4, mat_index=6)
            _add_strut(bm_yakh, (p0[0] + nx * side, p0[1] + ny * side, z0_y + 0.68), (p1[0] + nx * side, p1[1] + ny * side, z1_y + 0.68), radius=0.042, segments=4, mat_index=6)
            for st_f in (0.0, 0.33, 0.67):
                sx_p = p0[0] + (p1[0] - p0[0]) * st_f + nx * side
                sy_p = p0[1] + (p1[1] - p0[1]) * st_f + ny * side
                sz_p = z0_y + (z1_y - z0_y) * st_f
                _add_strut(bm_yakh, (sx_p, sy_p, sz_p), (sx_p, sy_p, sz_p + 1.26), radius=0.052, segments=5, mat_index=6)
            _add_box_prim(bm_yakh, (0.5 * (p0[0] + p1[0]) + nx * side, 0.5 * (p0[1] + p1[1]) + ny * side, z_m + 0.88), (tl * 0.96, 0.05, 0.62), yaw=yaw_s, mat_index=5)

    # V-shaped architectural concrete piers on hexagonal water pile-caps + Tall Curved Silver Gooseneck Streetlamp Poles (ref_cor_16!)
    for idx in range(1, len(yakh_pts) - 1, 3):
        px, py = yakh_pts[idx]
        zd = _yakh_z(px, py)
        p_prev = yakh_pts[max(0, idx - 1)]
        p_next = yakh_pts[min(len(yakh_pts) - 1, idx + 1)]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        _add_disc_prism(bm_yakh, px, py, 3.8, 3.2, -3.2, 1.4, segments=6, mat_side=0, mat_top=0)
        if zd > 4.6:
            for side_v in (-1.0, 1.0):
                _add_strut(
                    bm_yakh,
                    (px + nx * side_v * 0.85, py + ny * side_v * 0.85, 1.1),
                    (px + nx * side_v * 4.4, py + ny * side_v * 4.4, zd - 1.55),
                    radius=0.95, segments=8, mat_index=0, r_top=0.78,
                )
        # Signature tall curved silver gooseneck lamp poles sweeping inward over the deck (ref_cor_16!)
        for side_g in (-6.75, 6.75):
            sgn_in = -1.0 if side_g > 0 else 1.0
            bx_l, by_l = px + nx * side_g, py + ny * side_g
            _add_strut(bm_yakh, (bx_l, by_l, zd + 0.1), (bx_l, by_l, zd + 6.8), radius=0.11, r_top=0.075, segments=6, mat_index=6)
            p_bend = (bx_l + nx * sgn_in * 0.55, by_l + ny * sgn_in * 0.55, zd + 7.45)
            p_head = (bx_l + nx * sgn_in * 2.15, by_l + ny * sgn_in * 2.15, zd + 7.72)
            _add_strut(bm_yakh, (bx_l, by_l, zd + 6.75), p_bend, radius=0.072, r_top=0.062, segments=6, mat_index=6)
            _add_strut(bm_yakh, p_bend, p_head, radius=0.062, r_top=0.052, segments=6, mat_index=6)
            _add_box_prim(bm_yakh, (p_head[0], p_head[1], p_head[2] - 0.10), (0.34, 0.78, 0.14), yaw=math.atan2(ty, tx), mat_index=3)

    # 2 Semicircular cantilevered observation belvederes (`смотровые площадки`) w/ benches, compass plaques & windbreak glass
    for u_obs, side_obs in ((0.44, -1.0), (0.56, 1.0)):
        idx_o = max(1, min(len(yakh_pts) - 2, int(u_obs * (len(yakh_pts) - 1))))
        ox, oy = yakh_pts[idx_o]
        zo = _yakh_z(ox, oy)
        p_prev, p_next = yakh_pts[idx_o - 1], yakh_pts[idx_o + 1]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = max(1e-4, math.hypot(tx, ty))
        nx, ny = -ty / tl, tx / tl
        bx_o, by_o = ox + nx * side_obs * 7.2, oy + ny * side_obs * 7.2
        _add_disc_prism(bm_yakh, bx_o, by_o, 6.4, 6.4, zo - 0.55, zo + 0.14, segments=20, mat_side=0, mat_top=1)
        # Central bronze compass rose plaque & pedestal
        _add_disc_prism(bm_yakh, bx_o, by_o, 1.45, 1.45, zo + 0.14, zo + 0.22, segments=16, mat_side=8, mat_top=8)
        # Timber & steel belvedere benches + perimeter golden handrail + curved windbreak glass panels
        base_ang = math.atan2(ny * side_obs, nx * side_obs) - 0.5 * math.pi
        for bi in (2, 7):
            ab = base_ang + math.pi * (bi + 0.5) / 10.0
            _add_box_prim(bm_yakh, (bx_o + 4.3 * math.cos(ab), by_o + 4.3 * math.sin(ab), zo + 0.45), (0.75, 2.2, 0.48), yaw=ab, mat_index=9)
        for ri in range(10):
            a0 = base_ang + math.pi * ri / 10.0
            a1 = base_ang + math.pi * (ri + 1) / 10.0
            am = 0.5 * (a0 + a1)
            _add_strut(bm_yakh, (bx_o + 6.1 * math.cos(a0), by_o + 6.1 * math.sin(a0), zo + 1.18), (bx_o + 6.1 * math.cos(a1), by_o + 6.1 * math.sin(a1), zo + 1.18), radius=0.075, segments=5, mat_index=4)
            _add_strut(bm_yakh, (bx_o + 6.1 * math.cos(a0), by_o + 6.1 * math.sin(a0), zo + 0.1), (bx_o + 6.1 * math.cos(a0), by_o + 6.1 * math.sin(a0), zo + 1.85 if ri in (3, 4, 5, 6, 7) else zo + 1.18), radius=0.055, segments=4, mat_index=6)
            if 3 <= ri <= 6:
                _add_box_prim(bm_yakh, (bx_o + 6.08 * math.cos(am), by_o + 6.08 * math.sin(am), zo + 1.05), (0.06, 1.85, 1.55), yaw=am, mat_index=5)

    obj_yakh = _finalize_bmesh_obj(
        bm_yakh, "Mesh_SPB_Yakhtenny_Bridge", "SPB_Yakhtenny_Bridge",
        parent_col, [mat_concrete, mat_asphalt, mat_mullion, mat_lamp, mat_yakh_rail, mat_glass_rail, mat_steel, mat_cycle_lane, mat_bronze, mat_bench_wood, mat_road_paint], stage=1,
    )
    return [o for o in ([obj_viaduct, obj_cables, obj_lights, obj_yakh] + zsd_night_spots) if o is not None]


# ==============================================================================
# 6. VASILIEVSKY ISLAND ALLUVIUM (`НАМЫВ ВО`) & 3KM-14KM CITY SKYLINE
# ==============================================================================

def _build_vasilievsky_and_horizon_skyline(parent_col, mats, z_sampler):
    """
    Constructs:
    - SPB_Vasilievsky_Namyv_Alluvium: modern 16-24 story white/cream/grey courtyard waterfront blocks
      along Vasilievsky Island Alluvium (`X[2140..2850], Y[-4200..-1980]`) + muted urban base apron.
    - SPB_City_Horizon_Skyline: dense St. Petersburg 3km-14km perimeter-courtyard urban blocks
      sitting on `urban_ground_distant` fabric aprons with subtle warm arterial night glow.
    """
    mat_cream = _resolve_mat(mats, ["primorsky_porcelain_cream"], "Fallback_Skyline_Cream", (0.68, 0.65, 0.58, 1.0), roughness=0.46)
    mat_grey = _resolve_mat(mats, ["primorsky_porcelain_grey"], "Fallback_Skyline_Grey", (0.38, 0.41, 0.45, 1.0), roughness=0.46)
    mat_brick = _resolve_mat(mats, ["primorsky_brick_warm"], "Fallback_Skyline_Brick", (0.48, 0.25, 0.17, 1.0), roughness=0.72)
    mat_city = _resolve_mat(mats, ["osm_city_building", "primorsky_porcelain_cream"], "Fallback_Skyline_City", (0.44, 0.42, 0.40, 1.0), roughness=0.64)
    mat_mullion = _resolve_mat(mats, ["mullion", "crane_dark"], "Fallback_Skyline_Roof", (0.14, 0.15, 0.17, 1.0), metallic=0.65, roughness=0.40)
    mat_lamp = _resolve_mat(mats, ["street_lamp_warm"], "Fallback_Skyline_Lamp", (1.0, 0.80, 0.42, 1.0), emission_color=(1.0, 0.72, 0.28, 1.0), emission_strength=12.0)
    mat_urb_gnd = _resolve_mat(mats, ["urban_ground_distant"], "Mat_SPB_Urban_Ground_Distant", (0.24, 0.24, 0.23, 1.0), roughness=0.88, emission_strength=0.0)
    mat_namyv_asph = _resolve_mat(mats, ["road_asphalt", "asphalt_road", "asphalt"], "Fallback_Namyv_Asphalt", (0.14, 0.15, 0.17, 1.0), roughness=0.72)
    mat_namyv_gran = _resolve_mat(mats, ["promenade_granite", "lakhta_waterfront_granite", "granite_light"], "Fallback_Namyv_Granite", (0.58, 0.56, 0.54, 1.0), roughness=0.58)
    mat_namyv_lawn = _resolve_mat(mats, ["promenade_lawn", "park_grass"], "Fallback_Namyv_Turf", (0.14, 0.32, 0.11, 1.0), roughness=0.86)
    mat_office_sky = _resolve_mat(mats, ["kz2_curtain_wall", "mfb_interior"], "Fallback_Skyline_Glass", (0.05, 0.10, 0.18, 1.0), metallic=0.38, roughness=0.06)
    mat_roof_green = _resolve_mat(mats, ["spb_roof_zinc_green", "cottage_roof_slate"], "Fallback_Skyline_Roof_Green", (0.14, 0.20, 0.18, 1.0), metallic=0.28, roughness=0.48)
    mat_roof_terra = _resolve_mat(mats, ["spb_roof_terracotta_slate", "cottage_roof_slate"], "Fallback_Skyline_Roof_Terra", (0.24, 0.16, 0.14, 1.0), metallic=0.22, roughness=0.52)
    mat_sky_pine = _resolve_mat(mats, ["baltic_pine_foliage"], "Fallback_Namyv_Pine", (0.06, 0.15, 0.07, 1.0), roughness=0.82)
    mat_sky_birch = _resolve_mat(mats, ["baltic_birch_foliage"], "Fallback_Namyv_Birch", (0.12, 0.24, 0.09, 1.0), roughness=0.78)
    mat_sky_bark = _resolve_mat(mats, ["tree_trunk_bark"], "Fallback_Namyv_Bark", (0.20, 0.14, 0.10, 1.0), roughness=0.90)
    mat_namyv_paint = _resolve_mat(mats, ["road_marking_white"], "Fallback_Namyv_Paint", (0.90, 0.90, 0.88, 1.0), roughness=0.62)
    mat_namyv_epdm_r = _resolve_mat(mats, ["courtyard_epdm_red", "yakhtenny_red_bikelane"], "Fallback_Namyv_EPDM_Red", (0.64, 0.24, 0.18, 1.0), roughness=0.80)
    mat_namyv_epdm_g = _resolve_mat(mats, ["courtyard_epdm_green"], "Fallback_Namyv_EPDM_Green", (0.16, 0.40, 0.24, 1.0), roughness=0.80)
    mat_n_car_s = _resolve_mat(None, [], "Mat_Namyv_Car_Silver", (0.64, 0.67, 0.72, 1.0), metallic=0.78, roughness=0.20)
    mat_n_car_b = _resolve_mat(None, [], "Mat_Namyv_Car_Cobalt", (0.07, 0.16, 0.38, 1.0), metallic=0.68, roughness=0.20)
    mat_n_car_w = _resolve_mat(None, [], "Mat_Namyv_Car_Pearl", (0.76, 0.77, 0.79, 1.0), metallic=0.32, roughness=0.18)
    mat_n_tire = _resolve_mat(mats, ["car_rubber_tire", "mullion"], "Fallback_Namyv_Tire", (0.04, 0.045, 0.05, 1.0), roughness=0.84)
    mat_n_alloy = _resolve_mat(mats, ["car_alloy_wheel", "brushed_stainless"], "Fallback_Namyv_Alloy", (0.68, 0.70, 0.74, 1.0), metallic=0.92, roughness=0.20)
    mat_n_tail = _resolve_mat(mats, ["car_taillight_red", "aviation_red"], "Fallback_Namyv_Tail", (0.68, 0.04, 0.06, 1.0), roughness=0.08, emission_color=(0.82, 0.04, 0.05, 1.0), emission_strength=0.45)
    mat_river_water = _resolve_mat(mats, ["gulf_water", "razliv_water"], "Fallback_Neva_River_Water", (0.04, 0.09, 0.15, 1.0), metallic=0.05, roughness=0.06)
    mat_gold_dome = _resolve_mat(None, [], "Mat_SPB_Cathedral_Gold", (0.88, 0.68, 0.20, 1.0), metallic=0.94, roughness=0.16)
    mat_tv_red = _resolve_mat(None, [], "Mat_SPB_TVTower_Red", (0.68, 0.11, 0.09, 1.0), metallic=0.35, roughness=0.45)
    mat_tv_white = _resolve_mat(None, [], "Mat_SPB_TVTower_White", (0.82, 0.83, 0.84, 1.0), metallic=0.30, roughness=0.42)
    mat_port_orange = _resolve_mat(None, [], "Mat_SPB_Port_Crane_Orange", (0.76, 0.28, 0.08, 1.0), metallic=0.35, roughness=0.46)

    def _add_urban_canopy_tree(bm_t, tx, ty, tz, h_t, r_c, mat_f, mat_b, detailed=False):
        """Full-scale 11-20m St. Petersburg park/boulevard canopy tree.
        detailed=True builds an asymmetric 3-lobe organic layered crown (eliminates low-poly cone facets in hero foregrounds!)."""
        _add_disc_prism(bm_t, tx, ty, 0.34, 0.22, tz, tz + h_t * 0.42, segments=5, mat_side=mat_b, mat_top=mat_b)
        if detailed:
            ang = _det_hash(tx, ty, salt=661) * math.tau
            c_a, s_a = math.cos(ang), math.sin(ang)
            # Lower main spreading canopy lobe
            _add_disc_prism(bm_t, tx, ty, r_c * 0.68, r_c * 1.02, tz + h_t * 0.32, tz + h_t * 0.66, segments=7, mat_side=mat_f, mat_top=mat_f)
            _add_disc_prism(bm_t, tx, ty, r_c * 1.02, r_c * 0.56, tz + h_t * 0.65, tz + h_t * 0.90, segments=7, mat_side=mat_f, mat_top=mat_f)
            # 2 asymmetric offset side/crown lobes for natural broadleaf & pine silhouette!
            for sgn_l, dz_l, sc_l in ((1.0, 0.50, 0.68), (-0.85, 0.64, 0.58)):
                lx = tx + c_a * (r_c * 0.42 * sgn_l) - s_a * (r_c * 0.20 * sgn_l)
                ly = ty + s_a * (r_c * 0.42 * sgn_l) + c_a * (r_c * 0.20 * sgn_l)
                _add_disc_prism(bm_t, lx, ly, r_c * sc_l * 0.72, r_c * sc_l, tz + h_t * dz_l, tz + h_t * (dz_l + 0.22), segments=7, mat_side=mat_f, mat_top=mat_f)
                _add_disc_prism(bm_t, lx, ly, r_c * sc_l, r_c * sc_l * 0.38, tz + h_t * (dz_l + 0.21), tz + h_t * min(1.06, dz_l + 0.38), segments=7, mat_side=mat_f, mat_top=mat_f)
        else:
            _add_disc_prism(bm_t, tx, ty, r_c * 0.72, r_c, tz + h_t * 0.36, tz + h_t * 0.74, segments=6, mat_side=mat_f, mat_top=mat_f)
            _add_disc_prism(bm_t, tx, ty, r_c, r_c * 0.45, tz + h_t * 0.72, tz + h_t, segments=6, mat_side=mat_f, mat_top=mat_f)

    # --- 1. VASILIEVSKY ISLAND ALLUVIUM (`НАМЫВ ВО`) — REAL DENSE MODERN COURTYARD QUARTERS (SOUTH OF MALAYA NEVA) ---
    # Real St. Petersburg Neva Delta river channels: Malaya Neva, Smolenka, Bolshaya Nevka & Srednyaya Nevka
    malaya_neva_pts = [
        (2060.0, -2210.0), (2280.0, -2300.0), (2550.0, -2410.0), (2810.0, -2520.0),
        (2960.0, -2582.0), (3580.0, -2840.0), (4350.0, -3140.0), (5050.0, -3420.0),
        (5850.0, -4080.0), (6850.0, -4680.0), (8400.0, -5100.0), (10800.0, -5520.0),
    ]
    smolenka_pts = [
        (2740.0, -4040.0), (3450.0, -4320.0), (4150.0, -4480.0),
        (4850.0, -4340.0), (5450.0, -4240.0), (6020.0, -4190.0),
    ]
    bolshaya_nevka_pts = [
        (3340.0, -730.0), (4150.0, -705.0), (4950.0, -755.0),
        (5720.0, -1010.0), (6820.0, -1385.0),
    ]
    srednyaya_nevka_pts = [
        (3340.0, -985.0), (3760.0, -1085.0), (4180.0, -1220.0),
        (4650.0, -1315.0), (5150.0, -1330.0), (5540.0, -1100.0), (5740.0, -1005.0),
    ]
    malaya_nevka_pts = [
        (2020.0, -2060.0), (2650.0, -2090.0), (3280.0, -2140.0),
        (3920.0, -2200.0), (4550.0, -2260.0), (5250.0, -2220.0), (5950.0, -2050.0),
    ]
    rowing_canal_pts = [(2280.0, -1188.0), (3860.0, -1338.0)]
    prim_shore_pts = [
        (1880.0, -762.0), (2020.0, -718.0), (2115.0, -682.0), (2190.0, -636.0),
        (2275.0, -598.0), (2425.0, -598.0), (2510.0, -618.0), (2585.0, -638.0),
        (2820.0, -658.0), (3340.0, -648.0),
    ]
    zsd_north_clear_pts = list(ZSD_NORTH_CORRIDOR_PTS)

    def _dist_to_river(px, py, r_pts):
        best = 1e9
        for ri in range(len(r_pts) - 1):
            ax, ay = r_pts[ri]
            bx_r, by_r = r_pts[ri + 1]
            vx, vy = bx_r - ax, by_r - ay
            d2 = max(1e-6, vx * vx + vy * vy)
            t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / d2))
            d = math.hypot(px - (ax + t * vx), py - (ay + t * vy))
            if d < best:
                best = d
        return best

    def _polyline_y_at_x(px, r_pts):
        if px <= r_pts[0][0]:
            return r_pts[0][1]
        for ri in range(len(r_pts) - 1):
            x0, y0 = r_pts[ri]
            x1, y1 = r_pts[ri + 1]
            if x0 <= px <= x1:
                t = (px - x0) / max(1e-6, x1 - x0)
                return y0 + t * (y1 - y0)
        return r_pts[-1][1]

    def _add_river_ribbon_and_embankments(bm_r, r_pts, half_w, z_water, z_emb_bot, z_emb_top, emb_w, mat_w, mat_e, emb_start_idx=0, mat_road=None, add_parapet=False, add_water=True, north_emb_start_idx=None):
        """Continuous mitered quad-strip river water + twin authentic St. Petersburg embankments (granite promenade + granite parapet + dark-asphalt roadway!)."""
        n_p = len(r_pts)
        if n_p < 2:
            return
        normals = []
        for i in range(n_p):
            nx_acc, ny_acc = 0.0, 0.0
            if i > 0:
                dx0, dy0 = r_pts[i][0] - r_pts[i - 1][0], r_pts[i][1] - r_pts[i - 1][1]
                l0 = max(1e-6, math.hypot(dx0, dy0))
                nx_acc += -dy0 / l0
                ny_acc += dx0 / l0
            if i < n_p - 1:
                dx1, dy1 = r_pts[i + 1][0] - r_pts[i][0], r_pts[i + 1][1] - r_pts[i][1]
                l1 = max(1e-6, math.hypot(dx1, dy1))
                nx_acc += -dy1 / l1
                ny_acc += dx1 / l1
            nl = max(1e-6, math.hypot(nx_acc, ny_acc))
            normals.append((nx_acc / nl, ny_acc / nl))

        # Single continuous water surface strip (skipped when real Gulf of Finland water plane Z=-0.60m serves as seamless river water!)
        if add_water:
            wl_verts, wr_verts = [], []
            for i, (px, py) in enumerate(r_pts):
                nx, ny = normals[i]
                hw_i = half_w * (1.35 if (emb_start_idx > 0 and i == 0) else 1.0)
                wl_verts.append(bm_r.verts.new((px + nx * hw_i, py + ny * hw_i, z_water)))
                wr_verts.append(bm_r.verts.new((px - nx * hw_i, py - ny * hw_i, z_water)))
            for i in range(n_p - 1):
                try:
                    f = bm_r.faces.new((wl_verts[i], wr_verts[i], wr_verts[i + 1], wl_verts[i + 1]))
                    f.material_index = mat_w
                except ValueError:
                    pass

        def _add_miter_band(d0_abs, d1_abs, z_b, z_t, sgn_b, mat_idx, st_idx):
            in_b, in_t, out_t, out_b = [], [], [], []
            for i in range(st_idx, n_p):
                px, py = r_pts[i]
                nx, ny = normals[i]
                d_in, d_out = sgn_b * d0_abs, sgn_b * d1_abs
                in_b.append(bm_r.verts.new((px + nx * d_in, py + ny * d_in, z_b)))
                in_t.append(bm_r.verts.new((px + nx * d_in, py + ny * d_in, z_t)))
                out_t.append(bm_r.verts.new((px + nx * d_out, py + ny * d_out, z_t)))
                out_b.append(bm_r.verts.new((px + nx * d_out, py + ny * d_out, z_b)))
            for j in range(len(in_b) - 1):
                for q in (
                    (in_t[j], out_t[j], out_t[j + 1], in_t[j + 1]),
                    (in_b[j], in_t[j], in_t[j + 1], in_b[j + 1]),
                    (out_t[j], out_b[j], out_b[j + 1], out_t[j + 1]),
                ):
                    try:
                        f = bm_r.faces.new(q if sgn_b > 0 else q[::-1])
                        f.material_index = mat_idx
                    except ValueError:
                        pass

        # Twin continuous embankments flanking both banks (optional separate north_emb_start_idx when north island starts further east!)
        n_st = emb_start_idx if north_emb_start_idx is None else north_emb_start_idx
        for sgn in (-1.0, 1.0):
            st_i = n_st if sgn > 0 else emb_start_idx
            if mat_road is not None and emb_w >= 14.0:
                # Authentic 2-band St. Petersburg embankment: 5.5m Granite Promenade + Parapet + 11.0m Dark-Asphalt Roadway + 2.5m Inner Curb!
                _add_miter_band(half_w, half_w + 5.5, z_emb_bot, z_emb_top, sgn, mat_e, st_i)
                if add_parapet:
                    _add_miter_band(half_w + 0.15, half_w + 0.85, z_emb_top, z_emb_top + 0.88, sgn, mat_e, st_i)
                _add_miter_band(half_w + 5.5, half_w + emb_w - 2.2, z_emb_bot, z_emb_top - 0.16, sgn, mat_road, st_i)
                _add_miter_band(half_w + emb_w - 2.2, half_w + emb_w, z_emb_bot, z_emb_top - 0.04, sgn, mat_e, st_i)
            else:
                _add_miter_band(half_w, half_w + emb_w, z_emb_bot, z_emb_top, sgn, mat_e, st_i)

    bm_namyv = bmesh.new()
    # mats: [0=cream, 1=grey, 2=brick, 3=mullion, 4=lamp, 5=urb_gnd, 6=asphalt, 7=granite, 8=lawn,
    #        9=office_glass, 10=roof_green, 11=roof_terra, 12=pine, 13=birch, 14=bark,
    #        15=paint, 16=epdm_red, 17=epdm_green, 18=car_s, 19=car_b, 20=car_w, 21=tire, 22=alloy, 23=tail]
    # Continuous Namyv VO street grid strictly SOUTH of Malaya Neva (`Y=-4100..y_malaya_neva(X)-185, X=2170..2780`)
    stx_n, sty_n = 110.0, 108.0
    xs0_n, xs1_n = 2170.0, 2760.0
    ys0_n, ys1_n = -4080.0, -2420.0
    zg_base_n = 0.28  # Flat authentic St. Petersburg Neva Delta elevation!
    # Continuous dark-asphalt avenue surface covering Namyv VO south of Malaya Neva (top face at Z=0.42m < river 0.58m!)
    _add_box_prim(bm_namyv, (0.5 * (xs0_n + xs1_n) + 20.0, 0.5 * (ys0_n + (-2620.0)), -0.18), (xs1_n - xs0_n + 145.0, (-2620.0) - ys0_n + 140.0, 1.20), yaw=0.0, mat_index=6)

    namyv_count = 0
    bx = xs0_n
    while bx <= xs1_n:
        by = ys0_n
        while by <= ys1_n:
            zsd_x = 2115.0 - max(0.0, (-2500.0 - by) * 0.14)
            if bx < zsd_x + 78.0:
                by += sty_n
                continue
            # Keep Namyv VO strictly SOUTH of Malaya Neva river channel & granite embankment!
            if by > _polyline_y_at_x(bx, malaya_neva_pts) - 185.0 or _dist_to_river(bx, by, malaya_neva_pts) < 185.0:
                by += sty_n
                continue
            zg_b = 0.28
            hs = _det_hash(bx, by, salt=71)
            sh = _det_hash(bx, by, salt=74)
            sw = _det_hash(bx, by, salt=75)
            sd = _det_hash(bx, by, salt=76)
            styp = _det_hash(bx, by, salt=473)

            # 1) Local asphalt apron (only for northernmost blocks north of main slab, zero coplanar overlap!) + granite sidewalk + green courtyard
            blk_w, blk_d = stx_n - 18.0, sty_n - 18.0
            if by > -2560.0:
                _add_box_prim(bm_namyv, (bx, by, -0.19), (stx_n, sty_n, 1.18), yaw=0.0, mat_index=6)
            _add_box_prim(bm_namyv, (bx, by, zg_b + 0.26), (blk_w + 2.0, blk_d + 2.0, 0.28), yaw=0.0, mat_index=7)
            _add_box_prim(bm_namyv, (bx, by, zg_b + 0.36), (blk_w - 26.0, blk_d - 26.0, 0.24), yaw=0.0, mat_index=8)
            _add_box_prim(bm_namyv, (bx, by, zg_b + 0.49), (22.0, 14.0, 0.08), yaw=0.0, mat_index=16 if _det_hash(bx, by, salt=475) > 0.48 else 17)

            # 2) Avenue dashed lane stripes (both E-W & N-S), zebra crosswalks, warm streetlamps & sculpted cars
            av_yn = by - sty_n * 0.5
            av_xn = bx - stx_n * 0.5
            for dn in range(-2, 3):
                _add_box_prim(bm_namyv, (bx + dn * 16.0, av_yn, zg_b + 0.16), (5.5, 0.22, 0.02), yaw=0.0, mat_index=15)
                _add_box_prim(bm_namyv, (av_xn, by + dn * 16.0, zg_b + 0.16), (0.22, 5.5, 0.02), yaw=0.0, mat_index=15)
            for zbn in range(4):
                _add_box_prim(bm_namyv, (bx - stx_n * 0.40, av_yn - 2.2 + zbn * 1.45, zg_b + 0.165), (3.2, 0.52, 0.02), yaw=0.0, mat_index=15)
            _add_lamp_unit(bm_namyv, bx - blk_w * 0.48, by - blk_d * 0.48, zg_b + 0.40, pole_h=6.8, bulb_r=0.34, mat_pole=3, mat_bulb=4)
            _add_lamp_unit(bm_namyv, bx + blk_w * 0.48, by + blk_d * 0.48, zg_b + 0.40, pole_h=6.8, bulb_r=0.34, mat_pole=3, mat_bulb=4)
            for ci_n in range(5):
                cx_n = bx - 30.0 + ci_n * 15.0
                cy_n = by - blk_d * 0.5 - 2.4
                _add_sculpted_parked_car(
                    bm_namyv, cx_n, cy_n, zg_b + 0.16, 0.0,
                    mat_body=(18, 19, 20, 3)[ci_n % 4],
                    mat_glass=9, mat_wheel=21, mat_lamp=4,
                    mat_alloy=22, mat_tail=23, mat_trim=3,
                )
            _add_sculpted_parked_car(
                bm_namyv, bx + 14.0, av_yn + 2.8, zg_b + 0.16, 0.0 if hs > 0.5 else math.pi,
                mat_body=(20, 19, 18)[int(abs(bx + by)) % 3],
                mat_glass=9, mat_wheel=21, mat_lamp=4,
                mat_alloy=22, mat_tail=23, mat_trim=3,
            )

            # 3) Tall full-scale 13-17m boulevard & courtyard trees (reads lush & green inside courtyards!)
            for ti_n, (du_n, dv_n) in enumerate(((-20.0, -18.0), (20.0, -18.0), (-20.0, 18.0), (20.0, 18.0), (0.0, -22.0), (0.0, 22.0))):
                _add_urban_canopy_tree(
                    bm_namyv, bx + du_n, by + dv_n, zg_b + 0.46,
                    13.0 + 4.0 * _det_hash(bx + du_n, by + dv_n, salt=472 + ti_n),
                    4.6 + 1.5 * _det_hash(bx + du_n, by + dv_n, salt=488 + ti_n),
                    mat_f=12 if (ti_n % 3 == 0) else 13, mat_b=14,
                )

            # 4) COHERENT CLOSED U-SHAPED / O-SHAPED NAMYV VO MODERN COURTYARD QUARTERS (100% occupancy!)
            zg_m = zg_b - 0.15
            wm = 0 if hs < 0.50 else (1 if hs < 0.80 else 2)
            wm2 = 1 if wm == 0 else 0
            rm_n = 10 if (_det_hash(bx, by, salt=474) > 0.45) else 11
            wing_d = 15.0
            bh_main = 38.0 + 24.0 * sh
            _add_spb_modern_tower_block(bm_namyv, bx, by - blk_d * 0.5 + wing_d * 0.5 + 2.0, zg_m, blk_w - 6.0, wing_d, bh_main, 0.0, wm, 3, 9, 7, rm_n, sh)
            _add_spb_modern_tower_block(bm_namyv, bx + blk_w * 0.5 - wing_d * 0.5 - 2.0, by + 4.0, zg_m, wing_d, blk_d - 22.0, bh_main * (0.78 + 0.20 * sw), 0.0, wm2, 3, 9, 7, rm_n, sw, add_balconies=False)
            _add_spb_modern_tower_block(bm_namyv, bx - blk_w * 0.5 + wing_d * 0.5 + 2.0, by + 6.0, zg_m, wing_d, blk_d - 26.0, bh_main * (0.70 + 0.22 * sd), 0.0, wm, 3, 9, 7, rm_n, sd, add_balconies=False)
            if styp > 0.35:
                _add_spb_modern_tower_block(bm_namyv, bx - 10.0, by + blk_d * 0.5 - wing_d * 0.5 - 2.0, zg_m, blk_w * 0.56, wing_d, bh_main * (0.88 + 0.28 * sh), 0.0, wm2, 3, 9, 7, rm_n, (sh + 0.3) % 1.0, add_balconies=False)
            else:
                _add_spb_modern_tower_block(bm_namyv, bx + 20.0, by + blk_d * 0.5 - 12.0, zg_m, 22.0, 20.0, 56.0 + 22.0 * sh, 0.0, wm2, 3, 9, 7, rm_n, sh)
            namyv_count += 1
            by += sty_n
        bx += stx_n

    # Continuous Vasilievsky Western Granite Waterfront Seawall Embankment (stops cleanly at Malaya Neva south bank!)
    for x_sw, y_s0, y_s1 in ((2168.0, -2585.0, -2460.0), (2032.0, -4160.0, -2585.0)):
        ym_s = 0.5 * (y_s0 + y_s1)
        yl_s = y_s1 - y_s0
        _add_box_prim(bm_namyv, (x_sw, ym_s, 0.12), (4.2, yl_s, 4.25), yaw=0.0, mat_index=7)
        _add_box_prim(bm_namyv, (x_sw + 10.5, ym_s, 1.15), (18.0, yl_s, 2.0), yaw=0.0, mat_index=7)
        _add_box_prim(bm_namyv, (x_sw - 2.6, ym_s, -0.55), (3.4, yl_s, 2.0), yaw=0.0, mat_index=3)
        _add_strut(bm_namyv, (x_sw - 1.6, y_s0, 3.25), (x_sw - 1.6, y_s1, 3.25), radius=0.09, segments=5, mat_index=3)

    for y_emb in range(-4100, -2480, 95):
        x_emb = 2170.0 if y_emb > -2600 else 2035.0
        _add_lamp_unit(bm_namyv, x_emb, float(y_emb), 2.18, pole_h=6.0, bulb_r=0.38, mat_pole=3, mat_bulb=4)

    obj_namyv = _finalize_bmesh_obj(
        bm_namyv, "Mesh_SPB_Vasilievsky_Namyv_Alluvium", "SPB_Vasilievsky_Namyv_Alluvium",
        parent_col, [mat_cream, mat_grey, mat_brick, mat_mullion, mat_lamp, mat_urb_gnd, mat_namyv_asph, mat_namyv_gran, mat_namyv_lawn, mat_office_sky, mat_roof_green, mat_roof_terra, mat_sky_pine, mat_sky_birch, mat_sky_bark, mat_namyv_paint, mat_namyv_epdm_r, mat_namyv_epdm_g, mat_n_car_s, mat_n_car_b, mat_n_car_w, mat_n_tire, mat_n_alloy, mat_n_tail], stage=1,
    )
    if obj_namyv:
        obj_namyv["namyv_buildings_count"] = namyv_count

    # --- 2. 3KM - 14KM REAL ST. PETERSBURG HISTORIC CORE (VASILIEVSKY + PETROGRADSKAYA), RIVERS, PARKS & LANDMARKS ---
    bm_hor = bmesh.new()
    bm_hor_trees = bmesh.new()  # Dedicated foliage mesh (3 mats only) -> cuts peak single-object GPU HIP BLAS scratch buffer by >55%!
    # mats(bm_hor): [0=city, 1=horizon_distant_muted, 2=brick, 3=mullion, 4=lamp, 5=urb_gnd,
    #                6=roof_green, 7=roof_terra, 8=cream, 9=grey, 10=office_glass,
    #                11=asphalt, 12=granite, 13=lawn, 14=pine, 15=birch, 16=bark,
    #                17=river_water, 18=gold_dome, 19=tv_red, 20=tv_white,
    #                21=paint, 22=car_s, 23=car_b, 24=tail, 25=port_orange]
    # mats(bm_hor_trees): [0=pine, 1=birch, 2=bark]
    def _add_hor_tree(tx, ty, tz, h_t, r_c, is_pine=False, detailed=False):
        _add_urban_canopy_tree(bm_hor_trees, tx, ty, tz, h_t, r_c, mat_f=(0 if is_pine else 1), mat_b=2, detailed=detailed)
    mat_hor_muted = _resolve_mat(
        mats, ["osm_city_building"], "Mat_Horizon_Distant_Urban",
        (0.32, 0.31, 0.30, 1.0), roughness=0.72,
        emission_color=(1.0, 0.72, 0.34, 1.0), emission_strength=0.14,
    )

    def _is_petrovsky_park(px, py):
        # Strictly SOUTH of Malaya Nevka & NORTH of Malaya Neva on Petrovsky Island (Photo #1!)
        return (
            2960.0 <= px <= 4340.0
            and -2880.0 <= py <= -2220.0
            and py > _polyline_y_at_x(px, malaya_neva_pts) + 154.0
            and py < _polyline_y_at_x(px, malaya_nevka_pts) - 98.0
        )

    def _is_smolenskoye_park(px, py):
        return 3200.0 <= px <= 4740.0 and -4780.0 <= py <= -4020.0 and _dist_to_river(px, py, smolenka_pts) < 285.0

    def _is_historic_park(px, py):
        return _is_petrovsky_park(px, py) or _is_smolenskoye_park(px, py)

    # Flat authentic Neva Delta elevation: Z=0.28m terrain, Z=0.42m dark-asphalt urban street planes
    # Split cleanly around Malaya Nevka & Rechnoy Yacht Club blue harbor basin so ZERO asphalt slab ever blocks harbor water!
    zg_hist = 0.28
    _add_box_prim(bm_hor, (7700.0, -4660.0, -0.18), (9840.0, 4280.0, 1.20), yaw=0.0, mat_index=11)   # South of Y=-2520 (Vasilievsky/VO/SPb)
    _add_box_prim(bm_hor, (7902.5, -2430.0, -0.18), (9435.0, 180.0, 1.20), yaw=0.0, mat_index=11)    # Petrovsky East (X=3185..12620, Y=-2520..-2340)
    _add_box_prim(bm_hor, (9290.0, -1910.0, -0.18), (6660.0, 860.0, 1.20), yaw=0.0, mat_index=11)    # East of X=5960
    _add_box_prim(bm_hor, (5205.0, -1750.0, -0.18), (1510.0, 540.0, 1.20), yaw=0.0, mat_index=11)    # East Krestovsky (X=4450..5960, Y=-2020..-1480)

    # Seamless single-quad-strip rivers + authentic 2-band St. Petersburg granite promenade + parapet + dark-asphalt embankment roadways!
    # North embankment of Malaya Neva starts cleanly at Petrovsky Island's western headland (idx=4, X=2960 -> ZERO concrete wall sticking out into Gulf water!)
    _add_river_ribbon_and_embankments(
        bm_hor, malaya_neva_pts, half_w=132.0, z_water=0.58,
        z_emb_bot=0.20, z_emb_top=1.28, emb_w=19.0, mat_w=17, mat_e=12, emb_start_idx=1,
        mat_road=11, add_parapet=True, north_emb_start_idx=4,
    )
    _add_river_ribbon_and_embankments(
        bm_hor, smolenka_pts, half_w=28.0, z_water=0.58,
        z_emb_bot=0.20, z_emb_top=1.18, emb_w=10.0, mat_w=17, mat_e=12, emb_start_idx=0,
    )
    # Real Malaya Nevka (`Река Малая Невка`) separating Krestovsky Island (north) from Petrovsky Island (south):
    # Gulf of Finland water (Z=-0.60m) flows seamlessly through the carved channel (add_water=False!), granite embankments from X>=3280!
    _add_river_ribbon_and_embankments(
        bm_hor, malaya_nevka_pts, half_w=86.0, z_water=-0.60,
        z_emb_bot=-1.30, z_emb_top=1.18, emb_w=11.0, mat_w=17, mat_e=12, emb_start_idx=2,
        add_water=False,
    )
    # Bolshaya Nevka (140m wide) & curved Srednyaya Nevka (108m wide): real Gulf of Finland water (Z=-0.60m) flows seamlessly through carved bay & rivers (add_water=False!),
    # framed by crisp granite embankments dropping to Z=-1.30m below Gulf waterline!
    _add_river_ribbon_and_embankments(
        bm_hor, bolshaya_nevka_pts, half_w=70.0, z_water=-0.60,
        z_emb_bot=-1.30, z_emb_top=1.22, emb_w=16.0, mat_w=17, mat_e=12, emb_start_idx=0,
        mat_road=11, add_parapet=True, add_water=False,
    )
    _add_river_ribbon_and_embankments(
        bm_hor, srednyaya_nevka_pts, half_w=54.0, z_water=-0.60,
        z_emb_bot=-1.30, z_emb_top=1.16, emb_w=10.0, mat_w=17, mat_e=12, emb_start_idx=0,
        add_water=False,
    )
    # Iconic 1.6km straight St. Petersburg Rowing Canal (`Гребной канал`) north of Gazprom Arena: FULLY ENCLOSED West & East!
    _add_river_ribbon_and_embankments(
        bm_hor, rowing_canal_pts, half_w=46.0, z_water=-0.60,
        z_emb_bot=-1.30, z_emb_top=1.12, emb_w=12.0, mat_w=17, mat_e=12, emb_start_idx=0,
        add_water=False,
    )
    # West & East granite closure caps + continuous wooded north berm merging seamlessly into Bychy Island (Photo #1!)
    _add_box_prim(bm_hor, (2272.0, -1188.0, -0.09), (20.0, 120.0, 2.42), yaw=math.radians(-5.4), mat_index=12)
    _add_box_prim(bm_hor, (3868.0, -1339.0, -0.09), (26.0, 124.0, 2.42), yaw=math.radians(-5.4), mat_index=12)
    _add_box_prim(bm_hor, (3890.0, -1342.0, -0.25), (36.0, 126.0, 2.02), yaw=math.radians(-5.4), mat_index=13)
    # Continuous north wooded berm from West cap (X=2272) seamlessly into Bychy Island (X=3060, ZERO water gap!)
    _add_box_prim(bm_hor, (2665.0, -1148.0, -0.25), (790.0, 42.0, 2.05), yaw=math.radians(-5.4), mat_index=13)
    # Curved white/glass Rowing Club Residence on north-west bulge of Rowing Canal (clearly visible in Photo #1!)
    _add_box_prim(bm_hor, (2635.0, -1082.0, -0.22), (185.0, 72.0, 2.04), yaw=math.radians(-8.0), mat_index=12)
    _add_box_prim(bm_hor, (2635.0, -1082.0, 0.86), (168.0, 56.0, 0.14), yaw=math.radians(-8.0), mat_index=13)
    for rc_i, (rcx, rcy, rcyaw, rcl) in enumerate((
        (2575.0, -1088.0, math.radians(16.0), 62.0),
        (2635.0, -1074.0, math.radians(-4.0), 68.0),
        (2695.0, -1084.0, math.radians(-22.0), 58.0),
    )):
        _add_spb_modern_tower_block(bm_hor, rcx, rcy, 0.80, rcl, 16.0, 16.0 + 3.0 * (rc_i % 2), rcyaw, 20, 3, 10, 12, 6, 0.42, add_balconies=False)
    for rti in range(34):
        rtx = 2295.0 + rti * 23.0
        rty = -1122.0 - 0.095 * (rtx - 2295.0)
        if 2535.0 <= rtx <= 2735.0:
            continue
        _add_hor_tree(rtx, rty, 0.78, 11.5 + 3.5 * _det_hash(rtx, rty, salt=731), 4.6, is_pine=(rti % 3 == 0), detailed=False)
    # Sinuous natural Primorsky north shoreline bank hugging deep Piterland/Tri Vetra/Mistral bay cove (NO ruler-straight white wall!)
    for pi_s in range(len(prim_shore_pts) - 1):
        p0, p1 = prim_shore_pts[pi_s], prim_shore_pts[pi_s + 1]
        sl = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        syaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        nx_s, ny_s = -math.sin(syaw), math.cos(syaw)
        # Subtle dark stone coastal revetment + lush green wooded top verge
        _add_box_prim(bm_hor, (mx + nx_s * 3.8, my + ny_s * 3.8, -0.18), (sl + 5.0, 6.8, 2.22), yaw=syaw, mat_index=3)
        _add_box_prim(bm_hor, (mx + nx_s * 11.0, my + ny_s * 11.0, -0.22), (sl + 6.0, 12.0, 2.10), yaw=syaw, mat_index=13)
    # Piterland Cove Yacht Marina: 3 timber finger piers + 10 moored white boats east of Yakhtenny Bridge (Photo #2 & #3!)
    for mp_i, (mpx, mpy, mpyaw) in enumerate(((1992.0, -748.0, math.radians(-18.0)), (2044.0, -732.0, math.radians(-22.0)), (2094.0, -714.0, math.radians(-26.0)))):
        _add_box_prim(bm_hor, (mpx, mpy, 0.35), (2.8, 38.0, 0.38), yaw=mpyaw, mat_index=25)
        mc_p, ms_p = math.cos(mpyaw), math.sin(mpyaw)
        for mb_k in range(3):
            b_off = -10.0 + mb_k * 10.5
            bx_p = mpx + 5.6 * mc_p - b_off * ms_p
            by_p = mpy + 5.6 * ms_p + b_off * mc_p
            _add_box_prim(bm_hor, (bx_p, by_p, 0.42), (8.2, 2.6, 0.92), yaw=mpyaw, mat_index=20)
            _add_strut(bm_hor, (bx_p, by_p, 0.90), (bx_p, by_p, 10.5), radius=0.07, segments=4, mat_index=20)

    # Embankment life: warm lanterns, white dashed road centerlines, embankment traffic (w/ glowing headlights & taillights!) & boulevard trees along Malaya Neva
    for ri in range(1, len(malaya_neva_pts) - 2):
        p0, p1 = malaya_neva_pts[ri], malaya_neva_pts[ri + 1]
        seg_l = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        dx_r, dy_r = (p1[0] - p0[0]) / max(1e-6, seg_l), (p1[1] - p0[1]) / max(1e-6, seg_l)
        ryaw_r = math.atan2(dy_r, dx_r)
        nx_r, ny_r = -dy_r, dx_r
        # Dashed white center-line along the 11m embankment roadway (offset 143.15m)
        n_dash = max(4, int(seg_l / 18.0))
        for di in range(n_dash):
            td = (di + 0.5) / n_dash
            dx_c, dy_c = p0[0] + td * (p1[0] - p0[0]), p0[1] + td * (p1[1] - p0[1])
            for sgn_e in (-1.0, 1.0):
                if sgn_e > 0 and ri < 4:
                    continue  # North Malaya Neva embankment starts cleanly at Petrovsky headland (idx=4, X=2960!)
                _add_box_prim(bm_hor, (dx_c + nx_r * sgn_e * 143.15, dy_c + ny_r * sgn_e * 143.15, 1.14), (6.5, 0.24, 0.02), yaw=ryaw_r, mat_index=21)
        # Rhythmic riverside lanterns, cars & boulevard trees
        n_steps = max(2, int(seg_l / 52.0))
        for si in range(n_steps):
            t = (si + 0.5) / n_steps
            ex_c, ey_c = p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])
            for sgn_e in (-1.0, 1.0):
                if sgn_e > 0 and ri < 4:
                    continue
                # Lantern on outer granite promenade (135.5m)
                lx = ex_c + nx_r * sgn_e * 135.5
                ly = ey_c + ny_r * sgn_e * 135.5
                _add_lamp_unit(bm_hor, lx, ly, 1.28, pole_h=6.2, bulb_r=0.38, mat_pole=3, mat_bulb=4)
                # Traffic car driving along embankment roadway (Makarova / Petrovskaya Embankment!)
                if ex_c < 5800.0 and _det_hash(ex_c, ey_c + sgn_e * 9.0, salt=671) > 0.34:
                    lane_dir = 1.0 if ((si + int(sgn_e > 0)) % 2 == 0) else -1.0
                    c_off = 140.4 if lane_dir > 0 else 145.9
                    cx_e = ex_c + nx_r * sgn_e * c_off
                    cy_e = ey_c + ny_r * sgn_e * c_off
                    cyaw = ryaw_r if lane_dir > 0 else (ryaw_r + math.pi)
                    c_mat = (22, 23, 20, 3)[(si + ri) % 4]
                    _add_box_prim(bm_hor, (cx_e, cy_e, 1.62), (4.6, 1.85, 0.85), yaw=cyaw, mat_index=c_mat)
                    _add_box_prim(bm_hor, (cx_e - 0.25 * math.cos(cyaw), cy_e - 0.25 * math.sin(cyaw), 2.22), (2.4, 1.58, 0.62), yaw=cyaw, mat_index=10)
                    # Warm headlights front + glowing red taillights rear (visible at twilight!)
                    _add_box_prim(bm_hor, (cx_e + 2.32 * math.cos(cyaw), cy_e + 2.32 * math.sin(cyaw), 1.66), (0.10, 1.45, 0.22), yaw=cyaw, mat_index=4)
                    _add_box_prim(bm_hor, (cx_e - 2.32 * math.cos(cyaw), cy_e - 2.32 * math.sin(cyaw), 1.68), (0.10, 1.45, 0.22), yaw=cyaw, mat_index=24)
                # Boulevard tree inside inner granite curb (156.0m)
                if si % 2 == 0 and ex_c < 5800.0:
                    tx_e = ex_c + nx_r * sgn_e * 156.5
                    ty_e = ey_c + ny_r * sgn_e * 156.5
                    _add_hor_tree(tx_e, ty_e, 1.05, 13.0 + 3.0 * _det_hash(tx_e, ty_e, salt=631), 4.8, is_pine=False, detailed=(ex_c < 3350.0))

    # 4 River excursion boats & sailing yachts gliding along Malaya Neva w/ bright white hulls & subtle V-wakes!
    for b_idx, (bx_m, by_m, byaw_m, blen_m) in enumerate((
        (2920.0, -2565.0, math.radians(-22.0), 22.0),
        (3780.0, -2950.0, math.radians(158.0), 19.0),
        (4560.0, -3200.0, math.radians(-21.0), 24.0),
        (5420.0, -3720.0, math.radians(-38.0), 18.0),
    )):
        cm, sm = math.cos(byaw_m), math.sin(byaw_m)
        _add_box_prim(bm_hor, (bx_m, by_m, 1.25), (blen_m, 5.2, 1.4), yaw=byaw_m, mat_index=20)
        _add_box_prim(bm_hor, (bx_m - blen_m * 0.08 * cm, by_m - blen_m * 0.08 * sm, 2.45), (blen_m * 0.58, 3.8, 1.3), yaw=byaw_m, mat_index=10)
        for ws in (-1.0, 1.0):
            wx_s = bx_m - (blen_m * 1.1) * cm + ws * 3.8 * (-sm)
            wy_s = by_m - (blen_m * 1.1) * sm + ws * 3.8 * cm
            _add_box_prim(bm_hor, (wx_s, wy_s, 0.62), (blen_m * 1.35, 1.1, 0.04), yaw=byaw_m + ws * 0.14, mat_index=20)

    # --- RECHNOY YACHT CLUB (`Речной яхт-клуб профсоюзов`) RING-MOLE HARBOR + PETROVSKY ISLAND (SOUTH OF MALAYA NEVKA, Photo #1!) ---
    # Iconic semicircular granite ring-mole breakwater enclosing a sheltered blue yacht harbor at (3065, -2345)!
    ym_cx, ym_cy, ym_r = 3065.0, -2345.0, 114.0
    n_mole = 16
    for mi_y in range(n_mole):
        a0 = math.radians(175.0 - mi_y * (142.0 / n_mole))
        a1 = math.radians(175.0 - (mi_y + 1) * (142.0 / n_mole))
        am = 0.5 * (a0 + a1)
        seg_l_m = ym_r * abs(a1 - a0) + 2.5
        mx_m = ym_cx + ym_r * math.cos(am)
        my_m = ym_cy + ym_r * math.sin(am)
        _add_box_prim(bm_hor, (mx_m, my_m, -0.05), (seg_l_m, 14.0, 2.35), yaw=am + math.pi * 0.5, mat_index=12)
        _add_box_prim(bm_hor, (mx_m, my_m, 1.18), (seg_l_m, 7.5, 0.16), yaw=am + math.pi * 0.5, mat_index=13)
    # Mole headland white lighthouse beacon + Yacht Club Clubhouse Pavilion on inner SE peninsula
    tip_a = math.radians(33.0)
    _add_disc_prism(bm_hor, ym_cx + ym_r * math.cos(tip_a), ym_cy + ym_r * math.sin(tip_a), 5.5, 4.8, 1.1, 3.2, segments=10, mat_side=20, mat_top=20)
    _add_disc_prism(bm_hor, ym_cx + ym_r * math.cos(tip_a), ym_cy + ym_r * math.sin(tip_a), 2.0, 1.4, 3.2, 8.8, segments=10, mat_side=20, mat_top=19)
    # Sheltered inner harbor: 4 timber finger piers + 28 moored white sailing yachts w/ masts (Photo #1!)
    for yp_i, (ypx, ypy, yplen, ypyaw) in enumerate((
        (3015.0, -2335.0, 48.0, math.radians(18.0)),
        (3058.0, -2348.0, 56.0, math.radians(14.0)),
        (3104.0, -2360.0, 52.0, math.radians(12.0)),
        (3150.0, -2374.0, 44.0, math.radians(10.0)),
    )):
        _add_box_prim(bm_hor, (ypx, ypy, 0.72), (3.0, yplen, 0.36), yaw=ypyaw, mat_index=25)
        yc_m, ys_m = math.cos(ypyaw), math.sin(ypyaw)
        for yb_k in range(7):
            y_off = -yplen * 0.42 + yb_k * (yplen * 0.84 / 6.0)
            sd_y = 1.0 if (yb_k % 2 == 0) else -1.0
            sx_y = ypx + sd_y * 5.6 * yc_m - y_off * ys_m
            sy_y = ypy + sd_y * 5.6 * ys_m + y_off * yc_m
            _add_box_prim(bm_hor, (sx_y, sy_y, 0.82), (8.6, 2.7, 0.96), yaw=ypyaw, mat_index=20)
            _add_box_prim(bm_hor, (sx_y, sy_y, 1.45), (3.8, 1.8, 0.65), yaw=ypyaw, mat_index=10)
            _add_strut(bm_hor, (sx_y, sy_y, 1.55), (sx_y, sy_y, 12.9), radius=0.08, segments=4, mat_index=20)
    # Southern Krestovsky shore marina piers projecting south into Malaya Nevka opposite Yacht Club (Photo #1!)
    for sk_px in (3390.0, 3495.0, 3600.0, 3705.0):
        sk_py = _polyline_y_at_x(sk_px, malaya_nevka_pts) + 76.0
        _add_box_prim(bm_hor, (sk_px, sk_py, 0.34), (2.8, 42.0, 0.36), yaw=math.radians(-6.0), mat_index=25)
        for sk_bi in range(4):
            _add_box_prim(bm_hor, (sk_px + (5.4 if sk_bi % 2 == 0 else -5.4), sk_py - 14.0 + sk_bi * 9.5, 0.44), (8.0, 2.5, 0.90), yaw=math.radians(-6.0), mat_index=20)

    # Solid Petrovsky Island Plateau strictly EAST of Rechnoy Yacht Club blue harbor basin (X=3185..4340, Photo #1!)
    # Keeps entire inside of the semicircular ring-mole (3065, -2345) open REAL BLUE HARBOR WATER so all 28 yachts float in water!
    pk_xs = [3185.0, 3440.0, 3720.0, 4040.0, 4340.0]
    pk_ys = [_polyline_y_at_x(px, malaya_neva_pts) + 150.5 for px in pk_xs]
    pk_yn = [_polyline_y_at_x(px, malaya_nevka_pts) - 96.0 for px in pk_xs]
    # Add Yacht Club south stone peninsula quay (south of harbor basin Y=-2430..-2390) + blue harbor water sheet (Z=0.56m > terrain 0.28m!) inside ring-mole!
    _add_disc_prism(bm_hor, ym_cx, ym_cy, ym_r - 4.0, ym_r - 4.0, -1.30, 0.56, segments=28, mat_side=17, mat_top=17)
    _add_box_prim(bm_hor, (3078.0, -2425.0, -0.05), (225.0, 42.0, 2.25), yaw=math.radians(-18.0), mat_index=12)
    _add_box_prim(bm_hor, (3148.0, -2422.0, 3.6), (48.0, 22.0, 6.2), yaw=math.radians(-18.0), mat_index=20)  # Yacht Club clubhouse!
    # Add Petrovsky Island plateau rising cleanly from Gulf water Z=-0.60m with crisp granite seawalls!
    pk_sb, pk_st, pk_nb, pk_nt = [], [], [], []
    for px_i, pys_i, pyn_i in zip(pk_xs, pk_ys, pk_yn):
        pk_sb.append(bm_hor.verts.new((px_i, pys_i, -1.30)))
        pk_st.append(bm_hor.verts.new((px_i, pys_i, 0.72)))
        pk_nb.append(bm_hor.verts.new((px_i, pyn_i, -1.30)))
        pk_nt.append(bm_hor.verts.new((px_i, pyn_i, 0.72)))
    for pi in range(len(pk_xs) - 1):
        for q, mi in (
            ((pk_st[pi], pk_st[pi + 1], pk_nt[pi + 1], pk_nt[pi]), 13),
            ((pk_sb[pi], pk_sb[pi + 1], pk_st[pi + 1], pk_st[pi]), 12),
            ((pk_nt[pi], pk_nt[pi + 1], pk_nb[pi + 1], pk_nb[pi]), 12),
        ):
            try:
                f = bm_hor.faces.new(q)
                f.material_index = mi
            except ValueError:
                pass
    for q in ((pk_sb[0], pk_st[0], pk_nt[0], pk_nb[0]), (pk_nb[-1], pk_nt[-1], pk_st[-1], pk_sb[-1])):
        try:
            bm_hor.faces.new(q).material_index = 12
        except ValueError:
            pass
    # Petrovsky Prospekt boulevard + Roundabout at Bolshoy Petrovsky Bridge south landing!
    _add_box_prim(bm_hor, (3650.0, -2485.0, 0.78), (1180.0, 14.0, 0.14), yaw=math.radians(-16.0), mat_index=11)
    _add_disc_prism(bm_hor, 4015.0, -2405.0, 34.0, 34.0, 0.72, 0.86, segments=18, mat_side=11, mat_top=11)
    _add_disc_prism(bm_hor, 4015.0, -2405.0, 18.0, 18.0, 0.84, 0.94, segments=16, mat_side=13, mat_top=13)

    # Bolshoy Petrovsky Bridge (`Большой Петровский мост`) spanning Malaya Nevka (Krestovsky <-> Petrovsky, Photo #1!)
    bp_x, bp_y, bp_yaw = 4060.0, -2215.0, math.radians(76.0)
    _add_box_prim(bm_hor, (bp_x, bp_y, 9.6), (275.0, 23.0, 2.0), yaw=bp_yaw, mat_index=20)
    _add_box_prim(bm_hor, (bp_x, bp_y, 10.7), (272.0, 18.5, 0.24), yaw=bp_yaw, mat_index=11)
    for po_bp in (-78.0, 0.0, 78.0):
        _add_box_prim(bm_hor, (bp_x + po_bp * math.cos(bp_yaw), bp_y + po_bp * math.sin(bp_yaw), 4.0), (5.8, 21.0, 10.6), yaw=bp_yaw, mat_index=12)
    for d_bp in range(-5, 6):
        _add_box_prim(bm_hor, (bp_x + d_bp * 22.0 * math.cos(bp_yaw), bp_y + d_bp * 22.0 * math.sin(bp_yaw), 10.85), (8.0, 0.24, 0.03), yaw=bp_yaw, mat_index=21)
    for lp_bp in (-95.0, -45.0, 5.0, 55.0, 105.0):
        lx_b = bp_x + lp_bp * math.cos(bp_yaw) - 9.8 * math.sin(bp_yaw)
        ly_b = bp_y + lp_bp * math.sin(bp_yaw) + 9.8 * math.cos(bp_yaw)
        _add_lamp_unit(bm_hor, lx_b, ly_b, 10.7, pole_h=6.0, bulb_r=0.36, mat_pole=3, mat_bulb=4)

    # Petrovsky Island Elite Waterfront Quarters (`ЖК Петровская Ривьера / Neva Haus / Grand View`, strictly on Petrovsky Island!)
    petrov_quarters = [
        (3320.0, -2455.0, math.radians(-18.0), 78.0, 60.0, 24.0, 8),
        (3495.0, -2520.0, math.radians(-18.0), 80.0, 62.0, 26.0, 9),
        (3665.0, -2580.0, math.radians(-18.0), 82.0, 64.0, 28.0, 2),
        (3835.0, -2635.0, math.radians(-18.0), 80.0, 62.0, 26.0, 8),
        (3550.0, -2385.0, math.radians(-18.0), 76.0, 56.0, 24.0, 8),
    ]
    for pqx, pqy, pqyaw, pqw, pqd, pqh, pqm in petrov_quarters:
        cq, sq = math.cos(pqyaw), math.sin(pqyaw)
        _add_box_prim(bm_hor, (pqx, pqy, 0.78), (pqw + 8.0, pqd + 8.0, 0.16), yaw=pqyaw, mat_index=12)
        _add_box_prim(bm_hor, (pqx, pqy, 0.86), (pqw - 28.0, pqd - 28.0, 0.14), yaw=pqyaw, mat_index=13)
        _add_spb_modern_tower_block(bm_hor, pqx + (-pqd * 0.5 + 7.5) * (-sq), pqy + (-pqd * 0.5 + 7.5) * cq, 0.72, pqw, 14.5, pqh, pqyaw, pqm, 3, 10, 12, 6, 0.45, add_balconies=False)
        _add_spb_modern_tower_block(bm_hor, pqx + (-pqw * 0.5 + 7.5) * cq, pqy + (-pqw * 0.5 + 7.5) * sq, 0.72, 14.5, pqd - 16.0, pqh * 0.92, pqyaw, 8 if pqm != 8 else 2, 3, 10, 12, 7, 0.55, add_balconies=False)
        _add_spb_modern_tower_block(bm_hor, pqx + (pqw * 0.5 - 7.5) * cq, pqy + (pqw * 0.5 - 7.5) * sq, 0.72, 14.5, pqd - 16.0, pqh * 0.88, pqyaw, pqm, 3, 10, 12, 6, 0.65, add_balconies=False)

    # Dense Petrovsky Island Woodland Canopy (strictly south of Malaya Nevka & EAST of Yacht Club blue harbor!)
    for pk_i in range(850):
        tx_p = 3195.0 + 1120.0 * _det_hash(float(pk_i), 17.0, salt=601)
        ty_p = -2860.0 + 620.0 * _det_hash(float(pk_i), 31.0, salt=602)
        if not _is_petrovsky_park(tx_p, ty_p) or math.hypot(tx_p - ym_cx, ty_p - ym_cy) < ym_r + 22.0:
            continue
        if any(math.hypot(tx_p - q[0], ty_p - q[1]) < 56.0 for q in petrov_quarters) or math.hypot(tx_p - 4015.0, ty_p + 2405.0) < 48.0:
            continue
        _add_hor_tree(
            tx_p, ty_p, 0.74,
            14.5 + 6.0 * _det_hash(tx_p, ty_p, salt=603),
            6.0 + 2.5 * _det_hash(tx_p, ty_p, salt=604),
            is_pine=(pk_i % 3 == 0),
            detailed=(tx_p < 3450.0),
        )

    # --- KRESTOVSKY ISLAND: PRIMORSKY VICTORY PARK PLATEAU, SIBUR ARENA, ATHLETICS ARENA, LARGE NORTH & SOUTH PONDS (Photo #1!) ---
    kv_xs = [2560.0, 2860.0, 3220.0, 3580.0, 3920.0, 4240.0, 4460.0]
    kv_ys = [_polyline_y_at_x(kx, malaya_nevka_pts) + 104.0 for kx in kv_xs]
    kv_yn = [_polyline_y_at_x(kx, rowing_canal_pts) - 58.0 if kx <= 3880.0 else -1395.0 for kx in kv_xs]
    # Plateau top Z=0.62m (12cm below Kirov Square 0.74m & Batareynaya Alley 0.75m -> ZERO Z-fighting w/ Block D2 hero plaza!)
    kv_sb, kv_st, kv_nb, kv_nt = [], [], [], []
    for kx_i, kys_i, kyn_i in zip(kv_xs, kv_ys, kv_yn):
        kv_sb.append(bm_hor.verts.new((kx_i, kys_i, -1.30)))
        kv_st.append(bm_hor.verts.new((kx_i, kys_i, 0.62)))
        kv_nb.append(bm_hor.verts.new((kx_i, kyn_i, -1.30)))
        kv_nt.append(bm_hor.verts.new((kx_i, kyn_i, 0.62)))
    for ki in range(len(kv_xs) - 1):
        for q, mi in (
            ((kv_st[ki], kv_st[ki + 1], kv_nt[ki + 1], kv_nt[ki]), 13),
            ((kv_sb[ki], kv_sb[ki + 1], kv_st[ki + 1], kv_st[ki]), 12),
            ((kv_nt[ki], kv_nt[ki + 1], kv_nb[ki + 1], kv_nb[ki]), 12),
        ):
            try:
                bm_hor.faces.new(q).material_index = mi
            except ValueError:
                pass
    # Extended Victory Park Central Alley promenade from Fountain Plaza (X=3025) east to Divo Ostrov (X=4140) + radial park footpaths
    _add_box_prim(bm_hor, (3580.0, -1682.0, 0.65), (1120.0, 14.0, 0.08), yaw=math.radians(-5.5), mat_index=12)
    _add_box_prim(bm_hor, (3450.0, -1930.0, 0.65), (1150.0, 7.5, 0.08), yaw=math.radians(-6.5), mat_index=12)
    # 1) SIBUR ARENA (`Сибур Арена / КСК Арена`, elliptical silver-glass & blue sports arena SE of Gazprom Arena, Photo #1!)
    sbx, sby = 2665.0, -1785.0
    _add_box_prim(bm_hor, (sbx, sby, 0.66), (138.0, 108.0, 0.14), yaw=math.radians(-5.5), mat_index=12)
    _add_disc_prism(bm_hor, sbx, sby, 54.0, 56.0, 0.72, 16.5, segments=20, mat_side=10, mat_top=20)
    _add_disc_prism(bm_hor, sbx, sby, 57.0, 42.0, 16.5, 22.8, segments=20, mat_side=20, mat_top=9)
    # Indoor Tennis / Sports Pavilion east of Sibur Arena (pale blue/white vaulted roof visible in Photo #1!)
    tbx, tby = 2845.0, -1770.0
    _add_box_prim(bm_hor, (tbx, tby, 0.66), (92.0, 74.0, 0.14), yaw=math.radians(-5.5), mat_index=12)
    _add_disc_prism(bm_hor, tbx, tby, 36.0, 34.0, 0.72, 12.5, segments=16, mat_side=9, mat_top=10)
    _add_disc_prism(bm_hor, tbx, tby, 34.0, 14.0, 12.5, 16.5, segments=16, mat_side=10, mat_top=20)
    # 2) INDOOR ATHLETICS ARENA / VELODROME (`Легкоатлетический манеж`, bright white arched roof north of Kirov Square, Photo #1!)
    atx, aty = 2675.0, -1395.0
    _add_box_prim(bm_hor, (atx, aty, 0.66), (105.0, 82.0, 0.14), yaw=math.radians(-5.5), mat_index=12)
    _add_box_prim(bm_hor, (atx, aty, 7.6), (78.0, 52.0, 14.0), yaw=math.radians(-5.5), mat_index=9)
    _add_disc_prism(bm_hor, atx, aty, 38.0, 32.0, 14.4, 21.0, segments=16, mat_side=20, mat_top=20)
    # 3) LARGE ORGANIC VICTORY PARK SOUTH POND (`Южный пруд`, ONE single smooth non-overlapping kidney polygon -> ZERO Z-fighting crescents!)
    # (Hero Lebyazhy North Pond w/ Neoclassical Rotunda & hero western South Pond are built in lakhta_living_details.py!)
    sp_poly = [
        (3015.0, -1820.0), (3055.0, -1782.0), (3140.0, -1768.0), (3245.0, -1762.0),
        (3340.0, -1754.0), (3415.0, -1765.0), (3445.0, -1795.0), (3415.0, -1832.0),
        (3335.0, -1846.0), (3230.0, -1848.0), (3125.0, -1852.0), (3045.0, -1848.0),
    ]
    sp_vb = [bm_hor.verts.new((px, py, 0.62)) for px, py in sp_poly]
    sp_vt = [bm_hor.verts.new((px, py, 0.69)) for px, py in sp_poly]
    try:
        bm_hor.faces.new(sp_vt).material_index = 17
    except ValueError:
        pass
    for spi_k in range(len(sp_poly)):
        spn_k = (spi_k + 1) % len(sp_poly)
        try:
            bm_hor.faces.new((sp_vb[spi_k], sp_vb[spn_k], sp_vt[spn_k], sp_vt[spi_k])).material_index = 12
        except ValueError:
            pass
    # 4) Lush Primorsky Victory Park Woodland Canopy (1,100 trees surrounding Lebyazhy & South Ponds, strictly clear of ponds/arenas/Kirov Square!)
    for vpi in range(1350):
        vtx = 2580.0 + 1840.0 * _det_hash(float(vpi), 13.0, salt=751)
        vty = -2050.0 + 750.0 * _det_hash(float(vpi), 29.0, salt=752)
        if vty < _polyline_y_at_x(vtx, malaya_nevka_pts) + 112.0 or vty > (_polyline_y_at_x(vtx, rowing_canal_pts) - 66.0 if vtx <= 3880.0 else -1405.0):
            continue
        # Keep Kirov Square & Batareynaya Alley hero corridor (u=175..665, |v|<=76m) clean for Block D2 lindens!
        du_v = (vtx - 2371.5) * math.cos(math.radians(-5.5)) + (vty + 1565.4) * math.sin(math.radians(-5.5))
        dv_v = -(vtx - 2371.5) * math.sin(math.radians(-5.5)) + (vty + 1565.4) * math.cos(math.radians(-5.5))
        if 160.0 <= du_v <= 665.0 and abs(dv_v) <= 84.0:
            continue
        if du_v > 665.0 and abs(dv_v) <= 18.0:
            continue  # Keep eastern Batareynaya Alley clear
        if math.hypot(vtx - sbx, vty - sby) < 82.0 or math.hypot(vtx - tbx, vty - tby) < 62.0 or math.hypot(vtx - atx, vty - aty) < 72.0:
            continue
        # Exclude hero Lebyazhy North Pond, hero western South Pond & eastern South Pond kidney polygon cleanly!
        if math.hypot(vtx - 3095.0, vty + 1455.0) < 95.0 or math.hypot(vtx - 2945.0, vty + 1825.0) < 76.0:
            continue
        if 3000.0 <= vtx <= 3460.0 and -1868.0 <= vty <= -1742.0:
            continue
        if math.hypot(vtx - 4180.0, vty + 1520.0) < 42.0:
            continue
        _add_hor_tree(
            vtx, vty, 0.64,
            14.5 + 6.5 * _det_hash(vtx, vty, salt=753),
            6.2 + 2.6 * _det_hash(vtx, vty, salt=754),
            is_pine=(vpi % 3 == 0),
            detailed=(vtx < 3250.0),
        )

    # --- ELAGIN ISLAND (`ЕЛАГИН ОСТРОВ / ЦПКиО им. Кирова` at REAL GPS X=3420..5380), KAMENNY ISLAND & PRIMORSKY/STARAYA DEREVNYA ---
    def _add_island_plateau(bm_i, xs_i, y_south_list, y_north_list, z_bot=-1.30, z_top=0.72, mat_top=13, mat_side=12):
        """Builds a solid island plateau rising cleanly out of real Gulf water (Z=-0.60m) with crisp granite shoreline walls."""
        sb, st, nb, nt = [], [], [], []
        for x_v, ys_v, yn_v in zip(xs_i, y_south_list, y_north_list):
            sb.append(bm_i.verts.new((x_v, ys_v, z_bot)))
            st.append(bm_i.verts.new((x_v, ys_v, z_top)))
            nb.append(bm_i.verts.new((x_v, yn_v, z_bot)))
            nt.append(bm_i.verts.new((x_v, yn_v, z_top)))
        for k in range(len(xs_i) - 1):
            for q, mi in (
                ((st[k], st[k + 1], nt[k + 1], nt[k]), mat_top),
                ((sb[k], sb[k + 1], st[k + 1], st[k]), mat_side),
                ((nt[k], nt[k + 1], nb[k + 1], nb[k]), mat_side),
            ):
                try:
                    f = bm_i.faces.new(q)
                    f.material_index = mi
                except ValueError:
                    pass
        # End-cap granite seawalls (West Spit & East Spit)
        for q in ((sb[0], st[0], nt[0], nb[0]), (nb[-1], nt[-1], st[-1], sb[-1])):
            try:
                f = bm_i.faces.new(q)
                f.material_index = mat_side
            except ValueError:
                pass

    # 1) BYCHY ISLAND (`Бычий остров`, wooded yacht/rowing peninsula seamlessly joined to Rowing Canal north berm, X=2880..4040!)
    by_xs = [2880.0, 3120.0, 3420.0, 3720.0, 4040.0]
    by_ys = [-1162.0, -1180.0, -1202.0, -1230.0, -1260.0]
    by_yn = [-1085.0, -1015.0, -1035.0, -1125.0, -1210.0]
    _add_island_plateau(bm_hor, by_xs, by_ys, by_yn, z_bot=-1.30, z_top=0.72, mat_top=13, mat_side=12)
    # Dense Yacht club finger piers & 24 moored white boats along northern cove of Bychy Island (Photo #1!)
    for by_px, by_py in ((3060.0, -1025.0), (3160.0, -1005.0), (3265.0, -1002.0), (3375.0, -1012.0), (3505.0, -1042.0), (3645.0, -1085.0)):
        _add_box_prim(bm_hor, (by_px, by_py, 0.48), (3.0, 46.0, 0.38), yaw=math.radians(12.0), mat_index=25)
        for by_bi in range(4):
            _add_box_prim(bm_hor, (by_px + (6.0 if by_bi % 2 == 0 else -6.0), by_py + 14.0 - by_bi * 10.0, 0.62), (8.4, 2.7, 0.96), yaw=math.radians(12.0), mat_index=20)
            _add_strut(bm_hor, (by_px + (6.0 if by_bi % 2 == 0 else -6.0), by_py + 14.0 - by_bi * 10.0, 1.1), (by_px + (6.0 if by_bi % 2 == 0 else -6.0), by_py + 14.0 - by_bi * 10.0, 11.0), radius=0.07, segments=4, mat_index=20)
    for bti in range(240):
        tx_b = 2905.0 + 1095.0 * _det_hash(float(bti), 19.0, salt=721)
        ty_b = -1240.0 + 230.0 * _det_hash(float(bti), 27.0, salt=722)
        if _dist_to_river(tx_b, ty_b, rowing_canal_pts) < 62.0 or _dist_to_river(tx_b, ty_b, srednyaya_nevka_pts) < 66.0:
            continue
        if ty_b > -1025.0 or ty_b < -1152.0 - 0.095 * (tx_b - 2880.0):
            continue
        _add_hor_tree(tx_b, ty_b, 0.74, 13.0 + 4.5 * _det_hash(tx_b, ty_b, salt=723), 5.4, is_pine=(bti % 3 == 0), detailed=False)

    # 2) TRUE WIDE ALMOND-SHAPED ELAGIN ISLAND (`Елагин остров / ЦПКиО`, X=3360..5520, widening ~460m across its heart!)
    el_xs = [3360.0, 3620.0, 3960.0, 4340.0, 4740.0, 5140.0, 5480.0]
    el_ys, el_yn = [], []
    for ei, ex in enumerate(el_xs):
        y_bn_s = _polyline_y_at_x(ex, bolshaya_nevka_pts) - 70.0
        y_sn_n = _polyline_y_at_x(ex, srednyaya_nevka_pts) + 56.0
        if ei == 0 or ei == len(el_xs) - 1:
            ym_e = 0.5 * (y_bn_s + y_sn_n)
            y_bn_s = ym_e + 42.0
            y_sn_n = ym_e - 42.0
        el_ys.append(y_sn_n)
        el_yn.append(y_bn_s)
    _add_island_plateau(bm_hor, el_xs, el_ys, el_yn, z_bot=-1.30, z_top=0.72, mat_top=13, mat_side=12)

    # Winding classic white Elagin park promenades + 4 reflective ornamental ponds!
    _add_box_prim(bm_hor, (4420.0, -980.0, 0.76), (1780.0, 4.2, 0.08), yaw=math.radians(-4.0), mat_index=12)
    _add_box_prim(bm_hor, (4460.0, -1100.0, 0.76), (1120.0, 3.6, 0.08), yaw=math.radians(-8.0), mat_index=12)
    el_ponds = [
        (3920.0, -940.0, 88.0, 38.0), (4340.0, -920.0, 118.0, 48.0),
        (4660.0, -1080.0, 108.0, 42.0), (4920.0, -955.0, 82.0, 36.0),
    ]
    for pnx, pny, pnrx, pnry in el_ponds:
        _add_disc_prism(bm_hor, pnx, pny, pnrx, pnrx * 0.96, 0.73, 0.78, segments=14, mat_side=17, mat_top=17)
    # Neoclassical Yelagin Palace (`Елагин дворец`, Carlo Rossi, pale yellow/cream portico + central cupola) at (5160, -1005)
    epx, epy = 5160.0, -1005.0
    _add_box_prim(bm_hor, (epx, epy, 0.80), (140.0, 96.0, 0.16), yaw=0.0, mat_index=12)
    _add_box_prim(bm_hor, (epx, epy, 8.2), (62.0, 34.0, 15.0), yaw=0.0, mat_index=8)
    _add_pitched_hip_roof(bm_hor, epx, epy, 15.7, 62.0, 34.0, 4.2, 0.0, mat_roof=6, mat_cornice=3, mansard_flat=False)
    _add_disc_prism(bm_hor, epx, epy, 9.5, 9.2, 15.5, 22.0, segments=14, mat_side=8, mat_top=6)
    _add_disc_prism(bm_hor, epx, epy, 9.4, 2.2, 22.0, 27.5, segments=14, mat_side=6, mat_top=6)
    # 2nd Elagin Footbridge (over curved Srednyaya Nevka to Krestovsky/Divo Ostrov) & 3rd Elagin Footbridge (over Bolshaya Nevka to Primorsky)
    _add_box_prim(bm_hor, (4660.0, -1315.0, 6.4), (155.0, 11.0, 1.4), yaw=math.radians(82.0), mat_index=12)
    _add_box_prim(bm_hor, (4520.0, -725.0, 6.8), (188.0, 12.0, 1.4), yaw=math.radians(88.0), mat_index=12)
    # 1,050 Lush Forest Canopy Trees across wide almond-shaped Elagin Island (dedicated foliage mesh -> fast HIP BLAS!)
    for el_i in range(1250):
        tx_el = 3390.0 + 2060.0 * _det_hash(float(el_i), 11.0, salt=681)
        ty_el = -1285.0 + 520.0 * _det_hash(float(el_i), 23.0, salt=682)
        if ty_el > _polyline_y_at_x(tx_el, bolshaya_nevka_pts) - 78.0 or ty_el < _polyline_y_at_x(tx_el, srednyaya_nevka_pts) + 64.0:
            continue
        if any(((tx_el - px) / (rx + 12.0)) ** 2 + ((ty_el - py) / (ry + 12.0)) ** 2 < 1.0 for px, py, rx, ry in el_ponds):
            continue
        if math.hypot(tx_el - epx, ty_el - epy) < 78.0:
            continue
        _add_hor_tree(
            tx_el, ty_el, 0.74,
            15.0 + 6.5 * _det_hash(tx_el, ty_el, salt=683),
            6.5 + 2.8 * _det_hash(tx_el, ty_el, salt=684),
            is_pine=(el_i % 3 == 0),
            detailed=False,
        )

    # 3) KAMENNY ISLAND & EASTERN KRESTOVSKY / DIVO OSTROV PARKLAND (`Каменный остров / Диво Остров`, X=3960..6050, Y=-1620..-1120)
    km_xs = [3960.0, 4340.0, 4720.0, 5150.0, 5540.0, 5820.0, 6080.0]
    km_yn = [(_polyline_y_at_x(kx, srednyaya_nevka_pts) - 62.0) if kx <= 5680.0 else (_polyline_y_at_x(kx, bolshaya_nevka_pts) - 78.0) for kx in km_xs]
    km_ys = [-1620.0] * len(km_xs)
    _add_island_plateau(bm_hor, km_xs, km_ys, km_yn, z_bot=-1.30, z_top=0.72, mat_top=13, mat_side=12)
    # Iconic Divo Ostrov 55m White Ferris Wheel (`Колесо обозрения Диво Остров`) at (4180, -1520) on Krestovsky!
    fwx, fwy = 4180.0, -1520.0
    _add_strut(bm_hor, (fwx - 10.0, fwy - 12.0, 0.74), (fwx, fwy, 31.0), radius=0.95, segments=6, mat_index=20)
    _add_strut(bm_hor, (fwx + 10.0, fwy - 12.0, 0.74), (fwx, fwy, 31.0), radius=0.95, segments=6, mat_index=20)
    _add_strut(bm_hor, (fwx - 10.0, fwy + 12.0, 0.74), (fwx, fwy, 31.0), radius=0.95, segments=6, mat_index=20)
    _add_strut(bm_hor, (fwx + 10.0, fwy + 12.0, 0.74), (fwx, fwy, 31.0), radius=0.95, segments=6, mat_index=20)
    for fi in range(16):
        a0 = fi * math.tau / 16.0
        a1 = (fi + 1) * math.tau / 16.0
        r_fw = 25.0
        p0_fw = (fwx + r_fw * math.cos(a0), fwy, 31.0 + r_fw * math.sin(a0))
        p1_fw = (fwx + r_fw * math.cos(a1), fwy, 31.0 + r_fw * math.sin(a1))
        _add_strut(bm_hor, p0_fw, p1_fw, radius=0.55, segments=5, mat_index=20)
        if fi % 2 == 0:
            _add_strut(bm_hor, (fwx, fwy, 31.0), p0_fw, radius=0.22, segments=4, mat_index=20)
            _add_box_prim(bm_hor, (p0_fw[0], p0_fw[1], p0_fw[2] - 1.6), (2.4, 2.2, 2.6), yaw=0.0, mat_index=23 if (fi % 4 == 0) else 25)
    # 12 Aristocratic Neoclassical Kamenny Island Villas / Mansions nestled in dense parkland
    km_villas = []
    for kvi in range(12):
        kvx = 4340.0 + (kvi % 6) * 280.0 + (_det_hash(float(kvi), 13.0, salt=701) - 0.5) * 50.0
        kvy = -1425.0 if (kvi < 6) else -1535.0
        y_lim_v = (_polyline_y_at_x(kvx, srednyaya_nevka_pts) - 90.0) if kvx <= 5680.0 else (_polyline_y_at_x(kvx, bolshaya_nevka_pts) - 108.0)
        if kvy < y_lim_v:
            km_villas.append((kvx, kvy))
            _add_box_prim(bm_hor, (kvx, kvy, 0.80), (48.0, 36.0, 0.16), yaw=math.radians(8.0), mat_index=12)
            _add_box_prim(bm_hor, (kvx, kvy, 7.2), (34.0, 22.0, 13.0), yaw=math.radians(8.0), mat_index=8 if (kvi % 3 != 0) else 0)
            _add_pitched_hip_roof(bm_hor, kvx, kvy, 13.7, 34.0, 22.0, 3.6, math.radians(8.0), mat_roof=6 if (kvi % 2 == 0) else 7, mat_cornice=3, mansard_flat=False)
    for kti in range(680):
        tx_k = 3980.0 + 2060.0 * _det_hash(float(kti), 37.0, salt=705)
        ty_k = -1615.0 + 480.0 * _det_hash(float(kti), 53.0, salt=706)
        y_lim_k = (_polyline_y_at_x(tx_k, srednyaya_nevka_pts) - 66.0) if tx_k <= 5680.0 else (_polyline_y_at_x(tx_k, bolshaya_nevka_pts) - 86.0)
        if ty_k > y_lim_k or math.hypot(tx_k - fwx, ty_k - fwy) < 38.0:
            continue
        if any(math.hypot(tx_k - vx, ty_k - vy) < 34.0 for vx, vy in km_villas):
            continue
        _add_hor_tree(
            tx_k, ty_k, 0.74,
            14.5 + 6.0 * _det_hash(tx_k, ty_k, salt=707),
            6.4 + 2.6 * _det_hash(tx_k, ty_k, salt=708),
            is_pine=(kti % 3 == 0),
            detailed=False,
        )

    # 4) VERTICAL NORTH-SOUTH ORANGE RUNNING-TRACK STADIUM (`Стадион «Приморец»`, (3135, -515), Photo #2!) + Green Riverside Park Lawn
    stx_p, sty_p = 3135.0, -515.0
    st_yaw = math.radians(-8.0)
    c_st, s_st = math.cos(st_yaw), math.sin(st_yaw)
    _add_box_prim(bm_hor, (3055.0, -525.0, 0.36), (630.0, 195.0, 0.28), yaw=0.0, mat_index=13)
    # True vertical N-S oval terracotta-orange running track (92m E-W x 148m N-S w/ semicircular N/S ends!)
    _add_box_prim(bm_hor, (stx_p, sty_p, 0.56), (92.0, 62.0, 0.26), yaw=st_yaw, mat_index=25)
    for end_s in (-31.0, 31.0):
        _add_disc_prism(bm_hor, stx_p - end_s * s_st, sty_p + end_s * c_st, 46.0, 46.0, 0.44, 0.69, segments=20, mat_side=25, mat_top=25)
    # Crisp green football pitch inside oval track + white touchlines & center stripe + east white indoor sports hall!
    _add_box_prim(bm_hor, (stx_p, sty_p, 0.71), (62.0, 102.0, 0.08), yaw=st_yaw, mat_index=13)
    _add_box_prim(bm_hor, (stx_p, sty_p, 0.76), (58.0, 0.6, 0.02), yaw=st_yaw, mat_index=21)
    _add_box_prim(bm_hor, (stx_p + 66.0 * c_st, sty_p + 66.0 * s_st, 5.2), (24.0, 74.0, 9.2), yaw=st_yaw, mat_index=20)
    for zti in range(95):
        ztx = 2740.0 + 600.0 * _det_hash(float(zti), 61.0, salt=735)
        zty = -618.0 + 185.0 * _det_hash(float(zti), 73.0, salt=736)
        if math.hypot(ztx - stx_p, zty - sty_p) < 92.0 or _dist_to_zsd_north(ztx, zty) < 38.0 or math.hypot(ztx - ZSD_PRIMORSKIY_INTERCHANGE_XY[0], zty - ZSD_PRIMORSKIY_INTERCHANGE_XY[1]) < 120.0:
            continue
        _add_hor_tree(ztx, zty, 0.52, 12.5 + 4.0 * _det_hash(ztx, zty, salt=737), 5.0, is_pine=(zti % 3 == 0), detailed=True)

    # 5) Natural Organic Wooded Coastal Cove Belt between Piterland, Tri Vetra & Mistral (ZERO artificial 90-deg green rectangle carpet!)
    osm_prim_excl = (
        (1938.0, 2136.0, -640.0, -525.0),  # Tri Vetra / waterfront block
        (2355.0, 2425.0, -560.0, -502.0),  # Small lakeside pavilion building
        (2525.0, 2715.0, -602.0, -430.0),  # Mistral / Briz / Norte
    )
    for pwi in range(420):
        tx_pw = 1915.0 + 625.0 * _det_hash(float(pwi), 29.0, salt=711)
        ty_pw = -630.0 + 230.0 * _det_hash(float(pwi), 41.0, salt=712)
        if ty_pw < _polyline_y_at_x(tx_pw, prim_shore_pts) + 14.0:
            continue  # Strictly north of carved deep bay cove water!
        if any(x0 <= tx_pw <= x1 and y0 <= ty_pw <= y1 for x0, x1, y0, y1 in osm_prim_excl):
            continue
        _add_hor_tree(
            tx_pw, ty_pw, 0.36,
            13.0 + 5.5 * _det_hash(tx_pw, ty_pw, salt=713),
            5.6 + 2.4 * _det_hash(tx_pw, ty_pw, salt=714),
            is_pine=(pwi % 2 == 0),
            detailed=True,
        )

    # Staraya Derevnya / Chernaya Rechka / Ushakovskaya Embankment Belt (X=2760..6780, strictly NORTH of Bolshaya Nevka, clear of ZSD & Primorets stadium!)
    for sd_x in range(2760, 6780, 132):
        for sd_y in (-1240, -1100, -960, -820, -680, -540, -400, -260, -120, 20):
            if sd_y < _polyline_y_at_x(float(sd_x), bolshaya_nevka_pts) + 122.0:
                continue
            if sd_x < 3340 and sd_y < -520:
                continue
            if math.hypot(float(sd_x) - stx_p, float(sd_y) - sty_p) < 115.0:
                continue  # Keep Primorets orange stadium clear!
            if sd_x >= 4500 and sd_y >= -520:
                continue  # Handled by outer_zones north of -560
            if _dist_to_zsd_north(float(sd_x), float(sd_y)) < 102.0 or math.hypot(float(sd_x) - ZSD_PRIMORSKIY_INTERCHANGE_XY[0], float(sd_y) - ZSD_PRIMORSKIY_INTERCHANGE_XY[1]) < 155.0:
                continue
            hs_sd = _det_hash(float(sd_x), float(sd_y), salt=691)
            sh_sd = _det_hash(float(sd_x), float(sd_y), salt=692)
            _add_box_prim(bm_hor, (float(sd_x), float(sd_y), -0.18), (132.0, 140.0, 1.20), yaw=0.0, mat_index=11)
            _add_box_prim(bm_hor, (float(sd_x), float(sd_y), 0.56), (108.0, 112.0, 0.28), yaw=0.0, mat_index=12)
            _add_box_prim(bm_hor, (float(sd_x), float(sd_y), 0.68), (74.0, 74.0, 0.20), yaw=0.0, mat_index=13)
            bh_sd = 24.0 + 26.0 * sh_sd
            wm_sd = 8 if hs_sd < 0.50 else (9 if hs_sd < 0.80 else 2)
            rm_sd = 6 if hs_sd > 0.48 else 7
            _add_spb_modern_tower_block(bm_hor, float(sd_x), float(sd_y) - 36.0, 0.28, 92.0, 16.0, bh_sd, 0.0, wm_sd, 3, 10, 12, rm_sd, sh_sd, add_balconies=False)
            _add_spb_modern_tower_block(bm_hor, float(sd_x) + 34.0, float(sd_y) + 12.0, 0.28, 16.0, 72.0, bh_sd * 0.86, 0.0, 8 if wm_sd != 8 else 9, 3, 10, 12, rm_sd, sh_sd, add_balconies=False)
            _add_hor_tree(float(sd_x) - 18.0, float(sd_y) + 8.0, 0.74, 14.5, 5.8, is_pine=False, detailed=False)

    # South bank green riverside pocket park (`сквер`) filling the small Namyv-VO / Vasilievsky transition wedge cleanly!
    _add_box_prim(bm_hor, (2835.0, -2710.0, 0.62), (110.0, 88.0, 0.28), yaw=math.radians(-20.0), mat_index=13)
    for wti in range(18):
        wtx = 2785.0 + 95.0 * _det_hash(float(wti), 71.0, salt=641)
        wty = -2750.0 + 72.0 * _det_hash(float(wti), 83.0, salt=642)
        if _dist_to_river(wtx, wty, malaya_neva_pts) > 156.0:
            _add_hor_tree(wtx, wty, 0.74, 13.5 + 3.5 * _det_hash(wtx, wty, salt=643), 5.6, is_pine=(wti % 2 != 0), detailed=True)

    # Continuous lush Smolenskoye & Dekabristov Woodland Park along Smolenka River (exact non-overlapping strips + dense 500-tree canopy!)
    for s_ix in range(3200, 4720, 90):
        sx_c = float(s_ix) + 45.0
        sy_r = _polyline_y_at_x(sx_c, smolenka_pts)
        _add_box_prim(bm_hor, (sx_c, sy_r + 160.0, 0.56), (90.0, 240.0, 0.34), yaw=0.0, mat_index=13)
        _add_box_prim(bm_hor, (sx_c, sy_r - 160.0, 0.56), (90.0, 240.0, 0.34), yaw=0.0, mat_index=13)
    for sp_i in range(520):
        tx_s = 3220.0 + 1500.0 * _det_hash(float(sp_i), 43.0, salt=611)
        ty_s = -4760.0 + 720.0 * _det_hash(float(sp_i), 59.0, salt=612)
        if _dist_to_river(tx_s, ty_s, smolenka_pts) < 46.0 or not _is_smolenskoye_park(tx_s, ty_s):
            continue
        _add_hor_tree(
            tx_s, ty_s, 0.74,
            14.5 + 5.5 * _det_hash(tx_s, ty_s, salt=613),
            6.4 + 2.6 * _det_hash(tx_s, ty_s, salt=614),
            is_pine=(sp_i % 3 == 0),
        )

    # Betankura Cable-Stayed Bridge over Malaya Neva (4950, -3380) + Tuchkov Bridge (5920, -4130) + Birzhevoy Bridge (6780, -4640)
    for br_x, br_y, br_yaw, is_cable in (
        (4950.0, -3380.0, math.radians(68.0), True),
        (5920.0, -4130.0, math.radians(52.0), False),
        (6780.0, -4640.0, math.radians(62.0), False),
    ):
        _add_box_prim(bm_hor, (br_x, br_y, 10.2), (320.0, 26.0, 2.2), yaw=br_yaw, mat_index=12)
        _add_box_prim(bm_hor, (br_x, br_y, 11.4), (316.0, 21.0, 0.25), yaw=br_yaw, mat_index=11)
        # River concrete piers
        for po in (-95.0, -32.0, 32.0, 95.0):
            px_p = br_x + po * math.cos(br_yaw)
            py_p = br_y + po * math.sin(br_yaw)
            _add_box_prim(bm_hor, (px_p, py_p, 4.8), (6.5, 22.0, 9.2), yaw=br_yaw, mat_index=12)
        if is_cable:
            _add_disc_prism(bm_hor, br_x, br_y, 3.2, 1.4, 2.0, 49.0, segments=6, mat_side=20, mat_top=20)
            for cs_o in (-108.0, -72.0, -36.0, 36.0, 72.0, 108.0):
                cx_s = br_x + cs_o * math.cos(br_yaw)
                cy_s = br_y + cs_o * math.sin(br_yaw)
                _add_strut(bm_hor, (br_x, br_y, 46.5), (cx_s, cy_s, 11.2), radius=0.28, segments=4, mat_index=20)

    # Helper: Closed 4-Sided St. Petersburg Historic Perimeter Courtyard Block (`квартал-колодец`) at arbitrary island street orientation `byaw`
    def _add_spb_perimeter_block(bm_b, gx, gy, byaw, bw_blk, bd_blk, sh, sw, sd):
        zg = 0.28
        wing_t = 14.0
        ch, sh_a = math.cos(byaw), math.sin(byaw)
        half_w = bw_blk * 0.5
        half_d = bd_blk * 0.5
        # Granite sidewalk apron (Z top ~ 0.64m) + lush green inner courtyard (`двор-колодец`, Z top ~ 0.74m)
        _add_box_prim(bm_b, (gx, gy, zg + 0.22), (bw_blk + 4.5, bd_blk + 4.5, 0.28), yaw=byaw, mat_index=12)
        _add_box_prim(bm_b, (gx, gy, zg + 0.36), (bw_blk - wing_t * 2.0, bd_blk - wing_t * 2.0, 0.20), yaw=byaw, mat_index=13)
        # 3 tall courtyard trees inside every historic block (routed to dedicated foliage mesh!)
        for cti, (ctu, ctv) in enumerate(((-13.0, -7.0), (13.0, 7.0), (0.0, 0.0))):
            tx_c = gx + ctu * ch - ctv * sh_a
            ty_c = gy + ctu * sh_a + ctv * ch
            _add_hor_tree(
                tx_c, ty_c, zg + 0.44,
                12.5 + 3.4 * _det_hash(tx_c, ty_c, salt=580 + cti),
                4.5 + 1.3 * sw, is_pine=(cti % 2 != 0),
            )
        h_base = 18.0 + 6.8 * sh
        # 2 touching historic houses along North & South street facades
        for side_y in (-1.0, 1.0):
            lv_f = side_y * (half_d - wing_t * 0.5)
            for seg_i in (0, 1):
                lu_f = -half_w * 0.5 if seg_i == 0 else half_w * 0.5
                wx_f = gx + lu_f * ch - lv_f * sh_a
                wy_f = gy + lu_f * sh_a + lv_f * ch
                s_seg = _det_hash(wx_f, wy_f, salt=590)
                bh_s = h_base + (s_seg - 0.5) * 4.8
                wm_s = 0 if s_seg < 0.64 else (8 if s_seg < 0.88 else 2)
                rm_s = 6 if (_det_hash(wx_f, wy_f, salt=591) > 0.45) else 7
                _add_box_prim(bm_b, (wx_f, wy_f, zg + bh_s * 0.5), (half_w + 0.5, wing_t, bh_s), yaw=byaw, mat_index=wm_s)
                _add_pitched_hip_roof(bm_b, wx_f, wy_f, zg + bh_s, half_w + 0.5, wing_t, 3.2 + 1.8 * s_seg, byaw, mat_roof=rm_s, mat_cornice=3, mansard_flat=(s_seg > 0.72))
        # East & West closing facades
        inner_l = bd_blk - wing_t * 2.0 + 0.9
        for side_x in (-1.0, 1.0):
            lu_e = side_x * (half_w - wing_t * 0.5)
            wx_e = gx + lu_e * ch
            wy_e = gy + lu_e * sh_a
            s_e = _det_hash(wx_e, wy_e, salt=593)
            bh_e = h_base + (s_e - 0.5) * 4.2
            wm_e = 0 if s_e < 0.68 else 8
            rm_e = 6 if (_det_hash(wx_e, wy_e, salt=594) > 0.48) else 7
            _add_box_prim(bm_b, (wx_e, wy_e, zg + bh_e * 0.5), (wing_t, inner_l, bh_e), yaw=byaw, mat_index=wm_e)
            _add_pitched_hip_roof(bm_b, wx_e, wy_e, zg + bh_e, wing_t, inner_l, 3.0 + 1.6 * s_e, byaw, mat_roof=rm_e, mat_cornice=3, mansard_flat=(s_e > 0.70))
        # Classic Art Nouveau corner turret (~16%)
        if _det_hash(gx, gy, salt=485) > 0.84:
            lu_t, lv_t = -half_w + 5.0, -half_d + 5.0
            tx, ty = gx + lu_t * ch - lv_t * sh_a, gy + lu_t * sh_a + lv_t * ch
            rm_t = 6 if sd > 0.45 else 7
            _add_disc_prism(bm_b, tx, ty, 4.2, 3.9, zg + h_base, zg + h_base + 5.5, segments=8, mat_side=0, mat_top=rm_t)
            _add_disc_prism(bm_b, tx, ty, 4.4, 0.25, zg + h_base + 5.5, zg + h_base + 12.0, segments=8, mat_side=rm_t, mat_top=rm_t)
        # Warm avenue streetlamp at intersection corner
        if _det_hash(gx, gy, salt=88) > 0.50:
            lu_l, lv_l = -half_w - 3.5, -half_d - 3.5
            _add_disc_prism(bm_b, gx + lu_l * ch - lv_l * sh_a, gy + lu_l * sh_a + lv_l * ch, 0.85, 0.85, zg + 5.0, zg + 6.4, segments=6, mat_side=4, mat_top=4, cap_bot=True)

    # Historic Core Island A: VASILIEVSKY ISLAND (South of Malaya Neva) — Authentic -20° Lines & Prospekts Orientation!
    hor_count = 0
    yaw_vo = math.radians(-20.0)
    c_vo, s_vo = math.cos(yaw_vo), math.sin(yaw_vo)
    ox_vo, oy_vo = 4700.0, -4450.0
    for iu in range(-28, 30):
        for iv in range(-22, 24):
            u_l = iu * 104.0 + (iv % 2) * 14.0
            v_l = iv * 92.0
            gx = ox_vo + u_l * c_vo - v_l * s_vo
            gy = oy_vo + u_l * s_vo + v_l * c_vo
            if gx < 2850.0 or gx > 6740.0 or gy < -6200.0 or gy > -1500.0:
                continue
            if gy > _polyline_y_at_x(gx, malaya_neva_pts) - 195.0:
                continue  # Strictly south of Malaya Neva!
            if _dist_to_river(gx, gy, malaya_neva_pts) < 195.0 or _dist_to_river(gx, gy, smolenka_pts) < 74.0:
                continue
            if _is_smolenskoye_park(gx, gy) or math.hypot(gx - 6550.0, gy + 5550.0) < 135.0:
                continue
            hs = _det_hash(gx, gy, salt=81)
            sh = _det_hash(gx, gy, salt=84)
            sw = _det_hash(gx, gy, salt=85)
            sd = _det_hash(gx, gy, salt=86)
            if hs < 0.06:
                # Neighborhood green garden square (`сквер`) inside Vasilievsky
                _add_box_prim(bm_hor, (gx, gy, 0.56), (86.0, 74.0, 0.34), yaw=yaw_vo, mat_index=13)
                for pti in range(8):
                    tu_p = -28.0 + (pti % 4) * 19.0
                    tv_p = -18.0 + (pti // 4) * 36.0
                    _add_hor_tree(gx + tu_p * c_vo - tv_p * s_vo, gy + tu_p * s_vo + tv_p * c_vo, 0.74, 13.0 + 4.0 * _det_hash(gx, gy, salt=540 + pti), 5.2, is_pine=(pti % 3 == 0))
                continue
            _add_spb_perimeter_block(bm_hor, gx, gy, yaw_vo, 84.0 + 4.0 * sw, 72.0 + 4.0 * sd, sh, sw, sd)
            hor_count += 1

    # Historic Core Island B: PETROGRADSKAYA SIDE (North of Malaya Neva) — Authentic +14° Staggered Historic Quarter Grid (ZERO Manhattan bowling alleys!)
    yaw_ps = math.radians(14.0)
    c_ps, s_ps = math.cos(yaw_ps), math.sin(yaw_ps)
    ox_ps, oy_ps = 4850.0, -2450.0
    for iu in range(-26, 28):
        for iv in range(-22, 22):
            u_l = iu * 102.0 + (iv % 3) * 28.0
            v_l = iv * 90.0
            gx = ox_ps + u_l * c_ps - v_l * s_ps
            gy = oy_ps + u_l * s_ps + v_l * c_ps
            if gx < 2850.0 or gx > 6740.0 or gy < -4800.0 or gy > -1480.0:
                continue
            if gy < _polyline_y_at_x(gx, malaya_neva_pts) + 195.0:
                continue  # Strictly north of Malaya Neva!
            if gx < 4450.0 and gy > _polyline_y_at_x(gx, malaya_nevka_pts) - 105.0:
                continue  # Strictly preserve Primorsky Victory Park, Divo Ostrov & Malaya Nevka channel!
            if gx < 3320.0 and gy > -2680.0:
                continue  # Keep Rechnoy Yacht Club ring-mole & western Petrovsky Spit 100% clear of historic blocks!
            if _dist_to_river(gx, gy, malaya_neva_pts) < 195.0 or _dist_to_river(gx, gy, malaya_nevka_pts) < 135.0 or _is_petrovsky_park(gx, gy) or math.hypot(gx - 6650.0, gy + 4080.0) < 115.0 or math.hypot(gx - 6720.0, gy + 1620.0) < 95.0:
                continue
            hs = _det_hash(gx, gy, salt=91)
            sh = _det_hash(gx, gy, salt=94)
            sw = _det_hash(gx, gy, salt=95)
            sd = _det_hash(gx, gy, salt=96)
            if hs < 0.08:
                _add_box_prim(bm_hor, (gx, gy, 0.56), (84.0, 72.0, 0.34), yaw=yaw_ps, mat_index=13)
                for pti in range(8):
                    tu_p = -26.0 + (pti % 4) * 18.0
                    tv_p = -18.0 + (pti // 4) * 34.0
                    _add_hor_tree(gx + tu_p * c_ps - tv_p * s_ps, gy + tu_p * s_ps + tv_p * c_ps, 0.74, 13.5 + 4.0 * _det_hash(gx, gy, salt=550 + pti), 5.4, is_pine=(pti % 3 == 0))
                continue
            _add_spb_perimeter_block(bm_hor, gx, gy, yaw_ps, 82.0 + 6.0 * sw, 70.0 + 6.0 * sd, sh, sw, sd)
            hor_count += 1

    # Continuous Eastern St. Petersburg Urban Horizon (Central / Nevsky / Vyborgskaya / Kalininsky: X=6780..11800, Y=-6600..-1150)
    # Eliminates open-ocean cutoff behind St. Isaac's Cathedral & Peter & Paul Fortress!
    gx_e = 6820.0
    while gx_e <= 11650.0:
        gy_e = -6550.0
        while gy_e <= -1200.0:
            if _dist_to_river(gx_e, gy_e, malaya_neva_pts) < 185.0:
                gy_e += 155.0
                continue
            hse = _det_hash(gx_e, gy_e, salt=621)
            she = _det_hash(gx_e, gy_e, salt=622)
            swe = _det_hash(gx_e, gy_e, salt=623)
            sde = _det_hash(gx_e, gy_e, salt=624)
            jx_e = gx_e + (swe - 0.5) * 24.0
            jy_e = gy_e + (sde - 0.5) * 24.0
            if hse < 0.14:
                # Eastern city parks (Summer Garden, Tauride Garden, Sosnovka / Polyustrovo green patches)
                _add_box_prim(bm_hor, (jx_e, jy_e, 0.56), (138.0, 128.0, 0.34), yaw=0.0, mat_index=13)
                for pti in range(4):
                    _add_hor_tree(jx_e + (-35.0 if pti % 2 == 0 else 35.0), jy_e + (-30.0 if pti < 2 else 30.0), 0.74, 15.0 + 4.0 * swe, 7.5, is_pine=(pti % 2 == 0))
            else:
                # Historic Central SPb (6800..9000, 20-30m w/ pitched roofs) transitioning to outer Nevsky/Kalininsky blocks (9000..11650, 30-52m)
                is_outer = gx_e > 9000.0
                bh_e = (30.0 + 22.0 * she) if is_outer else (19.0 + 10.0 * she)
                yaw_e = math.radians(-12.0 if jy_e < _polyline_y_at_x(jx_e, malaya_neva_pts) else 10.0)
                rm_e = 6 if (_det_hash(jx_e, jy_e, salt=625) > 0.46) else 7
                wm_e = (8 if hse < 0.55 else 9) if is_outer else (0 if hse < 0.70 else 8)
                bw_e = 96.0 + 28.0 * swe
                bd_e = 24.0 + 10.0 * sde
                _add_box_prim(bm_hor, (jx_e, jy_e, 0.28 + bh_e * 0.5), (bw_e, bd_e, bh_e), yaw=yaw_e, mat_index=wm_e)
                _add_pitched_hip_roof(bm_hor, jx_e, jy_e, 0.28 + bh_e, bw_e, bd_e, 3.8, yaw_e, mat_roof=rm_e, mat_cornice=3, mansard_flat=is_outer)
                # Perpendicular L-wing closing the distant quarter
                _add_box_prim(bm_hor, (jx_e + 22.0, jy_e + 40.0, 0.28 + bh_e * 0.45), (bd_e, bw_e * 0.72, bh_e * 0.90), yaw=yaw_e, mat_index=wm_e)
                _add_pitched_hip_roof(bm_hor, jx_e + 22.0, jy_e + 40.0, 0.28 + bh_e * 0.90, bd_e, bw_e * 0.72, 3.4, yaw_e, mat_roof=rm_e, mat_cornice=3, mansard_flat=is_outer)
                hor_count += 1
            gy_e += 155.0
        gx_e += 165.0

    # Iconic Real St. Petersburg Horizon Landmarks at true geographic bearings (breaking flat skyline!)
    # 1) St. Isaac's Cathedral (Исаакиевский собор, 101.5m Golden Dome)
    ix, iy = 6550.0, -5550.0
    zi = _ground_z_at(ix, iy, z_sampler)
    _add_box_prim(bm_hor, (ix, iy, zi + 18.0), (102.0, 92.0, 36.0), yaw=0.0, mat_index=8)
    _add_disc_prism(bm_hor, ix, iy, 17.5, 17.5, zi + 36.0, zi + 66.0, segments=16, mat_side=8, mat_top=12)
    _add_disc_prism(bm_hor, ix, iy, 17.8, 12.0, zi + 66.0, zi + 78.0, segments=16, mat_side=18, mat_top=18)
    _add_disc_prism(bm_hor, ix, iy, 12.0, 3.2, zi + 78.0, zi + 88.0, segments=16, mat_side=18, mat_top=18)
    _add_disc_prism(bm_hor, ix, iy, 3.2, 0.5, zi + 88.0, zi + 101.5, segments=10, mat_side=18, mat_top=18)
    for bdx in (-34.0, 34.0):
        for bdy in (-30.0, 30.0):
            _add_disc_prism(bm_hor, ix + bdx, iy + bdy, 5.2, 4.8, zi + 36.0, zi + 52.0, segments=8, mat_side=8, mat_top=18)
            _add_disc_prism(bm_hor, ix + bdx, iy + bdy, 5.0, 0.6, zi + 52.0, zi + 60.0, segments=8, mat_side=18, mat_top=18)

    # 2) Peter & Paul Cathedral (Петропавловский собор, 122.5m Golden Needle Spire!)
    ppx, ppy = 6650.0, -4080.0
    zpp = _ground_z_at(ppx, ppy, z_sampler)
    _add_box_prim(bm_hor, (ppx, ppy, zpp + 16.0), (34.0, 24.0, 32.0), yaw=0.0, mat_index=8)
    _add_box_prim(bm_hor, (ppx - 8.0, ppy, zpp + 46.0), (14.0, 14.0, 28.0), yaw=0.0, mat_index=8)
    _add_disc_prism(bm_hor, ppx - 8.0, ppy, 6.2, 4.4, zpp + 60.0, zpp + 76.0, segments=8, mat_side=18, mat_top=18)
    _add_disc_prism(bm_hor, ppx - 8.0, ppy, 4.2, 0.18, zpp + 76.0, zpp + 122.5, segments=8, mat_side=18, mat_top=18)

    # 3) St. Petersburg TV Tower (Телебашня, 310m red-and-white lattice mast on Aptekarsky Island)
    tvx, tvy = 6720.0, -1620.0
    ztv = _ground_z_at(tvx, tvy, z_sampler)
    for t_seg in range(8):
        z_s0 = ztv + t_seg * 26.0
        z_s1 = z_s0 + 26.0
        r_s0 = max(2.2, 16.0 - t_seg * 1.75)
        r_s1 = max(2.0, 16.0 - (t_seg + 1) * 1.75)
        _add_disc_prism(bm_hor, tvx, tvy, r_s0, r_s1, z_s0, z_s1, segments=6, mat_side=(19 if t_seg % 2 == 0 else 20), mat_top=20)
    _add_disc_prism(bm_hor, tvx, tvy, 7.8, 7.2, ztv + 198.0, ztv + 206.0, segments=12, mat_side=20, mat_top=3)
    _add_disc_prism(bm_hor, tvx, tvy, 2.0, 0.35, ztv + 208.0, ztv + 310.0, segments=6, mat_side=19, mat_top=19)

    # 4) St. Petersburg Big Sea Port (`Большой порт Санкт-Петербург`, Kanonersky / Gutuevsky Terminals visible on far-right of L83 Panorama!)
    # 14 Iconic Blue & Orange Container Gantry Cranes + Stacked Colorful Shipping Container Yards + Port Terminal Sheds + 3 Docked Freighters
    port_berth_y = -6280.0
    _add_box_prim(bm_hor, (3350.0, port_berth_y - 165.0, 0.45), (2100.0, 340.0, 1.3), yaw=0.0, mat_index=12)
    for ci_p in range(14):
        cx_p = 2420.0 + ci_p * 135.0
        cy_p = port_berth_y - 24.0
        cm_p = 23 if (ci_p % 2 == 0) else 25  # Classic St. Petersburg Baltic port blue & orange gantry cranes!
        # Twin portal A-frame legs (38m tall) + horizontal 52m sea-side jib boom
        for lx_o in (-7.5, 7.5):
            _add_strut(bm_hor, (cx_p + lx_o, cy_p - 10.0, 1.1), (cx_p + lx_o, cy_p - 4.0, 40.0), radius=1.1, segments=5, mat_index=cm_p)
            _add_strut(bm_hor, (cx_p + lx_o, cy_p + 10.0, 1.1), (cx_p + lx_o, cy_p + 4.0, 40.0), radius=1.1, segments=5, mat_index=cm_p)
        _add_box_prim(bm_hor, (cx_p, cy_p + 8.0, 36.0), (17.0, 56.0, 3.2), yaw=0.0, mat_index=cm_p)
        _add_strut(bm_hor, (cx_p, cy_p - 2.0, 47.0), (cx_p, cy_p + 34.0, 37.0), radius=0.55, segments=4, mat_index=cm_p)
        # Stacked colorful container rows behind berth
        for row_i in range(3):
            ct_m = (23, 25, 19, 20)[(ci_p + row_i) % 4]
            _add_box_prim(bm_hor, (cx_p, cy_p - 68.0 - row_i * 26.0, 6.2), (105.0, 15.0, 10.5), yaw=0.0, mat_index=ct_m)
        if ci_p % 3 == 0:
            _add_box_prim(bm_hor, (cx_p + 55.0, cy_p - 210.0, 8.0), (165.0, 52.0, 14.5), yaw=0.0, mat_index=9)
    # 3 Docked Baltic Cargo / Container Freighters moored along the Sea Port quay
    for fx_p in (2680.0, 3360.0, 4020.0):
        _add_box_prim(bm_hor, (fx_p, port_berth_y + 26.0, 6.0), (165.0, 26.0, 11.5), yaw=0.0, mat_index=19)
        _add_box_prim(bm_hor, (fx_p - 54.0, port_berth_y + 26.0, 18.0), (26.0, 22.0, 15.0), yaw=0.0, mat_index=20)
        _add_box_prim(bm_hor, (fx_p + 18.0, port_berth_y + 26.0, 15.5), (96.0, 21.0, 8.5), yaw=0.0, mat_index=23)

    # Outer Modern Belts (Komendantsky / Kalininsky strictly NORTH of Bolshaya Nevka extending to X=11200 + Southern Baltic Pearl)
    # Per-block grounded granite & green courtyard lawns (NO floating flat Z=+4m slab burying southern courtyards!)
    outer_zones = [
        (4500.0, 7200.0, -560.0, 3200.0, 144.0, 140.0, 34.0, 66.0, 8),
        (7200.0, 11200.0, -560.0, 3200.0, 188.0, 180.0, 34.0, 64.0, 8),
        (-3000.0, 4600.0, -13600.0, -11700.0, 168.0, 158.0, 32.0, 58.0, 9),
    ]
    for xs0, xs1, ys0, ys1, stx, sty, h_min, h_max, m_pref in outer_zones:
        gx = xs0
        while gx <= xs1:
            gy = ys0
            while gy <= ys1:
                hs = _det_hash(gx, gy, salt=81)
                if hs > 0.10:
                    jx = gx + (_det_hash(gx, gy, salt=82) - 0.5) * 20.0
                    jy = gy + (_det_hash(gx, gy, salt=83) - 0.5) * 20.0
                    if _dist_to_river(jx, jy, bolshaya_nevka_pts) < 130.0 or _dist_to_river(jx, jy, srednyaya_nevka_pts) < 95.0 or _dist_to_zsd_north(jx, jy) < 102.0:
                        gy += sty
                        continue
                    zg = _ground_z_at(jx, jy, z_sampler)
                    sh = _det_hash(gx, gy, salt=84)
                    sw = _det_hash(gx, gy, salt=85)
                    sd = _det_hash(gx, gy, salt=86)
                    bh = h_min + (h_max - h_min) * sh
                    byaw = math.radians(11.0) + (math.pi * 0.5 if _det_hash(gx, gy, salt=87) > 0.5 else 0.0)
                    ch, sh_a = math.cos(byaw), math.sin(byaw)
                    roof_m = 6 if (_det_hash(gx, gy, salt=483) > 0.44) else 7
                    bw = 56.0 + 32.0 * sw
                    bd = 16.0 + 7.0 * sd
                    wm = m_pref if hs < 0.58 else (9 if m_pref == 8 else 8) if hs < 0.86 else 2
                    # Per-block grounded dark-asphalt avenue + green courtyard lawn (follows real terrain slope cleanly!)
                    _add_box_prim(bm_hor, (jx, jy, zg - 0.25), (stx, sty, 0.80), yaw=0.0, mat_index=11)
                    _add_box_prim(bm_hor, (jx, jy, zg + 0.26), (stx - 26.0, sty - 26.0, 0.24), yaw=0.0, mat_index=13)
                    if jx <= 6600.0 and jy <= 1100.0:
                        _add_hor_tree(jx - 16.0, jy + 14.0, zg + 0.38, 14.5 + 3.5 * sw, 6.0, is_pine=(hs <= 0.5))
                    _add_spb_modern_tower_block(bm_hor, jx, jy, zg - 0.3, bw, bd, bh, byaw, wm, 3, 10, 3, roof_m, sh, add_balconies=False)
                    if _det_hash(gx, gy, salt=89) > 0.20:
                        wx = jx + (bw * 0.36) * ch - (bd * 1.15) * sh_a
                        wy = jy + (bw * 0.36) * sh_a + (bd * 1.15) * ch
                        _add_spb_modern_tower_block(bm_hor, wx, wy, zg - 0.3, bd, bw * 0.68, bh * (0.76 + 0.22 * sd), byaw, wm, 3, 10, 3, roof_m, sd, add_balconies=False)
                    hor_count += 1
                gy += sty
            gx += stx

    obj_hor = _finalize_bmesh_obj(
        bm_hor, "Mesh_SPB_City_Horizon_Skyline", "SPB_City_Horizon_Skyline",
        parent_col, [mat_city, mat_hor_muted, mat_brick, mat_mullion, mat_lamp, mat_urb_gnd, mat_roof_green, mat_roof_terra, mat_cream, mat_grey, mat_office_sky, mat_namyv_asph, mat_namyv_gran, mat_namyv_lawn, mat_sky_pine, mat_sky_birch, mat_sky_bark, mat_river_water, mat_gold_dome, mat_tv_red, mat_tv_white, mat_namyv_paint, mat_n_car_s, mat_n_car_b, mat_n_tail, mat_port_orange], stage=1,
    )
    if obj_hor:
        obj_hor["horizon_buildings_count"] = hor_count

    obj_hor_trees = _finalize_bmesh_obj(
        bm_hor_trees, "Mesh_SPB_City_Horizon_Foliage", "SPB_City_Horizon_Foliage",
        parent_col, [mat_sky_pine, mat_sky_birch, mat_sky_bark], stage=1,
    )

    return [o for o in (obj_namyv, obj_hor, obj_hor_trees) if o is not None]


# ==============================================================================
# 7. COASTAL PARK LANDSCAPING (KRESTOVSKY, PARK 300, LAKHTA PLAZA, HWY VERGES)
# ==============================================================================

def _dist_point_seg_sq(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    d2 = vx * vx + vy * vy
    if d2 < 1e-8:
        dx, dy = px - ax, py - ay
        return dx * dx + dy * dy
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / d2))
    dx, dy = px - (ax + t * vx), py - (ay + t * vy)
    return dx * dx + dy * dy


def _min_dist_to_polylines(px, py, polys_bbox):
    best_d2 = float("inf")
    for x0, x1, y0, y1, pts in polys_bbox:
        if px < x0 - 40.0 or px > x1 + 40.0 or py < y0 - 40.0 or py > y1 + 40.0:
            continue
        for i in range(len(pts) - 1):
            d2 = _dist_point_seg_sq(px, py, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
            if d2 < best_d2:
                best_d2 = d2
    return math.sqrt(best_d2) if best_d2 < float("inf") else 9999.0


def _add_landscape_foliage(bm, x, y, zg, seed, mode="mix"):
    """Adds a multi-cluster organic Baltic pine, birch tree, or rounded coastal shrub grounded at zg."""
    _add_organic_foliage_cluster(bm, x, y, zg, seed, mode=mode, mat_pine=0, mat_birch=1, mat_bark=2)


def _build_coastal_park_landscaping(parent_col, mats, osm_data, z_sampler):
    """
    Builds dense multi-height Baltic pine, birch & coastal shrub landscaping:
    - Krestovsky Island parklands & green grass under/alongside ZSD (`X=2000..2680, Y=-1980..-1220`)
    - Park 300-letiya coastal & western lawns (`X=580..1850, Y=-720..-210`)
    - Lakhta Plaza / Tinkoff Arena waterfront parks (`X=400..760, Y=-70..340`)
    - Primorskoye Shosse / Savushkina coastal highway green verges
    Strictly avoids buildings, roads, bridges, Gazprom Arena, water & Hero Peninsula.
    """
    mat_pine = _resolve_mat(mats, ["baltic_pine_foliage"], "Fallback_Coast_Pine", (0.04, 0.14, 0.04, 1.0), roughness=0.78)
    mat_birch = _resolve_mat(mats, ["baltic_birch_foliage"], "Fallback_Coast_Birch", (0.09, 0.24, 0.05, 1.0), roughness=0.74)
    mat_bark = _resolve_mat(mats, ["tree_trunk_bark"], "Fallback_Coast_Bark", (0.20, 0.14, 0.10, 1.0), roughness=0.88)

    # Precompute building exclusion boxes in target belt (-1450..2800, -2100..650)
    bldg_boxes = []
    for b in osm_data.get("buildings", []):
        pts = b.get("outer_xy") or []
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if x1 < -1450.0 or x0 > 2800.0 or y1 < -2100.0 or y0 > 650.0:
            continue
        bldg_boxes.append((x0 - 5.0, x1 + 5.0, y0 - 5.0, y1 + 5.0))

    # Precompute road polylines in target belt: separate wide roadways vs narrow park footpaths
    drive_polys = []
    path_polys = []
    hwy_polys = []
    for r in osm_data.get("roads_bridges", []):
        pts = r.get("pts_xy") or []
        if len(pts) < 2:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if x1 < -1450.0 or x0 > 2800.0 or y1 < -2100.0 or y0 > 650.0:
            continue
        entry = (x0, x1, y0, y1, pts)
        rk = str(r.get("kind") or r.get("highway") or "").lower()
        if rk in ("footway", "path", "cycleway", "steps", "pedestrian", "track"):
            path_polys.append(entry)
        elif rk == "service":
            path_polys.append(entry)
        else:
            drive_polys.append(entry)
        if rk in ("motorway", "trunk", "primary", "motorway_link", "trunk_link"):
            hwy_polys.append(entry)

    zsd_spine_box = [(1890.0, 2700.0, -2600.0, -650.0, [
        (2647.4, -689.6), (2509.2, -776.8), (2279.2, -899.8), (2176.4, -968.9),
        (2086.9, -1057.2), (2011.7, -1176.0), (1974.8, -1262.1), (1946.5, -1470.2),
        (1979.2, -1641.0), (2068.5, -1859.1), (2105.5, -1999.9), (2149.8, -2578.9),
    ])]
    yakht_box = [(1880.0, 2160.0, -1280.0, -720.0, [
        (1890.8, -741.9), (1958.5, -978.2), (2141.5, -1256.5),
    ])]

    def _is_clear(px, py, min_road=11.0, check_z=True):
        if _in_peninsula_kz2_zone(px, py):
            return None
        # Exclude TPK / Novaya Lakhta / Lakhta Plaza interior & hero buildings
        if -660.0 <= px <= 90.0 and 95.0 <= py <= 355.0:
            return None
        dx_ga = px - GAZPROM_ARENA_CENTER[0]
        dy_ga = py - GAZPROM_ARENA_CENTER[1]
        if math.hypot(dx_ga, dy_ga) < 288.0:
            return None
        # Exclude Kirov Square & Victory Park Central Alley (`Батарейная дорога`, u=+145..+455, |v|<=92)
        u_ga = dx_ga * 0.995396 - dy_ga * 0.095846
        v_ga = dx_ga * 0.095846 + dy_ga * 0.995396
        if 140.0 <= u_ga <= 455.0 and abs(v_ga) <= 92.0:
            return None
        # Exclude Yakhtenny Bridge South Arrival Plaza & Metro Zenit Waterfront Apron
        if math.hypot(px - 2218.0, py - (-1312.0)) < 88.0:
            return None
        if math.hypot(px - 2058.0, py - (-1262.0)) < 82.0:
            return None
        # Exclude Sibur Arena, Athletics Arena & Malaya Nevka channel on Krestovsky Island (Sprint 49!)
        if math.hypot(px - 2665.0, py - (-1785.0)) < 78.0 or math.hypot(px - 2675.0, py - (-1395.0)) < 68.0:
            return None
        if px >= 2000.0 and py < -1945.0:
            return None
        # Exclude Metro Zenit dark SMA asphalt forecourt plaza (`X in [1832..1940], Y in [-1800..-1550]`)
        if 1832.0 <= px <= 1940.0 and -1800.0 <= py <= -1550.0:
            return None
        if math.hypot(px - PITERLAND_DOME_CENTER[0], py - PITERLAND_DOME_CENTER[1]) < 142.0:
            return None
        if math.hypot(px - TINKOFF_ARENA_CENTER[0], py - TINKOFF_ARENA_CENTER[1]) < 62.0:
            return None
        if math.hypot(px - PARK300_LIGHTHOUSE_XY[0], py - PARK300_LIGHTHOUSE_XY[1]) < 46.0:
            return None
        if math.hypot(px - PARK300_STAR_CIRCLE_XY[0], py - PARK300_STAR_CIRCLE_XY[1]) < 28.0:
            return None
        if _min_dist_to_polylines(px, py, zsd_spine_box) < 28.0:
            return None
        if _min_dist_to_polylines(px, py, yakht_box) < 26.0:
            return None
        for x0, x1, y0, y1 in bldg_boxes:
            if x0 <= px <= x1 and y0 <= py <= y1:
                return None
        if _min_dist_to_polylines(px, py, drive_polys) < min_road:
            return None
        if _min_dist_to_polylines(px, py, path_polys) < 4.2:
            return None
        zg = _ground_z_at(px, py, z_sampler)
        if check_z and zg < 0.08:
            return None
        return zg

    bm = bmesh.new()
    # mats: [0=pine, 1=birch, 2=bark]
    placed = []

    def _try_place(px, py, min_spacing=10.5, min_road=11.0, mode="mix"):
        for qx, qy in placed:
            if abs(qx - px) < min_spacing and abs(qy - py) < min_spacing:
                if math.hypot(qx - px, qy - py) < min_spacing:
                    return False
        zg = _is_clear(px, py, min_road=min_road)
        if zg is None:
            return False
        sd = _det_hash(px, py, salt=63)
        _add_landscape_foliage(bm, px, py, zg, sd, mode=mode)
        placed.append((px, py))
        return True

    # 1. Krestovsky Island Coastal Parkland & ZSD-Adjacent Lawn (cmp_04 hero green zone)
    gx = 1920.0
    while gx <= 2680.0:
        gy = -1920.0
        while gy <= -1225.0:
            # Keep west tip outside offshore water north of Y=-1380
            if gx < 1995.0 and gy > -1380.0:
                gy += 16.5
                continue
            jx = gx + (_det_hash(gx, gy, salt=64) - 0.5) * 11.0
            jy = gy + (_det_hash(gx, gy, salt=65) - 0.5) * 11.0
            d_arena = math.hypot(jx - GAZPROM_ARENA_CENTER[0], jy - GAZPROM_ARENA_CENTER[1])
            d_zsd = _min_dist_to_polylines(jx, jy, zsd_spine_box)
            # Denser framing under/beside ZSD and around Gazprom Arena green park belt
            if d_arena >= 268.0 and d_zsd >= 28.0:
                sp = 11.0 if d_zsd < 90.0 else 13.5
                f_mode = "shrub" if (d_zsd < 46.0 and _det_hash(jx, jy, salt=66) < 0.55) else "mix"
                _try_place(jx, jy, min_spacing=sp, min_road=10.5, mode=f_mode)
            gy += 16.5
        gx += 16.5

    # 2. Park 300-letiya Lush Coastal Woodland & Western Lawn Groves (enriched for L83 Panorama!)
    gx = 585.0
    while gx <= 1820.0:
        gy = -620.0
        while gy <= -190.0:
            jx = gx + (_det_hash(gx, gy, salt=67) - 0.5) * 11.0
            jy = gy + (_det_hash(gx, gy, salt=68) - 0.5) * 11.0
            # Stay inland of crescent beach line (roughly Y > -0.24*(X-580) - 368)
            y_beach_limit = -410.0 - 0.24 * (jx - 580.0) + 42.0
            if jy >= y_beach_limit:
                if _det_hash(jx, jy, salt=69) > 0.14:
                    _try_place(jx, jy, min_spacing=11.0, min_road=9.0, mode="mix")
            gy += 14.5
        gx += 14.5

    # 2b. Primorsky Prospekt / Lakhta Plaza / Park 300 Entrance Green Lawn Squares (`X=545..1120, Y=-245..-25`, eliminates bare empty lawn blocks in L83 Panorama!)
    gx = 545.0
    while gx <= 1120.0:
        gy = -245.0
        while gy <= -25.0:
            jx = gx + (_det_hash(gx, gy, salt=75) - 0.5) * 9.0
            jy = gy + (_det_hash(gx, gy, salt=76) - 0.5) * 9.0
            if _det_hash(jx, jy, salt=77) > 0.16:
                _try_place(jx, jy, min_spacing=10.0, min_road=8.5, mode="mix")
            gy += 13.0
        gx += 13.0

    # 3. Lakhta Plaza / Tinkoff Arena / Primorsky Waterfront Parks
    gx = 455.0
    while gx <= 765.0:
        gy = -40.0
        while gy <= 320.0:
            if gx < 525.0 and gy < 12.0:
                gy += 17.5
                continue
            jx = gx + (_det_hash(gx, gy, salt=70) - 0.5) * 10.0
            jy = gy + (_det_hash(gx, gy, salt=71) - 0.5) * 10.0
            if _det_hash(jx, jy, salt=72) > 0.22:
                _try_place(jx, jy, min_spacing=11.5, min_road=10.0, mode="mix")
            gy += 17.5
        gx += 17.5

    # 4. Primorskoye Shosse / Savushkina Highway Green Verges
    for xs0, xs1, ys0, ys1 in ((-1320.0, 620.0, 110.0, 395.0), (740.0, 2240.0, -245.0, -105.0)):
        gx = xs0
        while gx <= xs1:
            gy = ys0
            while gy <= ys1:
                jx = gx + (_det_hash(gx, gy, salt=73) - 0.5) * 10.0
                jy = gy + (_det_hash(gx, gy, salt=74) - 0.5) * 10.0
                d_hwy = _min_dist_to_polylines(jx, jy, hwy_polys)
                if 13.5 <= d_hwy <= 36.0:
                    f_mode = "shrub" if d_hwy < 21.0 else "mix"
                    _try_place(jx, jy, min_spacing=12.0, min_road=12.5, mode=f_mode)
                gy += 18.0
            gx += 18.0

    obj = _finalize_bmesh_obj(
        bm, "Mesh_SPB_Coastal_Park_Landscaping", "SPB_Coastal_Park_Landscaping",
        parent_col, [mat_pine, mat_birch, mat_bark], stage=1,
    )
    if obj:
        obj["foliage_count"] = len(placed)
    return obj


# ==============================================================================
# MASTER ENTRYPOINT
# ==============================================================================

def build_city_and_landmarks(parent_col, mats, osm_data, wf_data=None, z_sampler=None) -> dict:
    """
    Master entrypoint called by lakhta_surroundings.build_surroundings(...).
    Builds all mid-field and far-field St. Petersburg architectural surroundings:
    1. Primorsky waterfront hero landmarks (Lakhta Plaza, Tinkoff Arena, Piterland Dome)
    2. Olgino/Historic Lakhta 1-2 story cottages & Primorsky 16-25 story residential district
    3. Park 300-letiya St. Petersburg (crescent beach, alleys, lighthouse, trees, lamps, 3x 179.5m flagpoles)
    4. Gazprom Arena (8 inclined 112m pylons, stay cables, cyan-turquoise saucer crown)
    5. ZSD Marine Viaduct, twin cable-stayed bridges, shipping channel nav lights & Yakhtenny Bridge
    6. Vasilievsky Island Alluvium (`Namyv VO`) & 3km-14km St. Petersburg Horizon Skyline
    7. Coastal park landscaping & highway green verges (Krestovsky, Park 300, Lakhta Plaza, Primorskoye)
    """
    col = _get_or_create_col("Lakhta_City_And_Landmarks", parent_col)
    mats = mats if mats is not None else {}
    osm_data = osm_data or {}

    hero_objs = _build_waterfront_hero_buildings(col, mats, osm_data, z_sampler)
    urban_objs = _build_osm_typology_districts(col, mats, osm_data, z_sampler)
    park_objs = _build_park_300_letiya(col, mats, osm_data, wf_data, z_sampler)
    # Sprint 32: Auto-wire Aquapark Piterland interior & Flagstock waterfront space (lakhta_piterland_flagpoles.py)
    piterland_flagstock_res = None
    try:
        import lakhta_piterland_flagpoles as _lpf
        piterland_flagstock_res = _lpf.build_piterland_and_flagstock(col, mats, z_sampler=z_sampler)
        if isinstance(piterland_flagstock_res, dict):
            park_objs.extend(piterland_flagstock_res.get("objects", []))
    except ImportError:
        pass
    except Exception as _e_pf:
        print(f"[Lakhta Landmarks] WARNING: lakhta_piterland_flagpoles skipped: {_e_pf}")
    # Sprint 33: Auto-wire living marine/sky/promenade details (lakhta_living_details.py)
    living_details_res = None
    try:
        import lakhta_living_details as _lld
        living_details_res = _lld.build_living_world_details(col, mats, total_frames=1440, z_sampler=z_sampler)
        if isinstance(living_details_res, dict):
            park_objs.extend(living_details_res.get("objects", []))
    except ImportError:
        pass
    except Exception as _e_ld:
        print(f"[Lakhta Landmarks] WARNING: lakhta_living_details skipped: {_e_ld}")
    arena_res = _build_gazprom_arena(col, mats, osm_data, z_sampler)
    arena_obj = arena_res["arena"] if isinstance(arena_res, dict) else arena_res
    arena_all_objs = list(arena_res["objects"]) if isinstance(arena_res, dict) else ([arena_obj] if arena_obj else [])
    kres_ground_obj = _build_krestovsky_ground_surfacing(col, mats, z_sampler)
    if kres_ground_obj is not None:
        arena_all_objs.append(kres_ground_obj)
    # Sprint 31: 1-to-1 photo-calibrated Gazprom Arena Interiors (Gate 4 Security, 2F Foyer/Buffet, 7F Panoramic, VIP Skybox, Player Tunnel)
    arena_int_res = None
    try:
        import lakhta_arena_interiors as _lai
        arena_int_res = _lai.build_gazprom_arena_interiors(col, mats, z_sampler=z_sampler)
        if isinstance(arena_int_res, dict):
            arena_all_objs.extend(arena_int_res.get("objects", []))
    except Exception as _e_int:
        print(f"[Lakhta Landmarks] WARNING: lakhta_arena_interiors skipped: {_e_int}")
    bridge_objs = _build_zsd_and_yakhtenny_bridges(col, mats, osm_data, z_sampler)
    horizon_objs = _build_vasilievsky_and_horizon_skyline(col, mats, z_sampler)
    coast_park_obj = _build_coastal_park_landscaping(col, mats, osm_data, z_sampler)

    all_objs = list(hero_objs) + list(urban_objs) + list(park_objs)
    all_objs.extend(arena_all_objs)
    all_objs.extend(bridge_objs)
    all_objs.extend(horizon_objs)
    if coast_park_obj is not None:
        all_objs.append(coast_park_obj)

    return {
        "collection": col,
        "hero_landmarks": hero_objs,
        "urban_districts": urban_objs,
        "park_300_letiya": park_objs,
        "piterland_and_flagstock": piterland_flagstock_res,
        "living_world_details": living_details_res,
        "gazprom_arena": arena_obj,
        "krestovsky_ground_surfacing": kres_ground_obj,
        "gazprom_arena_interiors": arena_int_res,
        "gazprom_arena_roof_wings": arena_res["roof_wings"] if isinstance(arena_res, dict) else [],
        "gazprom_arena_jumbotrons": arena_res["jumbotrons"] if isinstance(arena_res, dict) else [],
        "gazprom_arena_lights": arena_res["pitch_lights"] if isinstance(arena_res, dict) else [],
        "bay_bridges": bridge_objs,
        "horizon_skyline": horizon_objs,
        "coastal_landscaping": coast_park_obj,
        "objects": all_objs,
    }
