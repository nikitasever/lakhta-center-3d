"""
Lakhta Center - Parametric Architectural 3D Modeling for Blender 5.3+
====================================================================
Engineering-grade procedural reconstruction based on official RAASN and Gorproject
blueprints and documentation:
- 462.0m architectural height, 86 above-ground habitable floors (typical 4.20m floor height).
- 5-pointed curved spiral geometry with 0.82 deg/floor CCW twist (~90 deg total).
- Plumb reinforced concrete core (B80, twist = 0.0 deg, Ø26.1m L1-58 -> Ø21.0m L59-80 -> L88).
  Includes 4 through-portals per floor for direct access to lift lobbies and stairs.
- Exoskeleton: 15 composite steel-concrete columns (1500x1500mm, Maltese cross HISTAR 460)
  transitioning to 10 columns at L57, 10 steel circular columns at L83, and 5 tubular Ø1020mm in spire.
- 4 two-story composite outrigger belt trusses (L17-18, L33-34, L49-50, L65-66, height 9.25m).
- 118-meter steel spire (L83 viewing gallery -> L89-100 5-tube spaceframe -> Ø1420mm mast -> 13m pinnacle cone).
- 3 climbing construction tower cranes (Liebherr 710 HC-L Litronic K-1, K-2, K-3).
- Pentagonal box foundation (57.5m side, 16.6m depth): 3.6m bottom slab (-17.65m), 10 radial
  2.5m concrete diaphragms, 2.0m top slab (-4.65m), 264 bored piles Ø2.0m, and slurry wall.
- Facade: Josef Gartner cold-bent double-glazed units (transmission 0.94), spandrel transoms,
  15 vertical BMU rails, 5 helical LED fin ribbons, and flashing aviation beacons every 45m.
- Surrounding environment: 300m MFB with ETFE Atrium & 19m mirror Planetarium sphere, Grand
  Entrance Arch (105m span), granite embankment, compacted construction soil, and 60km Baltic sea.
"""

import os
import sys
import math
import bpy
import mathutils

# Ensure local modules can be imported
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# ==============================================================================
# ARCHITECTURAL CONSTANTS & ENGINEERING SPECIFICATIONS (RAASN / GORPROJECT)
# ==============================================================================
TOTAL_HEIGHT = 462.0           # Total architectural pinnacle height (+462.000m)
NUM_FLOORS = 86                # 86 habitable floors above ground (L1 to L86)
FLOOR_HEIGHT = 4.20            # Typical floor-to-floor height in meters
TOWER_TOP_HEIGHT = 86 * FLOOR_HEIGHT  # 361.20m (L86 roof)
L83_ELEVATION = 83 * FLOOR_HEIGHT     # 348.60m (observation deck / steel column transition)
L88_ELEVATION = 377.35         # 377.35m (concrete separating slab, start of unheated spire)
SPIRE_BASE_HEIGHT = L83_ELEVATION     # Structural spire starts from L83 (+348.60m to +462.00m = 113.4m)
TOTAL_TWIST_DEG = 90.0         # 90 degrees total twist over tower
TWIST_PER_FLOOR_DEG = 0.82     # 0.82 degrees CCW per floor
TOTAL_TWIST_RAD = math.radians(TOTAL_TWIST_DEG)

CORE_RADIUS_L1_58 = 13.05      # Outer radius of 26.1m diameter core
CORE_RADIUS_L59_80 = 10.50     # Outer radius of 21.0m diameter core
CORE_RADIUS_L88 = 7.50         # Outer radius at L88 slab

# Central diametral core corridor orientation angle (30 degrees from X axis)
CORE_AXIS_ANGLE = math.radians(30.0)

def get_floor_elevation(fl: int) -> float:
    """Returns absolute Z elevation in meters of floor slab fl (1..86, or underground -3..-1)."""
    return fl * FLOOR_HEIGHT

def get_core_twist_angle(z: float) -> float:
    """The central concrete core is plumb (twist = 0.0) so elevator shafts run straight vertically."""
    return 0.0

def get_core_outer_radius(z: float) -> float:
    """Returns outer radius of the central circular core at elevation z."""
    return get_core_radius(z)

def get_core_inner_radius(z: float) -> float:
    """Returns inner radius of the central core accounting for stepped wall thickness."""
    return get_core_outer_radius(z) - get_core_wall_thickness(z)

def _petal_profile_factor(u: float) -> float:
    """
    Crisp pointed Gothic-arch petal law matching the 5-petal Lakhta Center plan.
    Produces two gently curved cold-bent flanks meeting at a crisp wing prow and V-creased valleys.
    """
    half_petal = math.pi / 5.0
    au = min(1.0, abs(u) / half_petal)
    return 0.74 * (1.0 - au ** 1.25) + 0.26 * max(0.0, math.cos(2.5 * u))


def get_column_positions(fl: int) -> list[tuple[float, float, float]]:
    """
    Returns list of (x, y, z) coordinates for all perimeter columns at floor fl (1..86).
    Returns 15 columns for L1-56, 10 columns for L57-83, 10 circular columns for L83-88.
    """
    z = fl * FLOOR_HEIGHT
    theta = get_twist_angle(z)
    r_tip, r_valley = get_radii(z)
    
    positions = []
    # 5 petals
    for k in range(5):
        phi_k = theta + k * (2.0 * math.pi / 5.0)
        # 1. Tip column (all floors up to 86)
        x_tip = (r_tip - 1.2) * math.cos(phi_k)
        y_tip = (r_tip - 1.2) * math.sin(phi_k)
        positions.append((x_tip, y_tip, z))
        
        # 2. Flank left column (up to L56)
        if fl <= 56:
            phi_fl = phi_k - 0.22
            r_fl = r_valley + (r_tip - r_valley) * _petal_profile_factor(-0.22) - 1.0
            positions.append((r_fl * math.cos(phi_fl), r_fl * math.sin(phi_fl), z))
            
        # 3. Flank right column (up to L83)
        if fl <= 83:
            phi_fr = phi_k + 0.22
            r_fr = r_valley + (r_tip - r_valley) * _petal_profile_factor(0.22) - 1.0
            positions.append((r_fr * math.cos(phi_fr), r_fr * math.sin(phi_fr), z))
            
    return positions

def get_twist_angle(z: float) -> float:
    """Returns twist angle in radians of the outer 5 wings at height z."""
    if z <= TOWER_TOP_HEIGHT:
        fl = z / FLOOR_HEIGHT
        return math.radians(fl * TWIST_PER_FLOOR_DEG)
    else:
        # Continue smooth twist through spire to exactly 90 degrees at 462m
        s = (z - TOWER_TOP_HEIGHT) / (TOTAL_HEIGHT - TOWER_TOP_HEIGHT)
        top_fl_twist = math.radians(NUM_FLOORS * TWIST_PER_FLOOR_DEG)
        return top_fl_twist + s * (TOTAL_TWIST_RAD - top_fl_twist)

def get_radii(z: float) -> tuple[float, float]:
    """
    Returns (r_tip, r_valley) of the 5-petal star profile at height z.
    C1-smooth strictly convex candle-flame silhouette (d^2 R / dz^2 <= 0 everywhere):
    - Lower entasis (0..67.2m): expands smoothly from 29.2m base to horizontal-tangent 32.8m belly at L16.
    - Upper convex ogive (67.2..462.0m): single zero-inflection Gothic flame curve 1.0 - u^1.90.
    - Authentic 5-petal ratio (~0.745 across tower, tapering smoothly to ~0.62 on spire).
    """
    z_belly = 67.2
    r_base = 29.2
    r_belly = 32.8
    if z <= z_belly:
        z_clamped = max(0.0, z)
        r_tip = r_belly - (r_belly - r_base) * (((z_belly - z_clamped) / z_belly) ** 2.0)
    else:
        u = min(1.0, max(0.0, (z - z_belly) / (TOTAL_HEIGHT - z_belly)))
        ogive = 1.0 - (u ** 1.90)
        r_tip = 0.06 + (r_belly - 0.06) * max(0.0, ogive)

    t_sp = min(1.0, max(0.0, (z - TOWER_TOP_HEIGHT) / (449.0 - TOWER_TOP_HEIGHT)))
    s_sp = t_sp * t_sp * (3.0 - 2.0 * t_sp)
    valley_ratio = 0.745 * (1.0 - s_sp) + 0.62 * s_sp
    r_valley = r_tip * valley_ratio
    return max(0.06, r_tip), max(0.04, r_valley)

def get_core_radius(z: float) -> float:
    """Returns the outer radius of the central circular/pentagonal core at height z."""
    if z <= 58 * FLOOR_HEIGHT:
        return CORE_RADIUS_L1_58
    elif z <= 80 * FLOOR_HEIGHT:
        s = (z - 58 * FLOOR_HEIGHT) / (22 * FLOOR_HEIGHT)
        return CORE_RADIUS_L1_58 * (1.0 - s) + CORE_RADIUS_L59_80 * s
    elif z <= L88_ELEVATION:
        s = (z - 80 * FLOOR_HEIGHT) / (L88_ELEVATION - 80 * FLOOR_HEIGHT)
        return CORE_RADIUS_L59_80 * (1.0 - s) + CORE_RADIUS_L88 * s
    else:
        return CORE_RADIUS_L88

def get_core_wall_thickness(z: float) -> float:
    """Stepped wall thickness of the central core per RAASN engineering specifications."""
    if z < 0:
        return 2.5  # B3-B2: 2500mm
    elif z <= 1 * FLOOR_HEIGHT:
        return 2.0  # B1-L1: 2000mm
    elif z <= 3 * FLOOR_HEIGHT:
        return 1.7  # L2-L3: 1700mm
    elif z <= 5 * FLOOR_HEIGHT:
        return 1.4  # L4-L5: 1400mm
    elif z <= 7 * FLOOR_HEIGHT:
        return 1.1  # L6-L7: 1100mm
    elif z <= 67 * FLOOR_HEIGHT:
        return 0.8  # L8-L67: 800mm
    elif z <= 80 * FLOOR_HEIGHT:
        return 0.6  # L68-L80: 600mm
    else:
        return 0.4  # L81-L89: 400mm

def sample_petal_star_contour(z: float, pts_per_petal=8, include_fin=True) -> list[tuple[float, float, float]]:
    """Samples perimeter vertices of the 5-petal star at elevation z with CCW twist."""
    theta = get_twist_angle(z)
    r_tip, r_valley = get_radii(z)
    vertices = []
    
    num_petals = 5
    d_petal = 2.0 * math.pi / num_petals
    half_petal = d_petal / 2.0

    for k in range(num_petals):
        phi_k = theta + k * d_petal
        for j in range(pts_per_petal):
            u = -half_petal + j * (d_petal / pts_per_petal)
            cos_factor = _petal_profile_factor(u) if abs(u) <= half_petal else 0.0
            r = r_valley + (r_tip - r_valley) * cos_factor

            # Subtle flat-chamfered wing corner closure (no pointy +0.45m triangle spike)
            if include_fin and abs(u) < (d_petal / pts_per_petal) * 0.5:
                r += 0.05

            angle = phi_k + u
            x = r * math.cos(angle)
            y = r * math.sin(angle)
            vertices.append((x, y, z))

    return vertices

def sample_plumb_core_contour(z: float, radius: float, num_pts=20) -> list[tuple[float, float, float]]:
    """Samples plumb (zero-twist) circular core boundary at elevation z."""
    vertices = []
    for k in range(num_pts):
        angle = k * (2.0 * math.pi / num_pts)
        x = radius * math.cos(angle)
        y = radius * math.sin(angle)
        vertices.append((x, y, z))
    return vertices

# ==============================================================================
# BLENDER HELPER UTILITIES
# ==============================================================================
def get_or_create_collection(name: str, parent=None) -> bpy.types.Collection:
    """Finds or creates a Blender collection and links it under parent or scene."""
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col

def create_mesh_object(name: str, verts, faces, collection=None, material=None, smooth=True) -> bpy.types.Object:
    """Creates a mesh object from pydata and links to collection and material."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update(calc_edges=True)

    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    
    if material:
        if isinstance(material, str):
            mat_obj = bpy.data.materials.get(material)
        else:
            mat_obj = material
        if mat_obj:
            obj.data.materials.append(mat_obj)

    if collection:
        collection.objects.link(obj)
    else:
        bpy.context.scene.collection.objects.link(obj)

    return obj

# ==============================================================================
# COMPONENT GENERATORS (ARCHITECTURAL & STRUCTURAL)
# ==============================================================================

def build_floor_slabs(parent_col, materials_dict=None) -> list[bpy.types.Object]:
    """Generates 86 individual floor slabs with cutout for the plumb central core."""
    col = get_or_create_collection("Lakhta_Slabs", parent_col)
    slab_objs = []
    mat = materials_dict.get("concrete_slab") if materials_dict else None
    
    pts_per_petal = 6
    total_outer = 5 * pts_per_petal
    core_pts = 10  # Plumb core hole polygon

    for i in range(1, NUM_FLOORS + 1):
        z_top = i * FLOOR_HEIGHT
        z_bot = z_top - 0.38  # Slab thickness
        
        outer_top = sample_petal_star_contour(z_top, pts_per_petal=pts_per_petal, include_fin=False)
        outer_bot = sample_petal_star_contour(z_bot, pts_per_petal=pts_per_petal, include_fin=False)
        
        # Plumb core hole (zero twist)
        r_core_hole = get_core_radius(z_top) + 0.15
        inner_top = sample_plumb_core_contour(z_top, r_core_hole, num_pts=core_pts)
        inner_bot = sample_plumb_core_contour(z_bot, r_core_hole, num_pts=core_pts)
        
        verts = outer_bot + outer_top + inner_bot + inner_top
        faces = []
        
        idx_ob = 0
        idx_ot = total_outer
        idx_ib = total_outer * 2
        idx_it = total_outer * 2 + core_pts
        
        # Outer vertical perimeter faces
        for j in range(total_outer):
            jn = (j + 1) % total_outer
            faces.append([idx_ob + j, idx_ob + jn, idx_ot + jn, idx_ot + j])
            
        # Inner vertical hole faces
        for j in range(core_pts):
            jn = (j + 1) % core_pts
            faces.append([idx_ib + j, idx_it + j, idx_it + jn, idx_ib + jn])
            
        # Top annular face
        for j in range(total_outer):
            jn = (j + 1) % total_outer
            i_idx = int(j * core_pts / total_outer) % core_pts
            i_idx_next = int(jn * core_pts / total_outer) % core_pts
            if i_idx == i_idx_next:
                faces.append([idx_ot + j, idx_ot + jn, idx_it + i_idx])
            else:
                faces.append([idx_ot + j, idx_ot + jn, idx_it + i_idx_next, idx_it + i_idx])

        # Bottom annular face
        for j in range(total_outer):
            jn = (j + 1) % total_outer
            i_idx = int(j * core_pts / total_outer) % core_pts
            i_idx_next = int(jn * core_pts / total_outer) % core_pts
            if i_idx == i_idx_next:
                faces.append([idx_ob + jn, idx_ob + j, idx_ib + i_idx])
            else:
                faces.append([idx_ob + jn, idx_ob + j, idx_ib + i_idx, idx_ib + i_idx_next])

        obj_name = f"Lakhta_Slab_F{i:02d}"
        slab_obj = create_mesh_object(obj_name, verts, faces, collection=col, material=mat, smooth=False)
        slab_obj["floor_number"] = i
        slab_obj["elevation"] = z_top
        slab_objs.append(slab_obj)

    return slab_objs

def build_central_core(parent_col, materials_dict=None) -> dict:
    """
    Generates the plumb reinforced concrete core (B80) with stepped wall thickness
    and doorway portals on each floor leading to elevator lobbies and floor plates.
    """
    col = get_or_create_collection("Lakhta_Core", parent_col)
    mat = materials_dict.get("concrete_core") if materials_dict else None
    
    floor_core_objs = []
    z_levels = [-17.65] + [i * FLOOR_HEIGHT for i in range(0, NUM_FLOORS + 1)]
    core_sides = 16  # Circular core resolution

    for i in range(len(z_levels) - 1):
        z_b = z_levels[i]
        z_t = z_levels[i + 1]
        
        r_out = get_core_radius(max(0.0, z_t))
        t_wall = get_core_wall_thickness(max(0.0, z_t))
        r_in = r_out - t_wall
        
        outer_b = sample_plumb_core_contour(z_b, r_out, num_pts=core_sides)
        outer_t = sample_plumb_core_contour(z_t, r_out, num_pts=core_sides)
        inner_b = sample_plumb_core_contour(z_b, r_in, num_pts=core_sides)
        inner_t = sample_plumb_core_contour(z_t, r_in, num_pts=core_sides)
        
        verts = outer_b + outer_t + inner_b + inner_t
        faces = []
        
        # Outer walls: leave 4 doorway openings for lift lobby and corridor access
        # Portals at indices {1, 5, 9, 13} align directly with CORE_AXIS_ANGLE (~33.75 deg) and
        # allow the interior close-up inspection camera at azimuth 217.9 deg to look straight through portal 9!
        portal_indices = {1, 5, 9, 13}  # 4 orthogonal portals aligned to CORE_AXIS_ANGLE
        
        for j in range(core_sides):
            jn = (j + 1) % core_sides
            if j in portal_indices and z_b >= 0:
                # Doorway opening on typical floor: skip outer and inner sheets, add portal jambs & threshold
                # Left jamb thickness reveal (at j)
                faces.append([j, 2 * core_sides + j, 3 * core_sides + j, core_sides + j])
                # Right jamb thickness reveal (at jn)
                faces.append([jn, core_sides + jn, 3 * core_sides + jn, 2 * core_sides + jn])
                # Bottom threshold reveal (at z_b)
                faces.append([j, jn, 2 * core_sides + jn, 2 * core_sides + j])
            else:
                # Solid outer wall
                faces.append([j, jn, core_sides + jn, core_sides + j])
                # Solid inner wall
                faces.append([2 * core_sides + j, 3 * core_sides + j, 3 * core_sides + jn, 2 * core_sides + jn])
            
        # Top rim
        for j in range(core_sides):
            jn = (j + 1) % core_sides
            faces.append([core_sides + j, core_sides + jn, 3 * core_sides + jn, 3 * core_sides + j])
            
        fl_num = i if z_b >= 0 else 0
        obj_name = f"Lakhta_Core_F{fl_num:02d}" if z_b >= 0 else "Lakhta_Core_Basement"
        core_obj = create_mesh_object(obj_name, verts, faces, collection=col, material=mat, smooth=True)
        core_obj["floor_number"] = fl_num
        core_obj["elevation"] = z_t
        floor_core_objs.append(core_obj)

    return {"core_floors": floor_core_objs}

def build_perimeter_columns(parent_col, materials_dict=None) -> list[bpy.types.Object]:
    """
    Generates the composite perimeter columns (1500x1500mm B80 with Maltese cross HISTAR 460):
    - 15 columns for L1-56 (10 corner + 5 intermediate flank)
    - 10 columns for L57-83 (2 per wing)
    - 10 circular steel columns for L83-88
    """
    col = get_or_create_collection("Lakhta_Columns", parent_col)
    mat = materials_dict.get("steel_columns") if materials_dict else None
    mat_obs_silver = (
        (materials_dict.get("steel_spire") if materials_dict else None)
        or (materials_dict.get("brushed_stainless") if materials_dict else None)
        or mat
    )
    
    column_objs = []
    
    column_configs = []
    for k in range(5):
        column_configs.append((k, "tip", 0.0, -1.2, 86))          # 5 main corner tip columns
        column_configs.append((k, "flank_left", -0.22, -1.0, 56))  # 5 flank left (up to L56)
        column_configs.append((k, "flank_right", +0.22, -1.0, 83)) # 5 flank right (up to L83)
        
    for col_idx, (petal_k, col_type, angle_offset, radius_offset, max_fl) in enumerate(column_configs):
        verts = []
        faces = []
        l83_face_indices = set()
        tube_sides = 16
        num_steps = max_fl
        
        for fl in range(num_steps + 1):
            z = fl * FLOOR_HEIGHT
            theta = get_twist_angle(z)
            r_tip, r_valley = get_radii(z)
            
            phi = theta + petal_k * (2.0 * math.pi / 5.0) + angle_offset
            cos_factor = _petal_profile_factor(angle_offset)
            r_center = r_valley + (r_tip - r_valley) * cos_factor + radius_offset
            cx = r_center * math.cos(phi)
            cy = r_center * math.sin(phi)
            
            # Column section tapers from 1.5m at base to 0.7m at top
            col_radius = 0.75 * (1.0 - 0.45 * (z / TOWER_TOP_HEIGHT))
            
            ring_start = fl * tube_sides
            for t in range(tube_sides):
                gamma = t * (2.0 * math.pi / tube_sides)
                vx = cx + col_radius * math.cos(gamma)
                vy = cy + col_radius * math.sin(gamma)
                verts.append((vx, vy, z))
                
            if fl > 0:
                pr = (fl - 1) * tube_sides
                cr = fl * tube_sides
                for t in range(tube_sides):
                    tn = (t + 1) % tube_sides
                    if fl >= 83:
                        l83_face_indices.add(len(faces))
                    faces.append([pr + t, pr + tn, cr + tn, cr + t])
                    
        obj_name = f"Lakhta_Column_{col_idx+1:02d}_{col_type}"
        col_obj = create_mesh_object(obj_name, verts, faces, collection=col, material=mat, smooth=True)
        if l83_face_indices and mat_obs_silver:
            col_obj.data.materials.append(mat_obs_silver)
            for f_idx in l83_face_indices:
                col_obj.data.polygons[f_idx].material_index = 1
        col_obj["column_index"] = col_idx
        column_objs.append(col_obj)
        
    return column_objs

def build_outrigger_trusses(parent_col, materials_dict=None) -> list[bpy.types.Object]:
    """
    Generates the 4 two-story composite outrigger belt trusses per engineering drawings:
    Levels 17-18 (+67.2m..+75.6m), Levels 33-34 (+134.4m..+142.8m),
    Levels 49-50 (+201.6m..+210.0m), Levels 65-66 (+268.8m..+277.2m).
    """
    col = get_or_create_collection("Lakhta_Outriggers", parent_col)
    mat = materials_dict.get("crane_dark") if materials_dict else None
    
    truss_objs = []
    outrigger_levels = [17, 33, 49, 65]
    h_outrigger = 9.25  # 9.25m two-story wall-truss height
    beam_w = 0.85       # Heavy steel flange width
    
    for fl in outrigger_levels:
        z = fl * FLOOR_HEIGHT
        theta = get_twist_angle(z)
        r_tip, _ = get_radii(z)
        r_core = get_core_radius(z)
        
        verts = []
        faces = []
        
        for k in range(5):
            phi = theta + k * (2.0 * math.pi / 5.0)
            
            x_core = r_core * math.cos(phi)
            y_core = r_core * math.sin(phi)
            x_col = (r_tip - 1.2) * math.cos(phi)
            y_col = (r_tip - 1.2) * math.sin(phi)
            
            dx = x_col - x_core
            dy = y_col - y_core
            length = math.hypot(dx, dy)
            if length < 0.001:
                continue
            nx = -dy / length * (beam_w * 0.5)
            ny = dx / length * (beam_w * 0.5)
            
            base_idx = len(verts)
            verts.extend([
                (x_core - nx, y_core - ny, z),
                (x_core + nx, y_core + ny, z),
                (x_col + nx, y_col + ny, z),
                (x_col - nx, y_col - ny, z),
                (x_core - nx, y_core - ny, z + h_outrigger),
                (x_core + nx, y_core + ny, z + h_outrigger),
                (x_col + nx, y_col + ny, z + h_outrigger),
                (x_col - nx, y_col - ny, z + h_outrigger),
            ])
            
            faces.append([base_idx + 0, base_idx + 1, base_idx + 2, base_idx + 3])
            faces.append([base_idx + 4, base_idx + 7, base_idx + 6, base_idx + 5])
            faces.append([base_idx + 0, base_idx + 4, base_idx + 5, base_idx + 1])
            faces.append([base_idx + 2, base_idx + 6, base_idx + 7, base_idx + 3])
            faces.append([base_idx + 1, base_idx + 5, base_idx + 6, base_idx + 2])
            faces.append([base_idx + 3, base_idx + 7, base_idx + 4, base_idx + 0])
            
        obj_name = f"Lakhta_Outrigger_Level_{fl}_{fl+1}"
        truss_obj = create_mesh_object(obj_name, verts, faces, collection=col, material=mat, smooth=False)
        truss_objs.append(truss_obj)
        
    return truss_objs

def build_facade_glazing(parent_col, materials_dict=None) -> dict:
    """
    Generates the architectural curtain wall (Josef Gartner cold-bent double-glazed units):
    - 86 per-floor vision glass rings (transmission 0.94)
    - 86 spandrel transom bands
    - 15 vertical BMU rails along wing corners
    - 5 helical LED fin ribbons
    - Flashing white aviation beacons every 45m per ICAO standards
    """
    col = get_or_create_collection("Lakhta_Facade", parent_col)
    mat_glass = materials_dict.get("glass") if materials_dict else None
    mat_outrigger_glass = (materials_dict.get("outrigger_glass") if materials_dict else None) or mat_glass
    mat_mullion = materials_dict.get("mullion") if materials_dict else None
    mat_steel_obs = (
        (materials_dict.get("steel_spire") if materials_dict else None)
        or (materials_dict.get("brushed_stainless") if materials_dict else None)
        or mat_mullion
    )
    mat_fluted = (materials_dict.get("fluted_corner_alu") if materials_dict else None) or mat_mullion
    mat_outrigger_louver = (
        (materials_dict.get("outrigger_dark_louver") if materials_dict else None)
        or (materials_dict.get("aluminum_louver") if materials_dict else None)
        or mat_mullion
    )
    mat_led = materials_dict.get("led_rib") if materials_dict else None
    mat_beacon = materials_dict.get("beacon") if materials_dict else None
    
    facade_rings = []
    spandrel_objs = []
    pts_per_petal = 12
    total_pts = 5 * pts_per_petal
    # 4 two-story outrigger mechanical louver belts (L17-18, L33-34, L49-50, L65-66 -> 1-indexed rings 18-19, 34-35, 50-51, 66-67)
    outrigger_facade_floors = {18, 19, 34, 35, 50, 51, 66, 67}
    
    for i in range(1, NUM_FLOORS + 1):
        z_b = (i - 1) * FLOOR_HEIGHT
        z_t = i * FLOOR_HEIGHT
        is_outrigger_belt = (i in outrigger_facade_floors)

        if is_outrigger_belt:
            # 100% flush outer cold-bent reflective curtain-wall glass (slot 0 = outrigger_glass)
            # + 6 recessed dark technical intake louver slats 0.38m INSIDE (slot 1 = outrigger_dark_louver)
            contour_b = sample_petal_star_contour(z_b + 0.14, pts_per_petal=pts_per_petal, include_fin=True)
            contour_t = sample_petal_star_contour(z_t - 0.12, pts_per_petal=pts_per_petal, include_fin=True)
            verts_g = contour_b + contour_t
            faces_g = []
            for j in range(total_pts):
                jn = (j + 1) % total_pts
                faces_g.append([j, jn, total_pts + jn, total_pts + j])
            n_outer_faces = len(faces_g)

            n_slats = 6
            z_mod_b = z_b + 0.18
            z_mod_t = z_t - 0.16
            dz_slat = (z_mod_t - z_mod_b) / n_slats
            for sl in range(n_slats):
                zs0 = z_mod_b + sl * dz_slat
                zs1 = zs0 + dz_slat * 0.65
                # Recessed ~0.38m inside outer glass envelope so sky reflections stay seamless
                c_in = [(vx * 0.985, vy * 0.985, vz) for vx, vy, vz in sample_petal_star_contour(zs0, pts_per_petal=pts_per_petal, include_fin=False)]
                c_out = [(vx * 0.991, vy * 0.991, vz) for vx, vy, vz in sample_petal_star_contour(zs1, pts_per_petal=pts_per_petal, include_fin=False)]
                b_idx = len(verts_g)
                verts_g.extend(c_in + c_out)
                for j in range(total_pts):
                    jn = (j + 1) % total_pts
                    faces_g.append([b_idx + j, b_idx + jn, b_idx + total_pts + jn, b_idx + total_pts + j])

            obj_name = f"Lakhta_Facade_F{i:02d}"
            facade_obj = create_mesh_object(obj_name, verts_g, faces_g, collection=col, material=mat_outrigger_glass, smooth=True)
            if mat_outrigger_louver:
                facade_obj.data.materials.append(mat_outrigger_louver)
                for p_idx, poly in enumerate(facade_obj.data.polygons):
                    if p_idx >= n_outer_faces:
                        poly.material_index = 1
                        poly.use_smooth = False
        else:
            # 1. Cold-Bent IGU Vision Glass (full 4.2m floor module with 0.26m transom gap)
            contour_b = sample_petal_star_contour(z_b + 0.14, pts_per_petal=pts_per_petal, include_fin=True)
            contour_t = sample_petal_star_contour(z_t - 0.12, pts_per_petal=pts_per_petal, include_fin=True)
            
            verts_g = contour_b + contour_t
            faces_g = []
            for j in range(total_pts):
                jn = (j + 1) % total_pts
                faces_g.append([j, jn, total_pts + jn, total_pts + j])
                
            obj_name = f"Lakhta_Facade_F{i:02d}"
            facade_obj = create_mesh_object(obj_name, verts_g, faces_g, collection=col, material=mat_glass, smooth=True)
        facade_obj["floor_number"] = i
        facade_obj["elevation"] = z_t
        facade_rings.append(facade_obj)
        
        # 2. Slim Inset Aluminum Transom Mullion (0.26m height, -0.025m radial inset)
        contour_sp_b = sample_petal_star_contour(z_b, pts_per_petal=pts_per_petal, include_fin=False)
        contour_sp_t = sample_petal_star_contour(z_b + 0.26, pts_per_petal=pts_per_petal, include_fin=False)
        verts_sp = [
            (vx * 0.999, vy * 0.999, vz) for vx, vy, vz in (contour_sp_b + contour_sp_t)
        ]
        faces_sp = []
        for j in range(total_pts):
            jn = (j + 1) % total_pts
            faces_sp.append([j, jn, total_pts + jn, total_pts + j])
        # L83-86 Double-Skin Observation Deck vertical mullions
        if i >= 83:
            c_top_m = sample_petal_star_contour(z_t, pts_per_petal=pts_per_petal, include_fin=False)
            for j in range(total_pts):
                pb = contour_sp_b[j]
                pt = c_top_m[j]
                rad_l = max(0.1, math.hypot(pb[0], pb[1]))
                tx_m, ty_m = -pb[1] / rad_l * 0.045, pb[0] / rad_l * 0.045
                nx_m, ny_m = pb[0] / rad_l * 0.08, pb[1] / rad_l * 0.08
                bi = len(verts_sp)
                verts_sp.extend([
                    (pb[0] - tx_m, pb[1] - ty_m, pb[2]), (pb[0] + tx_m, pb[1] + ty_m, pb[2]),
                    (pb[0] + tx_m + nx_m, pb[1] + ty_m + ny_m, pb[2]), (pb[0] - tx_m + nx_m, pb[1] - ty_m + ny_m, pb[2]),
                    (pt[0] - tx_m, pt[1] - ty_m, pt[2]), (pt[0] + tx_m, pt[1] + ty_m, pt[2]),
                    (pt[0] + tx_m + nx_m, pt[1] + ty_m + ny_m, pt[2]), (pt[0] - tx_m + nx_m, pt[1] - ty_m + ny_m, pt[2]),
                ])
                faces_sp.extend([
                    [bi + 0, bi + 1, bi + 5, bi + 4], [bi + 1, bi + 2, bi + 6, bi + 5],
                    [bi + 2, bi + 3, bi + 7, bi + 6], [bi + 3, bi + 0, bi + 4, bi + 7],
                ])
        sp_mat = mat_steel_obs if i >= 83 else mat_mullion
        sp_obj = create_mesh_object(f"Lakhta_Spandrel_F{i:02d}", verts_sp, faces_sp, collection=col, material=sp_mat, smooth=False)
        spandrel_objs.append(sp_obj)

    # Upper Observation Crown & L87-L88 Transition Glazing (+361.20m to +377.35m)
    crown_tiers = 4
    z_crown_b = TOWER_TOP_HEIGHT
    z_crown_t = L88_ELEVATION
    dz_crown = (z_crown_t - z_crown_b) / crown_tiers
    for c_i in range(crown_tiers):
        zb_c = z_crown_b + c_i * dz_crown
        zt_c = zb_c + dz_crown
        fl_c = NUM_FLOORS + 1 + c_i
        cb = sample_petal_star_contour(zb_c + 0.14, pts_per_petal=pts_per_petal, include_fin=True)
        ct = sample_petal_star_contour(zt_c - 0.10, pts_per_petal=pts_per_petal, include_fin=True)
        verts_cg = cb + ct
        faces_cg = [[j, (j + 1) % total_pts, total_pts + ((j + 1) % total_pts), total_pts + j] for j in range(total_pts)]
        cg_obj = create_mesh_object(f"Lakhta_Facade_F{fl_c:02d}_Crown", verts_cg, faces_cg, collection=col, material=mat_glass, smooth=True)
        cg_obj["floor_number"] = fl_c
        cg_obj["elevation"] = zt_c
        facade_rings.append(cg_obj)

        csb = sample_petal_star_contour(zb_c, pts_per_petal=pts_per_petal, include_fin=False)
        cst = sample_petal_star_contour(zb_c + 0.26, pts_per_petal=pts_per_petal, include_fin=False)
        verts_csp = [(vx * 0.999, vy * 0.999, vz) for vx, vy, vz in (csb + cst)]
        faces_csp = [[j, (j + 1) % total_pts, total_pts + ((j + 1) % total_pts), total_pts + j] for j in range(total_pts)]
        c_top_cr = sample_petal_star_contour(zt_c, pts_per_petal=pts_per_petal, include_fin=False)
        for j in range(total_pts):
            pb = csb[j]
            pt = c_top_cr[j]
            rad_l = max(0.1, math.hypot(pb[0], pb[1]))
            tx_m, ty_m = -pb[1] / rad_l * 0.045, pb[0] / rad_l * 0.045
            nx_m, ny_m = pb[0] / rad_l * 0.08, pb[1] / rad_l * 0.08
            bi = len(verts_csp)
            verts_csp.extend([
                (pb[0] - tx_m, pb[1] - ty_m, pb[2]), (pb[0] + tx_m, pb[1] + ty_m, pb[2]),
                (pb[0] + tx_m + nx_m, pb[1] + ty_m + ny_m, pb[2]), (pb[0] - tx_m + nx_m, pb[1] - ty_m + ny_m, pb[2]),
                (pt[0] - tx_m, pt[1] - ty_m, pt[2]), (pt[0] + tx_m, pt[1] + ty_m, pt[2]),
                (pt[0] + tx_m + nx_m, pt[1] + ty_m + ny_m, pt[2]), (pt[0] - tx_m + nx_m, pt[1] - ty_m + ny_m, pt[2]),
            ])
            faces_csp.extend([
                [bi + 0, bi + 1, bi + 5, bi + 4], [bi + 1, bi + 2, bi + 6, bi + 5],
                [bi + 2, bi + 3, bi + 7, bi + 6], [bi + 3, bi + 0, bi + 4, bi + 7],
            ])
        sp_cobj = create_mesh_object(f"Lakhta_Spandrel_F{fl_c:02d}", verts_csp, faces_csp, collection=col, material=mat_steel_obs, smooth=False)
        spandrel_objs.append(sp_cobj)

    # 3. 5 Fluted Vertical Aluminum Wing-Tip Corner Channels + Twin Chamfer Mullions & 15 BMU Rails (0..377.35m)
    corner_pockets = []
    pocket_steps = 90
    dz_pkt = L88_ELEVATION / pocket_steps
    import bmesh as _bm_fac
    for k in range(5):
        bm_pkt = _bm_fac.new()
        n_flutes = 11
        pocket_rings = []
        for s in range(pocket_steps + 1):
            z = s * dz_pkt
            theta = get_twist_angle(z)
            r_tip, _ = get_radii(z)
            phi = theta + k * (2.0 * math.pi / 5.0)
            ux, uy = math.cos(phi), math.sin(phi)
            tx, ty = -math.sin(phi), math.cos(phi)
            scale_t = max(0.35, min(1.0, r_tip / 28.0))
            half_w_pkt = 0.48 * scale_t
            row_v = []
            # Recessed trough (-0.16m) with 11 crisp corrugated vertical aluminum fins & outer chamfer frame rails
            for fi in range(n_flutes):
                u_p = -1.0 + 2.0 * (fi / (n_flutes - 1))
                off_t = u_p * half_w_pkt
                # Alternating corrugated flute ridges inside recessed pocket; raised outer chamfer rails on edges
                if fi in (0, n_flutes - 1):
                    r_p = r_tip + 0.09
                else:
                    flute_saw = 0.045 if (fi % 2 == 1) else -0.025
                    r_p = r_tip - 0.14 + flute_saw
                px = r_p * ux + off_t * tx
                py = r_p * uy + off_t * ty
                row_v.append(bm_pkt.verts.new((px, py, z)))
            pocket_rings.append(row_v)

        for s in range(pocket_steps):
            for fi in range(n_flutes - 1):
                f_p = bm_pkt.faces.new((
                    pocket_rings[s][fi], pocket_rings[s][fi + 1],
                    pocket_rings[s + 1][fi + 1], pocket_rings[s + 1][fi],
                ))
                f_p.smooth = False

        # 3 vertical BMU guide tracks per wing tip (15 total across 5 wings)
        for bmu_off in (-0.36, 0.0, 0.36):
            for s in range(pocket_steps):
                z0_b, z1_b = s * dz_pkt, (s + 1) * dz_pkt
                th0, th1 = get_twist_angle(z0_b), get_twist_angle(z1_b)
                rt0, _ = get_radii(z0_b)
                rt1, _ = get_radii(z1_b)
                p0_a = th0 + k * (2.0 * math.pi / 5.0)
                p1_a = th1 + k * (2.0 * math.pi / 5.0)
                b_sc0 = max(0.35, min(1.0, rt0 / 28.0)) * bmu_off
                b_sc1 = max(0.35, min(1.0, rt1 / 28.0)) * bmu_off
                c0x = (rt0 + 0.08) * math.cos(p0_a) - b_sc0 * math.sin(p0_a)
                c0y = (rt0 + 0.08) * math.sin(p0_a) + b_sc0 * math.cos(p0_a)
                c1x = (rt1 + 0.08) * math.cos(p1_a) - b_sc1 * math.sin(p1_a)
                c1y = (rt1 + 0.08) * math.sin(p1_a) + b_sc1 * math.cos(p1_a)
                dv_b = mathutils.Vector((c1x - c0x, c1y - c0y, z1_b - z0_b))
                quat_b = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(dv_b.normalized())
                _bm_fac.ops.create_cube(
                    bm_pkt, size=1.0,
                    matrix=mathutils.Matrix.Translation(((c0x + c1x) * 0.5, (c0y + c1y) * 0.5, (z0_b + z1_b) * 0.5))
                    @ quat_b.to_matrix().to_4x4()
                    @ mathutils.Matrix.Diagonal((0.06, 0.06, dv_b.length + 0.02, 1.0)),
                )

        # Crisp re-entrant petal valley corner fold spline (one per wing valley, 0..377.35m)
        for s in range(pocket_steps):
            z0_v, z1_v = s * dz_pkt, (s + 1) * dz_pkt
            th0_v, th1_v = get_twist_angle(z0_v), get_twist_angle(z1_v)
            _, rv0 = get_radii(z0_v)
            _, rv1 = get_radii(z1_v)
            pv0 = th0_v + k * (2.0 * math.pi / 5.0) + math.pi / 5.0
            pv1 = th1_v + k * (2.0 * math.pi / 5.0) + math.pi / 5.0
            v0x, v0y = (rv0 + 0.04) * math.cos(pv0), (rv0 + 0.04) * math.sin(pv0)
            v1x, v1y = (rv1 + 0.04) * math.cos(pv1), (rv1 + 0.04) * math.sin(pv1)
            dv_v = mathutils.Vector((v1x - v0x, v1y - v0y, z1_v - z0_v))
            quat_v = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(dv_v.normalized())
            _bm_fac.ops.create_cube(
                bm_pkt, size=1.0,
                matrix=mathutils.Matrix.Translation(((v0x + v1x) * 0.5, (v0y + v1y) * 0.5, (z0_v + z1_v) * 0.5))
                @ quat_v.to_matrix().to_4x4()
                @ mathutils.Matrix.Diagonal((0.12, 0.14, dv_v.length + 0.03, 1.0)),
            )

        _bm_fac.ops.recalc_face_normals(bm_pkt, faces=bm_pkt.faces)
        pkt_mesh = bpy.data.meshes.new(f"Mesh_Lakhta_Fluted_Corner_Pocket_W{k+1}")
        bm_pkt.to_mesh(pkt_mesh); bm_pkt.free()
        if mat_fluted:
            pkt_mesh.materials.append(mat_fluted)
        pkt_obj = bpy.data.objects.new(f"Lakhta_Fluted_Corner_Pocket_Wing_{k+1}", pkt_mesh)
        col.objects.link(pkt_obj)
        corner_pockets.append(pkt_obj)

    # 4. Twin Crisp Hairline Champagne LED Strips framing each wing's corner pocket (0..448.5m, terminating cleanly at pinnacle collar)
    led_ribs = []
    rib_steps = 160
    dz_rib = 448.5 / rib_steps
    
    for k in range(5):
        verts = []
        faces = []
        strip_w = 0.065
        strip_d = 0.075

        for side_s in (-1.0, +1.0):
            base_s_idx = len(verts)
            for s in range(rib_steps + 1):
                z = s * dz_rib
                theta = get_twist_angle(z)
                r_tip, _ = get_radii(z)
                phi = theta + k * (2.0 * math.pi / 5.0)
                ux, uy = math.cos(phi), math.sin(phi)
                tx, ty = -math.sin(phi), math.cos(phi)

                # Twin hairline rails frame the fluted pocket (0..377.35m) then converge cleanly along the spire (377.35..462m)
                scale_t = max(0.35, min(1.0, r_tip / 28.0))
                spire_taper = max(0.0, 1.0 - max(0.0, z - L88_ELEVATION) / (TOTAL_HEIGHT - L88_ELEVATION))
                shoulder_off = side_s * (0.47 * scale_t * spire_taper + 0.03 * (1.0 - spire_taper))

                bx = (r_tip + 0.05) * ux + shoulder_off * tx
                by = (r_tip + 0.05) * uy + shoulder_off * ty
                out_x = (r_tip + 0.05 + strip_d) * ux + shoulder_off * tx
                out_y = (r_tip + 0.05 + strip_d) * uy + shoulder_off * ty

                hw_x = tx * (strip_w * 0.5)
                hw_y = ty * (strip_w * 0.5)

                v0 = (bx - hw_x, by - hw_y, z)
                v1 = (bx + hw_x, by + hw_y, z)
                v2 = (out_x + hw_x, out_y + hw_y, z)
                v3 = (out_x - hw_x, out_y - hw_y, z)
                verts.extend([v0, v1, v2, v3])

                if s > 0:
                    p = base_s_idx + (s - 1) * 4
                    c = base_s_idx + s * 4
                    faces.append([p + 0, p + 1, c + 1, c + 0])
                    faces.append([p + 1, p + 2, c + 2, c + 1])
                    faces.append([p + 2, p + 3, c + 3, c + 2])
                    faces.append([p + 3, p + 0, c + 0, c + 3])
                
        rib_name = f"Lakhta_LED_Rib_Wing_{k+1}"
        rib_obj = create_mesh_object(rib_name, verts, faces, collection=col, material=mat_led, smooth=True)
        led_ribs.append(rib_obj)

    # Aviation Obstruction Beacons every 45m vertically + 449m mast collar + single crisp 462m apex lantern
    beacon_elevations = [45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0, 360.0, 405.0, 449.0]
    beacon_verts = []
    beacon_faces = []
    b_sz = 0.15

    def _add_beacon_octa(bx, by, bz, rad_b):
        bi = len(beacon_verts)
        beacon_verts.extend([
            (bx - rad_b, by, bz), (bx + rad_b, by, bz),
            (bx, by - rad_b, bz), (bx, by + rad_b, bz),
            (bx, by, bz - rad_b), (bx, by, bz + rad_b),
        ])
        # Octahedron faces (4 top, 4 bottom)
        for p_a, p_b in ((0, 2), (2, 1), (1, 3), (3, 0)):
            beacon_faces.append([bi + p_a, bi + p_b, bi + 5])
            beacon_faces.append([bi + p_b, bi + p_a, bi + 4])

    for b_z in beacon_elevations:
        theta = get_twist_angle(b_z)
        r_tip, r_val = get_radii(b_z)
        tiers_ring = ((0.0, r_tip + 0.24), (math.pi / 5.0, r_val + 0.18)) if b_z in (360.0, 405.0) else ((0.0, r_tip + 0.24),)
        for k in range(5):
            for ang_off, r_use in tiers_ring:
                phi = theta + k * (2.0 * math.pi / 5.0) + ang_off
                _add_beacon_octa(r_use * math.cos(phi), r_use * math.sin(phi), b_z, b_sz)
    # Single crisp central apex aviation beacon at +462.65m
    _add_beacon_octa(0.0, 0.0, 462.65, 0.24)
            
    beacons_obj = create_mesh_object("Lakhta_Aviation_Obstruction_Beacons", beacon_verts, beacon_faces, collection=col, material=mat_beacon, smooth=True)

    return {"facade_rings": facade_rings, "spandrels": spandrel_objs, "corner_pockets": corner_pockets, "led_ribs": led_ribs, "beacons": beacons_obj}

def _get_or_create_spire_warm_uplight_mat() -> bpy.types.Material:
    """
    Diurnal warm golden-white (~3100K) architectural uplight fixture material for the 87-90F spire
    ring-deck uplight bars (ref_d3_03, 0 TEX_IMAGE):
    - Daytime (f1..1260): Emission Strength 0.0 -> sleek dark anodized aluminum bar housing.
    - Twilight/Night (f1310 -> 4.5, f1380..1440 -> 9.5): warm golden-white uplighting grazing
      the 5-wing lattice, fluted fins, and horizontal ring beams.
    """
    mat_name = "Mat_Spire_Warm_Uplight"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (120, 0)
    bsdf.inputs["Base Color"].default_value = (0.12, 0.13, 0.15, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.65
    bsdf.inputs["Roughness"].default_value = 0.30
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.76, 0.40, 1.0)
    if "Emission Strength" in bsdf.inputs:
        es = bsdf.inputs["Emission Strength"]
        es.default_value = 0.0
        for fr, val in ((1, 0.0), (1260, 0.0), (1310, 7.5), (1380, 18.0), (1440, 18.0)):
            es.default_value = val
            es.keyframe_insert(data_path="default_value", frame=fr)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_spire(parent_col, materials_dict=None) -> dict:
    """
    Generates the 118-meter macro telephoto photo-grade Lakhta Center steel spire (+377.35m to +462.0m)
    matching real-world reference photography (ref_d3_01, ref_d3_02, ref_d3_03):
    - Lakhta_Spire_Central_Mast_1420mm: brushed stainless central pylon Ø1420mm (+420..+449m) w/ bolted collars
    - Lakhta_Spire_Crown_Louver_Glazing: 18-tier perforated dark stainless wind-mesh panels (Mat_Lakhta_Spire_Perforated_Mesh,
      ~36% open circular perforations) framed by 3D vertical fluted brushed-steel corner & valley trim strips
    - Lakhta_Spire_Spaceframe_Lattice: 5 converging heavy cylindrical tubular BMU corner rails held proud on
      multi-ribbed dark anodized stand-off yoke clamps, 19 curved horizontal star ring decks, high-contrast
      internal bright-steel diagonal truss braces visible through the perforated mesh, exterior BMU D-rung
      maintenance climber ladder w/ fall-arrest rail, and diurnal 3100K warm ring-deck uplight bars
    - Lakhta_Spire_Pinnacle_Cone_13m: seamless transition collar (+448.5m), 5 tapered half-cylindrical brushed-steel
      pinnacle lobes with recessed vertical shadow creases & interior rungs, recessed dark optical beacon bezels
      with steel safety grab hoops, solid conical brushed-steel pinnacle nose cap (+458.5..+462.0m), apex lightning
      arrestor rod (+462.55m), anemometer stub & upper continuation of the exterior BMU rung ladder
    - Lakhta_Spire_Crown_Beacon_Slits: dual vertical illuminated white aviation beacon slots recessed into all 5
      pinnacle faces (+455.35..+458.10m, Mat_Spire_Beacon_Slot), 3 intermediate tier corner white strobe lamps
      (+381.5m, +417.0m, +436.5m), and compact apex beacon collar
    """
    import bmesh as _bm_sp

    col = get_or_create_collection("Lakhta_Spire", parent_col)
    mats = materials_dict or {}
    mat_steel = mats.get("steel_spire")
    mat_brushed = mats.get("spire_brushed_steel") or mat_steel
    mat_mullion = mats.get("mullion") or mat_steel
    mat_louver = (
        mats.get("spire_perforated_mesh")
        or mats.get("spire_louver_glass")
        or mat_steel
    )
    mat_beacon_slot = (
        mats.get("spire_beacon_slot")
        or mats.get("spire_beacon_slit")
        or mat_steel
    )
    mat_warm_uplight = _get_or_create_spire_warm_uplight_mat()

    def _safe_mat(m, fallback):
        return m if m is not None else fallback

    mat_brushed = _safe_mat(mat_brushed, mat_steel)
    mat_mullion = _safe_mat(mat_mullion, mat_brushed)
    mat_steel = _safe_mat(mat_steel, mat_brushed)
    mat_beacon_slot = _safe_mat(mat_beacon_slot, mat_brushed)

    # --- Local fast bmesh primitive builders (zero lookup-table invalidation, exact material_index) ---
    def _ortho_basis(axis_vec: mathutils.Vector, hint=None):
        a = axis_vec.normalized()
        if hint is not None:
            h = mathutils.Vector(hint)
            u = h - a * h.dot(a)
            if u.length > 1e-4:
                u.normalize()
                return u, a.cross(u).normalized()
        ref = mathutils.Vector((0.0, 0.0, 1.0)) if abs(a.z) < 0.92 else mathutils.Vector((1.0, 0.0, 0.0))
        u = ref.cross(a).normalized()
        v = a.cross(u).normalized()
        return u, v

    def _add_tube(bm, p0, p1, r0: float, r1: float, sides: int, mat_idx: int, smooth=True, cap0=False, cap1=False):
        v0 = mathutils.Vector(p0)
        v1 = mathutils.Vector(p1)
        d = v1 - v0
        if d.length < 1e-4:
            return
        u, v = _ortho_basis(d)
        ring0, ring1 = [], []
        step = 2.0 * math.pi / sides
        for i in range(sides):
            ca, sa = math.cos(i * step), math.sin(i * step)
            off = u * ca + v * sa
            ring0.append(bm.verts.new(v0 + off * r0))
            ring1.append(bm.verts.new(v1 + off * r1))
        for i in range(sides):
            inext = (i + 1) % sides
            f = bm.faces.new((ring0[i], ring0[inext], ring1[inext], ring1[i]))
            f.material_index = mat_idx
            f.smooth = smooth
        if cap0:
            f0 = bm.faces.new(tuple(reversed(ring0)))
            f0.material_index = mat_idx
            f0.smooth = False
        if cap1:
            f1 = bm.faces.new(tuple(ring1))
            f1.material_index = mat_idx
            f1.smooth = False

    def _add_beam(bm, p0, p1, hw: float, hd: float, mat_idx: int, up_hint=None, cap=False):
        v0 = mathutils.Vector(p0)
        v1 = mathutils.Vector(p1)
        d = v1 - v0
        if d.length < 1e-4:
            return
        u, v = _ortho_basis(d, hint=up_hint)
        du, dv = u * hw, v * hd
        a0 = bm.verts.new(v0 - du - dv)
        a1 = bm.verts.new(v0 + du - dv)
        a2 = bm.verts.new(v0 + du + dv)
        a3 = bm.verts.new(v0 - du + dv)
        b0 = bm.verts.new(v1 - du - dv)
        b1 = bm.verts.new(v1 + du - dv)
        b2 = bm.verts.new(v1 + du + dv)
        b3 = bm.verts.new(v1 - du + dv)
        quads = [
            (a0, a1, b1, b0), (a1, a2, b2, b1),
            (a2, a3, b3, b2), (a3, a0, b0, b3),
        ]
        if cap:
            quads.extend([(a3, a2, a1, a0), (b0, b1, b2, b3)])
        for q in quads:
            f = bm.faces.new(q)
            f.material_index = mat_idx
            f.smooth = False

    def _add_d_rung(bm, base_pt, rad_dir, span_dir, span_len: float, depth: float, tube_r: float, mat_idx: int):
        """
        Builds a 3D bent U/D-shaped brushed-steel exterior BMU climber hoop or grab handle (ref_d3_02):
        - For the vertical exterior BMU ladder, pass span_dir=(0,0,1) so the iconic rounded-rectangle
          climber hoops march vertically in the radial-vertical silhouette plane (1-to-1 with ref_d3_02!).
        - For horizontal maintenance grab handles below beacon bezels, pass tangential span_dir.
        """
        bp = mathutils.Vector(base_pt)
        rd = mathutils.Vector(rad_dir).normalized()
        sd = mathutils.Vector(span_dir).normalized()
        hs = span_len * 0.5
        cham = min(depth * 0.28, hs * 0.34)
        pts = [
            bp - sd * hs,
            bp - sd * hs + rd * (depth - cham),
            bp - sd * (hs - cham) + rd * depth,
            bp + sd * (hs - cham) + rd * depth,
            bp + sd * hs + rd * (depth - cham),
            bp + sd * hs,
        ]
        for idx_s in range(len(pts) - 1):
            _add_tube(bm, pts[idx_s], pts[idx_s + 1], tube_r, tube_r, sides=6, mat_idx=mat_idx, smooth=True)

    # Shared spire geometric parameters
    z_sp_base = L88_ELEVATION       # 377.35m
    z_sp_top = 448.50               # Top of perforated lattice / base of pinnacle transition collar
    z_pinnacle_collar = 448.80      # Transition collar where 5 tubular rails become 5 tapered lobes
    z_nose_base = 458.50            # Solid conical brushed-steel nose cap start
    z_apex = TOTAL_HEIGHT           # 462.00m
    spire_tiers = 18                # 18 crisp horizontal tiers (~3.95m each) matching ref_d3_01
    ladder_wing_k = 2               # SW wing prow (left silhouette from iconic South/SE telephoto camera)

    def _rail_standoff(z: float) -> float:
        t = min(1.0, max(0.0, (z - z_sp_base) / max(1.0, z_pinnacle_collar - z_sp_base)))
        return 0.58 * (1.0 - t) + 0.34 * t

    def _rail_radius(z: float) -> float:
        t = min(1.0, max(0.0, (z - z_sp_base) / max(1.0, z_pinnacle_collar - z_sp_base)))
        return 0.24 * (1.0 - t) + 0.18 * t

    # =========================================================================
    # 1. CENTRAL TUBULAR MAST (Ø1420mm, +420m..+449m) w/ Bolted Flanges & Collars
    # =========================================================================
    bm_mast = _bm_sp.new()
    mast_r = 0.71
    _add_tube(bm_mast, (0.0, 0.0, 420.0), (0.0, 0.0, 449.0), mast_r, mast_r, sides=20, mat_idx=0, smooth=True, cap0=True, cap1=True)
    for z_fl in (424.0, 429.0, 434.0, 439.0, 444.0, 448.6):
        _add_tube(bm_mast, (0.0, 0.0, z_fl - 0.14), (0.0, 0.0, z_fl + 0.14), 0.90, 0.90, sides=20, mat_idx=1, smooth=False, cap0=True, cap1=True)
        _add_tube(bm_mast, (0.0, 0.0, z_fl - 0.22), (0.0, 0.0, z_fl - 0.14), 0.78, 0.90, sides=20, mat_idx=0, smooth=True)
        _add_tube(bm_mast, (0.0, 0.0, z_fl + 0.14), (0.0, 0.0, z_fl + 0.22), 0.90, 0.78, sides=20, mat_idx=0, smooth=True)
    # 5 vertical stainless conduit/cable pipes hugging the central shaft
    for k in range(5):
        ang_c = k * (2.0 * math.pi / 5.0) + 0.31
        cx, cy = 0.79 * math.cos(ang_c), 0.79 * math.sin(ang_c)
        _add_tube(bm_mast, (cx, cy, 420.2), (cx, cy, 448.5), 0.042, 0.042, sides=6, mat_idx=0, smooth=True)

    _bm_sp.ops.recalc_face_normals(bm_mast, faces=bm_mast.faces)
    mast_mesh = bpy.data.meshes.new("Lakhta_Spire_Central_Mast_1420mm")
    bm_mast.to_mesh(mast_mesh)
    bm_mast.free()
    for m_slot in (mat_brushed, mat_mullion):
        if m_slot:
            mast_mesh.materials.append(m_slot)
    mast_obj = bpy.data.objects.new("Lakhta_Spire_Central_Mast_1420mm", mast_mesh)
    col.objects.link(mast_obj)

    # =========================================================================
    # 2. PERFORATED STAINLESS WIND-MESH PANELS + VERTICAL FLUTED CORNER/VALLEY TRIMS
    #    (Lakhta_Spire_Crown_Louver_Glazing, +377.35m..+448.50m — satisfies SPIRE_02)
    # =========================================================================
    bm_lg = _bm_sp.new()
    uv_lg = bm_lg.loops.layers.uv.new("UVMap")
    pts_per_petal_sp = 8
    total_sp_pts = 5 * pts_per_petal_sp

    # 2A. Slot 0: Dark perforated stainless-steel wind-mesh skin recessed 0.02m inside outer envelope
    ring_bverts = []
    for s in range(spire_tiers + 1):
        z = z_sp_base + (s / spire_tiers) * (z_sp_top - z_sp_base)
        contour = sample_petal_star_contour(z, pts_per_petal=pts_per_petal_sp, include_fin=False)
        row_v = []
        for vx, vy, vz in contour:
            r_xy = max(0.05, math.hypot(vx, vy))
            sc = max(0.02, (r_xy - 0.02) / r_xy)
            row_v.append(bm_lg.verts.new((vx * sc, vy * sc, vz)))
        ring_bverts.append(row_v)

    for s in range(spire_tiers):
        v0_norm = s / spire_tiers
        v1_norm = (s + 1) / spire_tiers
        for j in range(total_sp_pts):
            jn = (j + 1) % total_sp_pts
            u0 = (j % pts_per_petal_sp) / float(pts_per_petal_sp)
            u1 = ((j % pts_per_petal_sp) + 1) / float(pts_per_petal_sp)
            f = bm_lg.faces.new((ring_bverts[s][j], ring_bverts[s][jn], ring_bverts[s + 1][jn], ring_bverts[s + 1][j]))
            f.material_index = 0
            f.smooth = True
            for loop, uv in zip(f.loops, ((u0, v0_norm), (u1, v0_norm), (u1, v1_norm), (u0, v1_norm))):
                loop[uv_lg].uv = uv

    # 2B. Slot 1: 3D Vertical Fluted Brushed-Steel Corner & Valley Strips (ref_d3_01 light ribbed bands)
    n_flutes_sp = 13
    for k in range(5):
        for is_valley in (False, True):
            flute_rings = []
            for s in range(spire_tiers + 1):
                z = z_sp_base + (s / spire_tiers) * (z_sp_top - z_sp_base)
                theta = get_twist_angle(z)
                r_tip, r_val = get_radii(z)
                phi = theta + k * (2.0 * math.pi / 5.0) + (math.pi / 5.0 if is_valley else 0.0)
                ux, uy = math.cos(phi), math.sin(phi)
                tx, ty = -math.sin(phi), math.cos(phi)
                r_base_f = r_val if is_valley else r_tip
                # Bold proportional width matching ref_d3_01 silver vertical fluted channels flanking every mesh bay
                t_sp = s / float(spire_tiers)
                hw_f = (0.58 if is_valley else 0.78) * (1.0 - 0.74 * t_sp)
                row_f = []
                for fi in range(n_flutes_sp):
                    uf = -1.0 + 2.0 * (fi / (n_flutes_sp - 1))
                    off_t = uf * hw_f
                    if fi in (0, n_flutes_sp - 1):
                        r_f = r_base_f + 0.055 * (1.0 - 0.55 * t_sp)
                    else:
                        saw = (0.044 if fi % 2 == 1 else -0.012) * (1.0 - 0.55 * t_sp)
                        r_f = r_base_f + 0.025 + saw
                    row_f.append(bm_lg.verts.new((r_f * ux + off_t * tx, r_f * uy + off_t * ty, z)))
                flute_rings.append(row_f)

            for s in range(spire_tiers):
                v0_f = s / float(spire_tiers)
                v1_f = (s + 1) / float(spire_tiers)
                for fi in range(n_flutes_sp - 1):
                    f_fl = bm_lg.faces.new((
                        flute_rings[s][fi], flute_rings[s][fi + 1],
                        flute_rings[s + 1][fi + 1], flute_rings[s + 1][fi],
                    ))
                    f_fl.material_index = 1
                    f_fl.smooth = False
                    u0_f = fi / float(n_flutes_sp - 1)
                    u1_f = (fi + 1) / float(n_flutes_sp - 1)
                    for loop, uv in zip(f_fl.loops, ((u0_f, v0_f), (u1_f, v0_f), (u1_f, v1_f), (u0_f, v1_f))):
                        loop[uv_lg].uv = uv

    _bm_sp.ops.recalc_face_normals(bm_lg, faces=bm_lg.faces)
    lg_mesh = bpy.data.meshes.new("Lakhta_Spire_Crown_Louver_Glazing")
    bm_lg.to_mesh(lg_mesh)
    bm_lg.free()
    for m_slot in (mat_louver, mat_brushed):
        if m_slot:
            lg_mesh.materials.append(m_slot)
    louver_obj = bpy.data.objects.new("Lakhta_Spire_Crown_Louver_Glazing", lg_mesh)
    col.objects.link(louver_obj)

    # =========================================================================
    # 3. MACRO SPIRE SPACEFRAME, TUBULAR BMU CORNER RAILS, RIBBED CLAMPS,
    #    INTERNAL DIAGONAL TRUSSES, EXTERIOR BMU LADDER & WARM RING UPLIGHTS
    #    (Lakhta_Spire_Spaceframe_Lattice, +376.8m..+448.8m)
    #    Slots: 0=mat_brushed, 1=mat_mullion, 2=mat_steel (bright inner diagonals), 3=mat_warm_uplight
    # =========================================================================
    bm_fr = _bm_sp.new()
    d_petal = 2.0 * math.pi / 5.0
    half_petal = d_petal * 0.5

    def _contour_pt(z: float, k: int, u_frac: float, radial_offset: float = 0.0) -> mathutils.Vector:
        """u_frac in [-1.0 (left valley) .. 0.0 (wing tip) .. +1.0 (right valley)]."""
        theta = get_twist_angle(z)
        r_tip, r_val = get_radii(z)
        u = u_frac * half_petal
        r = r_val + (r_tip - r_val) * _petal_profile_factor(u) + radial_offset
        ang = theta + k * d_petal + u
        return mathutils.Vector((r * math.cos(ang), r * math.sin(ang), z))

    tier_zs = [z_sp_base + (s / spire_tiers) * (z_pinnacle_collar - z_sp_base) for s in range(spire_tiers + 1)]

    # 3A. 5 Converging Heavy Tubular Brushed-Steel BMU Corner Rails + Dark Multi-Ribbed Stand-Off Clamp Yokes
    for k in range(5):
        rail_pts = []
        corner_pts = []
        for s, z in enumerate(tier_zs):
            theta = get_twist_angle(z)
            r_tip, _ = get_radii(z)
            phi = theta + k * d_petal
            ux, uy = math.cos(phi), math.sin(phi)
            so = _rail_standoff(z)
            rail_pts.append(mathutils.Vector(((r_tip + so) * ux, (r_tip + so) * uy, z)))
            corner_pts.append(mathutils.Vector(((r_tip - 0.10) * ux, (r_tip - 0.10) * uy, z)))

        # Bottom flared BMU rail cap just beneath L88 (+376.6m -> +377.35m, ref_d3_01 edges)
        th_b = get_twist_angle(z_sp_base - 0.75)
        rt_b, _ = get_radii(z_sp_base - 0.75)
        phi_b = th_b + k * d_petal
        p_cap_lo = mathutils.Vector(((rt_b + _rail_standoff(z_sp_base)) * math.cos(phi_b), (rt_b + _rail_standoff(z_sp_base)) * math.sin(phi_b), z_sp_base - 0.75))
        _add_tube(bm_fr, p_cap_lo, rail_pts[0], 0.19, _rail_radius(z_sp_base), sides=12, mat_idx=0, smooth=True, cap0=True)
        _add_tube(bm_fr, p_cap_lo, p_cap_lo + mathutils.Vector((0.0, 0.0, 0.14)), 0.23, 0.23, sides=12, mat_idx=1, smooth=False, cap0=True)

        for s in range(spire_tiers):
            r0 = _rail_radius(tier_zs[s])
            r1 = _rail_radius(tier_zs[s + 1])
            _add_tube(bm_fr, rail_pts[s], rail_pts[s + 1], r0, r1, sides=12, mat_idx=0, smooth=True)

        # At every tier: heavy dark stand-off yoke bracket + 3-ribbed clamp collar wrapping the tube (ref_d3_02)
        for s in range(spire_tiers + 1):
            z = tier_zs[s]
            rr = _rail_radius(z)
            t_sp = s / float(spire_tiers)
            p_in = corner_pts[s]
            p_out = rail_pts[s]
            # Twin upper/lower horizontal stand-off gusset arms
            dz_arm = 0.16 * (1.0 - 0.30 * t_sp)
            hw_arm = 0.085 * (1.0 - 0.25 * t_sp)
            hd_arm = 0.055 * (1.0 - 0.20 * t_sp)
            _add_beam(bm_fr, p_in + mathutils.Vector((0, 0, -dz_arm)), p_out + mathutils.Vector((0, 0, -dz_arm)), hw_arm, hd_arm, mat_idx=1, up_hint=(0, 0, 1))
            _add_beam(bm_fr, p_in + mathutils.Vector((0, 0, dz_arm)), p_out + mathutils.Vector((0, 0, dz_arm)), hw_arm, hd_arm, mat_idx=1, up_hint=(0, 0, 1))
            # Multi-ribbed dark anodized clamp collar (3 crisp bands around the brushed tube)
            dir_r = (rail_pts[min(s + 1, spire_tiers)] - rail_pts[max(s - 1, 0)]).normalized()
            for rib_o in (-0.15, 0.0, 0.15):
                c_a = p_out + dir_r * (rib_o - 0.042)
                c_b = p_out + dir_r * (rib_o + 0.042)
                _add_tube(bm_fr, c_a, c_b, rr + 0.045, rr + 0.045, sides=12, mat_idx=1, smooth=False, cap0=True, cap1=True)

    # 3B. 5 Slender Tubular Valley Guide Rails & Valley Clamps
    for k in range(5):
        v_pts = []
        for s, z in enumerate(tier_zs):
            theta = get_twist_angle(z)
            _, r_val = get_radii(z)
            phi_v = theta + k * d_petal + half_petal
            v_pts.append(mathutils.Vector(((r_val + 0.16) * math.cos(phi_v), (r_val + 0.16) * math.sin(phi_v), z)))
        for s in range(spire_tiers):
            t_sp = s / float(spire_tiers)
            rv_r = 0.11 * (1.0 - 0.45 * t_sp)
            _add_tube(bm_fr, v_pts[s], v_pts[s + 1], rv_r, rv_r * 0.98, sides=8, mat_idx=0, smooth=True)
            # Small dark valley collar at each tier
            dv = (v_pts[s + 1] - v_pts[s]).normalized()
            _add_tube(bm_fr, v_pts[s] - dv * 0.08, v_pts[s] + dv * 0.08, rv_r + 0.032, rv_r + 0.032, sides=8, mat_idx=1, smooth=False, cap0=True, cap1=True)

    # 3C. 19 Curved Horizontal Star Ring Beams, Inspection Decks & Diurnal Warm Uplight Bars
    ring_sub = 8  # follows curved 5-petal star accurately
    for s, z in enumerate(tier_zs):
        t_sp = s / float(spire_tiers)
        beam_h = max(0.18, 0.34 * (1.0 - 0.45 * t_sp))
        beam_d = max(0.28, 0.56 * (1.0 - 0.50 * t_sp))
        c_outer = sample_petal_star_contour(z, pts_per_petal=ring_sub, include_fin=False)
        n_c = len(c_outer)
        for j in range(n_c):
            jn = (j + 1) % n_c
            p0_o = mathutils.Vector(c_outer[j])
            p1_o = mathutils.Vector(c_outer[jn])
            # Offset slightly outward (+0.07m) for crisp dark horizontal shadow band across perforated panels
            r0_xy = max(0.1, math.hypot(p0_o.x, p0_o.y))
            r1_xy = max(0.1, math.hypot(p1_o.x, p1_o.y))
            q0 = mathutils.Vector((p0_o.x * (r0_xy + 0.07) / r0_xy, p0_o.y * (r0_xy + 0.07) / r0_xy, z))
            q1 = mathutils.Vector((p1_o.x * (r1_xy + 0.07) / r1_xy, p1_o.y * (r1_xy + 0.07) / r1_xy, z))
            _add_beam(bm_fr, q0, q1, hw=beam_d * 0.5, hd=beam_h * 0.5, mat_idx=1, up_hint=(0, 0, 1))
            # Recessed internal bright steel deck lip behind the mesh (catches golden uplight at night)
            q0_in = mathutils.Vector((p0_o.x * max(0.05, (r0_xy - 0.28)) / r0_xy, p0_o.y * max(0.05, (r0_xy - 0.28)) / r0_xy, z + beam_h * 0.35))
            q1_in = mathutils.Vector((p1_o.x * max(0.05, (r1_xy - 0.28)) / r1_xy, p1_o.y * max(0.05, (r1_xy - 0.28)) / r1_xy, z + beam_h * 0.35))
            _add_beam(bm_fr, q0_in, q1_in, hw=0.14 * (1.0 - 0.4 * t_sp), hd=0.06, mat_idx=0, up_hint=(0, 0, 1))

            # Continuous Diurnal 3100K Warm Golden-White Uplight Bars along every tier ring (ref_d3_03)
            if s < spire_tiers:
                # Upper recessed uplight bar grazing the inner diagonal trusses & perforated mesh from within
                u0_l = mathutils.Vector((p0_o.x * max(0.05, (r0_xy - 0.14)) / r0_xy, p0_o.y * max(0.05, (r0_xy - 0.14)) / r0_xy, z + beam_h * 0.58))
                u1_l = mathutils.Vector((p1_o.x * max(0.05, (r1_xy - 0.14)) / r1_xy, p1_o.y * max(0.05, (r1_xy - 0.14)) / r1_xy, z + beam_h * 0.58))
                _add_beam(bm_fr, u0_l, u1_l, hw=0.075 * (1.0 - 0.35 * t_sp), hd=0.052, mat_idx=3, up_hint=(0, 0, 1))
                # Outer lip grazing bar illuminating horizontal ring beams & fluted fins warmly at twilight/night
                u0_g = mathutils.Vector((p0_o.x * (r0_xy + 0.02) / r0_xy, p0_o.y * (r0_xy + 0.02) / r0_xy, z + beam_h * 0.54))
                u1_g = mathutils.Vector((p1_o.x * (r1_xy + 0.02) / r1_xy, p1_o.y * (r1_xy + 0.02) / r1_xy, z + beam_h * 0.54))
                _add_beam(bm_fr, u0_g, u1_g, hw=0.042 * (1.0 - 0.35 * t_sp), hd=0.036, mat_idx=3, up_hint=(0, 0, 1))

    # 3D. High-Contrast Internal Diagonal Steel Truss Braces Visible THROUGH Perforated Mesh (ref_d3_01!)
    # Placed recessed -0.22m behind the outer perforated mesh so bright brushed steel diagonals read cleanly
    # through the ~36% open circular perforations on every single bay of all 5 wings!
    for s in range(spire_tiers):
        z0, z1 = tier_zs[s], tier_zs[s + 1]
        t_sp = s / float(spire_tiers)
        n_diags = 3 if z0 < 410.0 else (2 if z0 < 436.0 else 1)
        truss_r = max(0.055, 0.105 * (1.0 - 0.45 * t_sp))
        in_off = -0.22 * (1.0 - 0.35 * t_sp)
        for k in range(5):
            # Left flank (u_frac: -0.88 .. -0.14) and Right flank (+0.14 .. +0.88)
            for side_sign in (-1.0, 1.0):
                u_start = 0.14 * side_sign
                u_end = 0.88 * side_sign
                for di in range(n_diags):
                    f0 = di / float(n_diags)
                    f1 = (di + 1) / float(n_diags)
                    # Parallel upward-sloping chevron diagonals matching ref_d3_01 (/ / / on left, \ \ \ on right)
                    ua = u_end + (u_start - u_end) * f0
                    ub = u_end + (u_start - u_end) * f1
                    pa = _contour_pt(z0 + 0.12, k, ua, radial_offset=in_off)
                    pb = _contour_pt(z1 - 0.12, k, ub, radial_offset=in_off)
                    _add_tube(bm_fr, pa, pb, truss_r, truss_r, sides=6, mat_idx=2, smooth=True)
                    # Secondary light counter-brace every 2nd tier for authentic spaceframe depth
                    if s % 2 == 0 and di == 0:
                        pc = _contour_pt(z0 + 0.12, k, ub, radial_offset=in_off - 0.18)
                        pd = _contour_pt(z1 - 0.12, k, ua, radial_offset=in_off - 0.18)
                        _add_tube(bm_fr, pc, pd, truss_r * 0.65, truss_r * 0.65, sides=6, mat_idx=0, smooth=True)

            # Vertical thin tension cables / guide rods in upper open spire bays (+420m..+448.8m, ref_d3_02 lower half)
            if z0 >= 418.0:
                for u_cab in (-0.62, -0.36, 0.36, 0.62):
                    pc0 = _contour_pt(z0, k, u_cab, radial_offset=-0.12)
                    pc1 = _contour_pt(z1, k, u_cab, radial_offset=-0.12)
                    _add_tube(bm_fr, pc0, pc1, 0.024, 0.024, sides=5, mat_idx=0, smooth=True)

        # Internal radial spokes tying the 5 corners to the central mast (+420..+448.8m)
        if z0 >= 420.0:
            for k in range(5):
                p_c = _contour_pt(z0, k, 0.0, radial_offset=-0.25)
                ang_m = get_twist_angle(z0) + k * d_petal
                p_m = mathutils.Vector((0.72 * math.cos(ang_m), 0.72 * math.sin(ang_m), z0))
                _add_tube(bm_fr, p_m, p_c, 0.075, 0.075, sides=6, mat_idx=1, smooth=False)

    # 3E. Exterior Brushed-Steel BMU Maintenance Rung Ladder climbing Wing `ladder_wing_k` (+406m..+448.8m, ref_d3_02)
    z_lad_start = 406.0
    z_lad_mid_end = z_pinnacle_collar
    rung_step_lo = 0.46
    n_rungs_lo = int((z_lad_mid_end - z_lad_start) / rung_step_lo)
    rail_spine_pts = []
    up_v = mathutils.Vector((0.0, 0.0, 1.0))
    for ri in range(n_rungs_lo + 1):
        zl = z_lad_start + ri * rung_step_lo
        th_l = get_twist_angle(zl)
        rt_l, _ = get_radii(zl)
        phi_l = th_l + ladder_wing_k * d_petal
        rad_v = mathutils.Vector((math.cos(phi_l), math.sin(phi_l), 0.0))
        r_outer_tube = rt_l + _rail_standoff(zl) + _rail_radius(zl) * 0.85
        # Mount vertical-plane D/U climber hoops cleanly along outer silhouette of the tubular rail (ref_d3_02!)
        base_pt = rad_v * r_outer_tube + mathutils.Vector((0.0, 0.0, zl))
        _add_d_rung(bm_fr, base_pt, rad_v, up_v, span_len=0.32, depth=0.36, tube_r=0.026, mat_idx=0)
        rail_spine_pts.append(base_pt + rad_v * 0.06)
    # Continuous slender stainless fall-arrest safety rail along the ladder centerline
    for ri in range(len(rail_spine_pts) - 1):
        _add_tube(bm_fr, rail_spine_pts[ri], rail_spine_pts[ri + 1], 0.022, 0.022, sides=6, mat_idx=0, smooth=True)

    _bm_sp.ops.recalc_face_normals(bm_fr, faces=bm_fr.faces)
    skin_mesh = bpy.data.meshes.new("Lakhta_Spire_Spaceframe_Lattice")
    bm_fr.to_mesh(skin_mesh)
    bm_fr.free()
    for m_slot in (mat_brushed, mat_mullion, mat_steel, mat_warm_uplight):
        if m_slot:
            skin_mesh.materials.append(m_slot)
    skin_obj = bpy.data.objects.new("Lakhta_Spire_Spaceframe_Lattice", skin_mesh)
    col.objects.link(skin_obj)

    # =========================================================================
    # 4. MACRO PINNACLE CONE (+448.5m..+462.55m) — 1-to-1 with ref_d3_02!
    #    5 Converging Tapered Brushed-Steel Conical Lobes, Dark Crease Core,
    #    Recessed Optical Beacon Bezels, Maintenance Grab Hoops, Solid Nose Cap,
    #    Upper Exterior BMU Rung Ladder & Apex Lightning Arrestor Rod
    #    Slots: 0=mat_brushed, 1=mat_mullion
    # =========================================================================
    bm_cone = _bm_sp.new()
    lobe_z_steps = 14
    lobe_arc_pts = 9

    def _pinnacle_outer_r(z: float) -> float:
        """Smooth C1 outer envelope bridging tubular rail outer radius at 448.8m to nose cap 0.62m at 458.5m."""
        t = min(1.0, max(0.0, (z - z_pinnacle_collar) / (z_nose_base - z_pinnacle_collar)))
        r_tip_z, _ = get_radii(z)
        return r_tip_z + 0.34 * (1.0 - t) + 0.03 * t

    # 4A. Dark central tapered inner core (creates crisp dark vertical shadow grooves between the 5 lobes)
    core_p_steps = 10
    for si in range(core_p_steps):
        z0_c = z_sp_top + (si / core_p_steps) * (z_nose_base - z_sp_top)
        z1_c = z_sp_top + ((si + 1) / core_p_steps) * (z_nose_base - z_sp_top)
        r0_c = _pinnacle_outer_r(z0_c) * 0.72
        r1_c = _pinnacle_outer_r(z1_c) * 0.72
        _add_tube(bm_cone, (0.0, 0.0, z0_c), (0.0, 0.0, z1_c), r0_c, r1_c, sides=20, mat_idx=1, smooth=True, cap0=(si == 0))

    # 4B. 5 Tapered Half-Cylindrical Brushed-Steel Pinnacle Lobes (+448.8m..+458.5m) + Dark Base Collar Seams
    for k in range(5):
        lobe_rings = []
        for si in range(lobe_z_steps + 1):
            t_l = si / float(lobe_z_steps)
            z = z_pinnacle_collar + t_l * (z_nose_base - z_pinnacle_collar)
            th = get_twist_angle(z)
            phi_k = th + k * d_petal
            r_out = _pinnacle_outer_r(z)
            r_in = r_out * 0.74
            # Slight angular gap on each side creates crisp dark vertical shadow groove down each valley (ref_d3_02)
            # Widens gently near beacon window zone (+455.2..+458.2m) so the flat recessed beacon bezel reads cleanly
            half_ang = half_petal * (0.76 if z < 454.8 else 0.72)
            row_l = []
            for ai in range(lobe_arc_pts):
                ua = -1.0 + 2.0 * (ai / (lobe_arc_pts - 1))
                ang = phi_k + ua * half_ang
                # Half-cylindrical convex lobe bulge
                bulge = math.cos(ua * math.pi * 0.5) ** 0.75
                r_pt = r_in + (r_out - r_in) * bulge + 0.14 * (1.0 - 0.70 * t_l) * bulge
                row_l.append(bm_cone.verts.new((r_pt * math.cos(ang), r_pt * math.sin(ang), z)))
            lobe_rings.append(row_l)

        for si in range(lobe_z_steps):
            for ai in range(lobe_arc_pts - 1):
                fl = bm_cone.faces.new((
                    lobe_rings[si][ai], lobe_rings[si][ai + 1],
                    lobe_rings[si + 1][ai + 1], lobe_rings[si + 1][ai],
                ))
                fl.material_index = 0
                fl.smooth = True

        # Crisp dark horizontal collar seam at base of each lobe (+448.65..+448.95m, ref_d3_02!)
        th_c0 = get_twist_angle(z_pinnacle_collar)
        phi_c0 = th_c0 + k * d_petal
        rc0 = _pinnacle_outer_r(z_pinnacle_collar)
        p_col0 = mathutils.Vector((rc0 * math.cos(phi_c0), rc0 * math.sin(phi_c0), z_pinnacle_collar - 0.14))
        p_col1 = mathutils.Vector((rc0 * 0.985 * math.cos(phi_c0), rc0 * 0.985 * math.sin(phi_c0), z_pinnacle_collar + 0.16))
        _add_tube(bm_cone, p_col0, p_col1, 0.25, 0.29, sides=12, mat_idx=1, smooth=False, cap0=True, cap1=True)

        # Tiny recessed silver ladder-step rungs inside the dark central vertical groove (ref_d3_02 center seam!)
        for r_step_i in range(11):
            z_gr = 450.0 + r_step_i * 0.44
            th_g = get_twist_angle(z_gr)
            phi_v = th_g + k * d_petal + half_petal
            rg_in = _pinnacle_outer_r(z_gr) * 0.74
            ux_g, uy_g = math.cos(phi_v), math.sin(phi_v)
            tx_g, ty_g = -uy_g, ux_g
            hw_g = 0.085 * (1.0 - 0.35 * (r_step_i / 11.0))
            pg0 = (rg_in * ux_g - hw_g * tx_g, rg_in * uy_g - hw_g * ty_g, z_gr)
            pg1 = (rg_in * ux_g + hw_g * tx_g, rg_in * uy_g + hw_g * ty_g, z_gr)
            _add_tube(bm_cone, pg0, pg1, 0.022, 0.022, sides=5, mat_idx=0, smooth=True)

        # 4C. Recessed Dark Optical Beacon Housing Bezel & Curved Steel Maintenance Grab Hoop (all 5 valley faces!)
        z_bz_lo, z_bz_hi = 455.20, 458.22
        th_b0, th_b1 = get_twist_angle(z_bz_lo), get_twist_angle(z_bz_hi)
        phi_v0 = th_b0 + k * d_petal + half_petal
        phi_v1 = th_b1 + k * d_petal + half_petal
        r_bz0 = _pinnacle_outer_r(z_bz_lo) * 0.85
        r_bz1 = _pinnacle_outer_r(z_bz_hi) * 0.85
        p_b0 = mathutils.Vector((r_bz0 * math.cos(phi_v0), r_bz0 * math.sin(phi_v0), z_bz_lo))
        p_b1 = mathutils.Vector((r_bz1 * math.cos(phi_v1), r_bz1 * math.sin(phi_v1), z_bz_hi))
        # Dark housing frame backing the dual white beacon slots
        _add_beam(bm_cone, p_b0, p_b1, hw=0.17, hd=0.06, mat_idx=1, up_hint=(-math.sin(phi_v0), math.cos(phi_v0), 0.0), cap=True)
        # Central horizontal dark transom dividing lower & upper vertical beacon slots (proud of lens face!)
        z_mid_bz = 0.5 * (z_bz_lo + z_bz_hi)
        th_bm = get_twist_angle(z_mid_bz)
        phi_vm = th_bm + k * d_petal + half_petal
        r_bzm = _pinnacle_outer_r(z_mid_bz) * 0.925
        tx_m, ty_m = -math.sin(phi_vm), math.cos(phi_vm)
        pm_l = (r_bzm * math.cos(phi_vm) - 0.175 * tx_m, r_bzm * math.sin(phi_vm) - 0.175 * ty_m, z_mid_bz)
        pm_r = (r_bzm * math.cos(phi_vm) + 0.175 * tx_m, r_bzm * math.sin(phi_vm) + 0.175 * ty_m, z_mid_bz)
        _add_beam(bm_cone, pm_l, pm_r, hw=0.145, hd=0.085, mat_idx=1, up_hint=(0, 0, 1), cap=True)

        # Curved tubular steel maintenance grab-handle hoop right below the beacon bezel (+454.80m, ref_d3_02!)
        z_grb = 454.80
        th_gb = get_twist_angle(z_grb)
        phi_gb = th_gb + k * d_petal + half_petal
        r_gb = _pinnacle_outer_r(z_grb) * 0.87
        rad_gb = mathutils.Vector((math.cos(phi_gb), math.sin(phi_gb), 0.0))
        tan_gb = mathutils.Vector((-math.sin(phi_gb), math.cos(phi_gb), 0.0))
        _add_d_rung(bm_cone, rad_gb * r_gb + mathutils.Vector((0.0, 0.0, z_grb)), rad_gb, tan_gb, span_len=0.26, depth=0.18, tube_r=0.018, mat_idx=0)

    # 4D. Solid Smooth Conical Brushed-Steel Pinnacle Nose Cap (+458.50m..+462.00m) + Collar + Lightning Rod
    r_nose_start = _pinnacle_outer_r(z_nose_base) * 0.94
    # Machined dark collar ring at nose cap seam (+458.42..+458.56m)
    _add_tube(bm_cone, (0.0, 0.0, z_nose_base - 0.08), (0.0, 0.0, z_nose_base + 0.06), r_nose_start + 0.025, r_nose_start + 0.015, sides=24, mat_idx=1, smooth=False, cap0=True)
    # 4-segment smooth conical brushed-steel cap tapering cleanly to apex at +462.00m
    nose_tiers = [
        (458.50, r_nose_start),
        (459.70, r_nose_start * 0.67),
        (460.90, r_nose_start * 0.34),
        (462.00, 0.026),
    ]
    for ni in range(len(nose_tiers) - 1):
        zn0, rn0 = nose_tiers[ni]
        zn1, rn1 = nose_tiers[ni + 1]
        _add_tube(bm_cone, (0.0, 0.0, zn0), (0.0, 0.0, zn1), rn0, rn1, sides=24, mat_idx=0, smooth=True, cap1=(ni == len(nose_tiers) - 2))
    # Slender vertical stainless apex lightning arrestor rod (+461.90..+462.55m)
    _add_tube(bm_cone, (0.0, 0.0, 461.90), (0.0, 0.0, 462.55), 0.024, 0.008, sides=10, mat_idx=0, smooth=True, cap1=True)

    # 4E. Upper Continuation of Exterior BMU Maintenance Rung Ladder (+449.0m..+460.5m) + Anemometer Stub (ref_d3_02!)
    rung_step_hi = 0.42
    z_hi_start = 449.10
    z_hi_end = 460.45
    n_rungs_hi = int((z_hi_end - z_hi_start) / rung_step_hi)
    hi_spine_pts = []
    for ri in range(n_rungs_hi + 1):
        zl = z_hi_start + ri * rung_step_hi
        t_h = (zl - z_hi_start) / max(1.0, z_hi_end - z_hi_start)
        th_l = get_twist_angle(zl)
        phi_l = th_l + ladder_wing_k * d_petal
        rad_v = mathutils.Vector((math.cos(phi_l), math.sin(phi_l), 0.0))
        tan_v = mathutils.Vector((-math.sin(phi_l), math.cos(phi_l), 0.0))
        if zl <= z_nose_base:
            r_surf = _pinnacle_outer_r(zl) + 0.12 * (1.0 - 0.70 * ((zl - z_pinnacle_collar) / (z_nose_base - z_pinnacle_collar)))
        else:
            t_nc = (zl - z_nose_base) / (z_apex - z_nose_base)
            r_surf = r_nose_start * (1.0 - t_nc) + 0.026 * t_nc
        w_rung = 0.30 * (1.0 - 0.34 * t_h)
        d_rung = 0.34 * (1.0 - 0.32 * t_h)
        base_pt = rad_v * max(0.05, r_surf - 0.03) + mathutils.Vector((0.0, 0.0, zl))
        _add_d_rung(bm_cone, base_pt, rad_v, up_v, span_len=w_rung, depth=d_rung, tube_r=0.022, mat_idx=0)
        hi_spine_pts.append(base_pt + rad_v * 0.05)
    for ri in range(len(hi_spine_pts) - 1):
        _add_tube(bm_cone, hi_spine_pts[ri], hi_spine_pts[ri + 1], 0.020, 0.020, sides=6, mat_idx=0, smooth=True)
    # Small horizontal meteorological/anemometer stub just below conical tip (+460.65m, ref_d3_02 top-left!)
    th_an = get_twist_angle(460.65)
    phi_an = th_an + ladder_wing_k * d_petal
    r_an_s = r_nose_start * (1.0 - (460.65 - z_nose_base) / (z_apex - z_nose_base))
    p_an0 = (r_an_s * math.cos(phi_an), r_an_s * math.sin(phi_an), 460.65)
    p_an1 = ((r_an_s + 0.28) * math.cos(phi_an), (r_an_s + 0.28) * math.sin(phi_an), 460.65)
    _add_tube(bm_cone, p_an0, p_an1, 0.028, 0.024, sides=8, mat_idx=0, smooth=True, cap1=True)

    _bm_sp.ops.recalc_face_normals(bm_cone, faces=bm_cone.faces)
    cone_mesh = bpy.data.meshes.new("Lakhta_Spire_Pinnacle_Cone_13m")
    bm_cone.to_mesh(cone_mesh)
    bm_cone.free()
    for m_slot in (mat_brushed, mat_mullion):
        if m_slot:
            cone_mesh.materials.append(m_slot)
    cone_obj = bpy.data.objects.new("Lakhta_Spire_Pinnacle_Cone_13m", cone_mesh)
    col.objects.link(cone_obj)

    # =========================================================================
    # 5. DUAL VERTICAL ILLUMINATED AVIATION BEACON SLOTS (ALL 5 PINNACLE FACES)
    #    + 3 INTERMEDIATE TIER WHITE STROBES + APEX BEACON COLLAR (ref_d3_02, ref_d3_03)
    #    Object: Lakhta_Spire_Crown_Beacon_Slits (Mat_Spire_Beacon_Slot, diurnal f1120=4.5 -> f1380=18.0)
    # =========================================================================
    bm_sl = _bm_sp.new()

    # 5A. Dual stacked vertical illuminated aviation beacon slots on ALL 5 pinnacle valley faces
    slot_bands = ((455.40, 456.44, 0.115), (456.98, 458.02, 0.100))
    for k in range(5):
        for zb_s, zt_s, hw_s in slot_bands:
            th0_s, th1_s = get_twist_angle(zb_s), get_twist_angle(zt_s)
            pv0 = th0_s + k * d_petal + half_petal
            pv1 = th1_s + k * d_petal + half_petal
            # Sit 0.04m proud of dark optical bezel backing so lenses gleam crisply from outside
            rb_s = _pinnacle_outer_r(zb_s) * 0.905
            rt_s = _pinnacle_outer_r(zt_s) * 0.905
            p0_s = mathutils.Vector((rb_s * math.cos(pv0), rb_s * math.sin(pv0), zb_s))
            p1_s = mathutils.Vector((rt_s * math.cos(pv1), rt_s * math.sin(pv1), zt_s))
            _add_beam(bm_sl, p0_s, p1_s, hw=hw_s, hd=0.032, mat_idx=0, up_hint=(-math.sin(pv0), math.cos(pv0), 0.0), cap=True)

    # 5B. Intermediate Tier High-Intensity White Corner Aviation Strobe Lamps (+381.5m, +417.0m, +436.5m, ref_d3_03!)
    for z_str in (381.5, 417.0, 436.5):
        th_st = get_twist_angle(z_str)
        rt_st, _ = get_radii(z_str)
        r_st = rt_st + _rail_standoff(z_str) + _rail_radius(z_str) + 0.07
        for k in range(5):
            phi_st = th_st + k * d_petal
            ux_s, uy_s = math.cos(phi_st), math.sin(phi_st)
            tx_s, ty_s = -uy_s, ux_s
            p_s0 = (r_st * ux_s - 0.13 * tx_s, r_st * uy_s - 0.13 * ty_s, z_str)
            p_s1 = (r_st * ux_s + 0.13 * tx_s, r_st * uy_s + 0.13 * ty_s, z_str)
            _add_beam(bm_sl, p_s0, p_s1, hw=0.085, hd=0.075, mat_idx=0, up_hint=(0, 0, 1), cap=True)

    # 5C. Compact High-Intensity White Apex Beacon Collar at Pinnacle Tip (+461.82..+462.18m, ref_d3_03!)
    _add_tube(bm_sl, (0.0, 0.0, 461.82), (0.0, 0.0, 462.18), 0.11, 0.07, sides=12, mat_idx=0, smooth=True, cap0=True, cap1=True)

    _bm_sp.ops.recalc_face_normals(bm_sl, faces=bm_sl.faces)
    slit_mesh = bpy.data.meshes.new("Lakhta_Spire_Crown_Beacon_Slits")
    bm_sl.to_mesh(slit_mesh)
    bm_sl.free()
    if mat_beacon_slot:
        slit_mesh.materials.append(mat_beacon_slot)
    slit_obj = bpy.data.objects.new("Lakhta_Spire_Crown_Beacon_Slits", slit_mesh)
    col.objects.link(slit_obj)

    return {"mast": mast_obj, "skin": skin_obj, "louver_glazing": louver_obj, "beacon_slits": slit_obj, "cone": cone_obj}

def build_climbing_formwork_rig(parent_col, materials_dict=None) -> bpy.types.Object:
    """
    Builds the Doka/Peri ACS self-climbing hydraulic formwork rig enclosing the active core top:
    - Cylindrical protective wind-shield shroud (Gazprom blue panels) wrapping the 26.1m core
    - Local Z spans from -7.0m (overlapping top 7m of poured core) to +4.5m (upper working deck)
    - Clean annular working deck with zero twisted polygon flaps or shading artifacts
    """
    col = get_or_create_collection("Lakhta_Core", parent_col)
    mat_blue = materials_dict.get("acs_blue") if materials_dict else None
    
    verts = []
    faces = []
    
    r_shroud = 13.8   # Wraps tightly around the 26.1m diameter core (R=13.05m)
    r_deck_in = 11.0  # Inner opening for climbing core access
    num_sides = 32
    z_bottom = -7.0   # Overlaps top 7 meters of poured concrete core
    z_top = 4.5       # Top working platform deck
    
    # 1. Cylindrical Protective Wind-Shield Shroud (Gazprom Blue safety panels)
    for s in range(num_sides):
        ang = s * (2.0 * math.pi / num_sides)
        verts.append((r_shroud * math.cos(ang), r_shroud * math.sin(ang), z_bottom))
    for s in range(num_sides):
        ang = s * (2.0 * math.pi / num_sides)
        verts.append((r_shroud * math.cos(ang), r_shroud * math.sin(ang), z_top))
        
    for s in range(num_sides):
        sn = (s + 1) % num_sides
        faces.append([s, sn, num_sides + sn, num_sides + s])
        
    # 2. Flat Annular Top Working Platform Deck (Clean 2D annular disk at z_top, zero twisted flaps)
    deck_in_base = len(verts)
    for s in range(num_sides):
        ang = s * (2.0 * math.pi / num_sides)
        verts.append((r_deck_in * math.cos(ang), r_deck_in * math.sin(ang), z_top))
        
    for s in range(num_sides):
        sn = (s + 1) % num_sides
        # Annular quad deck between r_deck_in and r_shroud at z_top
        faces.append([num_sides + s, num_sides + sn, deck_in_base + sn, deck_in_base + s])
        
    formwork_obj = create_mesh_object("Lakhta_ACS_Formwork_Rig", verts, faces, collection=col, material=mat_blue, smooth=False)
    return formwork_obj

def build_tower_crane(name: str, base_pos: tuple[float, float, float], parent_col, materials_dict=None) -> dict:
    """
    Builds an authentic Liebherr 710 HC-L climbing luffing-jib tower crane per photos:
    - 2.4x2.4m square steel open lattice mast extending down to -420.0m locally so it never floats above ground during climbs
    - 4 corner tubular steel chords with horizontal battens and X-diagonal lattice bracings (open bays, zero solid side sheets)
    - Slew unit with machine deck, counterweight ballast slabs, panoramic operator cabin, and A-frame back-stay
    - Triangular open lattice luffing jib (boom) with 3 chords and diagonal webbing (openwork truss, zero solid faces)
    - Continuous twin vertical steel hoist wire ropes dropping from boom tip to 3D multi-sheave hook block and forged steel hook
    """
    col = get_or_create_collection("Lakhta_Cranes", parent_col)
    mat_yellow = materials_dict.get("crane_yellow") if materials_dict else None
    mat_dark = materials_dict.get("crane_dark") if materials_dict else None
    
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.location = base_pos
    col.objects.link(root)
    
    mast_w = 2.4
    half_w = mast_w * 0.5
    mast_top_z = 36.0
    is_internal = ("Internal" in name) or (abs(base_pos[0]) < 1.0 and abs(base_pos[1]) < 1.0)
    mast_bot_z = -24.0 if is_internal else -420.0   # Internal climbing crane anchored in top core floors; exterior masts extend to ground Z=0
    sec_h = 4.0           # 4m standard HC-L mast sections
    num_secs = int((mast_top_z - mast_bot_z) / sec_h)
    
    # 1. 4-Chord Steel Open Lattice Tower Mast
    m_verts = []
    m_faces = []
    
    for s in range(num_secs + 1):
        z = mast_bot_z + s * sec_h
        m_verts.extend([
            (-half_w, -half_w, z),
            (+half_w, -half_w, z),
            (+half_w, +half_w, z),
            (-half_w, +half_w, z),
        ])
        if s > 0:
            pr = (s - 1) * 4
            cr = s * 4
            # Transverse horizontal perimeter ring battens
            m_faces.append([cr + 0, cr + 1, cr + 2, cr + 3])
            # X-diagonal lattice bracings on all 4 faces
            for j in range(4):
                jn = (j + 1) % 4
                m_faces.append([pr + j, cr + jn, pr + jn])
                m_faces.append([pr + jn, cr + j, cr + jn])
            
    mast_obj = create_mesh_object(f"{name}_Mast", m_verts, m_faces, collection=col, material=mat_yellow, smooth=False)
    mast_obj.parent = root
    # Wireframe modifier converts solid faces into authentic 3D openwork steel tubular lattice truss!
    mod_m = mast_obj.modifiers.new("Mast_Truss_Lattice", "WIREFRAME")
    mod_m.thickness = 0.09  # 90mm tubular steel chords and diagonals
    mod_m.use_replace = True
    
    # 2. Slewing Unit & Machine Deck
    slew_verts = []
    slew_faces = []
    deck_w = 3.2
    deck_l = 8.5
    d_half_w = deck_w * 0.5
    
    slew_verts.append((-d_half_w, 0.0, 0.0))
    slew_verts.append((+d_half_w, 0.0, 0.0))
    slew_verts.append((+d_half_w, -deck_l, 0.0))
    slew_verts.append((-d_half_w, -deck_l, 0.0))
    slew_faces.append([0, 1, 2, 3])
    
    # Counterweight concrete ballast blocks
    cw_z = 2.4
    slew_verts.extend([
        (-d_half_w, -deck_l, cw_z),
        (+d_half_w, -deck_l, cw_z),
        (+d_half_w, -deck_l + 2.8, cw_z),
        (-d_half_w, -deck_l + 2.8, cw_z)
    ])
    slew_faces.append([4, 5, 6, 7])
    slew_faces.append([0, 1, 5, 4])
    slew_faces.append([2, 3, 7, 6])
    
    # Operator Cabin with panoramic glazing
    cab_idx = len(slew_verts)
    slew_verts.extend([
        (+d_half_w, 0.4, 0.0), (+d_half_w + 1.9, 0.4, 0.0),
        (+d_half_w + 1.9, 3.0, 0.0), (+d_half_w, 3.0, 0.0),
        (+d_half_w, 0.4, 2.4), (+d_half_w + 1.9, 0.4, 2.4),
        (+d_half_w + 1.9, 3.0, 2.4), (+d_half_w, 3.0, 2.4),
    ])
    slew_faces.append([cab_idx + 0, cab_idx + 1, cab_idx + 2, cab_idx + 3])
    slew_faces.append([cab_idx + 4, cab_idx + 7, cab_idx + 6, cab_idx + 5])
    slew_faces.append([cab_idx + 0, cab_idx + 4, cab_idx + 5, cab_idx + 1])
    slew_faces.append([cab_idx + 2, cab_idx + 6, cab_idx + 7, cab_idx + 3])
    slew_faces.append([cab_idx + 1, cab_idx + 5, cab_idx + 6, cab_idx + 2])
    slew_faces.append([cab_idx + 3, cab_idx + 7, cab_idx + 4, cab_idx + 0])
    
    # A-Frame machine gantry: 3D tubular inclined legs & tiebacks
    af_h = 8.2
    af_w = 0.16
    af_idx = len(slew_verts)
    # Left leg box
    slew_verts.extend([
        (-d_half_w * 0.85 - af_w, -1.2, 0.0), (-d_half_w * 0.85 + af_w, -1.2, 0.0),
        (-af_w, -2.2, af_h), (+af_w, -2.2, af_h)
    ])
    slew_faces.append([af_idx + 0, af_idx + 1, af_idx + 3, af_idx + 2])
    # Right leg box
    af_r = len(slew_verts)
    slew_verts.extend([
        (+d_half_w * 0.85 - af_w, -1.2, 0.0), (+d_half_w * 0.85 + af_w, -1.2, 0.0),
        (+af_w, -2.2, af_h), (-af_w, -2.2, af_h)
    ])
    slew_faces.append([af_r + 0, af_r + 1, af_r + 2, af_r + 3])
    # Backstay tie rods from apex to ballast deck
    af_b = len(slew_verts)
    slew_verts.extend([
        (0.0, -2.2, af_h), (0.0, -deck_l + 1.0, cw_z + 0.2)
    ])
    slew_faces.append([af_b + 0, af_b + 1, af_b + 1, af_b + 0])
    
    slew_obj = create_mesh_object(f"{name}_Slew_Deck", slew_verts, slew_faces, collection=col, material=mat_dark, smooth=False)
    slew_obj.location = (0.0, 0.0, mast_top_z)
    slew_obj.parent = root
    
    # 3. Triangular Steel Open Lattice Luffing Boom (Jib)
    # Openwork truss webbing: zero solid perimeter face sheets!
    boom_verts = []
    boom_faces = []
    boom_len = 54.0
    boom_base_w = 2.2
    b_secs = 14
    dz_b = boom_len / b_secs
    
    for s in range(b_secs + 1):
        y_pos = s * dz_b
        factor = s / b_secs
        bw = (boom_base_w * (1.0 - factor * 0.55)) * 0.5
        bh = (boom_base_w * (1.0 - factor * 0.55)) * 0.866
        # Inverted triangle: 2 bottom chords, 1 top chord
        boom_verts.append((-bw, y_pos, 0.0))
        boom_verts.append((+bw, y_pos, 0.0))
        boom_verts.append((0.0, y_pos, bh))
        if s > 0:
            pr = (s - 1) * 3
            cr = s * 3
            # Transverse bulkhead triangular frame ring
            boom_faces.append([cr + 0, cr + 1, cr + 2])
            # Open lattice diagonal truss struts on all 3 faces
            # Bottom face diagonal truss:
            boom_faces.append([pr + 0, cr + 1, pr + 1])
            boom_faces.append([pr + 0, cr + 0, cr + 1])
            # Left sloping face diagonal truss:
            boom_faces.append([pr + 0, cr + 2, pr + 2])
            boom_faces.append([pr + 0, cr + 0, cr + 2])
            # Right sloping face diagonal truss:
            boom_faces.append([pr + 1, cr + 2, pr + 2])
            boom_faces.append([pr + 1, cr + 1, cr + 2])
            
    boom_obj = create_mesh_object(f"{name}_Boom", boom_verts, boom_faces, collection=col, material=mat_yellow, smooth=False)
    boom_obj.location = (0.0, 1.2, 0.8)
    boom_obj.rotation_euler = (math.radians(58.0), 0.0, 0.0)
    boom_obj.parent = slew_obj
    # Wireframe modifier creates true see-through 3D openwork steel tubular lattice boom!
    mod_b = boom_obj.modifiers.new("Boom_Truss_Lattice", "WIREFRAME")
    mod_b.thickness = 0.08  # 80mm tubular steel boom truss
    mod_b.use_replace = True
    
    # 4. Realistic Hoist Wire Cables & Multi-Sheave Hook Block
    tip_y = 1.2 + boom_len * math.cos(math.radians(58.0))
    tip_z = 0.8 + boom_len * math.sin(math.radians(58.0))
    hook_drop = 12.0  # Cable suspension length
    hook_top_z = tip_z - hook_drop
    
    c_verts = []
    c_faces = []
    cable_spread = 0.25
    c_verts.extend([
        (-cable_spread, tip_y, tip_z), (+cable_spread, tip_y, tip_z),
        (+cable_spread, tip_y, hook_top_z), (-cable_spread, tip_y, hook_top_z)
    ])
    c_faces.append([0, 1, 2, 3])
    cables_obj = create_mesh_object(f"{name}_Hoist_Cables", c_verts, c_faces, collection=col, material=mat_dark, smooth=False)
    cables_obj.parent = slew_obj
    
    # 3D Multi-Sheave Hook Block with heavy forged steel lifting hook
    hk_verts = []
    hk_faces = []
    hw = 0.55
    hl = 0.75
    hh = 1.3
    hx = 0.0
    hy = tip_y
    hz = hook_top_z
    
    # Pulley box
    hk_verts.extend([
        (hx - hw, hy - hl * 0.5, hz - hh), (hx + hw, hy - hl * 0.5, hz - hh),
        (hx + hw, hy + hl * 0.5, hz - hh), (hx - hw, hy + hl * 0.5, hz - hh),
        (hx - hw, hy - hl * 0.5, hz), (hx + hw, hy - hl * 0.5, hz),
        (hx + hw, hy + hl * 0.5, hz), (hx - hw, hy + hl * 0.5, hz),
    ])
    hk_faces.append([0, 1, 2, 3])
    hk_faces.append([4, 7, 6, 5])
    hk_faces.append([0, 4, 5, 1])
    hk_faces.append([2, 6, 7, 3])
    hk_faces.append([1, 5, 6, 2])
    hk_faces.append([3, 7, 4, 0])
    
    # Forged steel curved hook under the pulley block
    h_idx = len(hk_verts)
    hook_tip_z = hz - hh - 1.0
    hk_verts.extend([
        (hx - 0.22, hy, hz - hh), (hx + 0.22, hy, hz - hh),
        (hx + 0.22, hy + 0.45, hook_tip_z), (hx - 0.22, hy + 0.45, hook_tip_z),
        (hx, hy + 0.15, hook_tip_z - 0.35)
    ])
    hk_faces.append([h_idx + 0, h_idx + 1, h_idx + 2, h_idx + 3])
    hk_faces.append([h_idx + 2, h_idx + 3, h_idx + 4])
    
    hook_obj = create_mesh_object(f"{name}_Hook", hk_verts, hk_faces, collection=col, material=mat_dark, smooth=False)
    hook_obj.parent = slew_obj
    
    return {"root": root, "mast": mast_obj, "slew": slew_obj, "boom": boom_obj, "hook": hook_obj, "cables": cables_obj}

def build_foundation_pit(parent_col, materials_dict=None) -> dict:
    """
    Generates the pentagonal box foundation (57.5m side, 16.6m depth) per RAASN drawings:
    - Pentagonal slurry wall diaphragm (-30.0m to 0.0m, wall thickness 1.4m)
    - 264 bored piles Ø2.0m down to -82m (pile heads rise to -16.5m, exposed 1.15m above excavation bed)
    - 3D spatial rebar cage matrix for the 19,624 m³ continuous bottom slab pour (15-layer rebar grid)
    - 3.6m monolithic bottom foundation slab (-17.65m to -14.05m)
    - 10 radial concrete diaphragm walls (thickness 2500mm, height 9.4m from -14.05m to -4.65m)
    - 2.0m monolithic top foundation slab (-4.65m to -2.65m)
    - Concrete starter core base (-14.05m to 0.0m)
    """
    col = get_or_create_collection("Lakhta_Foundation", parent_col)
    mat_slurry = materials_dict.get("slurry_wall") if materials_dict else None
    mat_concrete = materials_dict.get("concrete_foundation") if materials_dict else None
    mat_rebar = materials_dict.get("rebar") if materials_dict else None
    
    r_pit = 38.2
    wall_thick = 1.4
    
    # 1. Slurry Wall Diaphragm with top guide beam
    w_verts = []
    w_faces = []
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        xo = r_pit * math.cos(ang)
        yo = r_pit * math.sin(ang)
        xi = (r_pit - wall_thick) * math.cos(ang)
        yi = (r_pit - wall_thick) * math.sin(ang)
        w_verts.extend([(xo, yo, -30.0), (xi, yi, -30.0), (xi, yi, 0.0), (xo, yo, 0.0)])
    for k in range(5):
        kn = (k + 1) % 5
        bc = k * 4
        bn = kn * 4
        w_faces.append([bc + 0, bn + 0, bn + 3, bc + 3])
        w_faces.append([bn + 1, bc + 1, bc + 2, bn + 2])
        w_faces.append([bc + 3, bn + 3, bn + 2, bc + 2])
    slurry_obj = create_mesh_object("Lakhta_Diaphragm_Slurry_Wall", w_verts, w_faces, collection=col, material=mat_slurry, smooth=False)
    slurry_obj["stage"] = 1

    # 2. 264 Bored Piles Ø2.0m (heads rise to -16.5m, exposed 1.15m above excavation floor)
    pile_verts = []
    pile_faces = []
    pile_r = 1.0
    pile_sides = 6
    p_rings = [(6.0, 12), (12.0, 24), (18.0, 36), (24.0, 48), (30.0, 64), (35.0, 80)]
    slab_z_bot = -17.65
    slab_z_top = -14.05
    
    for ring_r, count in p_rings:
        p_len = 65.0 if ring_r <= 18.0 else 55.0  # 65m under core, 55m perimeter
        p_z_top = -16.5  # Exposed pile head with rebar cage
        p_z_bot = slab_z_bot - p_len
        for i in range(count):
            ang = i * (2.0 * math.pi / count)
            cx = ring_r * math.cos(ang)
            cy = ring_r * math.sin(ang)
            
            p_base = len(pile_verts)
            for t in range(pile_sides):
                gamma = t * (2.0 * math.pi / pile_sides)
                pile_verts.append((cx + pile_r * math.cos(gamma), cy + pile_r * math.sin(gamma), p_z_top))
            for t in range(pile_sides):
                gamma = t * (2.0 * math.pi / pile_sides)
                pile_verts.append((cx + pile_r * math.cos(gamma), cy + pile_r * math.sin(gamma), p_z_bot))
            for t in range(pile_sides):
                tn = (t + 1) % pile_sides
                pile_faces.append([p_base + t, p_base + tn, p_base + pile_sides + tn, p_base + pile_sides + t])
                
    piles_obj = create_mesh_object("Lakhta_Foundation_Piles_264_Ø2000mm", pile_verts, pile_faces, collection=col, material=mat_concrete, smooth=True)
    piles_obj["stage"] = 1

    # 3. 3D Spatial Rebar Grid (15 layers, 9600 tons of A500C rebar for continuous bottom slab pour)
    reb_verts = []
    reb_faces = []
    r_slab = r_pit - wall_thick - 0.2
    
    # 3 vertical tiers of rebar reinforcement cages
    cage_z_levels = [-17.2, -15.85, -14.35]
    for cz in cage_z_levels:
        # Concentric pentagonal perimeter bars
        for r_tier in [8.0, 16.0, 24.0, 32.0, r_slab - 0.3]:
            base_idx = len(reb_verts)
            for k in range(5):
                ang = k * (2.0 * math.pi / 5.0)
                reb_verts.append((r_tier * math.cos(ang), r_tier * math.sin(ang), cz))
                reb_verts.append((r_tier * math.cos(ang), r_tier * math.sin(ang), cz + 0.08))
            for k in range(5):
                kn = (k + 1) % 5
                reb_faces.append([base_idx + k * 2, base_idx + kn * 2, base_idx + kn * 2 + 1, base_idx + k * 2 + 1])
                
        # Orthogonal cross-grid rebar lines
        grid_step = 4.0
        coords = [c for c in range(int(-r_slab + 4), int(r_slab - 4), int(grid_step))]
        for c in coords:
            w_span = math.sqrt(max(0.0, (r_slab - 1.0)**2 - c**2))
            if w_span > 2.0:
                b_idx = len(reb_verts)
                reb_verts.extend([(-w_span, c, cz), (w_span, c, cz), (w_span, c, cz + 0.06), (-w_span, c, cz + 0.06)])
                reb_faces.append([b_idx, b_idx + 1, b_idx + 2, b_idx + 3])
            h_span = math.sqrt(max(0.0, (r_slab - 1.0)**2 - c**2))
            if h_span > 2.0:
                b_idx = len(reb_verts)
                reb_verts.extend([(c, -h_span, cz), (c, h_span, cz), (c, h_span, cz + 0.06), (c, -h_span, cz + 0.06)])
                reb_faces.append([b_idx, b_idx + 1, b_idx + 2, b_idx + 3])

    rebar_obj = create_mesh_object("Lakhta_Bottom_Slab_Rebar_Grid_15_Layers", reb_verts, reb_faces, collection=col, material=mat_rebar, smooth=False)
    rebar_obj["stage"] = 1

    # 4. Monolithic Bottom Foundation Slab (3.6m thick, -17.65m to -14.05m)
    s_verts = []
    s_faces = []
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        s_verts.append((r_slab * math.cos(ang), r_slab * math.sin(ang), slab_z_bot))
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        s_verts.append((r_slab * math.cos(ang), r_slab * math.sin(ang), slab_z_top))
    s_faces.append([0, 1, 2, 3, 4])
    s_faces.append([9, 8, 7, 6, 5])
    for k in range(5):
        kn = (k + 1) % 5
        s_faces.append([k, kn, 5 + kn, 5 + k])
    slab_obj = create_mesh_object("Lakhta_Bottom_Foundation_Slab_3600mm", s_verts, s_faces, collection=col, material=mat_concrete, smooth=False)
    slab_obj["stage"] = 1

    # 5. 10 Radial Concrete Diaphragm Walls (thickness 2500mm, height 9.4m)
    dia_verts = []
    dia_faces = []
    dia_w = 2.5
    dia_z_bot = slab_z_top
    dia_z_top = -4.65  # Bottom of upper slab
    r_core_base = CORE_RADIUS_L1_58
    
    for d_idx in range(10):
        ang = d_idx * (2.0 * math.pi / 10.0)
        nx = -math.sin(ang) * (dia_w * 0.5)
        ny = math.cos(ang) * (dia_w * 0.5)
        
        xc = r_core_base * math.cos(ang)
        yc = r_core_base * math.sin(ang)
        xp = (r_slab - 0.5) * math.cos(ang)
        yp = (r_slab - 0.5) * math.sin(ang)
        
        base_idx = len(dia_verts)
        dia_verts.extend([
            (xc - nx, yc - ny, dia_z_bot), (xc + nx, yc + ny, dia_z_bot),
            (xp + nx, yp + ny, dia_z_bot), (xp - nx, yp - ny, dia_z_bot),
            (xc - nx, yc - ny, dia_z_top), (xc + nx, yc + ny, dia_z_top),
            (xp + nx, yp + ny, dia_z_top), (xp - nx, yp - ny, dia_z_top),
        ])
        dia_faces.append([base_idx + 0, base_idx + 1, base_idx + 2, base_idx + 3])
        dia_faces.append([base_idx + 4, base_idx + 7, base_idx + 6, base_idx + 5])
        dia_faces.append([base_idx + 0, base_idx + 4, base_idx + 5, base_idx + 1])
        dia_faces.append([base_idx + 2, base_idx + 6, base_idx + 7, base_idx + 3])
        dia_faces.append([base_idx + 1, base_idx + 5, base_idx + 6, base_idx + 2])
        dia_faces.append([base_idx + 3, base_idx + 7, base_idx + 4, base_idx + 0])
        
    dia_obj = create_mesh_object("Lakhta_Foundation_Radial_Diaphragms_2500mm", dia_verts, dia_faces, collection=col, material=mat_concrete, smooth=False)
    dia_obj["stage"] = 1

    # 6. Monolithic Top Foundation Slab (2.0m thick, -4.65m to -2.65m)
    ts_verts = []
    ts_faces = []
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        ts_verts.append((r_slab * math.cos(ang), r_slab * math.sin(ang), -4.65))
    for k in range(5):
        ang = k * (2.0 * math.pi / 5.0)
        ts_verts.append((r_slab * math.cos(ang), r_slab * math.sin(ang), -2.65))
    ts_faces.append([0, 1, 2, 3, 4])
    ts_faces.append([9, 8, 7, 6, 5])
    for k in range(5):
        kn = (k + 1) % 5
        ts_faces.append([k, kn, 5 + kn, 5 + k])
    top_slab_obj = create_mesh_object("Lakhta_Top_Foundation_Slab_2000mm", ts_verts, ts_faces, collection=col, material=mat_concrete, smooth=False)
    top_slab_obj["stage"] = 1

    # 7. Core Starter Base (-14.05m to 0.0m)
    cb_verts = []
    cb_faces = []
    r_cb = CORE_RADIUS_L1_58
    r_cbi = r_cb - 2.0
    outer_b = sample_plumb_core_contour(slab_z_top, r_cb)
    outer_t = sample_plumb_core_contour(0.0, r_cb)
    inner_b = sample_plumb_core_contour(slab_z_top, r_cbi)
    inner_t = sample_plumb_core_contour(0.0, r_cbi)
    cb_verts = outer_b + outer_t + inner_b + inner_t
    for j in range(20):
        jn = (j + 1) % 20
        cb_faces.append([j, jn, 20 + jn, 20 + j])
        cb_faces.append([40 + j, 60 + j, 60 + jn, 40 + jn])
        cb_faces.append([20 + j, 20 + jn, 60 + jn, 60 + j])
    core_base_obj = create_mesh_object("Lakhta_Foundation_Core_Base", cb_verts, cb_faces, collection=col, material=mat_concrete, smooth=False)
    core_base_obj["stage"] = 1

    return {
        "slurry_wall": slurry_obj,
        "piles": piles_obj,
        "rebar_grid": rebar_obj,
        "bottom_slab": slab_obj,
        "foundation_slab": slab_obj,  # alias
        "radial_diaphragms": dia_obj,
        "top_slab": top_slab_obj,
        "core_base": core_base_obj,
        "collection": col
    }

def build_environment(parent_col, materials_dict=None) -> dict:
    """
    Generates surrounding environment per real site plans & satellite imagery:
    - Authentic coastal peninsula (~650m x 240m) projecting into Gulf of Finland with pit cutout
    - Continuous Rapakivi granite embankment seawall & promenade along the water
    - 250km Gulf of Finland Baltic Sea water plane (smooth=False for crisp horizon)
    - Mainland coastline (Primorskoye Highway viaduct, pine forest, St. Petersburg city skyline)
    - Construction Camp: 2-story container cabins, perimeter fence, mobile concrete pumps and mixers (active Stages 1-4)
    - Crystalline Multi-Functional Building (MFB): South Wing & North Wing with sharp cantilever prows & faceted glass
    - Central Grand Atrium with translucent ETFE pneumatic roof (4000K)
    - 19m mirror stainless steel Planetarium sphere suspended in atrium plaza
    - 105m Grand Entrance Arch across plaza approach
    """
    col = get_or_create_collection("Lakhta_Environment", parent_col)
    mat_water = materials_dict.get("water_gulf") if materials_dict else None
    mat_emb = materials_dict.get("embankment") if materials_dict else None
    mat_ground = materials_dict.get("ground", mat_emb) if materials_dict else None
    mat_podium = materials_dict.get("podium") if materials_dict else None
    mat_mirror = materials_dict.get("planetarium") if materials_dict else None
    mat_pl_seam = materials_dict.get("planetarium_geodesic_seam") if materials_dict else None
    mat_pl_bronze = materials_dict.get("planetarium_collar_bronze") if materials_dict else None
    mat_etfe = materials_dict.get("etfe_membrane") if materials_dict else None
    mat_glass = materials_dict.get("glass") if materials_dict else None
    mat_mullion = materials_dict.get("mullion") if materials_dict else None
    mat_cabin = materials_dict.get("construction_cabin") if materials_dict else None
    mat_mfb_int = materials_dict.get("mfb_interior") if materials_dict else None
    mat_mainland = materials_dict.get("mainland") if materials_dict else None
    mat_dark = materials_dict.get("crane_dark") if materials_dict else None
    mat_granite = materials_dict.get("promenade_granite", mat_emb) if materials_dict else None
    mat_lawn = materials_dict.get("promenade_lawn", mat_mainland) if materials_dict else None
    mat_wood = materials_dict.get("visitor_wood_slat", mat_emb) if materials_dict else None
    mat_white = materials_dict.get("visitor_white_sculpt", mat_podium) if materials_dict else None

    # 1. Exact Real-World OSM/Satellite Coastline of Lakhta Cape Peninsula (CCW from SW to North)
    coast_pts = [
        (-437.0, -173.0), (-432.0, -140.0), (-361.0, -129.0), (-195.0, -130.0),
        (-25.0, -131.5), (+60.5, -131.5), (+114.0, -149.0), (+176.9, -167.8),
        (+207.9, -140.2), (+206.3, -125.0), (+215.4, +67.0), (+235.5, +129.4),
        (+246.1, +143.3)
    ]
    mainland_pts = [
        (+195.0, +195.0), (+140.0, +185.0), (+52.7, +172.2),
        (-35.0, +192.0), (-230.0, +208.0), (-437.0, +218.0)
    ]
    peninsula_poly = coast_pts + mainland_pts
    n_poly = len(peninsula_poly)

    def ray_poly_intersect(theta):
        """Computes intersection of ray from (0,0) with exact Lakhta Cape OSM polygon."""
        dx = math.cos(theta)
        dy = math.sin(theta)
        for i in range(n_poly):
            ax, ay = peninsula_poly[i]
            bx, by = peninsula_poly[(i + 1) % n_poly]
            edge_x = bx - ax
            edge_y = by - ay
            denom = edge_y * dx - edge_x * dy
            if abs(denom) < 1e-9:
                continue
            u = (ax * dy - ay * dx) / denom
            if 0.0 <= u <= 1.0:
                t = (ax + u * edge_x) * dx + (ay + u * edge_y) * dy
                if t > 0:
                    is_waterfront = (i < len(coast_pts) - 1)
                    return t, (ax + u * edge_x, ay + u * edge_y), is_waterfront
        return 220.0, (220.0 * dx, 220.0 * dy), False

    n_rays = 128
    ray_data = []
    for s in range(n_rays):
        th = s * (2.0 * math.pi / n_rays)
        t, pt, is_wf = ray_poly_intersect(th)
        ray_data.append((th, pt, is_wf))

    import os as _os_g, json as _json_g, bmesh as _bm_env
    from mathutils import geometry as _geom_env

    # 2. 250km Baltic Sea & Lakhtinsky Razliv Water Plane (Full 360-Degree Horizon)
    # Exact tessellation outside peninsula_poly so water meets Granite_Embankment cleanly with zero triangles cutting inland.
    bm_wat = _bm_env.new()
    wat_r1200 = [mathutils.Vector((1200.0 * math.cos(s * (2.0 * math.pi / n_rays)),
                                   1200.0 * math.sin(s * (2.0 * math.pi / n_rays)))) for s in range(n_rays)]
    wat_hole_cw = [mathutils.Vector((px, py)) for px, py in reversed(peninsula_poly)]
    wat_tris = _geom_env.tessellate_polygon([wat_r1200, wat_hole_cw])
    wat_loop_pts = wat_r1200 + wat_hole_cw
    wat_bverts = [bm_wat.verts.new((p.x, p.y, -0.6)) for p in wat_loop_pts]
    for i0, i1, i2 in wat_tris:
        v0, v1, v2 = wat_bverts[i0], wat_bverts[i1], wat_bverts[i2]
        nz = (v1.co - v0.co).cross(v2.co - v0.co).z
        f_w = bm_wat.faces.new((v0, v1, v2) if nz >= 0.0 else (v0, v2, v1))
        f_w.smooth = True

    # Far horizon rings (1200m -> 15000m -> 150000m) using exact wat_bverts[:n_rays] boundary
    far_rings = [wat_bverts[:n_rays]]
    for ring_r in (15000.0, 150000.0):
        far_rings.append([
            bm_wat.verts.new((ring_r * math.cos(s * (2.0 * math.pi / n_rays)),
                              ring_r * math.sin(s * (2.0 * math.pi / n_rays)), -0.6))
            for s in range(n_rays)
        ])
    for r_i in range(len(far_rings) - 1):
        r_a, r_b = far_rings[r_i], far_rings[r_i + 1]
        for s in range(n_rays):
            sn = (s + 1) % n_rays
            f_w = bm_wat.faces.new((r_a[s], r_b[s], r_b[sn], r_a[sn]))
            f_w.smooth = True
    w_mesh = bpy.data.meshes.new("Mesh_Gulf_Of_Finland_Water")
    bm_wat.to_mesh(w_mesh); bm_wat.free()
    if mat_water:
        w_mesh.materials.append(mat_water)
    water_obj = bpy.data.objects.new("Gulf_Of_Finland_Water", w_mesh)
    col.objects.link(water_obj)

    # 3. Rapakivi Granite Embankment Seawall & Promenade along the full peninsula perimeter
    emb_verts = []
    emb_faces = []
    n_coast = len(peninsula_poly)
    for s in range(n_coast + 1):
        pt = peninsula_poly[s % n_coast]
        pt_prev = peninsula_poly[(s - 1) % n_coast]
        pt_next = peninsula_poly[(s + 1) % n_coast]
        dx = pt_next[0] - pt_prev[0]
        dy = pt_next[1] - pt_prev[1]
        length = max(math.hypot(dx, dy), 1e-4)
        nx = dy / length
        ny = -dx / length
        
        # Submerged toe (-2.8m), promenade level (+0.0m flush with ground), parapet top (+0.85m)
        emb_verts.extend([
            (pt[0], pt[1], -2.8),
            (pt[0], pt[1], 0.0),
            (pt[0] - nx * 0.45, pt[1] - ny * 0.45, 0.0),
            (pt[0], pt[1], 0.85),
            (pt[0] - nx * 0.45, pt[1] - ny * 0.45, 0.85)
        ])
        if s > 0:
            pr = (s - 1) * 5
            cr = s * 5
            # Vertical granite seawall face dropping down into the water
            emb_faces.append([pr + 0, cr + 0, cr + 1, pr + 1])
            # Outer face of parapet railing (0.0m to 0.85m)
            emb_faces.append([pr + 1, cr + 1, cr + 3, pr + 3])
            # Parapet top cap (0.45m wide)
            emb_faces.append([pr + 3, cr + 3, cr + 4, pr + 4])
            # Inner face of parapet railing (0.85m down to promenade 0.0m)
            emb_faces.append([pr + 4, cr + 4, cr + 2, pr + 2])
            
    emb_obj = create_mesh_object("Granite_Embankment", emb_verts, emb_faces, collection=col, material=mat_emb, smooth=False)

    # 3B. Continuous Stainless & Clear-Glass Seawall Promenade Balustrade along coast_pts (Stage 3+, h=1.05m above parapet)
    # Uses exact mitered centerline of Granite_Embankment parapet cap (pt - 0.225 * miter_n) so zero corner gaps or chords occur.
    mat_stainless = (materials_dict.get("brushed_stainless") if materials_dict else None) or mat_mullion
    mat_bal_glass = (materials_dict.get("atrium_clear_glass") if materials_dict else None) or mat_glass
    bm_bal = _bm_env.new()
    bal_pts = []
    for ci in range(len(coast_pts)):
        pt_c = coast_pts[ci]
        pt_p = coast_pts[ci - 1] if ci > 0 else peninsula_poly[-1]
        pt_n = coast_pts[ci + 1] if ci + 1 < len(coast_pts) else peninsula_poly[len(coast_pts)]
        dx_m, dy_m = pt_n[0] - pt_p[0], pt_n[1] - pt_p[1]
        ln_m = max(math.hypot(dx_m, dy_m), 1e-4)
        nx_m, ny_m = dy_m / ln_m, -dx_m / ln_m
        bal_pts.append((pt_c[0] - nx_m * 0.225, pt_c[1] - ny_m * 0.225))

    for ci in range(len(bal_pts) - 1):
        ax_b, ay_b = bal_pts[ci]
        bx_b, by_b = bal_pts[ci + 1]
        dx_c, dy_c = bx_b - ax_b, by_b - ay_b
        seg_len = math.hypot(dx_c, dy_c)
        if seg_len < 0.5:
            continue
        mid_x, mid_y = 0.5 * (ax_b + bx_b), 0.5 * (ay_b + by_b)
        ang_seg = math.atan2(dy_c, dx_c)
        rot_seg = mathutils.Matrix.Rotation(ang_seg, 4, 'Z')

        # Continuous brushed-stainless top rail (Z=1.90m) & bottom shoe channel (Z=0.88m)
        for z_rail, h_rail, w_rail in ((1.90, 0.055, 0.075), (0.88, 0.06, 0.065)):
            ret_r = _bm_env.ops.create_cube(
                bm_bal, size=1.0,
                matrix=mathutils.Matrix.Translation((mid_x, mid_y, z_rail)) @ rot_seg @ mathutils.Matrix.Diagonal((seg_len, w_rail, h_rail, 1.0)),
            )
            vs_r = set(ret_r["verts"])
            for fc in bm_bal.faces:
                if all(vv in vs_r for vv in fc.verts):
                    fc.material_index = 0

        # Clear laminated glass balustrade panel (Z=0.91..1.87m)
        ret_gp = _bm_env.ops.create_cube(
            bm_bal, size=1.0,
            matrix=mathutils.Matrix.Translation((mid_x, mid_y, 1.39)) @ rot_seg @ mathutils.Matrix.Diagonal((max(0.2, seg_len - 0.08), 0.024, 0.94, 1.0)),
        )
        vs_gp = set(ret_gp["verts"])
        for fc in bm_bal.faces:
            if all(vv in vs_gp for vv in fc.verts):
                fc.material_index = 1

        # Stainless stanchion posts every ~3.2m
        n_posts = max(2, int(round(seg_len / 3.2)))
        for pi in range(n_posts + 1):
            tp = pi / n_posts
            px_p = ax_b + tp * (bx_b - ax_b)
            py_p = ay_b + tp * (by_b - ay_b)
            ret_p = _bm_env.ops.create_cube(
                bm_bal, size=1.0,
                matrix=mathutils.Matrix.Translation((px_p, py_p, 1.38)) @ rot_seg @ mathutils.Matrix.Diagonal((0.055, 0.055, 1.06, 1.0)),
            )
            vs_p = set(ret_p["verts"])
            for fc in bm_bal.faces:
                if all(vv in vs_p for vv in fc.verts):
                    fc.material_index = 0

    _bm_env.ops.recalc_face_normals(bm_bal, faces=bm_bal.faces)
    bal_mesh = bpy.data.meshes.new("Mesh_Lakhta_Promenade_Seawall_Balustrade")
    bm_bal.to_mesh(bal_mesh); bm_bal.free()
    if mat_stainless:
        bal_mesh.materials.append(mat_stainless)
    if mat_bal_glass:
        bal_mesh.materials.append(mat_bal_glass)
    bal_obj = bpy.data.objects.new("Lakhta_Promenade_Seawall_Balustrade", bal_mesh)
    col.objects.link(bal_obj); bal_obj["stage"] = 3

    # 4. Lakhta Peninsula Sub-Base Plane with Exact Polygon Tessellation & Pentagonal Pit Cutout
    # Sits at Z=-0.04m beneath the 3D granite paving/lawns (Z=+0.04..0.08m) using granite/embankment
    # material (no blurry z18 satellite ortho texture) so zero blurry pixels or z-fighting occur.
    _bm_ground = _bm_env.new()
    _uv_ground = _bm_ground.loops.layers.uv.new("UVMap")
    r_pit = 38.2
    n_pit = 80  # Divisible by 5 so all 5 pentagonal pit corners sit on exact vertices
    _outer_2d = [mathutils.Vector((px, py)) for px, py in peninsula_poly]
    _pit_2d_cw = []
    for s in range(n_pit):
        th = (n_pit - 1 - s) * (2.0 * math.pi / n_pit)
        phi = (th % (2.0 * math.pi / 5.0)) - (math.pi / 5.0)
        r_in = (r_pit * math.cos(math.pi / 5.0)) / math.cos(phi)
        _pit_2d_cw.append(mathutils.Vector((r_in * math.cos(th), r_in * math.sin(th))))

    _g_tris = _geom_env.tessellate_polygon([_outer_2d, _pit_2d_cw])
    _g_pts = _outer_2d + _pit_2d_cw
    _g_bverts = [_bm_ground.verts.new((p.x, p.y, -0.04)) for p in _g_pts]

    for i0, i1, i2 in _g_tris:
        v0, v1, v2 = _g_bverts[i0], _g_bverts[i1], _g_bverts[i2]
        nz = (v1.co - v0.co).cross(v2.co - v0.co).z
        f_g = _bm_ground.faces.new((v0, v1, v2) if nz >= 0.0 else (v0, v2, v1))
        for lp in f_g.loops:
            lp[_uv_ground].uv = (lp.vert.co.x * 0.02, lp.vert.co.y * 0.02)

    _g_mesh = bpy.data.meshes.new("Mesh_Lakhta_Site_Ground")
    _bm_ground.to_mesh(_g_mesh)
    _bm_ground.free()

    _site_sub_mat = mat_granite or mat_emb or mat_ground
    if _site_sub_mat:
        _g_mesh.materials.append(_site_sub_mat)
    ground_obj = bpy.data.objects.new("Lakhta_Site_Ground", _g_mesh)
    col.objects.link(ground_obj)

    # 6. Construction Camp (Строительный городок, active Stages 1-4)
    camp_col = get_or_create_collection("Lakhta_Construction_Camp", col)
    camp_verts = []
    camp_faces = []
    
    # 2 rows of 2-story modular construction container cabins
    for row in range(2):
        ry = 70.0 + row * 18.0
        for b in range(5):
            bx = 70.0 + b * 12.5
            cw = 5.8
            cd = 2.4
            ch = 5.4  # 2 stories
            idx = len(camp_verts)
            camp_verts.extend([
                (bx, ry, 0.0), (bx + cw, ry, 0.0),
                (bx + cw, ry + cd, 0.0), (bx, ry + cd, 0.0),
                (bx, ry, ch), (bx + cw, ry, ch),
                (bx + cw, ry + cd, ch), (bx, ry + cd, ch)
            ])
            camp_faces.append([idx + 0, idx + 1, idx + 2, idx + 3])
            camp_faces.append([idx + 4, idx + 7, idx + 6, idx + 5])
            camp_faces.append([idx + 0, idx + 4, idx + 5, idx + 1])
            camp_faces.append([idx + 2, idx + 6, idx + 7, idx + 3])
            camp_faces.append([idx + 1, idx + 5, idx + 6, idx + 2])
            camp_faces.append([idx + 3, idx + 7, idx + 4, idx + 0])
            
    # Site perimeter security fence
    fx0, fx1, fy0, fy1 = 50.0, 150.0, 55.0, 120.0
    f_idx = len(camp_verts)
    camp_verts.extend([
        (fx0, fy0, 0.0), (fx1, fy0, 0.0), (fx1, fy1, 0.0), (fx0, fy1, 0.0),
        (fx0, fy0, 2.2), (fx1, fy0, 2.2), (fx1, fy1, 2.2), (fx0, fy1, 2.2)
    ])
    camp_faces.append([f_idx + 0, f_idx + 1, f_idx + 5, f_idx + 4])
    camp_faces.append([f_idx + 1, f_idx + 2, f_idx + 6, f_idx + 5])
    camp_faces.append([f_idx + 2, f_idx + 3, f_idx + 7, f_idx + 6])
    camp_faces.append([f_idx + 3, f_idx + 0, f_idx + 4, f_idx + 7])
    
    camp_obj = create_mesh_object("Lakhta_Construction_Camp_Modules", camp_verts, camp_faces, collection=camp_col, material=mat_cabin, smooth=False)
    camp_obj["stage"] = 1

    # Mobile Concrete Pump Trucks along site perimeter pouring the bottom slab
    pumps_verts = []
    pumps_faces = []
    pump_locs = [(55.0, 42.0), (45.0, -48.0), (-45.0, -42.0), (-48.0, 32.0)]
    for px, py in pump_locs:
        # Truck orientation towards pit center (0,0)
        t_ang = math.atan2(-py, -px)
        cos_t = math.cos(t_ang)
        sin_t = math.sin(t_ang)
        # Helper to transform local truck coords to world coords
        def xf(lx, ly, lz):
            return (px + lx * (-sin_t) + ly * cos_t, py + lx * cos_t + ly * sin_t, lz)
        
        # 1. Truck chassis (9.0m long, 2.6m wide, 1.4m high)
        p0 = len(pumps_verts)
        pumps_verts.extend([
            xf(-1.3, -4.5, 0.0), xf(1.3, -4.5, 0.0), xf(1.3, 4.5, 0.0), xf(-1.3, 4.5, 0.0),
            xf(-1.3, -4.5, 1.4), xf(1.3, -4.5, 1.4), xf(1.3, 4.5, 1.4), xf(-1.3, 4.5, 1.4)
        ])
        for f in [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [2, 6, 7, 3], [1, 5, 6, 2], [3, 7, 4, 0]]:
            pumps_faces.append([p0 + i for i in f])
            
        # 2. Driver cab (at front of truck)
        c0 = len(pumps_verts)
        pumps_verts.extend([
            xf(-1.25, 2.2, 1.4), xf(1.25, 2.2, 1.4), xf(1.25, 4.4, 1.4), xf(-1.25, 4.4, 1.4),
            xf(-1.25, 2.2, 2.8), xf(1.25, 2.2, 2.8), xf(1.25, 4.4, 2.8), xf(-1.25, 4.4, 2.8)
        ])
        for f in [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [2, 6, 7, 3], [1, 5, 6, 2], [3, 7, 4, 0]]:
            pumps_faces.append([c0 + i for i in f])
            
        # 3. Articulated hydraulic distributor boom extending towards the pit
        b0 = len(pumps_verts)
        # Turret at mid-chassis
        pumps_verts.extend([
            xf(-0.4, -0.5, 1.4), xf(0.4, -0.5, 1.4), xf(0.4, 0.5, 1.4), xf(-0.4, 0.5, 1.4),
            xf(-0.4, -0.5, 2.6), xf(0.4, -0.5, 2.6), xf(0.4, 0.5, 2.6), xf(-0.4, 0.5, 2.6),
            # Boom section 1: rising 10m towards pit
            xf(-0.25, 7.5, 7.2), xf(0.25, 7.5, 7.2),
            # Boom section 2: extending 9m over pit edge
            xf(-0.2, 15.0, 5.5), xf(0.2, 15.0, 5.5)
        ])
        pumps_faces.append([b0 + 0, b0 + 1, b0 + 5, b0 + 4])
        pumps_faces.append([b0 + 2, b0 + 3, b0 + 7, b0 + 6])
        pumps_faces.append([b0 + 4, b0 + 5, b0 + 9, b0 + 8])
        pumps_faces.append([b0 + 8, b0 + 9, b0 + 11, b0 + 10])
        
    pumps_obj = create_mesh_object("Lakhta_Concrete_Pumps_Field", pumps_verts, pumps_faces, collection=camp_col, material=mat_dark, smooth=False)
    pumps_obj["stage"] = 1

    # 6B. Clean Granite Plaza Deck Cap covering the excavation pit annulus around tower base starting Stage 3
    cap_verts, cap_faces = [], []
    n_cap = 80
    for s in range(n_cap):
        th = s * (2.0 * math.pi / n_cap)
        phi = (th % (2.0 * math.pi / 5.0)) - (math.pi / 5.0)
        r_out_cap = (38.8 * math.cos(math.pi / 5.0)) / math.cos(phi)
        r_in_cap = 12.8
        cap_verts.append((r_in_cap * math.cos(th), r_in_cap * math.sin(th), 0.04))
        cap_verts.append((r_out_cap * math.cos(th), r_out_cap * math.sin(th), 0.04))
    for s in range(n_cap):
        sn = (s + 1) % n_cap
        cap_faces.append([s * 2, s * 2 + 1, sn * 2 + 1, sn * 2])
    pit_cap_obj = create_mesh_object("Lakhta_Plaza_Pit_Cap", cap_verts, cap_faces, collection=col, material=mat_granite, smooth=False)
    pit_cap_obj["stage"] = 3

    # 7. Multi-Functional Building (MFB) & Eastern Entrance Pavilion (Real OSM Coordinates!)
    col_podium = get_or_create_collection("Lakhta_Podium_Complex", col)

    mfb_cornice_edges = []
    mat_mfb_roof = (materials_dict.get("mfb_perforated_roof") if materials_dict else None) or mat_podium or mat_mullion
    mat_atrium_glass = (materials_dict.get("atrium_clear_glass") if materials_dict else None) or mat_glass

    # Atrium canyon orthonormal basis (centered at (-98, +17), axis U SW->NE, normal N SE->NW)
    _u_dx, _u_dy = 55.0, 48.66
    _u_len = math.hypot(_u_dx, _u_dy)
    ux_a, uy_a = _u_dx / _u_len, _u_dy / _u_len
    nx_a, ny_a = -uy_a, ux_a

    def _mfb_add_beam(bm_t, p_start, p_end, n_out, half_w=0.06, depth_out=0.09, depth_in=0.015, mat_i=1):
        seg = mathutils.Vector(p_end) - mathutils.Vector(p_start)
        if seg.length < 0.12:
            return
        n_u = n_out.normalized()
        s_u = seg.normalized()
        w_u = s_u.cross(n_u)
        if w_u.length < 1e-6:
            return
        w_u.normalize()
        offs = [
            -w_u * half_w - n_u * depth_in,
            w_u * half_w - n_u * depth_in,
            w_u * half_w + n_u * depth_out,
            -w_u * half_w + n_u * depth_out,
        ]
        vb = [bm_t.verts.new(mathutils.Vector(p_start) + o) for o in offs]
        vt = [bm_t.verts.new(mathutils.Vector(p_end) + o) for o in offs]
        for idx in range(4):
            nx_idx = (idx + 1) % 4
            fm = bm_t.faces.new((vb[idx], vb[nx_idx], vt[nx_idx], vt[idx]))
            fm.material_index = mat_i
        for cap_verts in (tuple(reversed(vb)), tuple(vt)):
            fc = bm_t.faces.new(cap_verts)
            fc.material_index = mat_i

    def _loft_curved_wing(bm_target, stations, add_skylights=True, add_bmu=True, cap_start=True, cap_end=True, start_glass_only=False):
        """
        Lofts a multi-station curved crystalline MFB wing with:
        - Cold-bent glazed curtain walls (slot 0) + physical mullions/transoms (slot 1)
        - Perforated mechanical roof deck (slot 2) + twin diagonal X-truss skylights (slot 3 + slot 1)
        - Perimeter BMU gondola rail (slot 1) & eaves cornice line recording
        stations: list of dicts with keys p_s_bot, p_n_bot, p_n_top, p_s_top (4-tuple of 3D coords)
        """
        rings = []
        for st in stations:
            v_sb = bm_target.verts.new(st["p_s_bot"])
            v_nb = bm_target.verts.new(st["p_n_bot"])
            v_nt = bm_target.verts.new(st["p_n_top"])
            v_st = bm_target.verts.new(st["p_s_top"])
            rings.append((v_sb, v_nb, v_nt, v_st))

        n_st = len(rings)
        for i in range(n_st - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            # South wall, North wall, Roof, Undercut soffit
            f_sw = bm_target.faces.new((r0[0], r1[0], r1[3], r0[3])); f_sw.material_index = 0
            f_nw = bm_target.faces.new((r1[1], r0[1], r0[2], r1[2])); f_nw.material_index = 0
            f_bt = bm_target.faces.new((r0[1], r1[1], r1[0], r0[0])); f_bt.material_index = 2

            # Roof panel: outer perforated roof margins + inner twin diagonal skylight strips
            s0_t, n0_t = r0[3].co, r0[2].co
            s1_t, n1_t = r1[3].co, r1[2].co
            if add_skylights:
                # 5 transverse bands across roof width: outer margin, skylight 1, spine deck, skylight 2, outer margin
                u_cuts = (0.0, 0.14, 0.42, 0.58, 0.86, 1.0)
                band_mats = (2, 3, 2, 3, 2)
                row0_r = [s0_t.lerp(n0_t, u) for u in u_cuts]
                row1_r = [s1_t.lerp(n1_t, u) for u in u_cuts]
                bv0 = [r0[3]] + [bm_target.verts.new(p) for p in row0_r[1:-1]] + [r0[2]]
                bv1 = [r1[3]] + [bm_target.verts.new(p) for p in row1_r[1:-1]] + [r1[2]]
                rn_up = (n0_t - s0_t).cross(s1_t - s0_t)
                if rn_up.length > 1e-6:
                    rn_up.normalize()
                    if rn_up.z < 0:
                        rn_up = -rn_up
                else:
                    rn_up = mathutils.Vector((0.0, 0.0, 1.0))
                for bi in range(5):
                    fr_b = bm_target.faces.new((bv0[bi], bv1[bi], bv1[bi + 1], bv0[bi + 1]))
                    fr_b.material_index = band_mats[bi]
                    if band_mats[bi] == 3:
                        # Diagonal X-truss mullions over each twin skylight bay (slot 4 = light brushed silver-titanium)
                        p00, p01 = row0_r[bi], row0_r[bi + 1]
                        p10, p11 = row1_r[bi], row1_r[bi + 1]
                        _mfb_add_beam(bm_target, p00, p11, rn_up, half_w=0.065, depth_out=0.10, mat_i=4)
                        _mfb_add_beam(bm_target, p01, p10, rn_up, half_w=0.065, depth_out=0.10, mat_i=4)
                        _mfb_add_beam(bm_target, p00, p10, rn_up, half_w=0.075, depth_out=0.11, mat_i=4)
                        _mfb_add_beam(bm_target, p01, p11, rn_up, half_w=0.075, depth_out=0.11, mat_i=4)
            else:
                f_rf = bm_target.faces.new((r0[3], r1[3], r1[2], r0[2])); f_rf.material_index = 2

            # Record eaves & boomerang ridge cornice edges for Stage 5 perimeter LED highlight (proud of +0.35m BMU rail)
            off_z = mathutils.Vector((0.0, 0.0, 0.36))
            mfb_cornice_edges.append((s0_t + off_z, s1_t + off_z))
            mfb_cornice_edges.append((n0_t + off_z, n1_t + off_z))
            if add_skylights:
                mfb_cornice_edges.append((s0_t.lerp(n0_t, 0.5) + off_z, s1_t.lerp(n1_t, 0.5) + off_z))

            # Curtain-wall vertical mullions & horizontal transoms on South & North walls
            for b0, b1, u1, u0, sign_n in ((r0[0], r1[0], r1[3], r0[3], -1.0), (r1[1], r0[1], r0[2], r1[2], 1.0)):
                wn = (b1.co - b0.co).cross(u0.co - b0.co)
                if wn.length < 1e-6:
                    continue
                wn.normalize()
                # Check outward relative to wing mid-center
                mid_w = 0.25 * (r0[0].co + r0[1].co + r1[0].co + r1[1].co)
                if (0.25 * (b0.co + b1.co + u1.co + u0.co) - mid_w).dot(wn) < 0.0:
                    wn = -wn
                edge_l = (b1.co - b0.co).length
                n_sub = max(1, int(round(edge_l / 3.8)))
                for mi in range(n_sub):
                    sm = mi / n_sub
                    _mfb_add_beam(bm_target, b0.co.lerp(b1.co, sm), u0.co.lerp(u1.co, sm), wn, half_w=0.06, depth_out=0.09, mat_i=1)
                h_wall = max(4.2, 0.5 * ((u0.co.z - b0.co.z) + (u1.co.z - b1.co.z)))
                n_ti = max(2, int(round(h_wall / 4.2)))
                for tj in range(1, n_ti + 1):
                    tt = tj / n_ti
                    is_eave = (tj == n_ti)
                    _mfb_add_beam(
                        bm_target, b0.co.lerp(u0.co, tt), b1.co.lerp(u1.co, tt), wn,
                        half_w=0.14 if is_eave else 0.055, depth_out=0.12 if is_eave else 0.08,
                        mat_i=4 if is_eave else 1,
                    )

            # Perimeter BMU gondola rail & parapet coping inside roof edges (sleek brushed silver slot 4)
            if add_bmu:
                up_v = mathutils.Vector((0.0, 0.0, 1.0))
                p_bmu_s0 = s0_t.lerp(n0_t, 0.03) + mathutils.Vector((0.0, 0.0, 0.35))
                p_bmu_s1 = s1_t.lerp(n1_t, 0.03) + mathutils.Vector((0.0, 0.0, 0.35))
                p_bmu_n0 = n0_t.lerp(s0_t, 0.03) + mathutils.Vector((0.0, 0.0, 0.35))
                p_bmu_n1 = n1_t.lerp(s1_t, 0.03) + mathutils.Vector((0.0, 0.0, 0.35))
                _mfb_add_beam(bm_target, p_bmu_s0, p_bmu_s1, up_v, half_w=0.12, depth_out=0.18, mat_i=4)
                _mfb_add_beam(bm_target, p_bmu_n0, p_bmu_n1, up_v, half_w=0.12, depth_out=0.18, mat_i=4)

        if cap_start:
            f_c0 = bm_target.faces.new((rings[0][1], rings[0][0], rings[0][3], rings[0][2]))
            f_c0.material_index = (3 if start_glass_only else 0)
            mfb_cornice_edges.append((rings[0][3].co + mathutils.Vector((0, 0, 0.14)), rings[0][2].co + mathutils.Vector((0, 0, 0.14))))
        if cap_end:
            f_c1 = bm_target.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
            f_c1.material_index = 0
            mfb_cornice_edges.append((rings[-1][3].co + mathutils.Vector((0, 0, 0.14)), rings[-1][2].co + mathutils.Vector((0, 0, 0.14))))

    import bmesh as _bm_env

    # 7A. Unified Curved SW + SE MFB Boomerang Wing (Sweeps from >20m Undercut SW Prow over Зал-трансформер & along SE Atrium Arcade)
    # Preserves 100% roof clearance >= 36.5m above Зал-трансформер (X[-188.2..-149.8], Y[-36.2..-11.8], Z[0.10..28.15])
    # and keeps SE inner wall strictly at u <= -24.5m outside Atrium galleries/Planetarium!
    bm_ms = _bm_env.new()
    sw_stations = []
    # Segment A: SW Prow (-224, -4) -> Atrium SW junction s=-27.8 (south wall aligns 1:1 with Segment B u=-39.8!)
    _cx_j0 = -98.0 + (-27.8) * ux_a
    _cy_j0 = +17.0 + (-27.8) * uy_a
    _xs_j0, _ys_j0 = _cx_j0 - 39.8 * nx_a, _cy_j0 - 39.8 * ny_a
    _xn_j0, _yn_j0 = _cx_j0 + 24.7 * nx_a, _cy_j0 + 24.7 * ny_a
    n_sw_seg = 18
    for i in range(n_sw_seg + 1):
        t = i / n_sw_seg
        # Smoothly sweep X from -222.5 (prow tip) to exact Atrium portal junction s=-27.8
        x_s = -222.5 + t * (_xs_j0 - (-222.5))
        y_s = -48.0 * (1.0 - t) + _ys_j0 * t - 7.5 * math.sin(math.pi * t)
        x_n = -212.5 * (1.0 - t) + _xn_j0 * t - 4.0 * math.sin(math.pi * t)
        y_n = 40.5 * (1.0 - t) + _yn_j0 * t + 3.0 * math.sin(math.pi * t)
        # Dramatic >24m cantilevered sloped prow undercut on first 26m (t < 0.25 -> Z_bot drops 19.5m -> 0.0m before X=-192)
        z_bot = max(0.0, 19.5 * max(0.0, 1.0 - t / 0.24) ** 1.35)
        # Sweeping folded boomerang roof (45.2m at prow -> 38.2m over central hall -> 36.2m meeting SE flank u=-39.8)
        h_s = 44.8 - 8.6 * (t ** 0.9) + 1.2 * math.sin(math.pi * t)
        h_n = 40.5 - 6.1 * (t ** 0.9) + 1.8 * math.sin(math.pi * t)
        # Ease roof overhang offsets smoothly to align 1:1 with se_stations[0]
        roof_dx_s = 2.2 * (1.0 - t) - nx_a * (1.6 * t)
        roof_dy_n = -1.4 * (1.0 - t)
        roof_dy_s = +0.7 * (1.0 - t) - ny_a * (1.6 * t)
        sw_stations.append({
            "p_s_bot": (x_s, y_s, z_bot),
            "p_n_bot": (x_n, y_n, z_bot * 0.72),
            "p_n_top": (x_n + 2.2 * (1.0 - t), y_n + roof_dy_n, h_n),
            "p_s_top": (x_s + roof_dx_s, y_s + roof_dy_s, h_s),
        })
    # Open at t=1 (connects into Atrium clear portal & SE flank)
    _loft_curved_wing(bm_ms, sw_stations, add_skylights=True, add_bmu=True, cap_start=True, cap_end=False)

    # Segment B: SE Atrium Flank Wing continuing seamlessly from s=-27.8 to s=+27.8 along u = -24.7..-39.8m
    se_stations = []
    n_se_seg = 14
    for i in range(n_se_seg + 1):
        t = i / n_se_seg
        s_val = -27.8 + t * 55.6
        cx_s = -98.0 + s_val * ux_a
        cy_s = +17.0 + s_val * uy_a
        # Keep inner Atrium wall strictly outside Atrium galleries & Planetarium (u <= -24.7 - 2.6*sin(pi*t))
        u_in = -24.7 - 2.6 * math.sin(math.pi * t)
        u_out = -39.8 + 4.5 * (t ** 1.2)
        x_n = cx_s + u_in * nx_a
        y_n = cy_s + u_in * ny_a
        x_s = cx_s + u_out * nx_a
        y_s = cy_s + u_out * ny_a
        h_in = 34.4 + 2.1 * math.sin(math.pi * t)
        h_out = 36.2 + 2.4 * math.sin(math.pi * t) - 2.5 * (t ** 1.5)
        se_stations.append({
            "p_s_bot": (x_s, y_s, 0.0),
            "p_n_bot": (x_n, y_n, 0.0),
            "p_n_top": (x_n, y_n, h_in),
            "p_s_top": (x_s - nx_a * 1.6, y_s - ny_a * 1.6, h_out),
        })
    _loft_curved_wing(bm_ms, se_stations, add_skylights=True, add_bmu=True, cap_start=False, cap_end=True)

    _bm_env.ops.recalc_face_normals(bm_ms, faces=bm_ms.faces)
    ms_mesh = bpy.data.meshes.new("Mesh_MFB_South_West_Wing")
    bm_ms.to_mesh(ms_mesh)
    bm_ms.free()
    mat_mfb_diagrid = mat_stainless or mat_podium or mat_mullion
    for m_add in (mat_mfb_int or mat_glass, mat_mullion or mat_podium, mat_mfb_roof, mat_atrium_glass, mat_mfb_diagrid):
        if m_add:
            ms_mesh.materials.append(m_add)
    podium_south = bpy.data.objects.new("Lakhta_MFB_South_Wing_Crystalline", ms_mesh)
    col_podium.objects.link(podium_south)
    podium_south["stage"] = 2

    # 7B. Unified Curved NW + NE MFB Boomerang Wing (u >= +24.7 along Atrium -> sweeps NE to Prow (-29,+106)..(-73,+109))
    bm_mn = _bm_env.new()
    ne_stations = []
    n_ne_seg = 22
    for i in range(n_ne_seg + 1):
        t = i / n_ne_seg
        if t <= 0.55:
            # Along NW Atrium flank: s = -27.8 .. +27.8, u = +24.7 .. +45.5m
            tl = t / 0.55
            s_val = -27.8 + tl * 55.6
            cx_s = -98.0 + s_val * ux_a
            cy_s = +17.0 + s_val * uy_a
            u_in = +24.7 + 2.6 * math.sin(math.pi * tl)
            u_out = +44.5 + 3.0 * math.sin(math.pi * tl)
            x_s = cx_s + u_in * nx_a
            y_s = cy_s + u_in * ny_a
            x_n = cx_s + u_out * nx_a
            y_n = cy_s + u_out * ny_a
            h_in = 34.4 + 2.2 * math.sin(math.pi * tl)
            h_out = 39.2 + 3.0 * math.sin(math.pi * tl)
            z_bot_tip = 0.0
        else:
            # Smooth continuous sweep past NE Atrium portal out to real OSM NE Prow (-28.9,+106.2)..(-72.8,+109.5)
            tl = (t - 0.55) / 0.45
            s0 = +27.8
            cx_0 = -98.0 + s0 * ux_a
            cy_0 = +17.0 + s0 * uy_a
            x_s0, y_s0 = cx_0 + 24.7 * nx_a, cy_0 + 24.7 * ny_a
            x_n0, y_n0 = cx_0 + 44.5 * nx_a, cy_0 + 44.5 * ny_a
            x_s = x_s0 * (1.0 - tl) + (-29.5) * tl + 3.5 * math.sin(math.pi * tl)
            y_s = y_s0 * (1.0 - tl) + (+104.5) * tl
            x_n = x_n0 * (1.0 - tl) + (-72.0) * tl - 3.0 * math.sin(math.pi * tl)
            y_n = y_n0 * (1.0 - tl) + (+109.2) * tl
            h_in = 34.4 * (1.0 - tl) + 28.5 * tl
            h_out = 39.2 * (1.0 - tl) + 32.5 * tl
            z_bot_tip = max(0.0, 7.5 * max(0.0, (tl - 0.65) / 0.35) ** 1.3)
        ne_stations.append({
            "p_s_bot": (x_s, y_s, z_bot_tip),
            "p_n_bot": (x_n, y_n, z_bot_tip),
            "p_n_top": (x_n - 1.2, y_n - 1.2, h_out),
            "p_s_top": (x_s + 1.0, y_s - 0.8, h_in),
        })
    _loft_curved_wing(bm_mn, ne_stations, add_skylights=True, add_bmu=True, cap_start=False, cap_end=True)

    _bm_env.ops.recalc_face_normals(bm_mn, faces=bm_mn.faces)
    mn_mesh = bpy.data.meshes.new("Mesh_MFB_North_Wing")
    bm_mn.to_mesh(mn_mesh)
    bm_mn.free()
    for m_add in (mat_mfb_int or mat_glass, mat_mullion or mat_podium, mat_mfb_roof, mat_atrium_glass, mat_mfb_diagrid):
        if m_add:
            mn_mesh.materials.append(m_add)
    podium_north = bpy.data.objects.new("Lakhta_MFB_North_Wing_Crystalline", mn_mesh)
    col_podium.objects.link(podium_north)
    podium_north["stage"] = 2

    # 7C. Grand Central MFB Atrium Vaulted Pneumatic ETFE Skylight, Steel Lattice Arches & Glazed Canyon Portals
    bm_etfe = _bm_env.new()
    bm_rib = _bm_env.new()
    atr_steps = 26
    atr_cols = 10
    atrium_grid = []
    atrium_pts_all = []

    for s in range(atr_steps + 1):
        t = s / atr_steps
        s_val = -27.5 + t * 55.0
        cx_a = -98.0 + s_val * ux_a
        cy_a = +17.0 + s_val * uy_a
        # Seamlessly tracks inner boomerang eaves u = ±(24.7 + 2.6*sin(pi*t))
        w_half = 24.7 + 2.6 * math.sin(math.pi * t)
        z_spring = 34.3 + 2.15 * math.sin(math.pi * t)
        z_crown_add = 9.2 + 2.8 * math.sin(math.pi * t)
        row_v = []
        row_p = []
        for c in range(atr_cols + 1):
            u_norm = -1.0 + 2.0 * (c / atr_cols)
            arch_profile = math.cos(u_norm * (math.pi * 0.5)) ** 0.80
            px = cx_a + nx_a * (u_norm * w_half)
            py = cy_a + ny_a * (u_norm * w_half)
            pz = z_spring + z_crown_add * arch_profile
            row_v.append(bm_etfe.verts.new((px, py, pz)))
            row_p.append((px, py, pz))
        atrium_grid.append(row_v)
        atrium_pts_all.append(row_p)

    # Pneumatic inflated ETFE pillow cushions inside every structural grid bay
    for s in range(atr_steps):
        for c in range(atr_cols):
            p00 = mathutils.Vector(atrium_pts_all[s][c])
            p10 = mathutils.Vector(atrium_pts_all[s + 1][c])
            p11 = mathutils.Vector(atrium_pts_all[s + 1][c + 1])
            p01 = mathutils.Vector(atrium_pts_all[s][c + 1])
            pmid = 0.25 * (p00 + p10 + p11 + p01) + mathutils.Vector((0.0, 0.0, 0.36))
            vmid = bm_etfe.verts.new(pmid)
            v00, v10 = atrium_grid[s][c], atrium_grid[s + 1][c]
            v11, v01 = atrium_grid[s + 1][c + 1], atrium_grid[s][c + 1]
            for tri in ((v00, v10, vmid), (v10, v11, vmid), (v11, v01, vmid), (v01, v00, vmid)):
                fe = bm_etfe.faces.new(tri)
                fe.smooth = True

    _bm_env.ops.recalc_face_normals(bm_etfe, faces=bm_etfe.faces)
    etfe_mesh = bpy.data.meshes.new("Mesh_Lakhta_MFB_ETFE_Roof")
    bm_etfe.to_mesh(etfe_mesh); bm_etfe.free()
    if mat_etfe:
        etfe_mesh.materials.append(mat_etfe)
    atrium_obj = bpy.data.objects.new("Lakhta_MFB_Atrium_ETFE_Cushion_Roof", etfe_mesh)
    col_podium.objects.link(atrium_obj)
    atrium_obj["stage"] = 2

    # Helper to add extruded structural steel rib / mullion beam into bm_rib
    def _add_strut(bm_t, p0, p1, rad=0.18, mat_i=0):
        v0 = mathutils.Vector(p0)
        v1 = mathutils.Vector(p1)
        dv = v1 - v0
        ln = dv.length
        if ln < 1e-3:
            return
        mid = (v0 + v1) * 0.5
        quat = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized())
        mat_x = mathutils.Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        ret = _bm_env.ops.create_cube(bm_t, size=1.0, matrix=mat_x @ mathutils.Matrix.Diagonal((rad * 2.0, rad * 1.6, ln, 1.0)))
        vset = set(ret["verts"])
        for fc in bm_t.faces:
            if all(vv in vset for vv in fc.verts):
                fc.material_index = mat_i

    # Curved Atrium Steel Arch Trusses + Diagonal Skylight Purlins
    for s in range(atr_steps + 1):
        for c in range(atr_cols):
            p0 = atrium_pts_all[s][c]
            p1 = atrium_pts_all[s][c + 1]
            _add_strut(bm_rib, (p0[0], p0[1], p0[2] - 0.35), (p1[0], p1[1], p1[2] - 0.35), rad=0.22, mat_i=0)
            if s < atr_steps:
                p_next = atrium_pts_all[s + 1][c]
                p_diag = atrium_pts_all[s + 1][c + 1]
                _add_strut(bm_rib, (p0[0], p0[1], p0[2] - 0.28), (p_next[0], p_next[1], p_next[2] - 0.28), rad=0.14, mat_i=0)
                _add_strut(bm_rib, (p0[0], p0[1], p0[2] - 0.32), (p_diag[0], p_diag[1], p_diag[2] - 0.32), rad=0.09, mat_i=0)

    # Front (SW/SE s=-27.5) & Back (NE/NW s=+27.5) Panoramic Glazed Curtain Walls + Revolving Entrance Drums
    for s_end, sign_end in ((-27.5, -1.0), (+27.5, +1.0)):
        cx_e = -98.0 + s_end * ux_a
        cy_e = +17.0 + s_end * uy_a
        w_e = 24.4
        z_top_e = 34.3
        n_bays = 16
        for b in range(n_bays):
            u0 = -w_e + (2.0 * w_e) * (b / n_bays)
            u1 = -w_e + (2.0 * w_e) * ((b + 1) / n_bays)
            um = 0.5 * (u0 + u1)
            # Gentle concave curtain-wall sweep wrapping inward
            bow0 = 2.6 * math.cos((u0 / w_e) * math.pi * 0.5) * (-sign_end)
            bow1 = 2.6 * math.cos((u1 / w_e) * math.pi * 0.5) * (-sign_end)
            x0_w = cx_e + nx_a * u0 + ux_a * bow0
            y0_w = cy_e + ny_a * u0 + uy_a * bow0
            x1_w = cx_e + nx_a * u1 + ux_a * bow1
            y1_w = cy_e + ny_a * u1 + uy_a * bow1
            # Full-height clear glass bay (Z=0..33.5m)
            g0 = bm_rib.verts.new((x0_w, y0_w, 0.0))
            g1 = bm_rib.verts.new((x1_w, y1_w, 0.0))
            g2 = bm_rib.verts.new((x1_w, y1_w, z_top_e))
            g3 = bm_rib.verts.new((x0_w, y0_w, z_top_e))
            fg = bm_rib.faces.new((g0, g1, g2, g3)); fg.material_index = 1
            # Slender structural vertical glass fin / mullion + parabolic bowstring steel cable-trusses
            _add_strut(bm_rib, (x0_w, y0_w, 0.0), (x0_w, y0_w, z_top_e), rad=0.10, mat_i=0)
            dir_in = -sign_end
            z_tr_list = (3.8, 7.6, 11.4, 15.2, 19.0, 22.8, 26.6, 30.4, 33.5)
            if 1 <= b <= n_bays - 1 and b % 2 == 0:
                # Parabolic vertical bowstring tension chord (max 1.65m inward bow at mid-height) + spreader struts & X-cables
                z_bow_pts = [0.0, 3.8, 7.6, 11.4, 15.2, 19.0, 22.8, 26.6, 30.4, z_top_e]
                bow_pts = []
                for zb_p in z_bow_pts:
                    d_bow = 1.65 * math.sin(math.pi * (zb_p / z_top_e))
                    bow_pts.append((x0_w + ux_a * (dir_in * d_bow), y0_w + uy_a * (dir_in * d_bow), zb_p))
                for bi_p in range(len(bow_pts) - 1):
                    _add_strut(bm_rib, bow_pts[bi_p], bow_pts[bi_p + 1], rad=0.045, mat_i=0)
                    if 0 < bi_p < len(bow_pts) - 1:
                        _add_strut(bm_rib, (x0_w, y0_w, z_bow_pts[bi_p]), bow_pts[bi_p], rad=0.038, mat_i=0)
                    # Diagonal tension tie cables inside bowstring truss
                    _add_strut(bm_rib, (x0_w, y0_w, z_bow_pts[bi_p]), bow_pts[bi_p + 1], rad=0.020, mat_i=0)
                    _add_strut(bm_rib, bow_pts[bi_p], (x0_w, y0_w, z_bow_pts[bi_p + 1]), rad=0.020, mat_i=0)
            # Horizontal structural transoms & horizontal bowstring wind-girt cable-trusses
            for z_tr in z_tr_list:
                _add_strut(bm_rib, (x0_w, y0_w, z_tr), (x1_w, y1_w, z_tr), rad=0.070, mat_i=0)
                if z_tr in (7.6, 15.2, 22.8, 30.4):
                    t_u0 = b / n_bays
                    t_u1 = (b + 1) / n_bays
                    d_hb0 = 1.45 * math.sin(math.pi * t_u0)
                    d_hb1 = 1.45 * math.sin(math.pi * t_u1)
                    xi_0 = x0_w + ux_a * (dir_in * d_hb0)
                    yi_0 = y0_w + uy_a * (dir_in * d_hb0)
                    xi_1 = x1_w + ux_a * (dir_in * d_hb1)
                    yi_1 = y1_w + uy_a * (dir_in * d_hb1)
                    _add_strut(bm_rib, (xi_0, yi_0, z_tr), (xi_1, yi_1, z_tr), rad=0.040, mat_i=0)
                    _add_strut(bm_rib, (x0_w, y0_w, z_tr), (xi_0, yi_0, z_tr), rad=0.032, mat_i=0)
                    _add_strut(bm_rib, (x0_w, y0_w, z_tr), (xi_1, yi_1, z_tr), rad=0.018, mat_i=0)
            # 4-arm stainless spider point-fixings at every interior glazing node (b=1..n_bays-1)
            if 1 <= b <= n_bays - 1:
                for z_sp_node in (3.8, 7.6, 11.4, 15.2, 19.0, 22.8, 26.6, 30.4):
                    p_node = (x0_w + ux_a * (dir_in * 0.14), y0_w + uy_a * (dir_in * 0.14), z_sp_node)
                    for su_arm in (-0.22, 0.22):
                        for sz_arm in (-0.22, 0.22):
                            p_arm = (x0_w + nx_a * su_arm, y0_w + ny_a * su_arm, z_sp_node + sz_arm)
                            _add_strut(bm_rib, p_node, p_arm, rad=0.022, mat_i=0)
            # Revolving Glass Entrance Doors at ground center (SE & NE portals)
            if abs(um) < 7.0 and b % 2 == 0:
                rx_d, ry_d = 0.5 * (x0_w + x1_w), 0.5 * (y0_w + y1_w)
                ret_c = _bm_env.ops.create_cone(
                    bm_rib, cap_ends=True, cap_tris=False, segments=16, radius1=1.75, radius2=1.75, depth=3.5,
                    matrix=mathutils.Matrix.Translation((rx_d, ry_d, 1.75)),
                )
                vset_c = set(ret_c["verts"])
                for fc in bm_rib.faces:
                    if all(vv in vset_c for vv in fc.verts):
                        fc.material_index = 1 if abs(fc.normal.z) < 0.5 else 0

    # Molded Thermo-Bent Elliptical Funnel Collar cradling SE/right flank of Ø19m Planetarium Sphere (-89.2, +10.8, +21.0)
    # Upper crown segmented in brushed bronze/timber panels with dark radial ribs; lower cradle is ribbed clear glass.
    pl_cx, pl_cy, pl_cz = -89.2, 10.8, 21.0
    col_segs, col_rings = 32, 8
    col_grid = []
    col_pts = []
    for ri in range(col_rings + 1):
        tr = ri / col_rings
        rad_col = 9.72 + tr * 4.75
        offset_se = (1.0 - tr) * 1.4 - tr * 5.6
        ring_v = []
        ring_p = []
        for si in range(col_segs):
            ang_c = (si / col_segs) * 2.0 * math.pi
            v_loc = (
                rad_col * math.cos(ang_c) * ux_a + offset_se * nx_a,
                rad_col * math.cos(ang_c) * uy_a + offset_se * ny_a,
                rad_col * math.sin(ang_c),
            )
            pt_w = (pl_cx + v_loc[0], pl_cy + v_loc[1], pl_cz + v_loc[2])
            ring_v.append(bm_rib.verts.new(pt_w))
            ring_p.append(pt_w)
        col_grid.append(ring_v)
        col_pts.append(ring_p)
    has_col_bronze = (mat_pl_bronze is not None)
    for ri in range(col_rings):
        for si in range(col_segs):
            sn = (si + 1) % col_segs
            ang_mid = ((si + 0.5) / col_segs) * 2.0 * math.pi
            fc = bm_rib.faces.new((col_grid[ri][si], col_grid[ri + 1][si], col_grid[ri + 1][sn], col_grid[ri][sn]))
            is_upper_funnel = (math.sin(ang_mid) >= -0.22)
            fc.material_index = (2 if (is_upper_funnel and has_col_bronze) else 1)
            fc.smooth = (not is_upper_funnel)
    # Radial & Hoop Structural Dark-Steel Grid Ribs across the Planetarium Funnel Collar & Glass Under-Cradle
    for si in range(col_segs):
        sn = (si + 1) % col_segs
        if si % 2 == 0:
            for ri in range(col_rings):
                _add_strut(bm_rib, col_pts[ri][si], col_pts[ri + 1][si], rad=0.046, mat_i=0)
        for ri in range(1, col_rings + 1):
            _add_strut(bm_rib, col_pts[ri][si], col_pts[ri][sn], rad=0.042, mat_i=0)

    _bm_env.ops.recalc_face_normals(bm_rib, faces=bm_rib.faces)
    rib_mesh = bpy.data.meshes.new("Mesh_Lakhta_MFB_Atrium_Lattice_And_Ends")
    bm_rib.to_mesh(rib_mesh); bm_rib.free()
    if mat_mullion and mat_atrium_glass:
        rib_mesh.materials.append(mat_mullion)
        rib_mesh.materials.append(mat_atrium_glass)
        if mat_pl_bronze:
            rib_mesh.materials.append(mat_pl_bronze)
    elif mat_mullion:
        rib_mesh.materials.append(mat_mullion)
    rib_obj = bpy.data.objects.new("Lakhta_MFB_Atrium_Steel_Lattice_Ribs", rib_mesh)
    col_podium.objects.link(rib_obj)
    rib_obj["stage"] = 2

    # 7D. 19-meter Geodesic Mirror Stainless Steel Planetarium Sphere (1,280 Beveled Triangular Plates + Dark Seams)
    bm_ico = _bm_env.new()
    _bm_env.ops.create_icosphere(bm_ico, subdivisions=3, radius=9.5)
    bm_pl = _bm_env.new()
    pl_center_vec = mathutils.Vector((pl_cx, pl_cy, pl_cz))
    for f_ico in bm_ico.faces:
        pts_o = [v.co.copy() for v in f_ico.verts]
        if len(pts_o) != 3:
            continue
        tri_center = (pts_o[0] + pts_o[1] + pts_o[2]) / 3.0
        n_out = tri_center.normalized()
        pts_in = [p + (tri_center - p) * 0.024 + n_out * 0.016 for p in pts_o]
        vo = [bm_pl.verts.new(p + pl_center_vec) for p in pts_o]
        vi = [bm_pl.verts.new(p + pl_center_vec) for p in pts_in]
        f_mir = bm_pl.faces.new((vi[0], vi[1], vi[2]))
        f_mir.material_index = 0
        f_mir.smooth = False
        for k_s in range(3):
            kn_s = (k_s + 1) % 3
            f_sm = bm_pl.faces.new((vo[k_s], vo[kn_s], vi[kn_s], vi[k_s]))
            f_sm.material_index = 1
            f_sm.smooth = False
    bm_ico.free()
    _bm_env.ops.recalc_face_normals(bm_pl, faces=bm_pl.faces)
    pl_mesh = bpy.data.meshes.new("Mesh_Lakhta_Planetarium_Sphere_19m")
    bm_pl.to_mesh(pl_mesh); bm_pl.free()
    if mat_mirror:
        pl_mesh.materials.append(mat_mirror)
    seam_mat_use = mat_pl_seam or mat_mullion
    if seam_mat_use:
        pl_mesh.materials.append(seam_mat_use)
    pl_obj = bpy.data.objects.new("Lakhta_Planetarium_Sphere_Ø19m", pl_mesh)
    col_podium.objects.link(pl_obj)
    pl_obj["stage"] = 2

    # 7E. Eastern Visitor Entrance Pavilion "Вход №13" — Sleek Taut Single-Arc Silver Kalzip Wing (Y[-60..+84], 144m)
    # + Authentic Covered Limestone-Walled Ramped Passage (Y[-21.5..-9.5], X[104..58]) matching b11328a7.jpg & e382dc7d.jpg
    mat_ep_stone = (materials_dict.get("east_pavilion_stone") if materials_dict else None) or mat_granite
    mat_basalt_floor = (
        (materials_dict.get("waterfront_granite") if materials_dict else None)
        or (materials_dict.get("visitor_dark_marble") if materials_dict else None)
        or mat_mullion
    )
    mat_passage_ceil = (materials_dict.get("visitor_white_sculpt") if materials_dict else None) or mat_podium
    mat_passage_limestone = (materials_dict.get("travertine_warm") if materials_dict else None) or mat_ep_stone
    mat_passage_led = bpy.data.materials.get("Mat_Lakhta_Passage_Linear_LED")
    if mat_passage_led is None:
        mat_passage_led = bpy.data.materials.new("Mat_Lakhta_Passage_Linear_LED")
        mat_passage_led.use_nodes = True
        nt_pled = mat_passage_led.node_tree
        bsdf_pled = nt_pled.nodes.get("Principled BSDF")
        if bsdf_pled:
            bsdf_pled.inputs["Base Color"].default_value = (1.0, 0.96, 0.90, 1.0)
            if "Emission Color" in bsdf_pled.inputs:
                bsdf_pled.inputs["Emission Color"].default_value = (1.0, 0.95, 0.88, 1.0)
            if "Emission Strength" in bsdf_pled.inputs:
                bsdf_pled.inputs["Emission Strength"].default_value = 2.4
    bm_ep = _bm_env.new()
    ep_steps = 88  # Exact 2.0m step across Y[-72..+104] (176m) -> s=17 is Y=-38.0, s=34 is Y=-4.0, s=47 is Y=+22.0, s=54 is Y=+36.0
    ep_rings = []
    # Track soffit ceiling, outer roof, and stone paver faces so recalc_face_normals never flips open-shell normals
    sof_faces_list = []
    roof_faces_list = []
    paver_faces_list = []

    def _ep_heights(tc):
        arc_s = math.sin(math.pi * tc)
        env_y = min(1.0, arc_s / 0.55)
        sm_y = env_y * env_y * (3.0 - 2.0 * env_y)
        z_out_sof = 3.40 + sm_y * ((7.25 + 0.55 * arc_s) - 3.40)
        z_out_top = 4.15 + sm_y * ((8.35 + 0.65 * arc_s) - 4.15)
        z_in_sof = 3.60 + sm_y * ((8.80 + 1.40 * arc_s) - 3.60)
        z_ridge = 4.35 + sm_y * ((11.40 + 2.10 * arc_s) - 4.35)
        return z_out_sof, z_out_top, z_in_sof, z_ridge

    def _ep_profile(t):
        tc = max(0.0, min(1.0, t))
        y_ep = -72.0 + tc * 176.0  # Sleek 176m low single Kalzip bird-wing Y[-72..+104], max ridge 13.5m (#4, #5, #6)
        x_in = 42.0 + 10.5 * (tc ** 1.15)
        x_out = 76.0 + 22.0 * math.sin(math.pi * (0.10 + 0.80 * tc))
        _, z_out_top, _, _ = _ep_heights(tc)
        return y_ep, x_in, x_out, z_out_top

    for s in range(ep_steps + 1):
        t = s / ep_steps
        y_ep, x_in, x_out, _ = _ep_profile(t)
        z_out_sof, z_out_top, z_in_sof, z_ridge = _ep_heights(max(0.0, min(1.0, t)))
        x_gl_in = x_in - 0.15
        x_gl_out = x_out + 0.15
        x_can_in = x_in - 1.85
        x_can_out = x_out + 3.35

        v_ib = bm_ep.verts.new((x_gl_in, y_ep, 0.40))
        v_ob = bm_ep.verts.new((x_gl_out, y_ep, 0.40))
        v_ot = bm_ep.verts.new((x_gl_out + 0.45, y_ep, z_out_sof))
        v_it = bm_ep.verts.new((x_gl_in - 0.25, y_ep, z_in_sof))
        v_can_o = bm_ep.verts.new((x_can_out, y_ep, z_out_top))
        v_can_i = bm_ep.verts.new((x_can_in, y_ep, z_in_sof + 0.65))
        v_can_mid = bm_ep.verts.new((0.42 * x_can_in + 0.58 * x_can_out, y_ep, z_ridge))
        ring = (v_ib, v_ob, v_ot, v_it, v_can_o, v_can_i, v_can_mid)

        if ep_rings:
            pr = ep_rings[-1]
            y_mid_seg = 0.5 * (pr[0].co.y + ring[0].co.y)
            in_arch_portal_in = (-3.5 < y_mid_seg < 21.5)
            in_arch_portal_out = (-38.5 < y_mid_seg < 36.5)

            # Outer glass wall & North Wing approach stairs ONLY outside Y[-38.5..+36.5] (single low Kalzip roof Z_out_soffit ~ 7.4..7.8m sits flush above ГАЗПРОМ/1 Вход/Podium; zero upper 2nd-story glazing!);
            # Inner west glass wall closed along Y[-38..-3.5] (curved wall left of plaza, #3 be6b690e) & Y[+21.5..+104], open at Passage exit Y[-3.5..+21.5]!
            if not in_arch_portal_out:
                f_out = bm_ep.faces.new((pr[1], ring[1], ring[2], pr[2])); f_out.material_index = 0
                if y_mid_seg > 36.5:
                    for st_z, st_off, st_in in ((0.16, 2.85, 1.90), (0.30, 1.90, 0.95), (0.42, 0.95, 0.0)):
                        s0 = bm_ep.verts.new((pr[1].co.x + st_off, pr[1].co.y, max(0.02, st_z - 0.14)))
                        s1 = bm_ep.verts.new((ring[1].co.x + st_off, ring[1].co.y, max(0.02, st_z - 0.14)))
                        s2 = bm_ep.verts.new((ring[1].co.x + st_off, ring[1].co.y, st_z))
                        s3 = bm_ep.verts.new((pr[1].co.x + st_off, pr[1].co.y, st_z))
                        s4 = bm_ep.verts.new((ring[1].co.x + st_in, ring[1].co.y, st_z))
                        s5 = bm_ep.verts.new((pr[1].co.x + st_in, pr[1].co.y, st_z))
                        fr_v = bm_ep.faces.new((s0, s1, s2, s3)); fr_v.material_index = 3
                        fr_t = bm_ep.faces.new((s3, s2, s4, s5)); fr_t.material_index = 3
            if not in_arch_portal_in:
                f_in = bm_ep.faces.new((ring[0], pr[0], pr[3], ring[3])); f_in.material_index = 0

            # Continuous swept brushed-titanium underside ceiling soffit bridging pr[3]..pr[2] cleanly with cassette panel grid!
            n_sof_u = 8
            n_sof_v = 1
            sof_pts = []
            t_pr = max(0.0, min(1.0, (s - 1) / ep_steps))
            z_os_pr, z_ot_pr, _, _ = _ep_heights(t_pr)
            h_fas_pr = z_ot_pr - z_os_pr
            h_fas_cur = z_out_top - z_out_sof
            arc_pr = math.sin(math.pi * t_pr)
            sm_pr = min(1.0, arc_pr / 0.55)
            sm_pr = sm_pr * sm_pr * (3.0 - 2.0 * sm_pr)
            sm_cur = min(1.0, math.sin(math.pi * t) / 0.55)
            sm_cur = sm_cur * sm_cur * (3.0 - 2.0 * sm_cur)
            for lv in range(n_sof_v + 1):
                fv = lv / n_sof_v
                p_in_e = pr[5].co.lerp(ring[5].co, fv) - mathutils.Vector((0.0, 0.0, 0.65))
                h_fas_lerp = h_fas_pr * (1.0 - fv) + h_fas_cur * fv
                p_out_e = pr[4].co.lerp(ring[4].co, fv) - mathutils.Vector((0.0, 0.0, h_fas_lerp))
                p_it_e = pr[3].co.lerp(ring[3].co, fv)
                p_ot_e = pr[2].co.lerp(ring[2].co, fv)
                sm_lv = sm_pr * (1.0 - fv) + sm_cur * fv
                row_s = []
                for lu in range(n_sof_u + 1):
                    fu = lu / n_sof_u
                    if fu <= 0.10:
                        pt_s = p_in_e.lerp(p_it_e, fu / 0.10)
                    elif fu >= 0.90:
                        pt_s = p_ot_e.lerp(p_out_e, (fu - 0.90) / 0.10)
                    else:
                        fu_c = (fu - 0.10) / 0.80
                        pt_s = p_it_e.lerp(p_ot_e, fu_c) + mathutils.Vector((0.0, 0.0, 0.75 * sm_lv * math.sin(math.pi * fu_c)))
                    row_s.append(pt_s)
                sof_pts.append(row_s)

            sof_verts = [[bm_ep.verts.new(pt) for pt in row_s] for row_s in sof_pts]
            for lv in range(n_sof_v):
                for lu in range(n_sof_u):
                    f_sf = bm_ep.faces.new((sof_verts[lv][lu + 1], sof_verts[lv][lu], sof_verts[lv + 1][lu], sof_verts[lv + 1][lu + 1]))
                    f_sf.material_index = 1
                    f_sf.smooth = True
                    sof_faces_list.append(f_sf)
                    p_a0, p_a1 = sof_pts[lv][lu], sof_pts[lv + 1][lu]
                    p_b0, p_b1 = sof_pts[lv][lu], sof_pts[lv][lu + 1]
                    for sp0, sp1 in ((p_a0, p_a1), (p_b0, p_b1)):
                        seg_s = sp1 - sp0
                        if seg_s.length > 0.05:
                            rot_s = mathutils.Vector((1.0, 0.0, 0.0)).rotation_difference(seg_s.normalized()).to_matrix().to_4x4()
                            ret_gr = _bm_env.ops.create_cube(
                                bm_ep, size=1.0,
                                matrix=mathutils.Matrix.Translation(0.5 * (sp0 + sp1) - mathutils.Vector((0.0, 0.0, 0.014)))
                                @ rot_s @ mathutils.Matrix.Diagonal((seg_s.length + 0.02, 0.032, 0.022, 1.0)),
                            )
                            vs_gr = set(ret_gr["verts"])
                            for fc in bm_ep.faces:
                                if all(vv in vs_gr for vv in fc.verts):
                                    fc.material_index = 2

            # Uniform smooth satin silver-titanium Kalzip outer roof cladding + longitudinal standing-seam ribs (053cf40a.jpg)
            f_rf_i = bm_ep.faces.new((pr[5], pr[6], ring[6], ring[5])); f_rf_i.material_index = 1; f_rf_i.smooth = True
            f_rf_o = bm_ep.faces.new((pr[6], pr[4], ring[4], ring[6])); f_rf_o.material_index = 1; f_rf_o.smooth = True
            roof_faces_list.extend([f_rf_i, f_rf_o])
            for u_kz in (0.14, 0.30, 0.46, 0.56, 0.72, 0.86):
                if u_kz <= 0.5:
                    f_kz = u_kz / 0.5
                    kp0 = pr[5].co.lerp(pr[6].co, f_kz) + mathutils.Vector((0.0, 0.0, 0.03))
                    kp1 = ring[5].co.lerp(ring[6].co, f_kz) + mathutils.Vector((0.0, 0.0, 0.03))
                else:
                    f_kz = (u_kz - 0.5) / 0.5
                    kp0 = pr[6].co.lerp(pr[4].co, f_kz) + mathutils.Vector((0.0, 0.0, 0.03))
                    kp1 = ring[6].co.lerp(ring[4].co, f_kz) + mathutils.Vector((0.0, 0.0, 0.03))
                kseg = kp1 - kp0
                if kseg.length > 0.05:
                    krot = mathutils.Vector((1.0, 0.0, 0.0)).rotation_difference(kseg.normalized()).to_matrix().to_4x4()
                    ret_kz = _bm_env.ops.create_cube(
                        bm_ep, size=1.0,
                        matrix=mathutils.Matrix.Translation(0.5 * (kp0 + kp1)) @ krot @ mathutils.Matrix.Diagonal((kseg.length + 0.02, 0.06, 0.045, 1.0)),
                    )
                    vskz = set(ret_kz["verts"])
                    for fc in {ff for vv in vskz for ff in vv.link_faces}:
                        if all(vv in vskz for vv in fc.verts):
                            fc.material_index = 4

            # Dark charcoal outer fascia skirt (z_out_sof -> z_out_top, #4/#5 match!) & inner titanium soffit fascia skirt
            f_fas = bm_ep.faces.new((
                bm_ep.verts.new((pr[4].co.x, pr[4].co.y, z_os_pr)),
                bm_ep.verts.new((ring[4].co.x, ring[4].co.y, z_out_sof)),
                ring[4], pr[4],
            ))
            f_fas.material_index = 2
            f_fas_i = bm_ep.faces.new((
                ring[5], pr[5],
                bm_ep.verts.new((pr[5].co.x, pr[5].co.y, pr[5].co.z - 0.65)),
                bm_ep.verts.new((ring[5].co.x, ring[5].co.y, ring[5].co.z - 0.65)),
            ))
            f_fas_i.material_index = 1

            # Tubular stainless roof-edge safety parapet railing along East eaves (-38.5..+36.5, #5 404299fe.jpg match!)
            if in_arch_portal_out:
                p_rl0 = mathutils.Vector((pr[4].co.x - 0.12, pr[4].co.y, pr[4].co.z))
                p_rl1 = mathutils.Vector((ring[4].co.x - 0.12, ring[4].co.y, ring[4].co.z))
                seg_rl = p_rl1 - p_rl0
                if seg_rl.length > 0.05:
                    rot_rl = mathutils.Vector((1.0, 0.0, 0.0)).rotation_difference(seg_rl.normalized()).to_matrix().to_4x4()
                    for z_r_off in (0.42, 0.85):
                        ret_rl = _bm_env.ops.create_cube(
                            bm_ep, size=1.0,
                            matrix=mathutils.Matrix.Translation(0.5 * (p_rl0 + p_rl1) + mathutils.Vector((0.0, 0.0, z_r_off)))
                            @ rot_rl @ mathutils.Matrix.Diagonal((seg_rl.length + 0.02, 0.045, 0.045, 1.0)),
                        )
                        vs_rl = set(ret_rl["verts"])
                        for fc in {ff for vv in vs_rl for ff in vv.link_faces}:
                            if all(vv in vs_rl for vv in fc.verts):
                                fc.material_index = 4
                    ret_rp = _bm_env.ops.create_cube(
                        bm_ep, size=1.0,
                        matrix=mathutils.Matrix.Translation(p_rl1 + mathutils.Vector((0.0, 0.0, 0.43)))
                        @ mathutils.Matrix.Diagonal((0.045, 0.045, 0.86, 1.0)),
                    )
                    vs_rp = set(ret_rp["verts"])
                    for fc in {ff for vv in vs_rp for ff in vv.link_faces}:
                        if all(vv in vs_rp for vv in fc.verts):
                            fc.material_index = 4

        # Vertical glass fins & dark curtain mullions ONLY outside Y[-38.5..+36.5] (outer) & Y[-4.5..+22.5] (inner)!
        if 0 < s < ep_steps and s % 2 == 0:
            if not (-38.5 <= y_ep <= 36.5):
                xm_e, zm_b, zm_t = x_gl_out + 0.22, 0.4, z_out_sof
                if zm_t > zm_b + 0.3:
                    ret_m = _bm_env.ops.create_cube(
                        bm_ep, size=1.0,
                        matrix=mathutils.Matrix.Translation((xm_e, y_ep, zm_b + (zm_t - zm_b) * 0.5))
                        @ mathutils.Matrix.Diagonal((0.22, 0.14, zm_t - zm_b, 1.0)),
                    )
                    vset_m = set(ret_m["verts"])
                    for fc in {ff for vv in vset_m for ff in vv.link_faces}:
                        if all(vv in vset_m for vv in fc.verts):
                            fc.material_index = 2
                    if xm_e > 70.0 and s % 4 == 0:
                        ret_gf = _bm_env.ops.create_cube(
                            bm_ep, size=1.0,
                            matrix=mathutils.Matrix.Translation((xm_e + 0.45, y_ep, zm_b + (zm_t - zm_b) * 0.5))
                            @ mathutils.Matrix.Diagonal((0.75, 0.06, zm_t - zm_b, 1.0)),
                        )
                        vset_gf = set(ret_gf["verts"])
                        for fc in {ff for vv in vset_gf for ff in vv.link_faces}:
                            if all(vv in vset_gf for vv in fc.verts):
                                fc.material_index = 0
            if not (-4.5 <= y_ep <= 22.5):
                xm_i, zm_ti = x_gl_in - 0.12, z_in_sof
                ret_mi = _bm_env.ops.create_cube(
                    bm_ep, size=1.0,
                    matrix=mathutils.Matrix.Translation((xm_i, y_ep, 0.4 + (zm_ti - 0.4) * 0.5)) @ mathutils.Matrix.Diagonal((0.22, 0.14, zm_ti - 0.4, 1.0)),
                )
                vset_mi = set(ret_mi["verts"])
                for fc in {ff for vv in vset_mi for ff in vv.link_faces}:
                    if all(vv in vset_mi for vv in fc.verts):
                        fc.material_index = 2
        ep_rings.append(ring)

    # Cap South Wing outer end (s=0, Y=-72), South Portal bulkhead (s=17, Y=-38.0 facing North), North Portal bulkhead (s=54, Y=+36.0 facing South flush with North Podium), and North Wing outer end (s=88, Y=+104)
    f_s0 = bm_ep.faces.new((ep_rings[0][0], ep_rings[0][1], ep_rings[0][2], ep_rings[0][3])); f_s0.material_index = 0
    f_s_port = bm_ep.faces.new((ep_rings[17][1], ep_rings[17][0], ep_rings[17][3], ep_rings[17][2])); f_s_port.material_index = 0
    f_n_port = bm_ep.faces.new((ep_rings[54][0], ep_rings[54][1], ep_rings[54][2], ep_rings[54][3])); f_n_port.material_index = 0
    f_s1 = bm_ep.faces.new((ep_rings[-1][1], ep_rings[-1][0], ep_rings[-1][3], ep_rings[-1][2])); f_s1.material_index = 0
    for ring_end, y_off_m in ((ep_rings[0], -0.08), (ep_rings[17], +0.08), (ep_rings[54], -0.08), (ep_rings[-1], +0.08)):
        for m_end_f in (0.20, 0.40, 0.60, 0.80):
            p_eb = ring_end[0].co.lerp(ring_end[1].co, m_end_f)
            p_et = ring_end[3].co.lerp(ring_end[2].co, m_end_f)
            ret_em = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((0.5 * (p_eb.x + p_et.x), p_eb.y + y_off_m, 0.5 * (p_eb.z + p_et.z))) @ mathutils.Matrix.Diagonal((0.16, 0.22, p_et.z - p_eb.z, 1.0)),
            )
            vsem = set(ret_em["verts"])
            for fc in {ff for vv in vsem for ff in vv.link_faces}:
                if all(vv in vsem for vv in fc.verts):
                    fc.material_index = 2

    # Smooth aerodynamic Arch abutment cheek ribs at South (Y=-38.0) & North (Y=+36.0) bulkheads
    for rp_s, y_ch_off in ((ep_rings[17], -0.45), (ep_rings[54], +0.45)):
        for x_p, z_p_top in ((rp_s[0].co.x, rp_s[3].co.z), (rp_s[1].co.x, rp_s[2].co.z)):
            ret_pr = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((x_p, rp_s[0].co.y + y_ch_off, 0.4 + (z_p_top - 0.4) * 0.5))
                @ mathutils.Matrix.Diagonal((0.55, 0.85, z_p_top - 0.4, 1.0)),
            )
            vs_pr = set(ret_pr["verts"])
            for fc in {ff for vv in vs_pr for ff in vv.link_faces}:
                if all(vv in vs_pr for vv in fc.verts):
                    fc.material_index = 1

    for s_fl in range(16):
        r_a, r_b = ep_rings[s_fl], ep_rings[s_fl + 1]
        w_off = 0.52 if s_fl % 2 == 0 else 0.68
        w0 = bm_ep.verts.new((r_a[1].co.x + w_off, r_a[1].co.y, 0.02))
        w1 = bm_ep.verts.new((r_b[1].co.x + w_off, r_b[1].co.y, 0.02))
        w2 = bm_ep.verts.new((r_b[1].co.x + w_off, r_b[1].co.y, 2.2))
        w3 = bm_ep.verts.new((r_a[1].co.x + w_off, r_a[1].co.y, 2.2))
        fw = bm_ep.faces.new((w0, w1, w2, w3)); fw.material_index = 3

    # Modular Granite Stone-Slab Masonry Pavement across Arch Courtyard & Tower Forecourt (Z=+0.432m, +8mm above 0.424m mortar)
    # Upper terrace ends cleanly at X=109.5m where 4 broad monumental granite steps descend to X=117.5m (Z=+0.432m -> +0.10m, 435fb5a9.jpg match!)
    def _set_bm_ep_mat(verts_seq, mat_i):
        vset = set(verts_seq)
        for fc in {ff for vv in vset for ff in vv.link_faces}:
            if all(vv in vset for vv in fc.verts):
                fc.material_index = mat_i

    _unified_arc_pts = [
        (-38.5, 53.5), (-28.5, 62.0), (-18.5, 74.0),
        (-9.5, 86.0), (-2.0, 95.0), (+5.8, 104.5),
    ]

    def _x_arc_wall(yq):
        if yq <= _unified_arc_pts[0][0]:
            return _unified_arc_pts[0][1]
        for ia in range(len(_unified_arc_pts) - 1):
            y0_a, x0_a = _unified_arc_pts[ia]
            y1_a, x1_a = _unified_arc_pts[ia + 1]
            if y0_a <= yq <= y1_a:
                return x0_a + (x1_a - x0_a) * ((yq - y0_a) / max(1e-6, y1_a - y0_a))
        return _unified_arc_pts[-1][1]

    # 1) Dark granite mortar substrate slabs keeping 1 Вход sunken spiral hall (Y[-38.5..+5.8], X<x_arc) 100% clear!
    for sub_cx, sub_cy, sub_sx, sub_sy in (
        (38.75, -10.75, 21.5, 94.5),   # West Forecourt & 13 Вход approach X=28..49.5, Y=-58..+36.5
        (79.50, +21.25, 60.0, 30.5),   # North Passage & Podium apron X=49.5..109.5, Y=+6.0..+36.5
        (79.50, -48.25, 60.0, 19.5),   # South Wing apron X=49.5..109.5, Y=-58.0..-38.5
        (102.00, -16.25, 15.0, 44.5),  # East Courtyard terrace X=94.5..109.5, Y=-38.5..+6.0
    ):
        ret_sub = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation((sub_cx, sub_cy, 0.212)) @ mathutils.Matrix.Diagonal((sub_sx, sub_sy, 0.424, 1.0)),
        )
        _set_bm_ep_mat(ret_sub["verts"], 2)

    # 2) Modular 1.965m x 1.965m honed granite paver tiles across Courtyard (X=48..108, Y=-58..+36.5)
    # Skips Covered Passage/North Stylobate (X[57.5..104.5], Y[+6.0..+36.5]) AND 1 Вход interior (50<=tx<=94 & -38.5<=ty<=+5.8 inside unified_ctrl arc)
    tile_step = 2.0
    tile_w = 1.965
    for ix in range(30):  # X = 48.0..108.0 (2m pitch)
        tx = 49.0 + ix * tile_step
        for iy in range(47):  # Y = -58.0..+36.0 (2m pitch)
            ty = -57.0 + iy * tile_step
            if 57.5 <= tx <= 104.5 and 6.0 <= ty <= 36.5:
                continue
            if -38.5 <= ty <= 5.8 and 49.0 <= tx <= min(94.5, _x_arc_wall(ty) - 0.5):
                continue
            jitter = ((ix * 7 + iy * 13) % 3) * 0.0007
            z_pv = 0.432 + jitter
            v0t = bm_ep.verts.new((tx - tile_w * 0.5, ty - tile_w * 0.5, z_pv))
            v1t = bm_ep.verts.new((tx + tile_w * 0.5, ty - tile_w * 0.5, z_pv))
            v2t = bm_ep.verts.new((tx + tile_w * 0.5, ty + tile_w * 0.5, z_pv))
            v3t = bm_ep.verts.new((tx - tile_w * 0.5, ty + tile_w * 0.5, z_pv))
            ft = bm_ep.faces.new((v0t, v1t, v2t, v3t)); ft.material_index = 3
            paver_faces_list.append(ft)
            # Mortar backing quad beneath exterior pavers east of 1 Вход diagonal arc
            if -38.5 <= ty <= 5.8 and tx <= 95.0:
                ret_m_bk = _bm_env.ops.create_cube(
                    bm_ep, size=1.0,
                    matrix=mathutils.Matrix.Translation((tx, ty, 0.212)) @ mathutils.Matrix.Diagonal((2.0, 2.0, 0.424, 1.0)),
                )
                _set_bm_ep_mat(ret_m_bk["verts"], 2)

    # Top landing granite coping row at X=108.02..109.50m (Z=+0.432m) flush with step 4
    for iy in range(47):
        ty = -57.0 + iy * tile_step
        jitter = ((30 * 7 + iy * 13) % 3) * 0.0007
        z_pv = 0.432 + jitter
        v0t = bm_ep.verts.new((108.02, ty - tile_w * 0.5, z_pv))
        v1t = bm_ep.verts.new((109.50, ty - tile_w * 0.5, z_pv))
        v2t = bm_ep.verts.new((109.50, ty + tile_w * 0.5, z_pv))
        v3t = bm_ep.verts.new((108.02, ty + tile_w * 0.5, z_pv))
        ft = bm_ep.faces.new((v0t, v1t, v2t, v3t)); ft.material_index = 3
        paver_faces_list.append(ft)

    # 2B) 4 Broad Honed-Granite Monumental Approach Steps (X=117.5 -> 109.5m, Y=-58.0..+36.5, Z=+0.10m -> +0.432m, 174130.jpg + 435fb5a9.jpg match!)
    # Split cleanly around Left Wedge (Y=-12.2..-9.0) & Right Wedge (Y=+3.4..+6.2)
    for y_sa, y_sb in ((-58.0, -12.2), (-9.0, +3.4), (+6.2, +36.5)):
        ym_st = 0.5 * (y_sa + y_sb)
        wy_st = y_sb - y_sa
        for i_st in range(4):
            xs_e = 117.5 - i_st * 2.0
            xs_w = xs_e - 2.0
            zs_bot = 0.04
            zs_top = 0.10 + (i_st + 1) * ((0.432 - 0.10) / 4.0)
            ret_st = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((0.5 * (xs_e + xs_w), ym_st, 0.5 * (zs_bot + zs_top)))
                @ mathutils.Matrix.Diagonal((1.98, wy_st, zs_top - zs_bot, 1.0)),
            )
            vset_st = set(ret_st["verts"])
            for fc in {ff for vv in vset_st for ff in vv.link_faces}:
                if all(vv in vset_st for vv in fc.verts):
                    fc.material_index = 3 if fc.normal.z > 0.5 else 2

    # 2C) TWO Symmetrical Sculptural Inclined Stone Wedge Ramp Enclosures (X=117.5..104.5, 174130.jpg + 435fb5a9.jpg!)
    # Left Wedge: Y=-12.2..-9.0 (south of ГАЗПРОМ steps); Right Wedge: Y=+3.4..+6.2 (north of ГАЗПРОМ steps before Covered Passage)
    def _add_wedge_wall(ya_w, yb_w):
        z_e_bot, z_e_top = 0.10, 0.58
        z_w_bot, z_w_top = 0.432, 4.45
        p_se_b = bm_ep.verts.new((117.5, ya_w, z_e_bot))
        p_sw_b = bm_ep.verts.new((104.5, ya_w, z_w_bot))
        p_sw_t = bm_ep.verts.new((104.5, ya_w, z_w_top))
        p_se_t = bm_ep.verts.new((117.5, ya_w, z_e_top))
        p_ne_b = bm_ep.verts.new((117.5, yb_w, z_e_bot))
        p_nw_b = bm_ep.verts.new((104.5, yb_w, z_w_bot))
        p_nw_t = bm_ep.verts.new((104.5, yb_w, z_w_top))
        p_ne_t = bm_ep.verts.new((117.5, yb_w, z_e_top))
        for q_w in (
            (p_se_b, p_sw_b, p_sw_t, p_se_t),  # South face
            (p_nw_b, p_ne_b, p_ne_t, p_nw_t),  # North face
            (p_sw_b, p_nw_b, p_nw_t, p_sw_t),  # West vertical face (X=104.5)
            (p_ne_b, p_se_b, p_se_t, p_ne_t),  # East toe face (X=117.5)
            (p_se_t, p_sw_t, p_nw_t, p_ne_t),  # Sloped top coping
            (p_sw_b, p_se_b, p_ne_b, p_nw_b),  # Bottom
        ):
            fw_g = bm_ep.faces.new(q_w)
            fw_g.material_index = 7

    def _build_full_wedge(y_outer_a, y_ramp_a, y_ramp_b, y_inner_b, louver_y, hr_y_pos):
        _add_wedge_wall(y_outer_a, y_ramp_a)
        _add_wedge_wall(y_ramp_b, y_inner_b)
        f_wrmp = bm_ep.faces.new((
            bm_ep.verts.new((117.5, y_ramp_a, 0.10)),
            bm_ep.verts.new((109.5, y_ramp_a, 0.432)),
            bm_ep.verts.new((109.5, y_ramp_b, 0.432)),
            bm_ep.verts.new((117.5, y_ramp_b, 0.10)),
        ))
        f_wrmp.material_index = 3
        paver_faces_list.append(f_wrmp)
        f_wrmp_l = bm_ep.faces.new((
            bm_ep.verts.new((109.5, y_ramp_a, 0.432)),
            bm_ep.verts.new((104.5, y_ramp_a, 0.432)),
            bm_ep.verts.new((104.5, y_ramp_b, 0.432)),
            bm_ep.verts.new((109.5, y_ramp_b, 0.432)),
        ))
        f_wrmp_l.material_index = 3
        paver_faces_list.append(f_wrmp_l)
        dv_whr = mathutils.Vector((-8.0, 0.0, 0.332))
        rot_whr = mathutils.Vector((1.0, 0.0, 0.0)).rotation_difference(dv_whr.normalized()).to_matrix().to_4x4()
        ret_whr = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation((113.5, hr_y_pos, 0.266 + 0.96)) @ rot_whr @ mathutils.Matrix.Diagonal((dv_whr.length + 0.05, 0.055, 0.055, 1.0)),
        )
        _set_bm_ep_mat(ret_whr["verts"], 4)
        for ilv in range(6):
            z_lv = 2.65 + ilv * 0.22
            x_lv_e = 104.5 + (4.45 - z_lv - 0.35) * ((117.5 - 104.5) / (4.45 - 0.58))
            x_lv_e = min(109.2, max(105.1, x_lv_e))
            ret_lv = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((0.5 * (104.85 + x_lv_e), louver_y, z_lv))
                @ mathutils.Matrix.Diagonal((max(0.4, x_lv_e - 104.85), 0.14, 0.10, 1.0)),
            )
            _set_bm_ep_mat(ret_lv["verts"], 2)

    _build_full_wedge(-12.2, -11.75, -10.35, -9.0, -9.02, -11.65)
    _build_full_wedge(+3.4, +4.65, +5.75, +6.2, +3.42, +5.65)

    # 4) Authentic Covered Limestone-Walled Ramped Passage ("проход в Лахту", 174511 / b11328a7.jpg match!)
    # Positioned RIGHT of [G] ГАЗПРОМ at Y=[+5.98..+18.85] (11.8m clear interior Y=[+6.5..+18.3], center Y=+12.4), X=[+104.0 -> +58.0]:
    # Leaves Y=[-38.5..+5.8] open courtyard for 1 Вход & [G] ГАЗПРОМ; exits straight onto Upper Stylobate toward Tower 13 Вход!
    def _passage_ramp_z(xp):
        if xp >= 104.0:
            return 0.432
        elif xp >= 70.0:
            sp = (104.0 - xp) / 34.0
            sm = sp * sp * (3.0 - 2.0 * sp)
            return 0.432 + (1.350 - 0.432) * sm
        elif xp >= 68.0:
            return 1.350
        elif xp >= 58.0:
            sp = (xp - 58.0) / 10.0
            sm = sp * sp * (3.0 - 2.0 * sp)
            return 0.432 + (1.350 - 0.432) * sm
        return 0.432

    def _passage_ceil_z(xp):
        if xp >= 104.0:
            return 5.15
        elif xp <= 68.0:
            return 6.15
        sp = (104.0 - xp) / 36.0
        return 5.15 + 1.00 * sp

    # 4A) Sloped Dark Basalt Mortar Substrate + Modular Honed Basalt/Granite Tiled Ramp (X=104 -> 58, Y=+6.5..+18.3)
    n_ramp_x = 30
    x_r_start, x_r_end = 104.0, 58.0
    dx_r = (x_r_start - x_r_end) / n_ramp_x
    n_ramp_y = 7
    y_r_s, y_r_n = +6.5, +18.3
    dy_r = (y_r_n - y_r_s) / n_ramp_y
    for irx in range(n_ramp_x):
        x0_p = x_r_start - irx * dx_r
        x1_p = x0_p - dx_r
        z0_p = _passage_ramp_z(x0_p)
        z1_p = _passage_ramp_z(x1_p)
        # Solid ramp substrate beneath pavers (slot 2)
        vb0 = bm_ep.verts.new((x0_p, y_r_s, 0.35))
        vb1 = bm_ep.verts.new((x1_p, y_r_s, 0.35))
        vb2 = bm_ep.verts.new((x1_p, y_r_n, 0.35))
        vb3 = bm_ep.verts.new((x0_p, y_r_n, 0.35))
        vt0 = bm_ep.verts.new((x0_p, y_r_s, z0_p - 0.012))
        vt1 = bm_ep.verts.new((x1_p, y_r_s, z1_p - 0.012))
        vt2 = bm_ep.verts.new((x1_p, y_r_n, z1_p - 0.012))
        vt3 = bm_ep.verts.new((x0_p, y_r_n, z0_p - 0.012))
        for idx_sub, q_sub in enumerate(((vt0, vt1, vt2, vt3), (vb0, vb1, vt1, vt0), (vb3, vb2, vt2, vt3))):
            fs_r = bm_ep.faces.new(q_sub)
            fs_r.material_index = 2
            if idx_sub == 0:
                paver_faces_list.append(fs_r)
        # Modular dark basalt/granite paver tiles (+10mm above substrate, 2.5cm joints, slot 5)
        for iry in range(n_ramp_y):
            xa_t = x0_p - 0.015
            xb_t = x1_p + 0.015
            ya_t = y_r_s + iry * dy_r + 0.015
            yb_t = y_r_s + (iry + 1) * dy_r - 0.015
            za_t = _passage_ramp_z(xa_t)
            zb_t = _passage_ramp_z(xb_t)
            ft_p = bm_ep.faces.new((
                bm_ep.verts.new((xa_t, ya_t, za_t)),
                bm_ep.verts.new((xb_t, ya_t, zb_t)),
                bm_ep.verts.new((xb_t, yb_t, zb_t)),
                bm_ep.verts.new((xa_t, yb_t, za_t)),
            ))
            ft_p.material_index = 5
            paver_faces_list.append(ft_p)

    # 4B) Left/South (Y=+5.98..+6.5) & Right/North (Y=+18.3..+18.85) Limestone/Travertine Course Walls + Coping Roof (X=104..68)
    n_wall_x = 20  # 1.8m bays across X=104..68
    dx_w = (104.0 - 68.0) / n_wall_x
    for side_y_in, side_y_out in ((+6.5, +5.98), (+18.3, +18.85)):
        ym_w = 0.5 * (side_y_in + side_y_out)
        th_w = abs(side_y_out - side_y_in)
        for iwx in range(n_wall_x):
            xw0 = 104.0 - iwx * dx_w
            xw1 = xw0 - dx_w
            z_bot_w = min(_passage_ramp_z(xw0), _passage_ramp_z(xw1)) - 0.05
            # 5 horizontal limestone courses (~1.05m each, 2cm mortar shadow reveal, slot 7)
            course_h = (6.15 - z_bot_w) / 5.0
            for icr in range(5):
                zc0 = z_bot_w + icr * course_h + 0.012
                zc1 = z_bot_w + (icr + 1) * course_h - 0.012
                ret_wc = _bm_env.ops.create_cube(
                    bm_ep, size=1.0,
                    matrix=mathutils.Matrix.Translation((0.5 * (xw0 + xw1), ym_w, 0.5 * (zc0 + zc1)))
                    @ mathutils.Matrix.Diagonal((dx_w - 0.022, th_w, max(0.2, zc1 - zc0), 1.0)),
                )
                _set_bm_ep_mat(ret_wc["verts"], 7)
        # Dark recessed backing core inside wall seams + top travertine coping beam
        ret_wb = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation((86.0, ym_w, 3.30)) @ mathutils.Matrix.Diagonal((36.0, th_w - 0.05, 5.80, 1.0)),
        )
        _set_bm_ep_mat(ret_wb["verts"], 2)

    # Top Horizontal Terrace Cap & Portal Coping Slab over Passage (X=68..104, Y=+5.98..+18.85, Z=6.18..6.55m)
    ret_pcap = _bm_env.ops.create_cube(
        bm_ep, size=1.0,
        matrix=mathutils.Matrix.Translation((86.0, 12.415, 6.365)) @ mathutils.Matrix.Diagonal((36.2, 12.87, 0.37, 1.0)),
    )
    vspcap = set(ret_pcap["verts"])
    for fc in {ff for vv in vspcap for ff in vv.link_faces}:
        if all(vv in vspcap for vv in fc.verts):
            fc.material_index = 7 if fc.normal.z > 0.5 else 1

    # 4C) Twin Continuous Brushed Stainless Handrails on Wall Brackets (Y=+6.60 & Y=+18.20, X=103.5..68.5)
    for hr_y, brk_y in ((+6.60, +6.54), (+18.20, +18.26)):
        n_hr = 18
        dx_hr = (103.5 - 68.5) / n_hr
        for ihr in range(n_hr):
            xh0 = 103.5 - ihr * dx_hr
            xh1 = xh0 - dx_hr
            zh0 = _passage_ramp_z(xh0) + 0.96
            zh1 = _passage_ramp_z(xh1) + 0.96
            dv_hr = mathutils.Vector((xh1 - xh0, 0.0, zh1 - zh0))
            rot_hr = mathutils.Vector((1.0, 0.0, 0.0)).rotation_difference(dv_hr.normalized()).to_matrix().to_4x4()
            ret_hr = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((0.5 * (xh0 + xh1), hr_y, 0.5 * (zh0 + zh1)))
                @ rot_hr @ mathutils.Matrix.Diagonal((dv_hr.length + 0.02, 0.055, 0.055, 1.0)),
            )
            _set_bm_ep_mat(ret_hr["verts"], 4)
            # Wall standoff bracket
            ret_hb = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((xh0, brk_y, zh0 - 0.04)) @ mathutils.Matrix.Diagonal((0.04, 0.14, 0.04, 1.0)),
            )
            _set_bm_ep_mat(ret_hb["verts"], 4)

    # 4D) Off-White/Silver Paneled Cassette Ceiling (5 cols across Y x 12 bays along X) + Dark Shadow-Slot Channels + Warm Linear Luminaires
    n_pc_x = 12
    n_pc_y = 5
    dx_pc = (104.0 - 68.0) / n_pc_x
    dy_pc = (y_r_n - y_r_s) / n_pc_y
    for ipx in range(n_pc_x):
        xc0 = 104.0 - ipx * dx_pc
        xc1 = xc0 - dx_pc
        zc0 = _passage_ceil_z(xc0)
        zc1 = _passage_ceil_z(xc1)
        for ipy in range(n_pc_y):
            yc0 = y_r_s + ipy * dy_pc + 0.015
            yc1 = y_r_s + (ipy + 1) * dy_pc - 0.015
            f_pc = bm_ep.faces.new((
                bm_ep.verts.new((xc0 - 0.06, yc1, zc0)),
                bm_ep.verts.new((xc0 - 0.06, yc0, zc0)),
                bm_ep.verts.new((xc1 + 0.06, yc0, zc1)),
                bm_ep.verts.new((xc1 + 0.06, yc1, zc1)),
            ))
            f_pc.material_index = 6
            sof_faces_list.append(f_pc)
        # Crisp dark transverse shadow-slot trough + recessed warm-white linear luminaire strip (b11328a7.jpg top!)
        ret_sl = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation((xc0, +12.4, zc0 + 0.045)) @ mathutils.Matrix.Diagonal((0.14, 11.8, 0.06, 1.0)),
        )
        _set_bm_ep_mat(ret_sl["verts"], 2)
        if 0 < ipx < n_pc_x:
            ret_pled = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((xc0, +12.4, zc0 + 0.005)) @ mathutils.Matrix.Diagonal((0.042, 11.4, 0.020, 1.0)),
            )
            _set_bm_ep_mat(ret_pled["verts"], 8)

    # 4E) Solid Travertine-and-Glass North Stylobate Podium (Y=+18.85..+36.0, X=68.0..104.0, Z=0.432..6.55m) + Rooftop Glass Balustrade
    # Unifies Covered Passage (Y=+6.5..+18.3) seamlessly with North Arch Wing flank!
    ret_np_hdr = _bm_env.ops.create_cube(
        bm_ep, size=1.0,
        matrix=mathutils.Matrix.Translation((86.0, 27.425, 5.85)) @ mathutils.Matrix.Diagonal((36.2, 17.15, 1.40, 1.0)),
    )
    _set_bm_ep_mat(ret_np_hdr["verts"], 7)
    ret_np_pl = _bm_env.ops.create_cube(
        bm_ep, size=1.0,
        matrix=mathutils.Matrix.Translation((86.0, 27.425, 0.54)) @ mathutils.Matrix.Diagonal((36.0, 17.10, 0.22, 1.0)),
    )
    _set_bm_ep_mat(ret_np_pl["verts"], 7)
    # Flush glazed curtain wall wrapping North (Y=+35.92), East (X=103.9) & West (X=68.1) faces of North Stylobate Podium (Z=0.65..5.15m)
    for gl_c, gl_s, n_muls, mul_axis in (
        ((103.9, 27.425, 2.90), (0.06, 17.0, 4.50), 7, 'Y'),
        ((86.0, 35.92, 2.90), (35.8, 0.06, 4.50), 15, 'X'),
        ((68.1, 27.425, 2.90), (0.06, 17.0, 4.50), 7, 'Y'),
    ):
        ret_np_gl = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation(gl_c) @ mathutils.Matrix.Diagonal((*gl_s, 1.0)),
        )
        _set_bm_ep_mat(ret_np_gl["verts"], 0)
        ret_np_tr = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation((gl_c[0], gl_c[1], 3.15))
            @ mathutils.Matrix.Diagonal((max(0.14, gl_s[0]), max(0.14, gl_s[1]), 0.12, 1.0)),
        )
        _set_bm_ep_mat(ret_np_tr["verts"], 2)
        for im in range(n_muls + 1):
            fm = im / n_muls
            mx = 68.1 + fm * 35.8 if mul_axis == 'X' else gl_c[0]
            my = 18.92 + fm * 17.0 if mul_axis == 'Y' else gl_c[1]
            ret_np_m = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((mx, my, 2.90)) @ mathutils.Matrix.Diagonal((0.14, 0.14, 4.50, 1.0)),
            )
            _set_bm_ep_mat(ret_np_m["verts"], 2)
    # Rooftop Safety Glass Balustrade + Brushed Stainless Handrail along Passage & North Podium Roof (Z=6.55..7.65m)
    for bl_p0, bl_p1 in (
        ((103.85, +6.10), (103.85, +35.85)),  # East podium edge
        ((68.15, +6.10), (103.85, +6.10)),    # South edge overlooking ГАЗПРОМ & open Arch Plaza
        ((68.15, +35.85), (103.85, +35.85)),  # North podium edge
    ):
        bx0, by0 = bl_p0
        bx1, by1 = bl_p1
        dl_b = math.hypot(bx1 - bx0, by1 - by0)
        rot_b = mathutils.Matrix.Rotation(math.atan2(by1 - by0, bx1 - bx0), 4, 'Z')
        mid_b = (0.5 * (bx0 + bx1), 0.5 * (by0 + by1))
        ret_bg = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation((mid_b[0], mid_b[1], 7.08)) @ rot_b @ mathutils.Matrix.Diagonal((dl_b, 0.025, 1.02, 1.0)),
        )
        _set_bm_ep_mat(ret_bg["verts"], 0)
        ret_bhr = _bm_env.ops.create_cube(
            bm_ep, size=1.0,
            matrix=mathutils.Matrix.Translation((mid_b[0], mid_b[1], 7.62)) @ rot_b @ mathutils.Matrix.Diagonal((dl_b + 0.06, 0.075, 0.055, 1.0)),
        )
        _set_bm_ep_mat(ret_bhr["verts"], 4)
        n_bp = max(2, int(round(dl_b / 2.4)))
        for ibp in range(n_bp + 1):
            fbp = ibp / n_bp
            ret_pst = _bm_env.ops.create_cube(
                bm_ep, size=1.0,
                matrix=mathutils.Matrix.Translation((bx0 + fbp * (bx1 - bx0), by0 + fbp * (by1 - by0), 7.08))
                @ mathutils.Matrix.Diagonal((0.05, 0.05, 1.06, 1.0)),
            )
            _set_bm_ep_mat(ret_pst["verts"], 4)

    # 3) Concentric radial granite paver bands wrapping the SE/East Tower Forecourt (r=26..48m, clipped X=26..48, Y=-58..+36)
    rad_rings = 11
    for ir in range(rad_rings):
        r0_p = 26.0 + ir * 2.0
        r1_p = r0_p + 1.96
        for ia in range(36):
            a0_p = math.radians(-62.0 + ia * 3.0)
            a1_p = math.radians(-62.0 + ia * 3.0 + 2.86)
            am_p = 0.5 * (a0_p + a1_p)
            rm_p = 0.5 * (r0_p + r1_p)
            xm_p, ym_p = rm_p * math.cos(am_p), rm_p * math.sin(am_p)
            if not (25.5 <= xm_p <= 48.0 and -58.0 <= ym_p <= 36.0):
                continue
            jitter_r = ((ir * 5 + ia * 11) % 3) * 0.0007
            zm_p = 0.432 + jitter_r
            p0r = bm_ep.verts.new((r0_p * math.cos(a0_p), r0_p * math.sin(a0_p), zm_p))
            p1r = bm_ep.verts.new((r1_p * math.cos(a0_p), r1_p * math.sin(a0_p), zm_p))
            p2r = bm_ep.verts.new((r1_p * math.cos(a1_p), r1_p * math.sin(a1_p), zm_p))
            p3r = bm_ep.verts.new((r0_p * math.cos(a1_p), r0_p * math.sin(a1_p), zm_p))
            frp = bm_ep.faces.new((p0r, p1r, p2r, p3r)); frp.material_index = 3
            paver_faces_list.append(frp)

    # Flush Curved Brushed-Titanium Tower Petal-Integrated Lobby Canopy (ang=-22°..+38° covering both -7° & +12° 13 Вход portals, Z=5.35..5.80m)
    th_can_steps = 12
    th_can_b = []
    th_can_t = []
    for ic in range(th_can_steps + 1):
        ang_c = math.radians(-22.0 + 60.0 * (ic / th_can_steps))
        d_p = 2.0 * math.pi / 5.0
        rel_c = ((ang_c - get_twist_angle(5.4) + d_p * 0.5) % d_p) - d_p * 0.5
        rt_c, rv_c = get_radii(5.4)
        r_pet = rv_c + (rt_c - rv_c) * _petal_profile_factor(rel_c)
        r_in_c = max(21.0, r_pet - 0.4)
        r_out_c = r_pet + 1.85
        th_can_b.append((
            bm_ep.verts.new((r_in_c * math.cos(ang_c), r_in_c * math.sin(ang_c), 5.35)),
            bm_ep.verts.new((r_out_c * math.cos(ang_c), r_out_c * math.sin(ang_c), 5.35)),
        ))
        th_can_t.append((
            bm_ep.verts.new((r_in_c * math.cos(ang_c), r_in_c * math.sin(ang_c), 5.80)),
            bm_ep.verts.new((r_out_c * math.cos(ang_c), r_out_c * math.sin(ang_c), 5.80)),
        ))
    for ic in range(th_can_steps):
        f_cb = bm_ep.faces.new((th_can_b[ic][1], th_can_b[ic][0], th_can_b[ic + 1][0], th_can_b[ic + 1][1])); f_cb.material_index = 1
        f_ct = bm_ep.faces.new((th_can_t[ic][0], th_can_t[ic][1], th_can_t[ic + 1][1], th_can_t[ic + 1][0])); f_ct.material_index = 1
        f_cf = bm_ep.faces.new((th_can_b[ic][1], th_can_b[ic + 1][1], th_can_t[ic + 1][1], th_can_t[ic][1])); f_cf.material_index = 4

    # MFB South Plaza Prow Cantilevered Entrance Fascia Canopy (91a0a6b8.jpg, Z=5.5..6.15m)
    ret_mfb_c = _bm_env.ops.create_cube(
        bm_ep, size=1.0,
        matrix=mathutils.Matrix.Translation((-112.0, -56.0, 5.82))
        @ mathutils.Matrix.Rotation(math.radians(-14.0), 4, 'Z')
        @ mathutils.Matrix.Diagonal((86.0, 11.5, 0.65, 1.0)),
    )
    vs_mfb_c = set(ret_mfb_c["verts"])
    for fc in bm_ep.faces:
        if all(vv in vs_mfb_c for vv in fc.verts):
            fc.material_index = 1 if abs(fc.normal.z) > 0.5 else 4

    # Sleek brushed-stainless architectural fascia emblem band "ЛАХТА ЦЕНТР" flush on SE vault canopy rim (slot 4)
    y_ga, _, xo_ga, h_ga = _ep_profile(0.27)
    y_gb, _, xo_gb, h_gb = _ep_profile(0.36)
    seg_g = mathutils.Vector((xo_gb - xo_ga, y_gb - y_ga, h_gb - h_ga))
    rot_g = mathutils.Vector((0.0, 1.0, 0.0)).rotation_difference(seg_g.normalized()).to_matrix().to_4x4()
    ret_gp = _bm_env.ops.create_cube(
        bm_ep, size=1.0,
        matrix=mathutils.Matrix.Translation((0.5 * (xo_ga + xo_gb) + 3.42, 0.5 * (y_ga + y_gb), 0.5 * (h_ga + h_gb) - 0.45)) @ rot_g @ mathutils.Matrix.Diagonal((0.08, seg_g.length, 0.72, 1.0)),
    )
    vs_gp = set(ret_gp["verts"])
    for fc in bm_ep.faces:
        if all(vv in vs_gp for vv in fc.verts):
            fc.material_index = 4

    _bm_env.ops.recalc_face_normals(bm_ep, faces=bm_ep.faces)
    bm_ep.normal_update()
    for f_sf in sof_faces_list:
        if f_sf.normal.z > 0.0:
            f_sf.normal_flip()
    for f_rf in roof_faces_list:
        if f_rf.normal.z < 0.0:
            f_rf.normal_flip()
    for f_pv in paver_faces_list:
        if f_pv.normal.z < 0.0:
            f_pv.normal_flip()
    ep_mesh = bpy.data.meshes.new("Mesh_Eastern_Entrance_Pavilion")
    bm_ep.to_mesh(ep_mesh); bm_ep.free()
    for m_ep in (
        mat_atrium_glass,
        mat_podium,
        mat_mullion,
        mat_ep_stone,
        mat_stainless,
        mat_basalt_floor,
        mat_passage_ceil,
        mat_passage_limestone,
        mat_passage_led,
    ):
        if m_ep:
            ep_mesh.materials.append(m_ep)
    east_pav_obj = bpy.data.objects.new("Lakhta_Entrance_Pavilion_East_Wing", ep_mesh)
    col_podium.objects.link(east_pav_obj)
    east_pav_obj["stage"] = 3

    # 7F. Internal Construction-Stage Tubular Steel Arch Skeleton (enclosed strictly INSIDE East Wing Kalzip envelope; hidden f>=326)
    bm_ar = _bm_env.new()
    arch_span, arch_w = 84.0, 8.5
    arch_cy = -14.0
    arch_steps = 28

    def _add_arch_tube(p0, p1, rad=0.22, mat_i=0):
        v0, v1 = mathutils.Vector(p0), mathutils.Vector(p1)
        dv = v1 - v0
        ln = dv.length
        if ln < 0.05:
            return
        quat = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(dv.normalized())
        ret_t = _bm_env.ops.create_cone(
            bm_ar, cap_ends=True, cap_tris=False, segments=8, radius1=rad, radius2=rad, depth=ln,
            matrix=mathutils.Matrix.Translation(0.5 * (v0 + v1)) @ quat.to_matrix().to_4x4(),
        )
        vst = set(ret_t["verts"])
        for fc in bm_ar.faces:
            if all(vv in vst for vv in fc.verts):
                fc.material_index = mat_i

    chords_w, chords_e, chords_top = [], [], []
    for s in range(arch_steps + 1):
        u = -0.5 + s / arch_steps
        yl = arch_cy + u * arch_span
        t_ep_a = max(0.0, min(1.0, (yl - (-72.0)) / 176.0))
        _, xi_a, xo_a, _ = _ep_profile(t_ep_a)
        _, _, _, z_ridge_a = _ep_heights(t_ep_a)
        ax_c = 0.5 * (xi_a + xo_a)
        zl_max = max(2.0, z_ridge_a - 3.35)
        zl = zl_max * max(0.0, 1.0 - (2.0 * u) ** 2)
        half_v = (arch_w * 0.5) * (1.0 - 0.35 * (1.0 - (2.0 * u) ** 2))
        chords_w.append((ax_c - half_v, yl, zl))
        chords_e.append((ax_c + half_v, yl, zl))
        chords_top.append((ax_c, yl, min(z_ridge_a - 0.90, zl + 2.2)))

    for s in range(arch_steps):
        # Twin inclined V-buttress lower steel chords + upper ridge chord (slot 0 = bright titanium)
        _add_arch_tube(chords_w[s], chords_w[s + 1], rad=0.24, mat_i=0)
        _add_arch_tube(chords_e[s], chords_e[s + 1], rad=0.24, mat_i=0)
        _add_arch_tube(chords_top[s], chords_top[s + 1], rad=0.20, mat_i=0)
        # Spatial triangular K/Warren diagonal bracing (slot 1 = dark mullion steel)
        _add_arch_tube(chords_w[s], chords_e[s], rad=0.12, mat_i=1)
        _add_arch_tube(chords_w[s], chords_top[s], rad=0.11, mat_i=1)
        _add_arch_tube(chords_e[s], chords_top[s], rad=0.11, mat_i=1)
        _add_arch_tube(chords_w[s], chords_top[s + 1], rad=0.09, mat_i=1)
        _add_arch_tube(chords_e[s], chords_top[s + 1], rad=0.09, mat_i=1)

    # Clean granite abutment plinths inside East Wing envelope at South & North footings
    for s_end in (0, arch_steps):
        ret_ab = _bm_env.ops.create_cube(
            bm_ar, size=1.0,
            matrix=mathutils.Matrix.Translation((chords_top[s_end][0], chords_top[s_end][1], 0.65)) @ mathutils.Matrix.Diagonal((arch_w + 1.2, 2.8, 1.3, 1.0)),
        )
        vsab = set(ret_ab["verts"])
        for fc in bm_ar.faces:
            if all(vv in vsab for vv in fc.verts):
                fc.material_index = 0

    _bm_env.ops.recalc_face_normals(bm_ar, faces=bm_ar.faces)
    ar_mesh = bpy.data.meshes.new("Mesh_Lakhta_Grand_Entrance_Arch")
    bm_ar.to_mesh(ar_mesh); bm_ar.free()
    for m_ar in (mat_podium, mat_mullion, mat_atrium_glass):
        if m_ar:
            ar_mesh.materials.append(m_ar)
    arch_obj = bpy.data.objects.new("Lakhta_Grand_Entrance_Arch", ar_mesh)
    col_podium.objects.link(arch_obj)
    arch_obj["stage"] = 2

    # 8. Authentic Public Waterfront & Promenade Architecture (Active Stage 3+)
    col_prom = get_or_create_collection("Lakhta_Promenade_Public", col)

    # 8A. Concave Stepped Open-Air Amphitheater + Stepped Granite Side Transition Wings
    bm_am = _bm_env.new()
    am_cx, am_cy = -12.0, -106.0
    n_arc = 36
    stage_pts = [bm_am.verts.new((am_cx + 18.0 * math.cos(math.radians(a)), am_cy - 18.0 + 18.0 * math.sin(math.radians(a)), 0.16))
                 for a in [180.0 * k / n_arc for k in range(n_arc + 1)]]
    st_center = bm_am.verts.new((am_cx, am_cy - 18.0, 0.16))
    for k in range(n_arc):
        f_st = bm_am.faces.new((st_center, stage_pts[k], stage_pts[k + 1]))
        f_st.material_index = 0

    bm_amb = _bm_env.new()

    def _set_bm_mat(verts_seq, mat_i):
        vset = set(verts_seq)
        for fc in {ff for vv in vset for ff in vv.link_faces}:
            if all(vv in vset for vv in fc.verts):
                fc.material_index = mat_i

    for tier in range(10):
        r0 = 20.0 + tier * 2.2
        r1 = r0 + 2.16
        r_rec = r0 + 0.04  # Crisp 4cm shadow-reveal recessed riser under granite overhang nosing (ref_g_01)
        zt = 0.25 + tier * 0.55
        zb = max(0.0, zt - 0.55)
        z_nose = max(zb + 0.04, zt - 0.075)
        for k in range(n_arc):
            a0 = math.radians(18.0 + 144.0 * (k / n_arc))
            a1 = math.radians(18.0 + 144.0 * ((k + 1) / n_arc))
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            # Dark recessed riser face + overhanging honed granite nosing lip + top tread deck
            pr0 = bm_am.verts.new((am_cx + r_rec * c0, am_cy + r_rec * s0, zb))
            pr1 = bm_am.verts.new((am_cx + r_rec * c1, am_cy + r_rec * s1, zb))
            pr2 = bm_am.verts.new((am_cx + r_rec * c1, am_cy + r_rec * s1, z_nose))
            pr3 = bm_am.verts.new((am_cx + r_rec * c0, am_cy + r_rec * s0, z_nose))
            pn0 = bm_am.verts.new((am_cx + r0 * c0, am_cy + r0 * s0, z_nose))
            pn1 = bm_am.verts.new((am_cx + r0 * c1, am_cy + r0 * s1, z_nose))
            pt0 = bm_am.verts.new((am_cx + r0 * c0, am_cy + r0 * s0, zt))
            pt1 = bm_am.verts.new((am_cx + r0 * c1, am_cy + r0 * s1, zt))
            pd0 = bm_am.verts.new((am_cx + r1 * c0, am_cy + r1 * s0, zt))
            pd1 = bm_am.verts.new((am_cx + r1 * c1, am_cy + r1 * s1, zt))
            f_ris = bm_am.faces.new((pr0, pr1, pr2, pr3)); f_ris.material_index = 1
            f_und = bm_am.faces.new((pr3, pr2, pn1, pn0)); f_und.material_index = 1
            f_nos = bm_am.faces.new((pn0, pn1, pt1, pt0)); f_nos.material_index = 0
            f_trd = bm_am.faces.new((pt0, pt1, pd1, pd0)); f_trd.material_index = 0

            # Multi-slat warm Nordic timber deck benches on dark steel support brackets (ref_g_01)
            if k % 4 != 2:
                am_mid = 0.5 * (a0 + a1)
                cm, sm = math.cos(am_mid), math.sin(am_mid)
                arc_len = (r0 + 0.52) * abs(a1 - a0)
                rot_b = mathutils.Matrix.Rotation(am_mid + math.pi * 0.5, 4, 'Z')
                # 4 spaced warm timber deck slats across bench depth (r0+0.20..r0+0.80, zt+0.42m)
                for islat in range(4):
                    rs = r0 + 0.24 + islat * 0.16
                    ret_sl = _bm_env.ops.create_cube(
                        bm_amb, size=1.0,
                        matrix=mathutils.Matrix.Translation((am_cx + rs * cm, am_cy + rs * sm, zt + 0.42))
                        @ rot_b @ mathutils.Matrix.Diagonal((arc_len - 0.03, 0.13, 0.055, 1.0)),
                    )
                    _set_bm_mat(ret_sl["verts"], 0)
                # Sloped timber backrest slats on alternate upper tiers (tiers 2, 5, 8)
                if tier in (2, 5, 8):
                    for ibk in range(2):
                        rb_k = r0 + 0.84 + ibk * 0.04
                        zb_k = zt + 0.60 + ibk * 0.16
                        ret_bk = _bm_env.ops.create_cube(
                            bm_amb, size=1.0,
                            matrix=mathutils.Matrix.Translation((am_cx + rb_k * cm, am_cy + rb_k * sm, zb_k))
                            @ rot_b @ mathutils.Matrix.Rotation(math.radians(-14.0), 4, 'X')
                            @ mathutils.Matrix.Diagonal((arc_len - 0.03, 0.045, 0.125, 1.0)),
                        )
                        _set_bm_mat(ret_bk["verts"], 0)
                # Dark-steel cantilevered support legs anchored cleanly on granite tread
                for f_leg in (-0.34, +0.34):
                    al_g = a0 + (0.5 + f_leg) * (a1 - a0)
                    rot_lg = mathutils.Matrix.Rotation(al_g + math.pi * 0.5, 4, 'Z')
                    ret_lg = _bm_env.ops.create_cube(
                        bm_amb, size=1.0,
                        matrix=mathutils.Matrix.Translation((am_cx + (r0 + 0.50) * math.cos(al_g), am_cy + (r0 + 0.50) * math.sin(al_g), zt + 0.20))
                        @ rot_lg @ mathutils.Matrix.Diagonal((0.06, 0.58, 0.40, 1.0)),
                    )
                    _set_bm_mat(ret_lg["verts"], 1)

        # Stepped granite flank transition wings tapering smoothly down to plaza level
        for a_start, a_end in ((2.0, 18.0), (162.0, 178.0)):
            for sk in range(4):
                t0_f = sk / 4.0
                t1_f = (sk + 1) / 4.0
                a0_w = math.radians(a_start + t0_f * (a_end - a_start))
                a1_w = math.radians(a_start + t1_f * (a_end - a_start))
                w_scale0 = t0_f if a_start < 90.0 else (1.0 - t0_f)
                w_scale1 = t1_f if a_start < 90.0 else (1.0 - t1_f)
                z0_w = 0.04 + (zt - 0.04) * w_scale0
                z1_w = 0.04 + (zt - 0.04) * w_scale1
                q0 = bm_am.verts.new((am_cx + r0 * math.cos(a0_w), am_cy + r0 * math.sin(a0_w), 0.02))
                q1 = bm_am.verts.new((am_cx + r0 * math.cos(a1_w), am_cy + r0 * math.sin(a1_w), 0.02))
                q2 = bm_am.verts.new((am_cx + r0 * math.cos(a1_w), am_cy + r0 * math.sin(a1_w), z1_w))
                q3 = bm_am.verts.new((am_cx + r0 * math.cos(a0_w), am_cy + r0 * math.sin(a0_w), z0_w))
                q4 = bm_am.verts.new((am_cx + r1 * math.cos(a1_w), am_cy + r1 * math.sin(a1_w), z1_w))
                q5 = bm_am.verts.new((am_cx + r1 * math.cos(a0_w), am_cy + r1 * math.sin(a0_w), z0_w))
                bm_am.faces.new((q0, q1, q2, q3)).material_index = 0
                bm_am.faces.new((q3, q2, q4, q5)).material_index = 0

    _bm_env.ops.recalc_face_normals(bm_am, faces=bm_am.faces)
    am_mesh = bpy.data.meshes.new("Mesh_Lakhta_Amphitheater")
    bm_am.to_mesh(am_mesh); bm_am.free()
    for m_am in (mat_granite, mat_mullion):
        if m_am:
            am_mesh.materials.append(m_am)
    am_obj = bpy.data.objects.new("Lakhta_Promenade_Amphitheater", am_mesh)
    col_prom.objects.link(am_obj); am_obj["stage"] = 3

    _bm_env.ops.recalc_face_normals(bm_amb, faces=bm_amb.faces)
    amb_mesh = bpy.data.meshes.new("Mesh_Lakhta_Amphitheater_Timber_Benches")
    bm_amb.to_mesh(amb_mesh); bm_amb.free()
    for m_amb in (mat_wood, mat_mullion):
        if m_amb:
            amb_mesh.materials.append(m_amb)
    am_bench_obj = bpy.data.objects.new("Lakhta_Amphitheater_Timber_Benches", amb_mesh)
    col_prom.objects.link(am_bench_obj); am_bench_obj["stage"] = 3

    # 8B. Promenade Curbed & Mounded Park Lawns (strictly outside cape_southbound roads X=124..197 & Diagonal Plaza X=112..170, Y=-55..+25)
    lawn_polys = [
        [(+168.0, -142.0), (+196.0, -134.0), (+194.0, -84.0), (+172.0, -84.0)],
        [(-315.0, -110.0), (-255.0, -110.0), (-255.0, -76.0), (-315.0, -76.0)],
    ]
    bm_lw = _bm_env.new()
    for lp in lawn_polys:
        cx_l = sum(p[0] for p in lp) / len(lp)
        cy_l = sum(p[1] for p in lp) / len(lp)
        v_ctr = bm_lw.verts.new((cx_l, cy_l, 0.52))
        v_ring_in = [bm_lw.verts.new((px, py, 0.18)) for px, py in lp]
        # Mounded lawn triangles (slot 0 = promenade_lawn)
        for idx_l in range(len(lp)):
            in_l = (idx_l + 1) % len(lp)
            f_lt = bm_lw.faces.new((v_ring_in[idx_l], v_ring_in[in_l], v_ctr))
            f_lt.material_index = 0
            f_lt.smooth = True
        # Continuous 0.18m-tall granite planter curb around each berm (slot 1 = promenade_granite)
        for idx_l in range(len(lp)):
            in_l = (idx_l + 1) % len(lp)
            ax_l, ay_l = lp[idx_l]
            bx_l, by_l = lp[in_l]
            dx_l, dy_l = bx_l - ax_l, by_l - ay_l
            ln_l = max(0.1, math.hypot(dx_l, dy_l))
            ret_cb = _bm_env.ops.create_cube(
                bm_lw, size=1.0,
                matrix=mathutils.Matrix.Translation(((ax_l + bx_l) * 0.5, (ay_l + by_l) * 0.5, 0.12))
                @ mathutils.Matrix.Rotation(math.atan2(dy_l, dx_l), 4, 'Z')
                @ mathutils.Matrix.Diagonal((ln_l + 0.18, 0.24, 0.22, 1.0)),
            )
            vsc = set(ret_cb["verts"])
            for fc in bm_lw.faces:
                if all(vv in vsc for vv in fc.verts):
                    fc.material_index = 1

    _bm_env.ops.recalc_face_normals(bm_lw, faces=bm_lw.faces)
    lw_mesh = bpy.data.meshes.new("Mesh_Lakhta_Promenade_Park_Lawns")
    bm_lw.to_mesh(lw_mesh); bm_lw.free()
    if mat_lawn:
        lw_mesh.materials.append(mat_lawn)
    if mat_granite:
        lw_mesh.materials.append(mat_granite)
    lawn_obj = bpy.data.objects.new("Lakhta_Promenade_Park_Lawns", lw_mesh)
    col_prom.objects.link(lawn_obj); lawn_obj["stage"] = 3

    # 8C. Flush Granite Reflecting Fountain Channel "Reka" + Harbor Basket Swings + "Pero" Mirror Feather + Chapel
    bm_pr = _bm_env.new()
    # Fountain "Reka" granite basin curb & reflective water tray strictly inside South promenade (Y=-124..-121m, X=+38..+102m)
    _bm_env.ops.create_cube(bm_pr, size=1.0, matrix=mathutils.Matrix.Translation((70.0, -122.5, 0.05)) @ mathutils.Matrix.Diagonal((64.0, 3.6, 0.10, 1.0)))
    ret_rw = _bm_env.ops.create_cube(bm_pr, size=1.0, matrix=mathutils.Matrix.Translation((70.0, -122.5, 0.08)) @ mathutils.Matrix.Diagonal((63.2, 2.8, 0.06, 1.0)))
    vsrw = set(ret_rw["verts"])
    for fc in bm_pr.faces:
        if all(vv in vsrw for vv in fc.verts):
            fc.material_index = 1
    # 4 Pairs of Angled Dark-Steel A-Frame Coastal Promenade Swings ("качели", e1b1b081.jpg match!) at X=-184..-148, Y=-114
    def _set_bm_pr_mat(verts_seq, mat_i):
        vset = set(verts_seq)
        for fc in {ff for vv in vset for ff in vv.link_faces}:
            if all(vv in vset for vv in fc.verts):
                fc.material_index = mat_i

    for sw_i in range(4):
        sx = -184.0 + sw_i * 10.5
        sy = -114.0
        # Front & back splayed A-frame dark-steel legs w/ grounded base flanges & apex gusset brackets (slot 2=mullion, slot 4=stainless)
        for end_dx in (0.0, 5.2):
            for splay_dy in (-1.65, +1.65):
                p_bot = mathutils.Vector((sx + end_dx, sy + splay_dy, 0.04))
                p_top = mathutils.Vector((sx + end_dx, sy, 4.65))
                d_leg = p_top - p_bot
                rot_leg = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(d_leg.normalized()).to_matrix().to_4x4()
                ret_leg = _bm_env.ops.create_cube(
                    bm_pr, size=1.0,
                    matrix=mathutils.Matrix.Translation(0.5 * (p_bot + p_top)) @ rot_leg @ mathutils.Matrix.Diagonal((0.17, 0.21, d_leg.length, 1.0)),
                )
                _set_bm_pr_mat(ret_leg["verts"], 2)
                # Bolted steel base flange plate flush on promenade deck
                ret_fl = _bm_env.ops.create_cube(
                    bm_pr, size=1.0,
                    matrix=mathutils.Matrix.Translation((sx + end_dx, sy + splay_dy, 0.035)) @ mathutils.Matrix.Diagonal((0.36, 0.40, 0.07, 1.0)),
                )
                _set_bm_pr_mat(ret_fl["verts"], 4)
            # Horizontal A-frame bracing strut at Z=3.85m + steel apex gusset collar
            ret_br = _bm_env.ops.create_cube(
                bm_pr, size=1.0,
                matrix=mathutils.Matrix.Translation((sx + end_dx, sy, 3.85)) @ mathutils.Matrix.Diagonal((0.12, 0.72, 0.10, 1.0)),
            )
            _set_bm_pr_mat(ret_br["verts"], 2)
            ret_gx = _bm_env.ops.create_cube(
                bm_pr, size=1.0,
                matrix=mathutils.Matrix.Translation((sx + end_dx, sy, 4.66)) @ mathutils.Matrix.Diagonal((0.28, 0.34, 0.34, 1.0)),
            )
            _set_bm_pr_mat(ret_gx["verts"], 4)
        # Heavy dark steel main beam + brushed-stainless tubular pivot crossbar (Z=4.68m / 4.46m)
        ret_beam = _bm_env.ops.create_cube(
            bm_pr, size=1.0,
            matrix=mathutils.Matrix.Translation((sx + 2.6, sy, 4.68)) @ mathutils.Matrix.Diagonal((5.85, 0.24, 0.26, 1.0)),
        )
        _set_bm_pr_mat(ret_beam["verts"], 2)
        ret_bar = _bm_env.ops.create_cone(
            bm_pr, cap_ends=True, segments=12, radius1=0.055, radius2=0.055, depth=5.2,
            matrix=mathutils.Matrix.Translation((sx + 2.6, sy, 4.46)) @ mathutils.Matrix.Rotation(math.pi * 0.5, 4, 'Y'),
        )
        _set_bm_pr_mat(ret_bar["verts"], 4)
        # V-splayed brushed-steel suspension rods + clevis collars + dark-steel C-frame bench ribs
        for cab_dx in (1.35, 3.85):
            ret_cl = _bm_env.ops.create_cone(
                bm_pr, cap_ends=True, segments=10, radius1=0.085, radius2=0.085, depth=0.14,
                matrix=mathutils.Matrix.Translation((sx + cab_dx, sy, 4.46)) @ mathutils.Matrix.Rotation(math.pi * 0.5, 4, 'Y'),
            )
            _set_bm_pr_mat(ret_cl["verts"], 4)
            for s_rod_y, z_rod_b in ((-0.46, 0.88), (+0.52, 1.48)):
                p_rt = mathutils.Vector((sx + cab_dx, sy, 4.46))
                p_rb = mathutils.Vector((sx + cab_dx, sy + s_rod_y, z_rod_b))
                dv_r = p_rt - p_rb
                rot_r = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(dv_r.normalized()).to_matrix().to_4x4()
                ret_rd = _bm_env.ops.create_cone(
                    bm_pr, cap_ends=True, segments=8, radius1=0.018, radius2=0.018, depth=dv_r.length,
                    matrix=mathutils.Matrix.Translation(0.5 * (p_rt + p_rb)) @ rot_r,
                )
                _set_bm_pr_mat(ret_rd["verts"], 4)
            # Curved dark-steel bench carrier C-rib + armrest
            ret_cr = _bm_env.ops.create_cube(
                bm_pr, size=1.0,
                matrix=mathutils.Matrix.Translation((sx + cab_dx, sy + 0.02, 0.82)) @ mathutils.Matrix.Diagonal((0.07, 1.08, 0.08, 1.0)),
            )
            _set_bm_pr_mat(ret_cr["verts"], 2)
            ret_cbk = _bm_env.ops.create_cube(
                bm_pr, size=1.0,
                matrix=mathutils.Matrix.Translation((sx + cab_dx, sy + 0.54, 1.18))
                @ mathutils.Matrix.Rotation(math.radians(-18.0), 4, 'X')
                @ mathutils.Matrix.Diagonal((0.07, 0.08, 0.72, 1.0)),
            )
            _set_bm_pr_mat(ret_cbk["verts"], 2)
        # Contoured multi-slat warm timber boat-bench seat (6 spaced curved slats) + 4-slat ergonomic backrest (slot 3=wood)
        for is_s in range(6):
            sy_sl = sy - 0.44 + is_s * 0.175
            sz_sl = 0.87 + 0.03 * ((is_s - 2.5) / 2.5) ** 2
            ret_sl = _bm_env.ops.create_cube(
                bm_pr, size=1.0,
                matrix=mathutils.Matrix.Translation((sx + 2.6, sy_sl, sz_sl)) @ mathutils.Matrix.Diagonal((2.92, 0.135, 0.045, 1.0)),
            )
            _set_bm_pr_mat(ret_sl["verts"], 3)
        for is_b in range(4):
            sb_y = sy + 0.45 + is_b * 0.055
            sb_z = 1.02 + is_b * 0.155
            ret_sb = _bm_env.ops.create_cube(
                bm_pr, size=1.0,
                matrix=mathutils.Matrix.Translation((sx + 2.6, sb_y, sb_z))
                @ mathutils.Matrix.Rotation(math.radians(-18.0), 4, 'X')
                @ mathutils.Matrix.Diagonal((2.92, 0.045, 0.115, 1.0)),
            )
            _set_bm_pr_mat(ret_sb["verts"], 3)
        # Grounded timber-and-steel perimeter safety guardrail enclosure w/ anchored steel stanchions (ZERO floating planks!)
        for ry_off in (-2.25, +2.25):
            for rz_bar in (0.44, 0.74):
                ret_rg = _bm_env.ops.create_cube(
                    bm_pr, size=1.0,
                    matrix=mathutils.Matrix.Translation((sx + 2.6, sy + ry_off, rz_bar)) @ mathutils.Matrix.Diagonal((5.75, 0.09, 0.095, 1.0)),
                )
                _set_bm_pr_mat(ret_rg["verts"], 3)
            for px_r in (0.0, 1.9, 3.3, 5.2):
                ret_pst = _bm_env.ops.create_cube(
                    bm_pr, size=1.0,
                    matrix=mathutils.Matrix.Translation((sx + px_r, sy + ry_off, 0.40)) @ mathutils.Matrix.Diagonal((0.075, 0.075, 0.80, 1.0)),
                )
                _set_bm_pr_mat(ret_pst["verts"], 2)
    _bm_env.ops.recalc_face_normals(bm_pr, faces=bm_pr.faces)
    pr_mesh = bpy.data.meshes.new("Mesh_Promenade_Furniture")
    bm_pr.to_mesh(pr_mesh); bm_pr.free()
    for m_pr in (mat_granite, mat_water, mat_mullion, mat_wood, mat_stainless):
        if m_pr:
            pr_mesh.materials.append(m_pr)
    prom_obj = bpy.data.objects.new("Lakhta_Promenade_Fountain_And_Swings", pr_mesh)
    col_prom.objects.link(prom_obj); prom_obj["stage"] = 3

    # "Pero" Sculptural Mirrored Stainless Feather Sculpture at Eastern Cape Point (188, -148)
    # Smooth S-curved twisted airfoil blade lofted across 36 smooth cross-sections rising from a bevelled granite plinth
    bm_fe = _bm_env.new()
    fe_cx, fe_cy = 188.0, -148.0
    # Bevelled circular granite plinth (slot 1)
    ret_fpl = _bm_env.ops.create_cone(
        bm_fe, cap_ends=True, segments=28, radius1=2.15, radius2=1.85, depth=0.45,
        matrix=mathutils.Matrix.Translation((fe_cx, fe_cy, 0.225)),
    )
    vs_fpl = set(ret_fpl["verts"])
    for fc in {ff for vv in vs_fpl for ff in vv.link_faces}:
        if all(vv in vs_fpl for vv in fc.verts):
            fc.material_index = 1
    # Smooth twisted feather blade (Z=0.40..15.8m, 36 vertical rings x 24 radial segments, slot 0 = mat_mirror, smooth=True)
    n_fe_z, n_fe_r = 36, 24
    fe_rings = []
    for iz in range(n_fe_z + 1):
        fz = iz / n_fe_z
        zz = 0.40 + fz * 15.4
        # Elegant feather chord envelope: narrow stem -> full graceful belly (fz~0.38) -> razor-crisp tapered tip
        chord_a = 0.22 + 1.48 * (math.sin(math.pi * (fz ** 0.78)) ** 0.85) * (1.0 - 0.15 * fz)
        thick_b = 0.14 + 0.34 * math.sin(math.pi * (fz ** 0.72)) * (1.0 - 0.45 * fz)
        if iz == n_fe_z:
            chord_a, thick_b = 0.03, 0.015
        # Graceful S-curve spine sweep + 78-degree helical sculptural twist
        sx_sp = 0.85 * math.sin(math.pi * 1.15 * fz)
        sy_sp = 0.45 * math.sin(math.pi * 0.85 * fz)
        tw_ang = math.radians(-20.0 + 78.0 * fz)
        ct, st = math.cos(tw_ang), math.sin(tw_ang)
        ring_v = []
        for ir in range(n_fe_r):
            phi = 2.0 * math.pi * (ir / n_fe_r)
            # Crisp lenticular/airfoil feather section with subtle central quill ridge
            lx = chord_a * math.cos(phi)
            ly = thick_b * (math.sin(phi) * (0.72 + 0.28 * abs(math.sin(phi))))
            wx = fe_cx + sx_sp + lx * ct - ly * st
            wy = fe_cy + sy_sp + lx * st + ly * ct
            ring_v.append(bm_fe.verts.new((wx, wy, zz)))
        fe_rings.append(ring_v)
    for iz in range(n_fe_z):
        ra, rb = fe_rings[iz], fe_rings[iz + 1]
        for ir in range(n_fe_r):
            irn = (ir + 1) % n_fe_r
            f_bl = bm_fe.faces.new((ra[ir], ra[irn], rb[irn], rb[ir]))
            f_bl.material_index = 0
            f_bl.smooth = True
    f_ftip = bm_fe.faces.new(fe_rings[-1]); f_ftip.material_index = 0; f_ftip.smooth = True
    _bm_env.ops.recalc_face_normals(bm_fe, faces=bm_fe.faces)
    fe_mesh = bpy.data.meshes.new("Mesh_Feather_And_Chapel")
    bm_fe.to_mesh(fe_mesh); bm_fe.free()
    for m_fe in (mat_mirror, mat_granite):
        if m_fe:
            fe_mesh.materials.append(m_fe)
    fe_obj = bpy.data.objects.new("Lakhta_Promenade_Feather_And_Chapel", fe_mesh)
    col_prom.objects.link(fe_obj); fe_obj["stage"] = 3

    # 8D. Clustered Triangular Plaza Prism Skylights, Linear Amphitheater Step Lights & Coastal Promenade Bollards
    mat_pl_warm = materials_dict.get("plaza_warm_led") if materials_dict else None
    mat_prom_blue = materials_dict.get("promenade_blue_led") if materials_dict else None
    mat_prism = (materials_dict.get("plaza_prism_skylight") if materials_dict else None) or mat_atrium_glass

    # Clustered 1.8-3.2m pitched triangular glass prism skylights on the granite plaza (Stage 3+)
    bm_pr_sk = _bm_env.new()
    prism_specs = [
        (-56.0, -56.0, 2.9, 0.85, 0.25),
        (-48.5, -62.0, 2.3, 0.70, 1.35),
        (-61.5, -63.0, 2.1, 0.65, 2.40),
        (+22.5, -72.0, 3.1, 0.90, 0.65),
        (+31.0, -64.5, 2.4, 0.72, 1.80),
        (+15.0, -66.0, 2.0, 0.62, 2.95),
    ]
    for px_s, py_s, rad_s, h_s, rot_s in prism_specs:
        pts_tri = [(px_s + rad_s * math.cos(rot_s + k * 2.094395), py_s + rad_s * math.sin(rot_s + k * 2.094395)) for k in range(3)]
        v_bot = [bm_pr_sk.verts.new((pt[0], pt[1], 0.04)) for pt in pts_tri]
        v_curb = [bm_pr_sk.verts.new((pt[0], pt[1], 0.20)) for pt in pts_tri]
        v_apex = bm_pr_sk.verts.new((px_s, py_s, 0.20 + h_s))
        for k in range(3):
            kn = (k + 1) % 3
            fc_c = bm_pr_sk.faces.new((v_bot[k], v_bot[kn], v_curb[kn], v_curb[k])); fc_c.material_index = 2
            fc_g = bm_pr_sk.faces.new((v_curb[k], v_curb[kn], v_apex)); fc_g.material_index = 0
            # Ridge mullion bar (slot 1)
            seg_r = v_apex.co - v_curb[k].co
            qr = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(seg_r.normalized()).to_matrix().to_4x4()
            ret_rm = _bm_env.ops.create_cube(
                bm_pr_sk, size=1.0,
                matrix=mathutils.Matrix.Translation(0.5 * (v_apex.co + v_curb[k].co)) @ qr @ mathutils.Matrix.Diagonal((0.08, 0.08, seg_r.length, 1.0)),
            )
            vsrm = set(ret_rm["verts"])
            for fc in bm_pr_sk.faces:
                if all(vv in vsrm for vv in fc.verts):
                    fc.material_index = 1

    _bm_env.ops.recalc_face_normals(bm_pr_sk, faces=bm_pr_sk.faces)
    pr_sk_mesh = bpy.data.meshes.new("Mesh_Lakhta_Plaza_Prism_Skylights")
    bm_pr_sk.to_mesh(pr_sk_mesh); bm_pr_sk.free()
    for m_ps in (mat_prism, mat_mullion, mat_granite):
        if m_ps:
            pr_sk_mesh.materials.append(m_ps)
    pr_sk_obj = bpy.data.objects.new("Lakhta_Plaza_Prism_Skylights", pr_sk_mesh)
    col_prom.objects.link(pr_sk_obj); pr_sk_obj["stage"] = 3

    # Subtle coastal bollards & continuous warm amphitheater step-riser accent strips (NO 4x7 floor grid!)
    bm_pl = _bm_env.new()
    for tier in (1, 3, 5, 7, 9):
        r_l = 20.0 + tier * 2.2 - 0.04
        z_l = 0.25 + tier * 0.55 - 0.06
        for k in range(14):
            a0 = math.radians(20.0 + 140.0 * (k / 14.0))
            a1 = math.radians(20.0 + 140.0 * ((k + 1) / 14.0))
            p0_l = mathutils.Vector((am_cx + r_l * math.cos(a0), am_cy + r_l * math.sin(a0), z_l))
            p1_l = mathutils.Vector((am_cx + r_l * math.cos(a1), am_cy + r_l * math.sin(a1), z_l))
            seg_l = p1_l - p0_l
            rot_l = mathutils.Vector((1.0, 0.0, 0.0)).rotation_difference(seg_l.normalized()).to_matrix().to_4x4()
            _bm_env.ops.create_cube(
                bm_pl, size=1.0,
                matrix=mathutils.Matrix.Translation(0.5 * (p0_l + p1_l)) @ rot_l @ mathutils.Matrix.Diagonal((seg_l.length + 0.04, 0.06, 0.05, 1.0)),
            )
    for ci in range(len(coast_pts) - 1):
        cx0, cy0 = coast_pts[ci]
        cx1, cy1 = coast_pts[ci + 1]
        for sub in range(6):
            st = (sub + 0.5) / 6.0
            px_l = cx0 + st * (cx1 - cx0)
            py_l = cy0 + st * (cy1 - cy0)
            _bm_env.ops.create_cube(
                bm_pl, size=1.0,
                matrix=mathutils.Matrix.Translation((px_l, py_l, 0.92)) @ mathutils.Matrix.Diagonal((0.36, 0.36, 0.14, 1.0)),
            )
    pl_l_mesh = bpy.data.meshes.new("Mesh_Lakhta_Plaza_Flush_Lights")
    bm_pl.to_mesh(pl_l_mesh); bm_pl.free()
    if mat_pl_warm:
        pl_l_mesh.materials.append(mat_pl_warm)
    pl_l_obj = bpy.data.objects.new("Lakhta_Plaza_Flush_Lights", pl_l_mesh)
    col_prom.objects.link(pl_l_obj); pl_l_obj["stage"] = 5

    # Warm Champagne-Gold Eaves Cornice LED Ribbons across East Pavilion overhang rim & MFB curved eaves
    bm_bc = _bm_env.new()

    def _add_cornice_seg(p0_v, p1_v, w_c=0.34, h_c=0.22):
        seg = mathutils.Vector(p1_v) - mathutils.Vector(p0_v)
        ln = seg.length
        if ln < 0.05:
            return
        mid = 0.5 * (mathutils.Vector(p0_v) + mathutils.Vector(p1_v))
        rot = mathutils.Vector((1.0, 0.0, 0.0)).rotation_difference(seg.normalized()).to_matrix().to_4x4()
        _bm_env.ops.create_cube(
            bm_bc, size=1.0,
            matrix=mathutils.Matrix.Translation(mid) @ rot @ mathutils.Matrix.Diagonal((ln + 0.14, w_c, h_c, 1.0)),
        )

    for s in range(ep_steps):
        t0_c = s / ep_steps
        t1_c = (s + 1) / ep_steps
        y0, xi0, xo0, _ = _ep_profile(t0_c)
        y1, xi1, xo1, _ = _ep_profile(t1_c)
        _, z_ot0, z_is0, z_rg0 = _ep_heights(t0_c)
        _, z_ot1, z_is1, z_rg1 = _ep_heights(t1_c)
        # Outer East Pavilion overhang eaves rim, inner tower-facing eaves rim, and asymmetric Kalzip roof ridge LED ribbon
        _add_cornice_seg((xo0 + 3.40, y0, z_ot0 - 0.08), (xo1 + 3.40, y1, z_ot1 - 0.08), w_c=0.34, h_c=0.20)
        _add_cornice_seg((xi0 - 1.90, y0, z_is0 + 0.55), (xi1 - 1.90, y1, z_is1 + 0.55), w_c=0.28, h_c=0.18)
        _add_cornice_seg((0.42 * (xi0 - 1.85) + 0.58 * (xo0 + 3.35), y0, z_rg0 + 0.04), (0.42 * (xi1 - 1.85) + 0.58 * (xo1 + 3.35), y1, z_rg1 + 0.04), w_c=0.32, h_c=0.20)

    # MFB South Wing & North Wing exact flush upper perimeter eaves & boomerang ridge LED lines
    for c_p0, c_p1 in mfb_cornice_edges:
        _add_cornice_seg(c_p0, c_p1, w_c=0.36, h_c=0.24)

    # Illuminated soffit perimeter strips under flush Tower Base Canopy (ang=-22°..+38°) & MFB South Plaza Prow (91a0a6b8.jpg)
    for ic in range(12):
        a0_l = math.radians(-22.0 + 60.0 * (ic / 12.0))
        a1_l = math.radians(-22.0 + 60.0 * ((ic + 1) / 12.0))
        d_p = 2.0 * math.pi / 5.0
        rt_l, rv_l = get_radii(5.4)
        th_l = get_twist_angle(5.4)
        r0_l = rv_l + (rt_l - rv_l) * _petal_profile_factor(((a0_l - th_l + d_p * 0.5) % d_p) - d_p * 0.5) + 1.55
        r1_l = rv_l + (rt_l - rv_l) * _petal_profile_factor(((a1_l - th_l + d_p * 0.5) % d_p) - d_p * 0.5) + 1.55
        _add_cornice_seg((r0_l * math.cos(a0_l), r0_l * math.sin(a0_l), 5.34), (r1_l * math.cos(a1_l), r1_l * math.sin(a1_l), 5.34), w_c=0.22, h_c=0.12)
    _add_cornice_seg((-154.0, -46.0, 5.48), (-70.0, -66.8, 5.48), w_c=0.34, h_c=0.16)

    bc_mesh = bpy.data.meshes.new("Mesh_Lakhta_Podium_Blue_Cornice")
    bm_bc.to_mesh(bc_mesh); bm_bc.free()
    if mat_prom_blue:
        bc_mesh.materials.append(mat_prom_blue)
    bc_obj = bpy.data.objects.new("Lakhta_Podium_Blue_Cornice_Lights", bc_mesh)
    col_podium.objects.link(bc_obj); bc_obj["stage"] = 5

    # 8E. Slender Tapered Steel Plaza Light Masts (4759edb0.jpg match)
    bm_lm = _bm_env.new()
    mast_coords = [
        (120.5, -39.0), (120.5, +24.0), (120.5, +42.0),
        (-225.0, -102.0), (-190.0, -102.0), (-145.0, -102.0), (-100.0, -102.0),
    ]
    for mx_p, my_p in mast_coords:
        ret_pl_b = _bm_env.ops.create_cone(
            bm_lm, cap_ends=True, segments=12, radius1=0.20, radius2=0.12, depth=9.2,
            matrix=mathutils.Matrix.Translation((mx_p, my_p, 4.6)),
        )
        vsm_b = set(ret_pl_b["verts"])
        for fc in {ff for vv in vsm_b for ff in vv.link_faces}:
            if all(vv in vsm_b for vv in fc.verts):
                fc.material_index = 0
        ret_pl_g = _bm_env.ops.create_cone(
            bm_lm, cap_ends=True, segments=12, radius1=0.12, radius2=0.10, depth=2.3,
            matrix=mathutils.Matrix.Translation((mx_p, my_p, 10.35)),
        )
        vsm_g = set(ret_pl_g["verts"])
        for fc in {ff for vv in vsm_g for ff in vv.link_faces}:
            if all(vv in vsm_g for vv in fc.verts):
                fc.material_index = 1
        ret_pl_c = _bm_env.ops.create_cone(
            bm_lm, cap_ends=True, segments=8, radius1=0.055, radius2=0.045, depth=2.15,
            matrix=mathutils.Matrix.Translation((mx_p, my_p, 10.35)),
        )
        vsm_c = set(ret_pl_c["verts"])
        for fc in {ff for vv in vsm_c for ff in vv.link_faces}:
            if all(vv in vsm_c for vv in fc.verts):
                fc.material_index = 2
    _bm_env.ops.recalc_face_normals(bm_lm, faces=bm_lm.faces)
    lm_mesh = bpy.data.meshes.new("Mesh_Lakhta_Plaza_Light_Masts")
    bm_lm.to_mesh(lm_mesh); bm_lm.free()
    for m_lm in (mat_stainless, mat_atrium_glass, mat_passage_led):
        if m_lm:
            lm_mesh.materials.append(m_lm)
    masts_obj = bpy.data.objects.new("Lakhta_Plaza_Light_Masts", lm_mesh)
    col_prom.objects.link(masts_obj); masts_obj["stage"] = 3

    # 8F. Smooth Sculpted Wave Retaining Wall + Architectural SW Waterfront Glazed Café/Gallery Pavilion (ref_g_01, ref_g_02, 5df66e60.jpg)
    mat_pav_warm_led = bpy.data.materials.get("Mat_Lakhta_Pavilion_Warm_LED")
    if mat_pav_warm_led is None:
        mat_pav_warm_led = bpy.data.materials.new("Mat_Lakhta_Pavilion_Warm_LED")
        mat_pav_warm_led.use_nodes = True
        bsdf_pw = mat_pav_warm_led.node_tree.nodes.get("Principled BSDF")
        if bsdf_pw:
            bsdf_pw.inputs["Base Color"].default_value = (1.0, 0.92, 0.78, 1.0)
            if "Emission Color" in bsdf_pw.inputs:
                bsdf_pw.inputs["Emission Color"].default_value = (1.0, 0.84, 0.56, 1.0)
            if "Emission Strength" in bsdf_pw.inputs:
                em_inp = bsdf_pw.inputs["Emission Strength"]
                em_inp.default_value = 3.2
                em_inp.keyframe_insert(data_path="default_value", frame=1)
                em_inp.keyframe_insert(data_path="default_value", frame=1240)
                em_inp.default_value = 11.5
                em_inp.keyframe_insert(data_path="default_value", frame=1380)
                em_inp.keyframe_insert(data_path="default_value", frame=1440)

    bm_ww = _bm_env.new()

    def _set_bm_ww_mat(verts_seq, mat_i):
        vset = set(verts_seq)
        for fc in {ff for vv in vset for ff in vv.link_faces}:
            if all(vv in vset for vv in fc.verts):
                fc.material_index = mat_i

    # 1) Smooth Continuous Lofted Sinusoidal Concrete Wave Retaining Wall (X=-252..-92, Y=-87.6..-84.8, zero blocky steps!)
    n_ww = 80
    x_ww0, x_ww1 = -252.0, -92.0
    dx_ww = (x_ww1 - x_ww0) / n_ww
    ww_rings = []
    for iww in range(n_ww + 1):
        xw = x_ww0 + iww * dx_ww
        zw = 2.45 + 1.15 * math.sin(2.0 * math.pi * (xw - x_ww0) / 36.0)
        # Bevelled top coping profile (y=-87.6 South face -> -84.8 North face)
        v_sb = bm_ww.verts.new((xw, -87.60, 0.02))
        v_st = bm_ww.verts.new((xw, -87.60, zw - 0.12))
        v_sc = bm_ww.verts.new((xw, -87.48, zw))
        v_nc = bm_ww.verts.new((xw, -84.92, zw))
        v_nt = bm_ww.verts.new((xw, -84.80, zw - 0.12))
        v_nb = bm_ww.verts.new((xw, -84.80, 0.02))
        ww_rings.append((v_sb, v_st, v_sc, v_nc, v_nt, v_nb))
    for iww in range(n_ww):
        ra, rb = ww_rings[iww], ww_rings[iww + 1]
        for jw in range(5):
            f_w = bm_ww.faces.new((ra[jw], rb[jw], rb[jw + 1], ra[jw + 1]))
            f_w.material_index = 6 if jw in (1, 2, 3) else 0
            f_w.smooth = True
    bm_ww.faces.new((ww_rings[0][0], ww_rings[0][1], ww_rings[0][2], ww_rings[0][3], ww_rings[0][4], ww_rings[0][5])).material_index = 0
    bm_ww.faces.new((ww_rings[-1][5], ww_rings[-1][4], ww_rings[-1][3], ww_rings[-1][2], ww_rings[-1][1], ww_rings[-1][0])).material_index = 0
    # Crisp horizontal architectural shadow-relief ribs flowing cleanly along South wave face (Y=-87.65)
    for iww in range(n_ww):
        xa_w = x_ww0 + iww * dx_ww
        xb_w = xa_w + dx_ww
        zm_w = 2.45 + 1.15 * math.sin(2.0 * math.pi * (0.5 * (xa_w + xb_w) - x_ww0) / 36.0)
        for z_rib in (0.68, 1.32, 1.96):
            if z_rib < zm_w - 0.30:
                ret_wr = _bm_env.ops.create_cube(
                    bm_ww, size=1.0,
                    matrix=mathutils.Matrix.Translation((0.5 * (xa_w + xb_w), -87.64, z_rib))
                    @ mathutils.Matrix.Diagonal((dx_ww + 0.02, 0.10, 0.075, 1.0)),
                )
                _set_bm_ww_mat(ret_wr["verts"], 1)

    # 2) Flagship Architectural SW Waterfront Glazed Café/Gallery Pavilion (X=-268..-242, Y=-75.4..-56.8, Z=0..9.85m)
    # Replaces monolithic dark box w/ panoramic floor-to-ceiling mullions on South/East/West, warm timber louver bays,
    # cantilevered chamfered metallic roof canopy w/ timber soffit & warm 3000K interior café ceiling + counter glow!
    pv_x0, pv_x1 = -268.0, -242.0
    pv_y0, pv_y1 = -75.0, -57.0
    pv_cx, pv_cy = 0.5 * (pv_x0 + pv_x1), 0.5 * (pv_y0 + pv_y1)
    # A) Raised honed granite plinth terrace (Z=0.0..0.42m) + East & South approach step (strictly north of Y=-76.0 lawn curb!)
    ret_pl0 = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx, pv_cy, 0.21)) @ mathutils.Matrix.Diagonal((26.6, 18.4, 0.42, 1.0)),
    )
    _set_bm_ww_mat(ret_pl0["verts"], 6)
    ret_pl1 = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx + 0.30, pv_cy - 0.15, 0.105)) @ mathutils.Matrix.Diagonal((27.4, 18.9, 0.21, 1.0)),
    )
    _set_bm_ww_mat(ret_pl1["verts"], 6)

    # B) Cantilevered chamfered brushed-titanium roof canopy & parapet (Z=8.35..9.85m) + warm recessed timber soffit slats
    # Main dark recessed shadow drip deck + projecting chamfered brushed-stainless fascia overhang (+2.2m South & East)
    ret_rf_in = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx + 0.5, pv_cy - 0.5, 9.25)) @ mathutils.Matrix.Diagonal((27.6, 19.6, 0.85, 1.0)),
    )
    _set_bm_ww_mat(ret_rf_in["verts"], 4)
    ret_rf_par = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx + 0.5, pv_cy - 0.5, 9.75)) @ mathutils.Matrix.Diagonal((27.2, 19.2, 0.20, 1.0)),
    )
    _set_bm_ww_mat(ret_rf_par["verts"], 1)
    # Chamfered metallic roof eaves trim + warm wood slatted soffit underside (Z=8.35..8.82m)
    ret_rf_tr = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx + 0.5, pv_cy - 0.5, 8.70)) @ mathutils.Matrix.Diagonal((28.2, 20.2, 0.28, 1.0)),
    )
    _set_bm_ww_mat(ret_rf_tr["verts"], 1)
    for is_sf in range(18):
        ys_sf = pv_y0 - 1.1 + is_sf * 1.10
        ret_sf = _bm_env.ops.create_cube(
            bm_ww, size=1.0,
            matrix=mathutils.Matrix.Translation((pv_cx + 0.5, ys_sf, 8.50)) @ mathutils.Matrix.Diagonal((27.8, 0.42, 0.08, 1.0)),
        )
        _set_bm_ww_mat(ret_sf["verts"], 3)

    # C) Structural Corner Steel Columns + Architectural Back Core Wall (North Y=-57.6 only, keeping South/East/West open glass!)
    for cx_col in (pv_x0 + 0.35, pv_x1 - 0.35):
        for cy_col in (pv_y0 + 0.35, pv_y1 - 0.35):
            ret_col = _bm_env.ops.create_cube(
                bm_ww, size=1.0,
                matrix=mathutils.Matrix.Translation((cx_col, cy_col, 4.42)) @ mathutils.Matrix.Diagonal((0.46, 0.46, 8.0, 1.0)),
            )
            _set_bm_ww_mat(ret_col["verts"], 1)
    ret_bw = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx, pv_y1 - 0.55, 4.42)) @ mathutils.Matrix.Diagonal((24.8, 0.70, 8.0, 1.0)),
    )
    _set_bm_ww_mat(ret_bw["verts"], 0)

    # D) Panoramic Dark-Mullioned Floor-to-Ceiling Curtain Glazing on South (Water-Facing), East (Promenade-Facing) & West Elevations
    # South curtain (Y=-74.6, X=-267.4..-242.6, 11 bays)
    ret_gl_s = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx, pv_y0 + 0.40, 4.42)) @ mathutils.Matrix.Diagonal((24.8, 0.06, 7.95, 1.0)),
    )
    _set_bm_ww_mat(ret_gl_s["verts"], 2)
    # East curtain (X=-242.4, Y=-74.6..-57.6, 8 bays — hero face seen directly in living_02!)
    ret_gl_e = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_x1 - 0.40, pv_cy, 4.42)) @ mathutils.Matrix.Diagonal((0.06, 17.0, 7.95, 1.0)),
    )
    _set_bm_ww_mat(ret_gl_e["verts"], 2)
    # West curtain (X=-267.6, Y=-74.6..-57.6, 8 bays)
    ret_gl_w = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_x0 + 0.40, pv_cy, 4.42)) @ mathutils.Matrix.Diagonal((0.06, 17.0, 7.95, 1.0)),
    )
    _set_bm_ww_mat(ret_gl_w["verts"], 2)

    # Vertical anodized dark mullions & horizontal transoms (Z=0.45, 3.15, 5.75, 8.35m) on South, East & West glazing
    for ix_m in range(12):
        xm = (pv_x0 + 0.40) + ix_m * (25.2 / 11.0)
        ret_ms = _bm_env.ops.create_cube(
            bm_ww, size=1.0,
            matrix=mathutils.Matrix.Translation((xm, pv_y0 + 0.36, 4.42)) @ mathutils.Matrix.Diagonal((0.12, 0.24, 7.98, 1.0)),
        )
        _set_bm_ww_mat(ret_ms["verts"], 1)
    for iy_m in range(9):
        ym = (pv_y0 + 0.40) + iy_m * (17.2 / 8.0)
        for xe_m in (pv_x1 - 0.36, pv_x0 + 0.36):
            ret_me = _bm_env.ops.create_cube(
                bm_ww, size=1.0,
                matrix=mathutils.Matrix.Translation((xe_m, ym, 4.42)) @ mathutils.Matrix.Diagonal((0.24, 0.12, 7.98, 1.0)),
            )
            _set_bm_ww_mat(ret_me["verts"], 1)
    for z_tr in (0.48, 3.15, 5.75, 8.35):
        ret_trs = _bm_env.ops.create_cube(
            bm_ww, size=1.0,
            matrix=mathutils.Matrix.Translation((pv_cx, pv_y0 + 0.36, z_tr)) @ mathutils.Matrix.Diagonal((25.2, 0.24, 0.14, 1.0)),
        )
        _set_bm_ww_mat(ret_trs["verts"], 1)
        for xe_m in (pv_x1 - 0.36, pv_x0 + 0.36):
            ret_tre = _bm_env.ops.create_cube(
                bm_ww, size=1.0,
                matrix=mathutils.Matrix.Translation((xe_m, pv_cy, z_tr)) @ mathutils.Matrix.Diagonal((0.24, 17.2, 0.14, 1.0)),
            )
            _set_bm_ww_mat(ret_tre["verts"], 1)

    # Recessed East & South Entrance Door Portal Frames w/ Brushed-Stainless Pull Handles
    for dx_p, dy_p, rot_p in ((pv_x1 - 0.32, pv_cy - 1.0, math.pi * 0.5), (pv_cx + 1.5, pv_y0 + 0.32, 0.0)):
        rot_dm = mathutils.Matrix.Rotation(rot_p, 4, 'Z')
        ret_dh = _bm_env.ops.create_cube(
            bm_ww, size=1.0,
            matrix=mathutils.Matrix.Translation((dx_p, dy_p, 2.95)) @ rot_dm @ mathutils.Matrix.Diagonal((2.8, 0.30, 0.16, 1.0)),
        )
        _set_bm_ww_mat(ret_dh["verts"], 4)
        for h_off in (-0.20, +0.20):
            hv = rot_dm @ mathutils.Vector((h_off, -0.14, 0.0))
            ret_hd = _bm_env.ops.create_cube(
                bm_ww, size=1.0,
                matrix=mathutils.Matrix.Translation((dx_p + hv.x, dy_p + hv.y, 1.50)) @ rot_dm @ mathutils.Matrix.Diagonal((0.04, 0.08, 1.10, 1.0)),
            )
            _set_bm_ww_mat(ret_hd["verts"], 4)

    # E) Warm Vertical Timber Louver Screen Bays (East-North corner Y=-63.5..-57.8 & South-West corner X=-267.4..-260.2)
    for il_e in range(14):
        yl_e = -63.4 + il_e * 0.42
        ret_le = _bm_env.ops.create_cube(
            bm_ww, size=1.0,
            matrix=mathutils.Matrix.Translation((pv_x1 - 0.14, yl_e, 4.42)) @ mathutils.Matrix.Diagonal((0.28, 0.075, 7.90, 1.0)),
        )
        _set_bm_ww_mat(ret_le["verts"], 3)
    for il_s in range(16):
        xl_s = -267.2 + il_s * 0.44
        ret_ls = _bm_env.ops.create_cube(
            bm_ww, size=1.0,
            matrix=mathutils.Matrix.Translation((xl_s, pv_y0 + 0.14, 4.42)) @ mathutils.Matrix.Diagonal((0.075, 0.28, 7.90, 1.0)),
        )
        _set_bm_ww_mat(ret_ls["verts"], 3)

    # F) Warm 3000K Architectural Interior Café / Gallery Volume (visible through panoramic glass in living_02 & dusk!)
    # Sculpted mezzanine gallery floor slab (Z=4.45m, rear half Y=-65..-58) + smoked glass mezzanine rail
    ret_mez = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx - 1.0, pv_y1 - 4.2, 4.45)) @ mathutils.Matrix.Diagonal((21.0, 6.8, 0.28, 1.0)),
    )
    _set_bm_ww_mat(ret_mez["verts"], 0)
    ret_mrl = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx - 1.0, pv_y1 - 7.55, 5.12)) @ mathutils.Matrix.Diagonal((21.0, 0.04, 1.05, 1.0)),
    )
    _set_bm_ww_mat(ret_mrl["verts"], 2)
    # Warm stone-and-timber café bar counter + warm under-counter LED strip + 3000K linear ceiling coves (slot 5)
    ret_bar_c = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx + 1.5, pv_y1 - 4.8, 0.98)) @ mathutils.Matrix.Diagonal((9.5, 1.25, 1.10, 1.0)),
    )
    _set_bm_ww_mat(ret_bar_c["verts"], 3)
    ret_bar_t = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx + 1.5, pv_y1 - 4.8, 1.56)) @ mathutils.Matrix.Diagonal((9.8, 1.45, 0.08, 1.0)),
    )
    _set_bm_ww_mat(ret_bar_t["verts"], 0)
    ret_bar_l = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx + 1.5, pv_y1 - 5.46, 1.44)) @ mathutils.Matrix.Diagonal((9.4, 0.06, 0.08, 1.0)),
    )
    _set_bm_ww_mat(ret_bar_l["verts"], 5)
    # 5 warm 3000K linear architectural ceiling light coves + warm mezzanine underside strip (visible cleanly from outside!)
    for icv in range(5):
        xcv = pv_x0 + 3.2 + icv * 4.8
        ret_cv = _bm_env.ops.create_cube(
            bm_ww, size=1.0,
            matrix=mathutils.Matrix.Translation((xcv, pv_cy, 8.22)) @ mathutils.Matrix.Diagonal((0.24, 15.2, 0.12, 1.0)),
        )
        _set_bm_ww_mat(ret_cv["verts"], 5)
    ret_mcv = _bm_env.ops.create_cube(
        bm_ww, size=1.0,
        matrix=mathutils.Matrix.Translation((pv_cx - 1.0, pv_y1 - 7.45, 4.30)) @ mathutils.Matrix.Diagonal((20.6, 0.14, 0.10, 1.0)),
    )
    _set_bm_ww_mat(ret_mcv["verts"], 5)

    _bm_env.ops.recalc_face_normals(bm_ww, faces=bm_ww.faces)
    ww_mesh = bpy.data.meshes.new("Mesh_Lakhta_Wave_Wall_And_Pavilion")
    bm_ww.to_mesh(ww_mesh); bm_ww.free()
    for m_ww in (mat_podium, mat_mullion, mat_atrium_glass, mat_wood, mat_stainless, mat_pav_warm_led, mat_granite):
        if m_ww:
            ww_mesh.materials.append(m_ww)
    wwp_obj = bpy.data.objects.new("Lakhta_Promenade_Wave_Wall_And_Pavilion", ww_mesh)
    col_prom.objects.link(wwp_obj); wwp_obj["stage"] = 3

    return {
        "water": water_obj,
        "ground": ground_obj,
        "pit_cap": pit_cap_obj,
        "embankment": emb_obj,
        "seawall_balustrade": bal_obj,
        "podium": podium_south,
        "podium_north": podium_north,
        "east_pavilion": east_pav_obj,
        "atrium": atrium_obj,
        "planetarium": pl_obj,
        "arch": arch_obj,
        "amphitheater": am_obj,
        "promenade": prom_obj,
        "prism_skylights": pr_sk_obj,
        "feather_chapel": fe_obj,
        "light_masts": masts_obj,
        "wave_wall_pavilion": wwp_obj,
        "construction_camp": camp_obj,
        "pumps": pumps_obj,
        "mainland": ground_obj,
        "podium_collection": col_podium
    }

# ==============================================================================
# MASTER GEOMETRY BUILDER
# ==============================================================================
def build_lakhta_geometry(materials_dict=None) -> dict:
    """
    Main entry point for building all Lakhta Center 3D procedural architecture.
    Returns a structured dictionary of all created objects and collections.
    """
    master_col = get_or_create_collection("Lakhta_Center_Master")
    
    foundation_dict = build_foundation_pit(master_col, materials_dict)
    core_dict = build_central_core(master_col, materials_dict)
    formwork_obj = build_climbing_formwork_rig(master_col, materials_dict)
    slab_objs = build_floor_slabs(master_col, materials_dict)
    column_objs = build_perimeter_columns(master_col, materials_dict)
    facade_dict = build_facade_glazing(master_col, materials_dict)
    outrigger_objs = build_outrigger_trusses(master_col, materials_dict)
    spire_dict = build_spire(master_col, materials_dict)
    
    # 4 Liebherr Cranes: 3 exterior 710 HC-L (K-1, K-2, K-3) + 1 internal 357 HC-L (K-4) inside central core shaft
    cranes = []
    crane_angles = [40.0, 160.0, 280.0]
    crane_dist = 16.5
    for idx, deg in enumerate(crane_angles):
        rad = math.radians(deg)
        cx = crane_dist * math.cos(rad)
        cy = crane_dist * math.sin(rad)
        crane = build_tower_crane(f"Lakhta_Crane_{idx+1}_Liebherr", (cx, cy, 0.0), master_col, materials_dict)
        cranes.append(crane)
        
    # Internal crane K-4 climbing inside the central elevator core shaft
    crane_k4 = build_tower_crane("Lakhta_Crane_4_Liebherr_Internal", (0.0, 0.0, 0.0), master_col, materials_dict)
    cranes.append(crane_k4)
        
    env_dict = build_environment(master_col, materials_dict)
    
    result = {
        "foundation": foundation_dict,
        "core": core_dict,
        "formwork": formwork_obj,
        "slabs": slab_objs,
        "columns": column_objs,
        "facade": facade_dict,
        "outriggers": outrigger_objs,
        "spire": spire_dict,
        "cranes": cranes,
        "environment": env_dict,
        "master_collection": master_col
    }
    
    return result

if __name__ == "__main__":
    import lakhta_materials
    mats = lakhta_materials.create_all_materials()
    geo = build_lakhta_geometry(mats)
    print("Successfully built Lakhta Center procedural architecture:")
    print(f" - Slabs: {len(geo['slabs'])}")
    print(f" - Columns: {len(geo['columns'])}")
    print(f" - Facade rings: {len(geo['facade']['facade_rings'])}")
    print(f" - LED ribs: {len(geo['facade']['led_ribs'])}")
    print(f" - Tower cranes: {len(geo['cranes'])}")
