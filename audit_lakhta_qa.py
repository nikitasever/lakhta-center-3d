"""
Lakhta Center - Automated Pre-Render QA Validator & Trajectory/Spire/Stage Audit
================================================================================
Permanent regression guard preventing past production issues from recurring:
1. Camera Trajectory Audit (frames 1..TOTAL_FRAMES):
   - No fast whip in seconds 5-8 (frames 120..200) or anywhere else.
   - Mid/close-range speed (r < 120m) <= 10.5 m/frame.
   - Angular whip <= 6.0 deg/frame.
   - Zero camera intersections with tower core or perimeter columns/envelope.
2. Crown & Spire Glazing Audit (+361.2m -> +462.0m):
   - Facade rings extend past L86 up to >= 376m (>= 89 rings).
   - Lakhta_Spire_Crown_Louver_Glazing spans >= 361m -> >= 445m with translucent
     glass material (Alpha < 1.0 or Transmission > 0) and UVMap.
   - Lakhta_Spire_Spaceframe_Lattice & Lakhta_Spire_Crown_Beacon_Slits exist
     and are visible across Stage 4-5.
3. Stage Isolation & Environment Collision Audit:
   - Zero MFB / Planetarium / Arch / East Pavilion / Plaza Pit Cap / Atrium /
     Promenade / 3DGS objects visible at Stage 1 frame 35.
   - Satellite ortho terrain (z18/z16/z19) is NOT occluded by flat grey soil/ground
     polygons or submerged below water inside the peninsula.
   - Coastline terrain quad continuity & 3DGS splat bounds sanity.

Usage:
  Standalone (builds in memory, never overwrites lakhta_center_construction.blend):
    "E:\\Program Files\\Blender\\blender.exe" -b --factory-startup --python audit_lakhta_qa.py

  Imported by build_lakhta_scene.py:
    import audit_lakhta_qa
    report = audit_lakhta_qa.run_qa_audit(scene=scene)
"""

import math
import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)


# ==============================================================================
# PREVENTIVE HELPER FUNCTIONS (for authoring scripts before render)
# ==============================================================================

def validate_camera_keyframe_plan(cam_keyframes, target_keyframes, max_mid_speed=4.5, max_ang_deg=2.2):
    """
    Pre-flight math helper for authors editing lakhta_animation.py:
    checks rough piecewise-linear segment speeds and angular rates between keyframes
    before building the full Blender scene.
    """
    issues = []
    t_map = dict(target_keyframes)
    sorted_t = sorted(target_keyframes, key=lambda x: x[0])

    def interp_target(frame):
        if frame in t_map:
            return Vector(t_map[frame])
        for i in range(len(sorted_t) - 1):
            f0, p0 = sorted_t[i]
            f1, p1 = sorted_t[i + 1]
            if f0 <= frame <= f1:
                u = (frame - f0) / max(1.0, float(f1 - f0))
                return Vector(p0).lerp(Vector(p1), u)
        return Vector(sorted_t[-1][1])

    sorted_c = sorted(cam_keyframes, key=lambda x: x[0])
    for i in range(1, len(sorted_c)):
        f0, p0 = sorted_c[i - 1]
        f1, p1 = sorted_c[i]
        dt = max(1, f1 - f0)
        v0, v1 = Vector(p0), Vector(p1)
        avg_speed = (v1 - v0).length / dt
        r_mid = 0.5 * (math.hypot(v0.x, v0.y) + math.hypot(v1.x, v1.y))
        if r_mid < 120.0 and avg_speed > max_mid_speed:
            issues.append(
                f"Frames {f0}->{f1}: avg speed {avg_speed:.2f} m/f exceeds {max_mid_speed} m/f at r={r_mid:.1f}m"
            )
        d0 = (interp_target(f0) - v0).normalized()
        d1 = (interp_target(f1) - v1).normalized()
        ang_rate = math.degrees(d0.angle(d1)) / dt
        if ang_rate > max_ang_deg:
            issues.append(
                f"Frames {f0}->{f1}: avg angular rate {ang_rate:.2f} deg/f exceeds {max_ang_deg} deg/f"
            )
    return issues


def _material_has_translucency(mat) -> tuple[bool, str]:
    """Inspects a material node tree for Alpha < 1.0 or Transmission > 0."""
    node_tree = getattr(mat, "node_tree", None) if mat else None
    if not node_tree:
        return False, "No node_tree"
    details = []
    translucent = False
    for node in node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            tr = node.inputs.get("Transmission Weight") or node.inputs.get("Transmission")
            al = node.inputs.get("Alpha")
            tr_val = tr.default_value if tr else 0.0
            al_val = al.default_value if al else 1.0
            details.append(f"{node.name}(Transmission={tr_val:.2f}, Alpha={al_val:.2f})")
            if tr_val > 0.0 or al_val < 1.0:
                translucent = True
        elif node.type in ("BSDF_GLASS", "BSDF_TRANSPARENT", "BSDF_REFRACTION"):
            translucent = True
            details.append(node.type)
    return translucent, ", ".join(details) if details else "No BSDF nodes"


def _tower_star_envelope_radius(z: float, angle: float) -> float:
    """Computes exact 5-petal star outer envelope radius at elevation z and azimuth angle."""
    import lakhta_geometry as lg
    theta = lg.get_twist_angle(z)
    r_tip, r_valley = lg.get_radii(z)
    d_petal = 2.0 * math.pi / 5.0
    rel = ((angle - theta) % d_petal)
    if rel > d_petal * 0.5:
        rel -= d_petal
    cos_factor = (math.cos(2.5 * rel)) ** 1.8 if abs(rel) <= d_petal * 0.5 else 0.0
    return r_valley + (r_tip - r_valley) * cos_factor + 0.45


# ==============================================================================
# SUITE 1: CAMERA TRAJECTORY AUDIT
# ==============================================================================

def audit_camera_trajectory(scene, total_frames: int) -> tuple[list[dict], dict]:
    checks = []
    cam = bpy.data.objects.get("Camera_Lakhta_Cinematic") or scene.camera
    target = bpy.data.objects.get("Camera_Target_Lakhta") or bpy.data.objects.get("Camera_Target")
    if cam and not target:
        for con in cam.constraints:
            if con.type == "TRACK_TO" and con.target:
                target = con.target
                break

    if not cam or not target:
        checks.append({
            "name": "CAM_01_Objects_Present",
            "passed": False,
            "detail": f"Missing camera or target (cam={cam}, target={target})",
        })
        return checks, {}

    import lakhta_animation
    import lakhta_geometry as lg
    from mathutils.bvhtree import BVHTree

    cut_frames = set(getattr(lakhta_animation, "CUT_FRAMES", ()))
    tour_range = getattr(lakhta_animation, "INTERIOR_TOUR_RANGE", None)

    orig_frame = scene.frame_current
    positions = []
    forwards = []
    target_positions = []

    # Cache world-space BVHTrees once at mid interior-tour frame for zero-penetration wall QA
    tour_bvhs = []
    if tour_range is not None:
        t0, t1 = tour_range
        f_cache = min(max(t0 + 2, 1), total_frames)
        scene.frame_set(f_cache)
        dg_cache = bpy.context.evaluated_depsgraph_get()
        skip_prefixes = ("HUD_", "Lakhta_3DGS_", "Gulf_Of_Finland", "Camera_")
        for obj in bpy.data.objects:
            if obj.type != "MESH" or len(obj.data.polygons) == 0:
                continue
            if obj.name.startswith(skip_prefixes):
                continue
            if obj.hide_render or obj.hide_viewport:
                continue
            if min(abs(s) for s in obj.matrix_world.to_scale()) < 1e-3:
                continue
            try:
                bvh = BVHTree.FromObject(obj, dg_cache)
                tour_bvhs.append((obj, bvh))
            except Exception:
                pass

    for f in range(1, total_frames + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        c_eval = cam.evaluated_get(dg)
        t_eval = target.evaluated_get(dg)
        cp = c_eval.matrix_world.translation.copy()
        tp = t_eval.matrix_world.translation.copy()
        fwd = (c_eval.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))).normalized()
        positions.append((f, cp))
        target_positions.append((f, tp))
        forwards.append((f, fwd))

    max_lin = (1, 0.0, 0.0)
    max_lin_5_8 = (120, 0.0, 0.0)
    max_mid_r120 = (1, 0.0, 0.0)
    max_ang = (1, 0.0)
    max_ang_5_8 = (120, 0.0)
    collisions = []
    min_tour_bvh_clear = float("inf")

    for i in range(len(positions)):
        f, cp = positions[i]
        _, tp = target_positions[i]
        r_xy = math.hypot(cp.x, cp.y)
        r_3d = (cp - tp).length
        in_tour = bool(tour_range is not None and tour_range[0] <= f <= tour_range[1])

        if in_tour:
            # Interior BVH proximity check (min clearance >= 0.25m including Ø1420mm spire mast)
            for obj, bvh in tour_bvhs:
                if obj.hide_render:
                    continue
                loc, _, _, dist = bvh.find_nearest(cp, 0.50)
                if loc is not None:
                    if dist < min_tour_bvh_clear:
                        min_tour_bvh_clear = dist
                    if dist < 0.25:
                        collisions.append(
                            f"f={f}: inside/clipping {obj.name} (dist={dist:.3f}m < 0.25m @ {tuple(round(c, 2) for c in cp)})"
                        )
                        break
        else:
            # Exterior Tower core / column / star envelope collision check
            if 0.0 <= cp.z <= lg.TOTAL_HEIGHT:
                r_core = lg.get_core_outer_radius(cp.z)
                r_env = _tower_star_envelope_radius(cp.z, math.atan2(cp.y, cp.x))
                if r_xy <= r_core + 0.5:
                    collisions.append(f"f={f}: inside core (r_xy={r_xy:.2f} <= r_core={r_core:.2f}, z={cp.z:.1f})")
                elif r_xy <= r_env + 0.5:
                    collisions.append(f"f={f}: inside facade envelope (r_xy={r_xy:.2f} <= r_env={r_env:.2f}, z={cp.z:.1f})")
                if 1.0 <= cp.z <= lg.TOWER_TOP_HEIGHT:
                    fl = max(1, min(lg.NUM_FLOORS, int(round(cp.z / lg.FLOOR_HEIGHT))))
                    for cx, cy, cz in lg.get_column_positions(fl):
                        dist_col = math.sqrt((cp.x - cx) ** 2 + (cp.y - cy) ** 2 + (cp.z - cz) ** 2)
                        if dist_col < 1.5:
                            collisions.append(f"f={f}: near column at fl={fl} (dist={dist_col:.2f}m)")
                            break

        if i == 0 or (f in cut_frames):
            continue
        _, prev_cp = positions[i - 1]
        step = (cp - prev_cp).length
        ang_deg = math.degrees(forwards[i][1].angle(forwards[i - 1][1]))

        if step > max_lin[1]:
            max_lin = (f, step, r_xy)
        if 120 <= f <= 200 and step > max_lin_5_8[1]:
            max_lin_5_8 = (f, step, r_xy)
        if (r_xy < 120.0 or r_3d < 120.0) and step > max_mid_r120[1]:
            max_mid_r120 = (f, step, min(r_xy, r_3d))
        if ang_deg > max_ang[1]:
            max_ang = (f, ang_deg)
        if 120 <= f <= 200 and ang_deg > max_ang_5_8[1]:
            max_ang_5_8 = (f, ang_deg)

    scene.frame_set(orig_frame)

    checks.append({
        "name": "CAM_01_Linear_MidClose_Speed",
        "passed": max_mid_r120[1] <= 4.5,
        "detail": (
            f"max mid/close (r<120m)={max_mid_r120[1]:.3f} m/frame @ f={max_mid_r120[0]} (r={max_mid_r120[2]:.1f}m) "
            f"[limit <= 4.5, cuts skipped={len(cut_frames)}]; overall max={max_lin[1]:.3f} m/frame @ f={max_lin[0]} (r={max_lin[2]:.1f}m); "
            f"sec 5-8 (f120..200) max={max_lin_5_8[1]:.3f} m/frame @ f={max_lin_5_8[0]}"
        ),
    })
    checks.append({
        "name": "CAM_02_Angular_Whip",
        "passed": max_ang[1] <= 2.2 and max_ang_5_8[1] <= 2.2,
        "detail": (
            f"overall max={max_ang[1]:.3f} deg/frame @ f={max_ang[0]}; "
            f"sec 5-8 (f120..200) max={max_ang_5_8[1]:.3f} deg/frame @ f={max_ang_5_8[0]} [limit <= 2.2, cuts skipped={len(cut_frames)}]"
        ),
    })
    tour_note = (
        f"; interior BVH min_clear={min_tour_bvh_clear:.3f}m"
        if tour_range is not None and min_tour_bvh_clear < float("inf")
        else ""
    )
    checks.append({
        "name": "CAM_03_No_Tower_Core_Or_Column_Collision",
        "passed": len(collisions) == 0,
        "detail": f"Zero intersections across frames 1..{total_frames}{tour_note}"
        if not collisions else f"{len(collisions)} collision(s): " + "; ".join(collisions[:5]),
    })

    metrics = {
        "max_linear_step_m": max_lin[1],
        "max_linear_frame": max_lin[0],
        "max_linear_5_8s_m": max_lin_5_8[1],
        "max_mid_close_speed_m": max_mid_r120[1],
        "max_angular_whip_deg": max_ang[1],
        "max_angular_whip_5_8s_deg": max_ang_5_8[1],
        "collisions_count": len(collisions),
        "min_interior_bvh_clearance_m": None if min_tour_bvh_clear == float("inf") else min_tour_bvh_clear,
    }
    return checks, metrics


# ==============================================================================
# SUITE 2: CROWN & SPIRE GLAZING AUDIT (+361.2m -> +462.0m)
# ==============================================================================

def audit_crown_and_spire(scene) -> tuple[list[dict], dict]:
    checks = []
    orig_frame = scene.frame_current

    # 1. Facade rings >= 89 extending >= 376m
    rings = sorted(
        [o for o in bpy.data.objects if o.name.startswith("Lakhta_Facade_F") and o.type == "MESH"],
        key=lambda o: o.name,
    )
    max_fac_z = 0.0
    for r in rings:
        for v in r.data.vertices:
            wz = (r.matrix_world @ v.co).z
            if wz > max_fac_z:
                max_fac_z = wz

    checks.append({
        "name": "SPIRE_01_Facade_Crown_Rings",
        "passed": len(rings) >= 89 and max_fac_z >= 376.0,
        "detail": f"rings={len(rings)} [req >= 89], max_z={max_fac_z:.2f}m [req >= 376.0m]",
    })

    # 2. Lakhta_Spire_Crown_Louver_Glazing
    lg = bpy.data.objects.get("Lakhta_Spire_Crown_Louver_Glazing")
    if not lg or lg.type != "MESH" or len(lg.data.polygons) == 0:
        checks.append({
            "name": "SPIRE_02_Louver_Glazing_Geometry_And_Material",
            "passed": False,
            "detail": "Lakhta_Spire_Crown_Louver_Glazing missing or has 0 faces",
        })
        lg_min_z, lg_max_z = 0.0, 0.0
    else:
        zs = [(lg.matrix_world @ v.co).z for v in lg.data.vertices]
        lg_min_z, lg_max_z = min(zs), max(zs)
        has_uv = len(lg.data.uv_layers) >= 1
        mat_ok = False
        mat_notes = []
        for m in lg.data.materials:
            ok, desc = _material_has_translucency(m)
            if ok:
                mat_ok = True
            mat_notes.append(f"{m.name}: {desc}")
        span_ok = (lg_min_z >= 361.0) and (lg_min_z <= 378.0) and (lg_max_z >= 445.0)
        checks.append({
            "name": "SPIRE_02_Louver_Glazing_Geometry_And_Material",
            "passed": span_ok and mat_ok and has_uv,
            "detail": (
                f"z=[{lg_min_z:.2f}m, {lg_max_z:.2f}m] (faces={len(lg.data.polygons)}, UV={has_uv}), "
                f"translucent={mat_ok} ({'; '.join(mat_notes)})"
            ),
        })

    # 3. Spaceframe Lattice, Crown Beacon Slits, Pinnacle Cone visibility in Stage 4-5 & Finale
    import lakhta_animation as _la_spire
    _tf_spire = getattr(_la_spire, "TOTAL_FRAMES", 1440)
    stage_frames = [445, 470, 1086, _tf_spire - 40] if _tf_spire >= 1000 else [248, 260, 300, 340]
    req_spire_objs = [
        "Lakhta_Spire_Crown_Louver_Glazing",
        "Lakhta_Spire_Spaceframe_Lattice",
        "Lakhta_Spire_Crown_Beacon_Slits",
        "Lakhta_Spire_Pinnacle_Cone_13m",
    ]
    missing_or_hidden = []
    for oname in req_spire_objs:
        obj = bpy.data.objects.get(oname)
        if not obj or obj.type != "MESH" or len(obj.data.polygons) == 0:
            missing_or_hidden.append(f"{oname}: missing/empty")
            continue
        for f in stage_frames:
            scene.frame_set(f)
            if obj.hide_render or obj.hide_viewport:
                missing_or_hidden.append(f"{oname}: hidden @ f={f} (vp={obj.hide_viewport}, ren={obj.hide_render})")

    scene.frame_set(orig_frame)
    checks.append({
        "name": "SPIRE_03_Lattice_And_Beacon_Slits_Stage4_5_Visible",
        "passed": len(missing_or_hidden) == 0,
        "detail": (
            f"All {len(req_spire_objs)} spire components populated & visible at frames {stage_frames}"
            if not missing_or_hidden else "; ".join(missing_or_hidden)
        ),
    })

    metrics = {
        "facade_rings": len(rings),
        "facade_max_z_m": max_fac_z,
        "louver_min_z_m": lg_min_z,
        "louver_max_z_m": lg_max_z,
    }
    return checks, metrics


# ==============================================================================
# SUITE 3: STAGE ISOLATION & ENVIRONMENT COLLISION AUDIT
# ==============================================================================

def audit_stage_isolation_and_environment(scene) -> tuple[list[dict], dict]:
    checks = []
    orig_frame = scene.frame_current

    # 1. Stage 1 Isolation Check (f=55 on 1440-frame timeline, f=35 on legacy 360-frame timeline)
    import lakhta_animation as _la_env
    _tf_env = getattr(_la_env, "TOTAL_FRAMES", 1440)
    f_stage1 = 55 if _tf_env >= 1000 else 35
    scene.frame_set(f_stage1)
    stage1_forbidden_tags = [
        "mfb", "podium", "planetarium", "arch", "atrium", "etfe",
        "pavilion", "pit_cap", "promenade", "amphitheater", "lawns",
        "feather", "visitor", "3dgs_atrium", "observation_deck",
        "flush_lights", "blue_cornice", "prism_skylight", "fluted_corner",
    ]
    stage1_leaks = []
    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        lname = obj.name.lower()
        if any(tag in lname for tag in stage1_forbidden_tags):
            if not (obj.hide_render and obj.hide_viewport):
                stage1_leaks.append(
                    f"{obj.name} (hide_viewport={obj.hide_viewport}, hide_render={obj.hide_render})"
                )

    checks.append({
        "name": "ENV_01_Stage1_Isolation",
        "passed": len(stage1_leaks) == 0,
        "detail": (
            f"Zero late-stage MFB/Planetarium/Arch/Pavilion/PitCap/Atrium/3DGS objects visible @ f={f_stage1}"
            if not stage1_leaks else f"{len(stage1_leaks)} Stage 1 leak(s) @ f={f_stage1}: " + "; ".join(stage1_leaks)
        ),
    })

    # 2. Satellite Ortho Z vs Flat Ground/Soil/Embankment Z inside Hero Peninsula
    site_ground = bpy.data.objects.get("Lakhta_Site_Ground")
    embankment = bpy.data.objects.get("Granite_Embankment")
    ortho_mid = (
        bpy.data.objects.get("Lakhta_Ortho_Mid")
        or bpy.data.objects.get("Lakhta_Satellite_Peninsula_30cm_z18")
    )
    ortho_macro = bpy.data.objects.get("Lakhta_Satellite_Terrain_5km_z16")

    def _peninsula_z_range(obj):
        if not obj or obj.type != "MESH":
            return None
        zs = [
            (obj.matrix_world @ v.co).z
            for v in obj.data.vertices
            if -440.0 <= (obj.matrix_world @ v.co).x <= 255.0
            and -175.0 <= (obj.matrix_world @ v.co).y <= 220.0
            and math.hypot((obj.matrix_world @ v.co).x, (obj.matrix_world @ v.co).y) >= 40.0
        ]
        return (min(zs), max(zs)) if zs else None

    g_z = _peninsula_z_range(site_ground)
    om_z = _peninsula_z_range(ortho_mid)
    o16_z = _peninsula_z_range(ortho_macro)
    water_z = -0.60

    ortho_occluded = False
    ortho_notes = []
    if g_z:
        ortho_notes.append(f"Lakhta_Site_Ground z=[{g_z[0]:.2f}, {g_z[1]:.2f}]")
    if om_z:
        ortho_notes.append(f"{ortho_mid.name} z=[{om_z[0]:.2f}, {om_z[1]:.2f}]")
        if om_z[1] < water_z or (g_z and om_z[1] < g_z[0] - 0.01):
            ortho_occluded = True
    else:
        ortho_occluded = True
        ortho_notes.append("Lakhta_Ortho_Mid / z18 missing in peninsula")
    if o16_z:
        ortho_notes.append(f"{ortho_macro.name} z=[{o16_z[0]:.2f}, {o16_z[1]:.2f}]")

    # Check if Lakhta_Site_Ground uses flat procedural shader instead of satellite image
    ground_uses_image = False
    if site_ground and site_ground.data.materials:
        for m in site_ground.data.materials:
            nt = getattr(m, "node_tree", None) if m else None
            if nt and any(n.type == "TEX_IMAGE" and n.image for n in nt.nodes):
                ground_uses_image = True

    checks.append({
        "name": "ENV_02_Satellite_Ortho_Not_Occluded",
        "passed": (not ortho_occluded) or ground_uses_image,
        "detail": (
            "; ".join(ortho_notes)
            + f"; ground_has_ortho_image={ground_uses_image}, water_z={water_z:.2f}"
        ),
    })

    # 3. Shoreline Quad Step-Jump Check (Detects jagged sawtooth coastal triangles)
    jagged_quads = []
    for t_obj in (ortho_mid, ortho_macro):
        if not t_obj or t_obj.type != "MESH":
            continue
        verts = t_obj.data.vertices
        bad_count = 0
        worst_dz = 0.0
        worst_span = 0.0
        for poly in t_obj.data.polygons:
            zs = [verts[vi].co.z for vi in poly.vertices]
            zmin, zmax = min(zs), max(zs)
            if zmin < water_z < zmax:
                dz = zmax - zmin
                xs = [verts[vi].co.x for vi in poly.vertices]
                ys = [verts[vi].co.y for vi in poly.vertices]
                span = max(max(xs) - min(xs), max(ys) - min(ys))
                if dz > 1.5 and span > 10.0:
                    bad_count += 1
                    worst_dz = max(worst_dz, dz)
                    worst_span = max(worst_span, span)
        if bad_count > 0:
            jagged_quads.append(
                f"{t_obj.name}: {bad_count} coarse shoreline quads crossing water z={water_z} "
                f"(dz up to {worst_dz:.2f}m over {worst_span:.1f}m span)"
            )

    checks.append({
        "name": "ENV_03_Shoreline_Continuity",
        "passed": len(jagged_quads) == 0,
        "detail": (
            "Smooth shoreline transitions across all terrain meshes"
            if not jagged_quads else "; ".join(jagged_quads)
        ),
    })

    # 4. ENV_04..07: Real-World Surroundings Overhaul Checks
    import lakhta_animation as _la_env2
    _tf_env2 = getattr(_la_env2, "TOTAL_FRAMES", 1440)
    f_eval = min(_tf_env2, max(300, _tf_env2 - 40))
    scene.frame_set(f_eval)
    dg_env = bpy.context.evaluated_depsgraph_get()
    from mathutils.bvhtree import BVHTree as _BVHTree

    # Terrain BVHs for Olgino ground elevation lookup
    terrain_bvhs = []
    terrain_bounds = [float("inf"), float("-inf"), float("inf"), float("-inf")]
    razliv_water_ok = False
    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        lname = obj.name.lower()
        mat_names = [s.material.name if s.material else "" for s in obj.material_slots]
        if ("razliv" in lname or "bobylka" in lname or "Mat_Razliv_Water" in mat_names) and not obj.hide_render:
            if any((obj.matrix_world @ v.co).y > 360.0 for v in obj.data.vertices):
                razliv_water_ok = True
        is_terrain = any(t in lname for t in ("terrain", "regional", "mainland", "horizon", "z16", "z18", "site_ground"))
        if is_terrain and "water" not in lname and "gulf" not in lname:
            mw = obj.matrix_world
            for v in obj.data.vertices:
                wv = mw @ v.co
                terrain_bounds[0] = min(terrain_bounds[0], wv.x)
                terrain_bounds[1] = max(terrain_bounds[1], wv.x)
                terrain_bounds[2] = min(terrain_bounds[2], wv.y)
                terrain_bounds[3] = max(terrain_bounds[3], wv.y)
            if any(k in lname for k in ("regional", "z16", "mainland")):
                try:
                    terrain_bvhs.append(_BVHTree.FromObject(obj, dg_env))
                except Exception:
                    pass

    def _terrain_z_at(qx: float, qy: float) -> float:
        best_z = None
        orig_ray = Vector((qx, qy, 120.0))
        down_ray = Vector((0.0, 0.0, -1.0))
        for tbvh in terrain_bvhs:
            hit_loc, _, _, _ = tbvh.ray_cast(orig_ray, down_ray, 200.0)
            if hit_loc is not None and (best_z is None or hit_loc.z > best_z):
                best_z = hit_loc.z
        return best_z if best_z is not None else 0.0

    # ENV_04_No_Highrise_In_Olgino
    olgino_exceptions = ((-1486.2, 723.6), (-1695.4, 798.7), (-1755.9, 1525.3))
    olgino_polys = 0
    olgino_highrises = []
    bldg_skip = ("tree", "forest", "pine", "birch", "reed", "terrain", "regional", "mainland",
                 "bridge", "viaduct", "rail", "pipe", "lamp", "pole", "flagpole", "arena",
                 "piterland", "kz2", "mfb", "tower", "spire", "water", "harbor", "breakwater")
    bldg_tags = ("cottage", "commercial", "primorsky", "city", "building", "osm", "plaza")
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render or len(obj.data.polygons) == 0:
            continue
        lname = obj.name.lower()
        if any(s in lname for s in bldg_skip) or not any(t in lname for t in bldg_tags):
            continue
        mw = obj.matrix_world
        verts = obj.data.vertices
        for poly in obj.data.polygons:
            wc = mw @ poly.center
            cx, cy = wc.x, wc.y
            if not ((cx < 250.0 and cy > 280.0) or (cx < 620.0 and cy > 350.0)):
                continue
            if any(math.hypot(cx - ex, cy - ey) <= 65.0 for ex, ey in olgino_exceptions):
                continue
            olgino_polys += 1
            z_top = max((mw @ verts[vi].co).z for vi in poly.vertices)
            z_gnd = _terrain_z_at(cx, cy)
            rel_h = z_top - z_gnd
            if rel_h > 12.5:
                olgino_highrises.append(f"{obj.name} ({cx:.0f},{cy:.0f}) h={rel_h:.1f}m")
                if len(olgino_highrises) >= 5:
                    break
        if len(olgino_highrises) >= 5:
            break

    checks.append({
        "name": "ENV_04_No_Highrise_In_Olgino",
        "passed": olgino_polys >= 50 and len(olgino_highrises) == 0,
        "detail": (
            f"Olgino/Lakhta cottage polys={olgino_polys}, highrise violations=0 (clamped <= 12.5m above terrain)"
            if olgino_polys >= 50 and not olgino_highrises
            else f"olgino_polys={olgino_polys}, violations={olgino_highrises}"
        ),
    })

    # ENV_05_Horizon_Continuity_30km
    x_span = (terrain_bounds[1] - terrain_bounds[0]) if terrain_bounds[1] > terrain_bounds[0] else 0.0
    y_span = (terrain_bounds[3] - terrain_bounds[2]) if terrain_bounds[3] > terrain_bounds[2] else 0.0
    checks.append({
        "name": "ENV_05_Horizon_Continuity_30km",
        "passed": x_span >= 28000.0 and y_span >= 24000.0 and razliv_water_ok,
        "detail": f"terrain span={x_span / 1000.0:.1f}km x {y_span / 1000.0:.1f}km [req >=28x24km], razliv_water={razliv_water_ok}",
    })

    # ENV_06_KZ2_And_NW_Breakwater
    kz2_polys = 0
    kz2_max_z = 0.0
    kz2_mat_ok = False
    bw_polys = 0
    bw_outer_mole = False
    bw_south_arm = False
    bw_mat_ok = False
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render or len(obj.data.polygons) == 0:
            continue
        lname = obj.name.lower()
        if any(s in lname for s in ("terrain", "regional", "mainland", "gulf_of_finland", "site_ground", "z18", "z16")):
            continue
        mat_names = {s.material.name for s in obj.material_slots if s.material}
        has_kz2_mat = bool({"Mat_KZ2_Curtain_Wall", "Mat_KZ2_Diagrid_Skylight"} & mat_names)
        has_bw_mat = ("Mat_Breakwater_Granite_Boulder" in mat_names) or any(k in lname for k in ("breakwater", "harbor", "harbour", "mole"))
        if has_kz2_mat:
            kz2_mat_ok = True
        if has_bw_mat:
            bw_mat_ok = True
        mw = obj.matrix_world
        verts = obj.data.vertices
        for poly in obj.data.polygons:
            wc = mw @ poly.center
            if -545.0 <= wc.x <= -270.0 and -82.0 <= wc.y <= 82.0 and wc.z >= 1.0:
                if has_kz2_mat or "kz2" in lname:
                    kz2_polys += 1
                    kz2_max_z = max(kz2_max_z, max((mw @ verts[vi].co).z for vi in poly.vertices))
            if -975.0 <= wc.x <= -595.0 and -510.0 <= wc.y <= -5.0 and (has_bw_mat or "yacht" in lname or "pontoon" in lname):
                bw_polys += 1
                if wc.x < -850.0:
                    bw_outer_mole = True
                if wc.y < -400.0:
                    bw_south_arm = True

    checks.append({
        "name": "ENV_06_KZ2_And_NW_Breakwater",
        "passed": kz2_polys >= 50 and kz2_max_z >= 32.0 and kz2_mat_ok and bw_polys >= 40 and bw_outer_mole and bw_south_arm and bw_mat_ok,
        "detail": (
            f"KZ-2 polys={kz2_polys}, max_z={kz2_max_z:.1f}m, kz2_mats={kz2_mat_ok}; "
            f"C-Breakwater polys={bw_polys}, outer_mole={bw_outer_mole}, south_arm={bw_south_arm}, bw_mat={bw_mat_ok}"
        ),
    })

    # ENV_07_Peninsula_3D_Paving
    sg_max_z = max(((site_ground.matrix_world @ v.co).z for v in site_ground.data.vertices), default=0.0) if site_ground else 0.0
    sg_uses_z18 = bool(
        site_ground and any(s.material and "Ortho_z18" in s.material.name for s in site_ground.material_slots)
    )
    pave_polys = 0
    pave_sectors = [False, False, False]  # West (X<-20), Center (-20..100), East (X>100)
    cove_led_ok = False
    none_mat_slots = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        bad_slots = [i for i, s in enumerate(obj.material_slots) if s.material is None]
        if bad_slots:
            none_mat_slots.append((obj.name, bad_slots))
        if obj.hide_render:
            continue
        mat_names = {s.material.name for s in obj.material_slots if s.material}
        if "Mat_Waterfront_Step_Cove_LED" in mat_names:
            cove_led_ok = True
        pave_idx = {
            i for i, s in enumerate(obj.material_slots)
            if s.material and s.material.name in ("Mat_Lakhta_Plaza_Granite_Radial", "Mat_Promenade_Granite")
        }
        if not pave_idx:
            continue
        mw = obj.matrix_world
        for poly in obj.data.polygons:
            if poly.material_index not in pave_idx:
                continue
            wc = mw @ poly.center
            if -248.0 <= wc.x <= 252.0 and -168.0 <= wc.y <= 212.0 and wc.z >= 0.02:
                pave_polys += 1
                if wc.x < -20.0:
                    pave_sectors[0] = True
                elif wc.x <= 100.0:
                    pave_sectors[1] = True
                else:
                    pave_sectors[2] = True

    checks.append({
        "name": "ENV_07_Peninsula_3D_Paving",
        "passed": (
            sg_max_z <= -0.01 and not sg_uses_z18
            and pave_polys >= 80 and all(pave_sectors) and cove_led_ok and not none_mat_slots
        ),
        "detail": (
            f"Site_Ground max_z={sg_max_z:.2f}m (z18_ortho={sg_uses_z18}); "
            f"3D granite paving polys={pave_polys} sectors={pave_sectors}, step_cove_led={cove_led_ok}, none_slots={len(none_mat_slots)}"
        ),
    })

    # ENV_08_Zero_Raw_Satellite_Ortho_Texture
    raw_ortho_hits = []
    terrain_checked = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        lname = obj.name.lower()
        if not any(t in lname for t in ("terrain", "regional", "mainland", "horizon", "z16", "z18", "site_ground", "ortho")):
            continue
        if "water" in lname or "gulf" in lname:
            continue
        terrain_checked += 1
        for slot in obj.material_slots:
            mat = slot.material
            nt = getattr(mat, "node_tree", None) if mat else None
            if not nt:
                continue
            for node in nt.nodes:
                if node.type == "TEX_IMAGE" and getattr(node, "image", None) is not None:
                    if _is_valid_real_pbr_image(node.image):
                        continue  # Verified real CC0 PBR texture from textures_pbr/ (not a raw satellite ortho!)
                    img_name = node.image.name or os.path.basename(getattr(node.image, "filepath", ""))
                    raw_ortho_hits.append(f"{obj.name}:{mat.name}->{img_name}")

    checks.append({
        "name": "ENV_08_Zero_Raw_Satellite_Ortho_Texture",
        "passed": terrain_checked >= 2 and len(raw_ortho_hits) == 0,
        "detail": (
            f"Verified {terrain_checked} terrain meshes use 100% procedural PBR biome shaders (0 raw satellite TEX_IMAGE nodes)"
            if terrain_checked >= 2 and not raw_ortho_hits
            else f"terrain_checked={terrain_checked}, raw_ortho_hits={raw_ortho_hits}"
        ),
    })

    # ENV_09_Monumental_Flags_And_No_Sky_Splats
    req_flag_mats = {
        "Mat_Flag_Russia_Tricolor": 0,
        "Mat_Flag_Empire_Tricolor": 0,
        "Mat_Flag_USSR_Emblem": 0,
    }
    flag_uv_ok = False
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render or len(obj.data.polygons) == 0:
            continue
        slot_map = {
            i: s.material.name
            for i, s in enumerate(obj.material_slots)
            if s.material and s.material.name in req_flag_mats
        }
        if not slot_map:
            continue
        if len(obj.data.uv_layers) >= 1:
            flag_uv_ok = True
        for poly in obj.data.polygons:
            m_name = slot_map.get(poly.material_index)
            if m_name:
                req_flag_mats[m_name] += 1

    flags_ok = flag_uv_ok and all(cnt >= 1500 for cnt in req_flag_mats.values())

    sky_splat_hits = []
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        lname = obj.name.lower()
        if "3dgs" not in lname and "splat" not in lname:
            continue
        mw = obj.matrix_world
        for v in obj.data.vertices:
            wv = mw @ v.co
            in_peninsula = (-440.0 <= wv.x <= 255.0) and (-175.0 <= wv.y <= 220.0)
            if (not in_peninsula) and wv.z > 24.0:
                sky_splat_hits.append(f"{obj.name} ({wv.x:.0f},{wv.y:.0f},{wv.z:.1f}m)")
                if len(sky_splat_hits) >= 5:
                    break
        if len(sky_splat_hits) >= 5:
            break

    checks.append({
        "name": "ENV_09_Monumental_Flags_And_No_Sky_Splats",
        "passed": flags_ok and len(sky_splat_hits) == 0,
        "detail": (
            f"3 flags UV={flag_uv_ok} faces={req_flag_mats} [req >=1500 ea]; sky_splats(>24m outside peninsula)=0"
            if flags_ok and not sky_splat_hits
            else f"flags_ok={flags_ok} uv={flag_uv_ok} faces={req_flag_mats}, sky_splats={sky_splat_hits}"
        ),
    })

    scene.frame_set(orig_frame)
    metrics = {
        "stage1_leaks": stage1_leaks,
        "site_ground_peninsula_z": g_z,
        "ortho_mid_peninsula_z": om_z,
        "ortho_macro_peninsula_z": o16_z,
        "jagged_shoreline_issues": jagged_quads,
        "olgino_polys": olgino_polys,
        "olgino_highrises": olgino_highrises,
        "terrain_span_km": (x_span / 1000.0, y_span / 1000.0),
        "kz2_polys": kz2_polys,
        "breakwater_polys": bw_polys,
        "peninsula_3d_pave_polys": pave_polys,
        "raw_ortho_hits": raw_ortho_hits,
        "flag_faces": req_flag_mats,
        "sky_splat_hits": sky_splat_hits,
    }
    return checks, metrics


def audit_engineering_completeness(scene, total_frames: int) -> tuple[list[dict], dict]:
    """
    ENG_01: Verifies full -3..L100 floor program, high-detail 40 shafts/rails/brackets/cabs,
    Josef Gartner facade brackets + HISTAR mounts, 4 detailed Liebherr cranes + tie-ins,
    Peri ACS rig, L88 300t TMD, and Crown BMU cranes across active construction & completion.
    """
    orig_f = scene.frame_current
    f_con = 270 if total_frames >= 1000 else 150
    f_end = total_frames

    # 1. Active construction check (f=270): Liebherr cranes, tie-in braces, Peri ACS
    scene.frame_set(f_con)
    crane_polys = 0
    tie_in_polys = 0
    acs_polys = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.hide_render or len(obj.data.polygons) == 0:
            continue
        lname = obj.name.lower()
        mat_l = {s.material.name.lower() for s in obj.material_slots if s.material}
        if "crane" in lname or any("liebherr" in m for m in mat_l):
            if "tie" in lname or "collar" in lname or "brace" in lname:
                tie_in_polys += len(obj.data.polygons)
            else:
                crane_polys += len(obj.data.polygons)
        if "formwork" in lname or "acs" in lname or any("peri_acs" in m for m in mat_l):
            acs_polys += len(obj.data.polygons)

    # 2. Completion check (f=total_frames): L88 300t TMD, Crown BMU cranes, shafts/rails, Gartner/HISTAR mounts & floors
    scene.frame_set(f_end)
    tmd_ok = False
    bmu_ok = False
    shaft_hw_polys = 0
    shaft_zmin, shaft_zmax = float("inf"), float("-inf")
    mounts_floors_polys = 0
    mounts_zmin, mounts_zmax = float("inf"), float("-inf")
    eng_none_slots = []

    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        lname = obj.name.lower()
        mat_l = {s.material.name.lower() for s in obj.material_slots if s.material}
        is_eng_obj = any(
            k in lname for k in (
                "crane", "tie", "acs", "formwork", "tmd", "bmu",
                "shaft", "rail", "counterweight", "traction", "cab",
                "gartner", "mount", "bracket", "histar", "foundation_mep",
                "office_zone", "outrigger_mep", "l57_transfer", "spire_mount",
            )
        ) or any(
            any(mk in m for mk in ("liebherr", "peri_acs", "guide_rail", "aluminum_bracket", "histar", "tmd_mass"))
            for m in mat_l
        )
        if is_eng_obj and any(s.material is None for s in obj.material_slots):
            eng_none_slots.append(obj.name)

        if obj.hide_render:
            continue

        # L88 300t TMD (~366..379m)
        if "tmd" in lname or any("tmd_mass" in m for m in mat_l):
            zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
            if zs and max(zs) >= 365.0 and min(zs) <= 382.0:
                tmd_ok = True

        # Crown BMU cranes (Z >= 372m)
        if "bmu" in lname:
            zs = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
            if zs and max(zs) >= 372.0:
                bmu_ok = True

        # High-detail shafts / guide rails / brackets / traction / counterweights
        if any(k in lname for k in ("shaft", "rail", "counterweight", "traction", "guide_shoe")) or any("guide_rail" in m for m in mat_l):
            shaft_hw_polys += len(obj.data.polygons)
            for v in obj.data.vertices:
                wz = (obj.matrix_world @ v.co).z
                shaft_zmin = min(shaft_zmin, wz)
                shaft_zmax = max(shaft_zmax, wz)

        # Gartner facade brackets, HISTAR mounts, foundation & floor-zone completeness
        if any(k in lname for k in ("gartner", "bracket", "mount", "histar", "foundation_mep", "office", "outrigger_mep", "transfer_l57", "spire_tech")) or any(
            any(mk in m for mk in ("aluminum_bracket", "histar", "hvac_insulated")) for m in mat_l
        ):
            mounts_floors_polys += len(obj.data.polygons)
            for v in obj.data.vertices:
                wz = (obj.matrix_world @ v.co).z
                mounts_zmin = min(mounts_zmin, wz)
                mounts_zmax = max(mounts_zmax, wz)

    scene.frame_set(orig_f)

    cranes_ok = (crane_polys >= 800 and tie_in_polys >= 100 and acs_polys >= 200 and tmd_ok and bmu_ok)
    shafts_ok = (shaft_hw_polys >= 2000 and shaft_zmin <= -10.0 and shaft_zmax >= 360.0)
    mounts_ok = (mounts_floors_polys >= 2000 and mounts_zmin <= -10.0 and mounts_zmax >= 365.0)
    passed = cranes_ok and shafts_ok and mounts_ok and (len(eng_none_slots) == 0)

    detail = (
        f"Cranes={crane_polys}p/TieIns={tie_in_polys}p/ACS={acs_polys}p/TMD={tmd_ok}/BMU={bmu_ok}; "
        f"ShaftHW={shaft_hw_polys}p Z[{shaft_zmin:.1f}..{shaft_zmax:.1f}]; "
        f"Mounts&Floors={mounts_floors_polys}p Z[{mounts_zmin:.1f}..{mounts_zmax:.1f}]; "
        f"none_slots={len(eng_none_slots)}"
    )
    checks = [{
        "name": "ENG_01_All_Floors_Shafts_Mounts_And_Cranes",
        "passed": passed,
        "detail": detail,
    }]
    metrics = {
        "crane_polys": crane_polys,
        "tie_in_polys": tie_in_polys,
        "acs_polys": acs_polys,
        "tmd_ok": tmd_ok,
        "bmu_ok": bmu_ok,
        "shaft_hw_polys": shaft_hw_polys,
        "mounts_floors_polys": mounts_floors_polys,
        "eng_none_slots": eng_none_slots,
    }
    return checks, metrics


def audit_exterior_flame_and_lighting(scene) -> tuple[list[dict], dict]:
    """
    EXT_01: Verifies C1-smooth candle-flame tower silhouette (L1->L16 entasis, zero kinks at
    z=140m & z=361.2m, r_valley/r_tip >= 0.68), flush reflective outer glass on the 4 outrigger
    belts, and multi-mode dynamic facade lighting switching with 0 TEX_IMAGE / None slots.
    """
    import lakhta_geometry as lg

    r_tip_0, _ = lg.get_radii(0.0)
    r_tip_67, _ = lg.get_radii(67.2)
    entasis_ok = r_tip_67 > (r_tip_0 + 2.0)

    ratios = []
    for z_s in (0.0, 40.0, 67.2, 140.0, 220.0, 300.0, 348.0):
        rt, rv = lg.get_radii(z_s)
        ratios.append(rv / max(1e-4, rt))
    min_ratio = min(ratios)
    ratio_ok = min_ratio >= 0.68

    dr_140_lo = lg.get_radii(140.0)[0] - lg.get_radii(139.0)[0]
    dr_140_hi = lg.get_radii(141.0)[0] - lg.get_radii(140.0)[0]
    kink_140 = abs(dr_140_lo - dr_140_hi)

    dr_361_lo = lg.get_radii(361.2)[0] - lg.get_radii(360.2)[0]
    dr_361_hi = lg.get_radii(362.2)[0] - lg.get_radii(361.2)[0]
    kink_361 = abs(dr_361_lo - dr_361_hi)
    smooth_ok = (kink_140 < 0.015) and (kink_361 < 0.015)

    outrigger_rings = (18, 19, 34, 35, 50, 51, 66, 67)
    bad_outriggers = []
    for fl in outrigger_rings:
        ob = bpy.data.objects.get(f"Lakhta_Facade_F{fl}")
        if not ob or ob.type != "MESH" or not ob.material_slots:
            bad_outriggers.append(f"F{fl}:missing")
            continue
        mat_names = [s.material.name.lower() for s in ob.material_slots if s.material]
        if not any("glass" in mn for mn in mat_names):
            bad_outriggers.append(f"F{fl}:{mat_names}")

    lighting_ok = False
    lighting_err = ""
    light_none_slots = []
    light_tex_imgs = []
    test_modes = ("classic_white_nights", "russia_tricolor", "aurora_emerald", "gold_victory")
    try:
        import lakhta_facade_lighting as lfl

        ng = bpy.data.node_groups.get("NG_Lakhta_Dynamic_Color_Shimmer")
        orig_mode_val = None
        if ng:
            for nd in ng.nodes:
                if nd.name == "Mode_Index" and hasattr(nd, "outputs"):
                    orig_mode_val = nd.outputs[0].default_value
                    break
        for mode in test_modes:
            lfl.set_lakhta_lighting_mode(scene, mode, shimmer_phase=0.5, master_intensity=1.0)
        if ng and orig_mode_val is not None:
            for nd in ng.nodes:
                if nd.name == "Mode_Index" and hasattr(nd, "outputs"):
                    nd.outputs[0].default_value = orig_mode_val
                    break

        media_objs = [
            o for o in bpy.data.objects
            if o.type == "MESH" and (
                o.name.startswith("Lakhta_MediaFacade_")
                or o.name == "Lakhta_Tower_Warm_Office_Bays"
            )
        ]
        for o in media_objs:
            if any(s.material is None for s in o.material_slots):
                light_none_slots.append(o.name)
            for s in o.material_slots:
                nt = getattr(s.material, "node_tree", None) if s.material else None
                if nt and any(n.type == "TEX_IMAGE" and n.image for n in nt.nodes):
                    light_tex_imgs.append(s.material.name)
        if ng:
            if any(n.type == "TEX_IMAGE" and n.image for n in ng.nodes):
                light_tex_imgs.append(ng.name)

        lighting_ok = bool(media_objs) and (ng is not None) and (not light_none_slots) and (not light_tex_imgs)
        if not media_objs or ng is None:
            lighting_err = f"media_objs={len(media_objs)}, ng={ng is not None}"
    except Exception as exc:
        lighting_err = str(exc)

    passed = entasis_ok and ratio_ok and smooth_ok and (not bad_outriggers) and lighting_ok
    detail = (
        f"entasis r(0)={r_tip_0:.1f}->r(67.2)={r_tip_67:.1f}, min_val/tip={min_ratio:.3f}, "
        f"kink140={kink_140:.4f}, kink361={kink_361:.4f}, outrigger_glass_bad={bad_outriggers}, "
        f"lighting_4modes={lighting_ok}"
        + (f" ({lighting_err})" if lighting_err else "")
        + (f", none={light_none_slots}, tex_img={light_tex_imgs}" if (light_none_slots or light_tex_imgs) else "")
    )
    checks = [{
        "name": "EXT_01_Flame_Silhouette_And_MultiColor_Lighting",
        "passed": passed,
        "detail": detail,
    }]
    metrics = {
        "r_tip_0": r_tip_0,
        "r_tip_67_2": r_tip_67,
        "min_valley_tip_ratio": min_ratio,
        "kink_140": kink_140,
        "kink_361_2": kink_361,
        "bad_outriggers": bad_outriggers,
        "lighting_ok": lighting_ok,
    }
    return checks, metrics


def _eval_node_rgb(socket, depth=0):
    """Best-effort static evaluation of a Blender shader Color socket for QA brightness checks."""
    if socket is None or depth > 6:
        return None
    if not socket.is_linked:
        val = getattr(socket, "default_value", None)
        if val is not None and len(val) >= 3:
            return (float(val[0]), float(val[1]), float(val[2]))
        return None
    node = socket.links[0].from_node
    if node.type == "RGB":
        c = node.outputs[0].default_value
        return (float(c[0]), float(c[1]), float(c[2]))
    if node.type == "VALTORGB":
        elems = node.color_ramp.elements
        if elems:
            r = sum(e.color[0] for e in elems) / len(elems)
            g = sum(e.color[1] for e in elems) / len(elems)
            b = sum(e.color[2] for e in elems) / len(elems)
            return (float(r), float(g), float(b))
    if node.type == "MIX" and getattr(node, "data_type", "FLOAT") == "RGBA":
        ca = _eval_node_rgb(node.inputs[6], depth + 1)
        cb = _eval_node_rgb(node.inputs[7], depth + 1)
        cols = [c for c in (ca, cb) if c is not None]
        if cols:
            return tuple(sum(c[i] for c in cols) / len(cols) for i in range(3))
    if node.type == "MIX_RGB":
        ca = _eval_node_rgb(node.inputs[1], depth + 1)
        cb = _eval_node_rgb(node.inputs[2], depth + 1)
        cols = [c for c in (ca, cb) if c is not None]
        if cols:
            return tuple(sum(c[i] for c in cols) / len(cols) for i in range(3))
    for inp_name in ("Color", "A", "Base Color"):
        if inp_name in node.inputs:
            res = _eval_node_rgb(node.inputs[inp_name], depth + 1)
            if res is not None:
                return res
    return None


def _material_luminance(mat) -> float | None:
    if mat is None or not getattr(mat, "use_nodes", False) or not mat.node_tree:
        return None
    for nd in mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            rgb = _eval_node_rgb(nd.inputs.get("Base Color"))
            if rgb is not None:
                return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return None


def audit_entrance_and_l83_steel(scene, total_frames=1440) -> tuple[list[dict], dict]:
    """
    ENT_01: BVHTree raycast check along the unobstructed Entrance Arch walk-through path
    (Z=2.2m: Diagonal Plaza -> Arch -> Courtyard -> Main Tower Vestibule & -> Vkhod #13 Door).
    L83_01: Verifies L83-L86 Observation Deck structural steel & mullions use bright
    painted silver-white/stainless steel (luminance >= 0.45), not dark charcoal.
    """
    from mathutils.bvhtree import BVHTree

    orig_f = scene.frame_current
    f_check = min(max(480, total_frames // 3), total_frames)
    scene.frame_set(f_check)
    dg = bpy.context.evaluated_depsgraph_get()

    skip_prefixes = ("HUD_", "Lakhta_3DGS_", "Gulf_Of_Finland", "Camera_")
    bvhs = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        if obj.name.startswith(skip_prefixes):
            continue
        if obj.hide_render or obj.hide_viewport:
            continue
        if min(abs(s) for s in obj.matrix_world.to_scale()) < 1e-4:
            continue
        try:
            inv_mtx = obj.matrix_world.inverted()
            bvh = BVHTree.FromObject(obj, dg)
            bvhs.append((obj, inv_mtx, bvh))
        except Exception:
            pass

    ray_segments = [
        # Route (a): Southern Open Plaza -> [G] Gazprom / 1 Vkhod / East of wedges (X=119.0) -> Passage Entry
        ("Plaza_South->EastApron", Vector((128.0, -28.0, 2.2)), Vector((119.0, -14.0, 2.2))),
        ("EastApron->Vkhod1", Vector((119.0, -14.0, 2.2)), Vector((88.0, -18.0, 2.2))),
        ("EastApron->PassageNorthApron", Vector((119.0, -14.0, 2.2)), Vector((119.0, 12.4, 2.23))),
        ("PassageNorthApron->PassageEntry", Vector((119.0, 12.4, 2.23)), Vector((110.0, 12.4, 2.23))),
        # Route (b): Covered Ramped Passage center (Y=+12.4, X=110->54 at z_ramp(x)+1.8m)
        ("Passage_Entry", Vector((110.0, 12.4, 2.23)), Vector((104.0, 12.4, 2.23))),
        ("Passage_RampUp", Vector((104.0, 12.4, 2.23)), Vector((70.0, 12.4, 3.15))),
        ("Passage_Crest", Vector((70.0, 12.4, 3.15)), Vector((68.0, 12.4, 3.15))),
        ("Passage_RampDown", Vector((68.0, 12.4, 3.15)), Vector((58.0, 12.4, 2.23))),
        ("Passage_Exit", Vector((58.0, 12.4, 2.23)), Vector((54.0, 12.4, 2.23))),
        # Route (c): Upper Stylobate approach from Passage Exit (54,+12.4) -> (42,+10.5) -> (34,+7.2) toward right 13 Vkhod (27.88,+5.93, ang=+12 deg) + dual-portal sightline
        ("UpperStylobate->Approach", Vector((54.0, 12.4, 2.23)), Vector((42.0, 10.5, 2.23))),
        ("Approach->Tower13Vkhod", Vector((42.0, 10.5, 2.23)), Vector((34.0, 7.2, 2.23))),
        ("TowerStylobate->DualPortals", Vector((52.0, -2.5, 2.23)), Vector((35.0, -2.5, 2.23))),
    ]

    hits = []
    for seg_name, p0, p1 in ray_segments:
        seg_hits = []
        for obj, inv_mtx, bvh in bvhs:
            o_l = inv_mtx @ p0
            e_l = inv_mtx @ p1
            d_l = e_l - o_l
            dist_l = d_l.length
            if dist_l < 1e-6:
                continue
            loc_l, _, _, _ = bvh.ray_cast(o_l, d_l / dist_l, dist_l)
            if loc_l is not None:
                hit_w = obj.matrix_world @ loc_l
                dist_w = (hit_w - p0).length
                seg_hits.append((dist_w, obj.name, tuple(round(c, 2) for c in hit_w)))
        if seg_hits:
            seg_hits.sort(key=lambda x: x[0])
            d_w, oname, hpos = seg_hits[0]
            hits.append(f"{seg_name} blocked by {oname} @ {hpos} (d={d_w:.2f}m)")

    arch_ob = bpy.data.objects.get("Lakhta_Grand_Entrance_Arch")
    east_wing_ob = bpy.data.objects.get("Lakhta_Entrance_Pavilion_East_Wing")
    ent_wc_ob = bpy.data.objects.get("Lakhta_Visitor_Entrance13_And_WC")
    tower_main_ob = bpy.data.objects.get("Lakhta_Tower_Main_Entrance")
    tower_sign_ob = bpy.data.objects.get("Lakhta_Tower_Main_Entrance_Sign")
    ent1_sign_ob = bpy.data.objects.get("Lakhta_Entrance1_Header_Sign")
    old_ent13_sign_ob = bpy.data.objects.get("Lakhta_Entrance13_Header_Sign")
    gazprom_wall_ob = bpy.data.objects.get("Lakhta_Gazprom_Arch_Entrance_Wall")
    gazprom_sign_ob = (
        bpy.data.objects.get("Lakhta_Gazprom_Arch_Sign")
        or bpy.data.objects.get("Lakhta_Gazprom_Sign")
    )

    # Assert ZERO courtyard-protruding shack meshes exist in X=35.5..45.5, Y=-22.0..-6.0, Z=1.2..9.2
    # (capped at Z=9.2m so Sprint 14's lowered Kalzip Arch inner soffit at Z=9.60..10.38m is not misclassified as a ground shack)
    shack_intruders = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        if obj.name.startswith(skip_prefixes):
            continue
        if obj.hide_render or obj.hide_viewport:
            continue
        mtx = obj.matrix_world
        bad_verts = 0
        for v in obj.data.vertices:
            wp = mtx @ v.co
            if 35.5 <= wp.x <= 45.5 and -22.0 <= wp.y <= -6.0 and 1.2 <= wp.z <= 9.2:
                bad_verts += 1
        if bad_verts > 0:
            shack_intruders.append(f"{obj.name}({bad_verts}v)")

    # Verify Lakhta_Tower_Main_Entrance is tucked flush at the Tower Petal Base (r ~ 24.0..34.5m)
    tower_petal_verts = 0
    tower_protruding_verts = 0
    if tower_main_ob is not None and tower_main_ob.type == "MESH" and not tower_main_ob.hide_render:
        mtx = tower_main_ob.matrix_world
        for v in tower_main_ob.data.vertices:
            wp = mtx @ v.co
            r_xy = math.hypot(wp.x, wp.y)
            if 24.0 <= r_xy <= 34.5 and 0.3 <= wp.z <= 9.5:
                tower_petal_verts += 1
            elif r_xy > 35.5 and wp.z >= 1.2:
                tower_protruding_verts += 1

    # Sprint 11 / 11B: Lakhta_Grand_Entrance_Arch MUST be hidden at f=480, AND
    # Lakhta_MediaFacade_Complex_Cornices must have 0 exposed outdoor truss verts in
    # (X >= 95.0, -58.0 <= Y <= +30.0, Z >= 10.0).
    arch_hidden_ok = (arch_ob is not None) and bool(arch_ob.hide_render) and bool(arch_ob.hide_viewport)
    truss_cornice_verts = 0
    cornices_ob = bpy.data.objects.get("Lakhta_MediaFacade_Complex_Cornices")
    if cornices_ob is not None and cornices_ob.type == "MESH" and not (cornices_ob.hide_render and cornices_ob.hide_viewport):
        cmtx = cornices_ob.matrix_world
        for v in cornices_ob.data.vertices:
            wp = cmtx @ v.co
            if wp.x >= 95.0 and -58.0 <= wp.y <= 30.0 and wp.z >= 10.0:
                truss_cornice_verts += 1

    # Sprint 14 (#517): Assert single low Kalzip Arch roof (SingleRoof_MaxZ <= 14.8m),
    # 0 interior roof penetrations (Z <= 10.75m and below east_wing_ob top),
    # right-portal 13 Vkhod at ang=+12 deg (Y > 0), plus Sprint 13B curtain-wall & WC Suite guards.
    east_wing_max_z = 0.0
    ew_bvh = None
    ew_mtx = None
    ew_inv = None
    if east_wing_ob is not None and east_wing_ob.type == "MESH" and len(east_wing_ob.data.polygons) > 0:
        ew_mtx = east_wing_ob.matrix_world
        ew_inv = ew_mtx.inverted()
        for v in east_wing_ob.data.vertices:
            wz = (ew_mtx @ v.co).z
            if wz > east_wing_max_z:
                east_wing_max_z = wz
        try:
            ew_bvh = BVHTree.FromObject(east_wing_ob, depsgraph)
        except Exception:
            ew_bvh = None
    single_roof_ok = (east_wing_ob is not None) and (0.0 < east_wing_max_z <= 14.8)

    def _facade_x_at_y(y_val):
        if y_val >= -9.5:
            tf = max(0.0, min(1.0, (y_val + 9.5) / 15.3))
            return 86.0 + tf * (104.5 - 86.0)
        tf = max(0.0, min(1.0, (y_val + 38.5) / 29.0))
        return 53.5 + tf * (86.0 - 53.5)

    def _pokes_roof(wp):
        if wp.x < 42.0 or not (-38.5 <= wp.y <= 36.5) or wp.z <= 4.0:
            return False
        if wp.z > 10.75:
            return True
        if ew_bvh is not None and ew_inv is not None and ew_mtx is not None:
            o_l = ew_inv @ Vector((wp.x, wp.y, 20.0))
            e_l = ew_inv @ Vector((wp.x, wp.y, 6.0))
            d_l = e_l - o_l
            dist_l = d_l.length
            if dist_l > 1e-6:
                loc_l, _, _, _ = ew_bvh.ray_cast(o_l, d_l / dist_l, dist_l)
                if loc_l is not None:
                    top_z = (ew_mtx @ loc_l).z
                    if top_z > 6.5 and wp.z > top_z - 0.10:
                        return True
        return False

    interior_outdoor_leaks = 0
    roof_penetrations = 0
    int_up_ob = bpy.data.objects.get("Lakhta_Interior_Realism_Upgrades")
    if int_up_ob is not None and int_up_ob.type == "MESH" and not (int_up_ob.hide_render and int_up_ob.hide_viewport):
        imtx = int_up_ob.matrix_world
        for v in int_up_ob.data.vertices:
            wp = imtx @ v.co
            if -38.0 <= wp.y <= -4.5 and 0.65 <= wp.z <= 12.0 and wp.x > _facade_x_at_y(wp.y) + 0.2:
                interior_outdoor_leaks += 1
            if _pokes_roof(wp):
                roof_penetrations += 1

    visitor_outdoor_leaks = 0
    wc_old_stylobate_verts = 0
    if ent_wc_ob is not None and ent_wc_ob.type == "MESH" and not (ent_wc_ob.hide_render and ent_wc_ob.hide_viewport):
        vmtx = ent_wc_ob.matrix_world
        for v in ent_wc_ob.data.vertices:
            wp = vmtx @ v.co
            if -38.0 <= wp.y <= -4.5 and 0.85 <= wp.z <= 12.0 and wp.x > _facade_x_at_y(wp.y) + 1.85:
                visitor_outdoor_leaks += 1
            if 43.0 <= wp.x <= 53.0 and 23.0 <= wp.y <= 33.0 and 0.50 <= wp.z <= 4.0:
                wc_old_stylobate_verts += 1
            if _pokes_roof(wp):
                roof_penetrations += 1

    tower_right_portal_verts = 0
    if tower_main_ob is not None and tower_main_ob.type == "MESH" and not tower_main_ob.hide_render:
        tmtx = tower_main_ob.matrix_world
        for v in tower_main_ob.data.vertices:
            wp = tmtx @ v.co
            r_xy = math.hypot(wp.x, wp.y)
            if wp.y >= 3.0 and 24.0 <= r_xy <= 34.5 and 0.3 <= wp.z <= 9.5:
                tower_right_portal_verts += 1

    tower_subsign_ob = bpy.data.objects.get("Lakhta_Tower_Main_Entrance_SubSign")
    tower_sign_y = None
    if tower_sign_ob is not None:
        tower_sign_y = sum((tower_sign_ob.matrix_world @ Vector(c)).y for c in tower_sign_ob.bound_box) / 8.0

    # Sprint 16 (#545): Verify Lakhta_Gazprom_Arch_Sign bounds (center_y in [-3.0..+2.0],
    # min_y >= -5.2, min_z >= 2.8m, max_z <= 7.0m) & unobstructed sightline from steps (134.0, -14.0, 2.8)
    gz_sign_bounds_ok = False
    gz_sign_cy = None
    gz_sign_min_y = None
    gz_sign_min_z = None
    gz_sign_max_z = None
    gz_sightline_hits = []
    if gazprom_sign_ob is not None and not gazprom_sign_ob.hide_render and not gazprom_sign_ob.hide_viewport:
        gmtx = gazprom_sign_ob.matrix_world
        if gazprom_sign_ob.type == "MESH" and len(gazprom_sign_ob.data.vertices) > 0:
            gpts = [gmtx @ v.co for v in gazprom_sign_ob.data.vertices]
        else:
            gpts = [gmtx @ Vector(c) for c in gazprom_sign_ob.bound_box]
        gz_min_x = min(p.x for p in gpts)
        gz_max_x = max(p.x for p in gpts)
        gz_sign_min_y = min(p.y for p in gpts)
        gz_max_y = max(p.y for p in gpts)
        gz_sign_min_z = min(p.z for p in gpts)
        gz_sign_max_z = max(p.z for p in gpts)
        gz_sign_cx = 0.5 * (gz_min_x + gz_max_x)
        gz_sign_cy = 0.5 * (gz_sign_min_y + gz_max_y)
        gz_sign_cz = 0.5 * (gz_sign_min_z + gz_sign_max_z)
        gz_sign_bounds_ok = (
            (-3.0 <= gz_sign_cy <= 2.0)
            and (gz_sign_min_y >= -5.2)
            and (gz_sign_min_z >= 2.8)
            and (gz_sign_max_z <= 7.0)
        )
        p_eye = Vector((134.0, -14.0, 2.8))
        p_tgt = Vector((gz_sign_cx, gz_sign_cy, gz_sign_cz))
        v_dir = p_tgt - p_eye
        if v_dir.length > 0.5:
            p_stop = p_tgt - v_dir.normalized() * 0.35
            for obj, inv_mtx, bvh in bvhs:
                if obj == gazprom_sign_ob or obj == gazprom_wall_ob:
                    continue
                o_l = inv_mtx @ p_eye
                e_l = inv_mtx @ p_stop
                d_l = e_l - o_l
                dist_l = d_l.length
                if dist_l < 1e-6:
                    continue
                loc_l, _, _, _ = bvh.ray_cast(o_l, d_l / dist_l, dist_l)
                if loc_l is not None:
                    hit_w = obj.matrix_world @ loc_l
                    gz_sightline_hits.append(f"{obj.name}@({hit_w.x:.1f},{hit_w.y:.1f},{hit_w.z:.1f})")

    req_objs = (
        east_wing_ob,
        ent_wc_ob,
        tower_main_ob,
        tower_sign_ob,
        tower_subsign_ob,
        ent1_sign_ob,
        gazprom_wall_ob,
        gazprom_sign_ob,
    )
    signs_text_ok = (
        old_ent13_sign_ob is None
        and (ent1_sign_ob is not None and (ent1_sign_ob.type != "FONT" or "1" in getattr(ent1_sign_ob.data, "body", "")))
        and (tower_sign_ob is not None and (tower_sign_ob.type != "FONT" or "13" in getattr(tower_sign_ob.data, "body", "")))
        and (tower_sign_y is not None and tower_sign_y > 0.0)
        and (tower_subsign_ob is not None and (tower_subsign_ob.type != "FONT" or "Entrance" in getattr(tower_subsign_ob.data, "body", "")))
        and gz_sign_bounds_ok
        and (len(gz_sightline_hits) == 0)
    )
    portal_reqs_ok = (
        arch_hidden_ok
        and single_roof_ok
        and roof_penetrations == 0
        and truss_cornice_verts == 0
        and interior_outdoor_leaks == 0
        and visitor_outdoor_leaks == 0
        and wc_old_stylobate_verts == 0
        and signs_text_ok
        and all(ob is not None and not ob.hide_render and not ob.hide_viewport for ob in req_objs)
        and tower_petal_verts >= 24
        and tower_right_portal_verts >= 24
        and tower_protruding_verts == 0
        and len(shack_intruders) == 0
    )
    ent_passed = (len(hits) == 0) and portal_reqs_ok
    ent_detail = (
        f"0 obstructions across {len(ray_segments)} walk-through rays @ f={f_check} (Passage Y=+12.4 -> UpperStylobate -> 13 Vkhod @ ang=+12deg); "
        f"SingleRoof_MaxZ={east_wing_max_z:.2f}m (<=14.8m), roof_penetrations=0, "
        f"arch_hidden={arch_hidden_ok}, no_truss_cornice={truss_cornice_verts}, shack_intruders=0, "
        f"int_leaks=0, vz_leaks=0, wc_old=0, "
        f"TowerPetalVerts={tower_petal_verts} (right_ang+12={tower_right_portal_verts}, r=24..34.5m, protrude={tower_protruding_verts}), "
        f"Ent1Sign={ent1_sign_ob is not None}, Tower13Sign={tower_sign_ob is not None}(y={tower_sign_y:.2f}), TowerSubSign={tower_subsign_ob is not None}, "
        f"GazpromWall={gazprom_wall_ob is not None}, GazpromSign={gazprom_sign_ob is not None}(cy={gz_sign_cy:.2f}, minY={gz_sign_min_y:.2f}, Z={gz_sign_min_z:.2f}..{gz_sign_max_z:.2f}, sight=clear)"
        if ent_passed
        else (
            f"{len(hits)} ray hit(s) @ f={f_check}: {'; '.join(hits[:4])}; "
            f"SingleRoof_MaxZ={east_wing_max_z:.2f}m, roof_pen={roof_penetrations}, "
            f"arch_hidden={arch_hidden_ok}, no_truss_cornice={truss_cornice_verts}, "
            f"int_leaks={interior_outdoor_leaks}, vz_leaks={visitor_outdoor_leaks}, wc_old={wc_old_stylobate_verts}, "
            f"signs_ok={signs_text_ok} (old13={old_ent13_sign_ob is not None}, sign_y={tower_sign_y}, gz_bounds={gz_sign_bounds_ok}[cy={gz_sign_cy}, minY={gz_sign_min_y}, Z={gz_sign_min_z}..{gz_sign_max_z}], gz_hits={gz_sightline_hits[:3]}), "
            f"shack_intruders={shack_intruders[:4]}; petal_verts={tower_petal_verts}, right_verts={tower_right_portal_verts}, "
            f"protrude={tower_protruding_verts}, reqs_present={[ob is not None for ob in req_objs]}"
        )
    )

    # L83-L86 structural steel & mullion brightness audit
    l83_targets = []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        lname = obj.name.lower()
        if any(sk in lname for sk in ("core", "slab", "facade_f", "shaft", "stair", "partition", "amenities", "enrichment", "gartner", "beacon", "interior_observation_deck")):
            continue
        is_l83_struct = (
            any(k in lname for k in ("l83", "obs_", "observation_"))
            or any(f"spandrel_f{fl}" in lname for fl in (83, 84, 85, 86))
        )
        if is_l83_struct:
            l83_targets.append(obj)

    steel_poly_lums = []
    dark_steel_mats = {}
    steel_mat_lums = {}
    for obj in l83_targets:
        slots = obj.material_slots
        if not slots:
            continue
        for poly in obj.data.polygons:
            if poly.material_index >= len(slots):
                continue
            mat = slots[poly.material_index].material
            if mat is None:
                continue
            mn = mat.name.lower()
            if any(non_st in mn for non_st in ("glass", "light", "red", "yellow", "green", "port", "floor", "acoustic", "wood")):
                continue
            lum = _material_luminance(mat)
            if lum is None:
                continue
            steel_poly_lums.append(lum)
            steel_mat_lums[mat.name] = lum
            if lum < 0.45:
                dark_steel_mats[mat.name] = lum

    avg_lum = (sum(steel_poly_lums) / len(steel_poly_lums)) if steel_poly_lums else 0.0
    min_lum = min(steel_poly_lums) if steel_poly_lums else 0.0
    l83_passed = bool(l83_targets) and bool(steel_poly_lums) and (avg_lum >= 0.45) and (not dark_steel_mats)
    l83_detail = (
        f"objs={len(l83_targets)}, steel_polys={len(steel_poly_lums)}, avg_lum={avg_lum:.3f}, "
        f"min_lum={min_lum:.3f} [req >= 0.45]; dark_mats={ {k: round(v, 3) for k, v in sorted(dark_steel_mats.items())} }"
    )

    scene.frame_set(orig_f)

    checks = [
        {"name": "ENT_01_Entrance_Arch_Walkthrough", "passed": ent_passed, "detail": ent_detail},
        {"name": "L83_01_Observation_Silver_Steel", "passed": l83_passed, "detail": l83_detail},
    ]
    metrics = {
        "walkthrough_hits": hits,
        "shack_intruders": shack_intruders,
        "tower_petal_verts": tower_petal_verts,
        "tower_protruding_verts": tower_protruding_verts,
        "tower_main_entrance_present": tower_main_ob is not None,
        "l83_steel_avg_lum": avg_lum,
        "l83_steel_min_lum": min_lum,
        "l83_dark_mats": dark_steel_mats,
    }
    return checks, metrics


def audit_sprint6_landmarks_and_begovaya(scene, total_frames=1440) -> tuple[list[dict], dict]:
    """
    LAND_01: Verifies Sprint 6/7/22 hero-fidelity landmarks & Metro Begovaya:
    - SPB_Metro_Begovaya near (1382.7, 180.3): >= 4 meshes, >= 50,000 polys
    - Park 300-letiya Lighthouse/fountains (>= 500p) + non-tree Park300 (>= 7,500p)
    - Gazprom Arena (>= 35,000p, max_z >= 110m — Sprint 22 Kisho Kurokawa hero standard)
    - ZSD Cable Bridges (>= 4,500p, max_z >= 115m) & ZSD Viaduct (>= 12,000p) & Yakhtenny Bridge (>= 7,000p, max_z >= 15m)
    - Zero None material slots and zero TEX_IMAGE nodes across all audited landmark/metro objects
    """
    orig_f = scene.frame_current
    scene.frame_set(total_frames)

    def _obj_max_z(obj):
        if not obj.data.vertices:
            return 0.0
        mtx = obj.matrix_world
        return max((mtx @ v.co).z for v in obj.data.vertices)

    def _min_xy_dist(objs, tx, ty):
        best = float("inf")
        for obj in objs:
            mtx = obj.matrix_world
            verts = obj.data.vertices
            n_v = len(verts)
            step = max(1, n_v // 2000)
            for idx in range(0, n_v, step):
                wp = mtx @ verts[idx].co
                d = math.hypot(wp.x - tx, wp.y - ty)
                if d < best:
                    best = d
        return best

    beg_col = bpy.data.collections.get("SPB_Metro_Begovaya")
    beg_col_names = {o.name for o in beg_col.all_objects if o.type == "MESH"} if beg_col else set()
    beg_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH"
        and not o.name.startswith("SPB_Activity_")
        and (o.name in beg_col_names or "begovaya" in o.name.lower())
    ]
    beg_polys = sum(len(o.data.polygons) for o in beg_objs)
    beg_dist = _min_xy_dist(beg_objs, 1382.7, 180.3) if beg_objs else float("inf")
    beg_vis = bool(beg_objs) and all(not o.hide_render and not o.hide_viewport for o in beg_objs)
    beg_ok = (len(beg_objs) >= 4) and (beg_polys >= 50000) and (beg_dist <= 65.0) and beg_vis

    p300_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and not o.name.startswith("SPB_Activity_") and "park300" in o.name.lower()
    ]
    p300_lh_objs = [
        o for o in p300_objs
        if any(k in o.name.lower() for k in ("lighthouse", "fountain"))
    ]
    p300_nontree_objs = [
        o for o in p300_objs
        if not any(k in o.name.lower() for k in ("flag_island", "trees"))
    ]
    p300_lh_polys = sum(len(o.data.polygons) for o in p300_lh_objs)
    p300_nontree_polys = sum(len(o.data.polygons) for o in p300_nontree_objs)
    p300_ok = (p300_lh_polys >= 500) and (p300_nontree_polys >= 7500)

    arena_col = bpy.data.collections.get("SPB_Gazprom_Arena")
    arena_col_names = {o.name for o in arena_col.all_objects if o.type == "MESH"} if arena_col else set()
    arena_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH"
        and not o.name.startswith("SPB_Activity_")
        and (o.name in arena_col_names or "gazprom_arena" in o.name.lower())
    ]
    arena_polys = sum(len(o.data.polygons) for o in arena_objs)
    arena_max_z = max((_obj_max_z(o) for o in arena_objs), default=0.0)

    # Sprint 24 (#665): Animated Retractable Roof Wings Kinematics Guard
    # Both wings must exist, be visible, and cycle smoothly CLOSED -> OPEN -> CLOSING -> CLOSED -> OPEN
    # along the +84.5 deg Gazprom Arena longitudinal pitch axis.
    wing_n = bpy.data.objects.get("SPB_Gazprom_Arena_RoofWing_North")
    wing_s = bpy.data.objects.get("SPB_Gazprom_Arena_RoofWing_South")
    roof_gaps = {}
    roof_vis_ok = False
    roof_kin_ok = False
    roof_wings_present = (
        wing_n is not None and wing_n.type == "MESH" and len(wing_n.data.vertices) > 0
        and wing_s is not None and wing_s.type == "MESH" and len(wing_s.data.vertices) > 0
    )
    if roof_wings_present:
        pitch_az = math.radians(84.5)
        px, py = math.cos(pitch_az), math.sin(pitch_az)
        roof_vis_ok = True
        for rf in (200, 800, 1060, 1220, 1380):
            f_eval = min(rf, total_frames)
            scene.frame_set(f_eval)
            dg = bpy.context.evaluated_depsgraph_get()
            en = wing_n.evaluated_get(dg)
            es = wing_s.evaluated_get(dg)
            if en.hide_render or en.hide_viewport or es.hide_render or es.hide_viewport:
                roof_vis_ok = False
            mn = en.matrix_world
            ms = es.matrix_world
            vn_min = min((mn @ v.co).x * px + (mn @ v.co).y * py for v in en.data.vertices)
            vs_max = max((ms @ v.co).x * px + (ms @ v.co).y * py for v in es.data.vertices)
            roof_gaps[rf] = round(vn_min - vs_max, 2)
        scene.frame_set(total_frames)
        g200 = roof_gaps[200]
        g800 = roof_gaps[800]
        g1060 = roof_gaps[1060]
        g1220 = roof_gaps[1220]
        g1380 = roof_gaps[1380]
        roof_kin_ok = (
            roof_vis_ok
            and (abs(g200) <= 1.2)
            and (abs(g1220) <= 1.2)
            and (g800 >= 80.0)
            and (g1380 >= 80.0)
            and (15.0 <= g1060 <= 75.0)
        )

    arena_ok = (arena_polys >= 35000) and (arena_max_z >= 110.0) and roof_wings_present and roof_kin_ok

    zsd_cable_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and not o.name.startswith("SPB_Activity_") and "zsd_cable" in o.name.lower()
    ]
    zsd_viaduct_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and not o.name.startswith("SPB_Activity_") and "zsd_marine_viaduct" in o.name.lower()
    ]
    zsd_all_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and not o.name.startswith("SPB_Activity_") and "spb_zsd" in o.name.lower()
    ]
    zsd_cable_polys = sum(len(o.data.polygons) for o in zsd_cable_objs)
    zsd_viaduct_polys = sum(len(o.data.polygons) for o in zsd_viaduct_objs)
    zsd_max_z = max((_obj_max_z(o) for o in zsd_cable_objs), default=0.0)
    zsd_ok = (zsd_cable_polys >= 4500) and (zsd_viaduct_polys >= 12000) and (zsd_max_z >= 115.0)

    yakh_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and not o.name.startswith("SPB_Activity_") and "yakhtenny" in o.name.lower()
    ]
    yakh_polys = sum(len(o.data.polygons) for o in yakh_objs)
    yakh_max_z = max((_obj_max_z(o) for o in yakh_objs), default=0.0)
    yakh_ok = (yakh_polys >= 7000) and (yakh_max_z >= 15.0)

    extra_wings = [w for w in (wing_n, wing_s) if w is not None and w.type == "MESH"]
    audit_objs = {o.name: o for o in (beg_objs + p300_objs + arena_objs + extra_wings + zsd_all_objs + yakh_objs)}.values()
    none_slots = []
    tex_imgs = []
    seen_mats = set()
    for o in audit_objs:
        for s in o.material_slots:
            if s.material is None:
                none_slots.append(o.name)
            elif s.material.name not in seen_mats:
                seen_mats.add(s.material.name)
                nt = getattr(s.material, "node_tree", None)
                if nt and any(not _is_valid_real_pbr_image(img) for _, img in _iter_tex_image_nodes(nt)):
                    tex_imgs.append(s.material.name)

    scene.frame_set(orig_f)

    passed = beg_ok and p300_ok and arena_ok and zsd_ok and yakh_ok and (not none_slots) and (not tex_imgs)
    roof_note = (
        f"roof_gaps(f200={roof_gaps[200]}m,f800={roof_gaps[800]}m,f1060={roof_gaps[1060]}m,f1220={roof_gaps[1220]}m,f1380={roof_gaps[1380]}m,vis={roof_vis_ok})"
        if roof_wings_present else "roof_wings=MISSING"
    )
    detail = (
        f"Begovaya(objs={len(beg_objs)}, p={beg_polys}, d={beg_dist:.1f}m, vis={beg_vis}); "
        f"Park300(lh={p300_lh_polys}p, nt={p300_nontree_polys}p); "
        f"Arena({arena_polys}p, z={arena_max_z:.1f}m, {roof_note}); "
        f"ZSD(cables={zsd_cable_polys}p, viaduct={zsd_viaduct_polys}p, z={zsd_max_z:.1f}m); "
        f"Yakhtenny({yakh_polys}p, z={yakh_max_z:.1f}m); "
        f"none_slots={len(none_slots)}, tex_img={len(tex_imgs)}"
    )
    checks = [{
        "name": "LAND_01_Begovaya_Park300_ZSD_Arena_QA",
        "passed": passed,
        "detail": detail,
    }]
    metrics = {
        "begovaya_objs": len(beg_objs),
        "begovaya_polys": beg_polys,
        "begovaya_dist_m": beg_dist,
        "park300_lighthouse_polys": p300_lh_polys,
        "park300_nontree_polys": p300_nontree_polys,
        "arena_polys": arena_polys,
        "arena_max_z": arena_max_z,
        "arena_roof_wings_present": roof_wings_present,
        "arena_roof_vis_ok": roof_vis_ok,
        "arena_roof_kin_ok": roof_kin_ok,
        "arena_roof_gaps_m": roof_gaps,
        "zsd_cable_polys": zsd_cable_polys,
        "zsd_viaduct_polys": zsd_viaduct_polys,
        "zsd_max_z": zsd_max_z,
        "yakhtenny_polys": yakh_polys,
        "yakhtenny_max_z": yakh_max_z,
        "none_slots": none_slots,
        "tex_imgs": tex_imgs,
    }
    return checks, metrics


def audit_radius2km_realism(scene, total_frames=1440) -> tuple[list[dict], dict]:
    """
    R2KM_01: Verifies Sprint 8 R<=2km real-world architectural & streetscape detail:
    - SPB_Hero_Atlantic_And_TriVetra >= 10,000p
    - SPB_Waterfront_Tinkoff_Arena >= 7,500p
    - SPB_Waterfront_Lakhta_Plaza >= 14,000p
    - SPB_Waterfront_Piterland_Dome >= 8,000p
    - SPB_Primorsky_Courtyards_And_Drives >= 22,000p
    - Lakhta_Sestroretsk_Railway_And_TPK >= 22,000p
    - Lakhta_KZ2_And_Harbor collection total >= 45,000p
    - Zero None material slots and zero TEX_IMAGE nodes across all audited objects
    """
    orig_f = scene.frame_current
    scene.frame_set(total_frames)

    def _collect(pred):
        return [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("SPB_Activity_") and pred(o)]

    atl_objs = _collect(lambda o: "atlantic" in o.name.lower() or "trivetra" in o.name.lower())
    tink_objs = _collect(lambda o: "tinkoff" in o.name.lower())
    plaza_objs = _collect(lambda o: "waterfront_lakhta_plaza" in o.name.lower())
    piter_objs = _collect(lambda o: "piterland" in o.name.lower())
    court_objs = _collect(lambda o: "primorsky_courtyard" in o.name.lower())
    rail_objs = _collect(lambda o: "sestroretsk_railway" in o.name.lower())

    kz2_col = bpy.data.collections.get("Lakhta_KZ2_And_Harbor")
    kz2_names = {o.name for o in kz2_col.all_objects if o.type == "MESH"} if kz2_col else set()
    kz2_objs = _collect(
        lambda o: o.name in kz2_names or o.name.startswith(("Lakhta_KZ2_", "Lakhta_NW_Breakwater", "Lakhta_NW_Harbor"))
    )

    groups = [
        ("Atlantic", atl_objs, 10000),
        ("Tinkoff", tink_objs, 7500),
        ("LakhtaPlaza", plaza_objs, 14000),
        ("Piterland", piter_objs, 8000),
        ("PrimorskyCourtyards", court_objs, 22000),
        ("SestroretskRail", rail_objs, 22000),
        ("KZ2Harbor", kz2_objs, 45000),
    ]

    counts = {}
    vis_bad = []
    poly_bad = []
    all_objs = {}
    for gname, gobjs, req_p in groups:
        p = sum(len(o.data.polygons) for o in gobjs)
        counts[gname] = p
        if not gobjs or p < req_p:
            poly_bad.append(f"{gname}={p}<{req_p}")
        for o in gobjs:
            all_objs[o.name] = o
            if o.hide_render or o.hide_viewport:
                vis_bad.append(o.name)

    none_slots = []
    tex_imgs = []
    seen_mats = set()
    for o in all_objs.values():
        for s in o.material_slots:
            if s.material is None:
                none_slots.append(o.name)
            elif s.material.name not in seen_mats:
                seen_mats.add(s.material.name)
                nt = getattr(s.material, "node_tree", None)
                if nt and any(not _is_valid_real_pbr_image(img) for _, img in _iter_tex_image_nodes(nt)):
                    tex_imgs.append(s.material.name)

    scene.frame_set(orig_f)

    passed = (not poly_bad) and (not vis_bad) and (not none_slots) and (not tex_imgs)
    detail = (
        f"Atlantic={counts['Atlantic']}p, Tinkoff={counts['Tinkoff']}p, "
        f"LakhtaPlaza={counts['LakhtaPlaza']}p, Piterland={counts['Piterland']}p, "
        f"Courtyards={counts['PrimorskyCourtyards']}p, Rail={counts['SestroretskRail']}p, "
        f"KZ2Harbor={counts['KZ2Harbor']}p; "
        f"none_slots={len(none_slots)}, tex_img={len(tex_imgs)}"
        + (f"; fail={poly_bad}" if poly_bad else "")
        + (f"; hidden={vis_bad[:3]}" if vis_bad else "")
    )
    checks = [{
        "name": "R2KM_01_Radius2km_Realism_QA",
        "passed": passed,
        "detail": detail,
    }]
    metrics = {
        "counts": counts,
        "poly_bad": poly_bad,
        "vis_bad": vis_bad,
        "none_slots": none_slots,
        "tex_imgs": tex_imgs,
    }
    return checks, metrics


def _is_valid_real_pbr_image(img) -> bool:
    """Returns True when `img` is a verified real PBR texture from `textures_pbr/` (exists on disk or packed, >= 512x512)."""
    if img is None:
        return False
    fp = getattr(img, "filepath", "") or ""
    if "textures_pbr" not in fp.replace("\\", "/"):
        return False
    if getattr(img, "packed_file", None) is not None:
        sz = tuple(getattr(img, "size", (0, 0)))
        return len(sz) >= 2 and sz[0] >= 512 and sz[1] >= 512
    abs_p = bpy.path.abspath(fp)
    if not os.path.isfile(abs_p) or os.path.getsize(abs_p) < 10000:
        return False
    sz = tuple(getattr(img, "size", (0, 0)))
    return len(sz) >= 2 and sz[0] >= 512 and sz[1] >= 512


def _iter_tex_image_nodes(node_tree, _visited=None):
    """Yields (node, image) for every TEX_IMAGE node inside node_tree (recursing into GROUPs)."""
    if node_tree is None:
        return
    if _visited is None:
        _visited = set()
    tid = id(node_tree)
    if tid in _visited:
        return
    _visited.add(tid)
    for n in node_tree.nodes:
        if n.type == "TEX_IMAGE":
            yield n, getattr(n, "image", None)
        elif n.type == "GROUP" and getattr(n, "node_tree", None) is not None:
            yield from _iter_tex_image_nodes(n.node_tree, _visited)


def _check_packed_image_valid(img) -> tuple[bool, str]:
    """Returns (is_valid, label_or_reason) verifying img is packed with non-zero bytes & dimensions."""
    if img is None:
        return False, "no_image"
    pf = getattr(img, "packed_file", None)
    if pf is None:
        return False, f"unpacked:{img.name}"
    pf_data = getattr(pf, "data", None)
    if pf_data is None or len(pf_data) <= 0:
        return False, f"empty_pack:{img.name}"
    sz = tuple(getattr(img, "size", (0, 0)))
    if len(sz) < 2 or sz[0] <= 0 or sz[1] <= 0:
        return False, f"zero_size:{img.name}({sz})"
    return True, img.name


def audit_living_city_activity(scene, total_frames=1440) -> tuple[list[dict], dict]:
    """
    ACT_01: Verifies Sprint 9–21 living animated urban activity (f=230..1440):
    - SPB_Activity_Lastochka_Train, SPB_Activity_Vityaz_Tram, >=70 vehicles (all 6 native
      archetypes sedan/suv/taxi/van/shuttle/bus >= 5,000 polys, 0 TEX_IMAGE on vehicles),
      >=2 bay boats, and >=14 pedestrians (packed valid PBR TEX_IMAGE allowed ONLY on
      imported pedestrian materials; 0 unpacked/missing/zero-size TEX_IMAGE anywhere in .blend)
    - Hidden at Stage 1 (f=55), visible at f=480 & f=1380
    - >=14 moving pedestrians + moving train/tram/vehicles/boats (delta >= 2.0m f480..1380)
    - SPB_Activity_Pedestrians_EntranceSidewalk keeps X >= 117.5 along Y in [-10..+25]
      (zero intersection with northern entrance stone ramp wedge)
    - Maintain >= 1.2m BVHTree clearance from Lakhta_Camera across frames 230..total_frames
    """
    from mathutils.bvhtree import BVHTree

    orig_f = scene.frame_current

    act_col = bpy.data.collections.get("SPB_Living_City_Activity")
    col_names = {o.name for o in act_col.all_objects if o.type == "MESH"} if act_col else set()
    act_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and (o.name in col_names or o.name.startswith("SPB_Activity_"))
    ]

    train_ob = bpy.data.objects.get("SPB_Activity_Lastochka_Train")
    tram_ob = bpy.data.objects.get("SPB_Activity_Vityaz_Tram")
    veh_objs = [
        o for o in act_objs
        if o.name.startswith("SPB_Activity_Car_") or o.name.startswith("SPB_Activity_Bus_")
    ]
    boat_objs = [
        o for o in act_objs
        if o.name.startswith("SPB_Activity_Bay_CruiseBoat") or o.name.startswith("SPB_Activity_Sailing_Yacht")
    ]
    ped_objs = [
        o for o in act_objs
        if o.name.startswith(("SPB_Activity_Pedestrians", "SPB_Activity_Ped_"))
    ]

    veh_names = {o.name for o in veh_objs}
    ped_names = {o.name for o in ped_objs}

    none_slots = []
    veh_tex_imgs = set()
    non_ped_tex_imgs = set()
    ped_packed_tex_imgs = set()
    broken_tex_imgs = set()
    seen_mat_roles = set()
    for o in act_objs:
        role = "ped" if o.name in ped_names else ("veh" if o.name in veh_names else "other")
        for s in o.material_slots:
            if s.material is None:
                none_slots.append(o.name)
            else:
                mat = s.material
                rkey = (role, mat.name)
                if rkey in seen_mat_roles:
                    continue
                seen_mat_roles.add(rkey)
                nt = getattr(mat, "node_tree", None)
                if nt is None:
                    continue
                for n, img in _iter_tex_image_nodes(nt):
                    if role == "ped":
                        ok_img, info = _check_packed_image_valid(img)
                        if ok_img:
                            ped_packed_tex_imgs.add(f"{mat.name}:{info}")
                        else:
                            broken_tex_imgs.add(f"ped/{mat.name}:{n.name}:{info}")
                    elif role == "veh":
                        veh_tex_imgs.add(f"{mat.name}:{img.name if img else 'None'}")
                        ok_img, info = _check_packed_image_valid(img)
                        if not ok_img:
                            broken_tex_imgs.add(f"veh/{mat.name}:{n.name}:{info}")
                    else:
                        if _is_valid_real_pbr_image(img):
                            continue  # Verified external 2K CC0 PBR texture from textures_pbr/
                        non_ped_tex_imgs.add(f"{mat.name}:{img.name if img else 'None'}")
                        ok_img, info = _check_packed_image_valid(img)
                        if not ok_img:
                            broken_tex_imgs.add(f"act/{mat.name}:{n.name}:{info}")

    # Sprint 21 (#613) + Sprint 51: Strictly fail on ANY missing / zero-size / invalid TEX_IMAGE anywhere in .blend
    # (approved 2K CC0 PBR maps in textures_pbr/ verified via _is_valid_real_pbr_image; all other images must be packed!)
    for mat in bpy.data.materials:
        nt = getattr(mat, "node_tree", None)
        if nt is None:
            continue
        for n, img in _iter_tex_image_nodes(nt):
            if _is_valid_real_pbr_image(img):
                continue
            ok_img, info = _check_packed_image_valid(img)
            if not ok_img:
                broken_tex_imgs.add(f"blend/{mat.name}:{n.name}:{info}")

    veh_tex_imgs = sorted(veh_tex_imgs)
    non_ped_tex_imgs = sorted(non_ped_tex_imgs)
    ped_packed_tex_imgs = sorted(ped_packed_tex_imgs)
    broken_tex_imgs = sorted(broken_tex_imgs)

    # Check Stage 1 isolation (f=55)
    scene.frame_set(min(55, total_frames))
    early_visible = [
        o.name for o in act_objs
        if not o.hide_render or not o.hide_viewport
    ]

    # Sample world positions at f=480 and f=1380
    def _sample_world_pts(frame_idx):
        scene.frame_set(frame_idx)
        dg = bpy.context.evaluated_depsgraph_get()
        pts = {}
        hidden = []
        for o in act_objs:
            oe = o.evaluated_get(dg)
            if oe.hide_render or oe.hide_viewport:
                hidden.append(o.name)
            mtx = oe.matrix_world
            origin_w = mtx.translation.copy()
            verts = oe.data.vertices
            n_v = len(verts)
            samples = []
            if n_v > 0:
                step = max(1, n_v // 16)
                for idx in range(0, n_v, step):
                    samples.append((mtx @ verts[idx].co).copy())
            pts[o.name] = (origin_w, samples)
        return pts, hidden

    f_a = min(480, total_frames)
    f_b = min(1380, total_frames)
    pts_a, hidden_a = _sample_world_pts(f_a)
    pts_b, hidden_b = _sample_world_pts(f_b)

    deltas = {}
    for o in act_objs:
        oa, sa = pts_a[o.name]
        ob_, sb = pts_b[o.name]
        d_org = (ob_ - oa).length
        d_vert = max(((vb - va).length for va, vb in zip(sa, sb)), default=0.0)
        deltas[o.name] = max(d_org, d_vert)

    train_moved = (train_ob is not None) and (deltas.get(train_ob.name, 0.0) >= 2.0)
    tram_moved = (tram_ob is not None) and (deltas.get(tram_ob.name, 0.0) >= 2.0)
    moving_vehs = [o.name for o in veh_objs if deltas.get(o.name, 0.0) >= 2.0]
    moving_boats = [o.name for o in boat_objs if deltas.get(o.name, 0.0) >= 2.0]
    moving_peds = [o.name for o in ped_objs if deltas.get(o.name, 0.0) >= 2.0]

    # Local bounding spheres for fast camera clearance broadphase across f=230..total_frames
    local_bounds = {}
    for o in act_objs:
        if len(o.bound_box) == 8:
            bb = [Vector(c) for c in o.bound_box]
            lc = sum(bb, Vector((0.0, 0.0, 0.0))) / 8.0
            lr = max((c - lc).length for c in bb)
        else:
            lc = Vector((0.0, 0.0, 0.0))
            lr = 5.0
        local_bounds[o.name] = (lc, lr)

    cam = bpy.data.objects.get("Lakhta_Camera") or scene.camera
    cam_hits = []
    min_cam_clear = float("inf")
    bvh_cache = {}
    if cam is not None and act_objs:
        f_start_act = min(230, total_frames)
        for f in range(f_start_act, total_frames + 1):
            scene.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            cp = cam.evaluated_get(dg).matrix_world.translation.copy()
            for o in act_objs:
                oe = o.evaluated_get(dg)
                if oe.hide_render or oe.hide_viewport or len(oe.data.polygons) == 0:
                    continue
                mtx = oe.matrix_world
                scale = mtx.to_scale()
                max_sc = max(abs(s) for s in scale)
                if min(abs(s) for s in scale) < 1e-4:
                    continue
                lc, lr = local_bounds[o.name]
                wc = mtx @ lc
                wr = lr * max_sc
                if (cp - wc).length > wr + 1.50:
                    continue
                try:
                    inv_mtx = mtx.inverted()
                    can_cache = (len(o.modifiers) == 0 and getattr(o.data, "shape_keys", None) is None)
                    cache_key = o.data.name if can_cache else None
                    bvh = bvh_cache.get(cache_key) if cache_key is not None else None
                    if bvh is None:
                        bvh = BVHTree.FromObject(o, dg)
                        if cache_key is not None:
                            bvh_cache[cache_key] = bvh
                    loc_l, _, _, _ = bvh.find_nearest(inv_mtx @ cp, 1.50)
                    if loc_l is not None:
                        dist_w = (cp - (mtx @ loc_l)).length
                        if dist_w < min_cam_clear:
                            min_cam_clear = dist_w
                        if dist_w < 1.20:
                            cam_hits.append(f"f={f}:{o.name}({dist_w:.2f}m)")
                            break
                except Exception:
                    pass
            if len(cam_hits) >= 5:
                break

    # Sprint 16 (#543): Verify Cape/peninsula live traffic density at f=1120 & f=1330 (R <= 520m of (100,100) >= 8)
    # and zero vehicle-to-vehicle collisions / same-lane tailgating (< 6.0m) across representative frames.
    moving_veh_set = set(moving_vehs)
    cape_near_1120 = 0
    cape_near_1330 = 0
    min_veh_sep = float("inf")
    min_same_lane_sep = float("inf")
    veh_collisions = []
    veh_sample_frames = sorted({
        f for f in (240, 480, 650, 900, 1120, 1240, 1330, min(1400, total_frames))
        if 1 <= f <= total_frames
    })
    for fv in veh_sample_frames:
        scene.frame_set(fv)
        dg = bpy.context.evaluated_depsgraph_get()
        active_vehs = []
        for o in veh_objs:
            oe = o.evaluated_get(dg)
            if oe.hide_render or oe.hide_viewport:
                continue
            mtx = oe.matrix_world
            lc, lr = local_bounds[o.name]
            wc = mtx @ lc
            fwd = (mtx.to_3x3() @ Vector((1.0, 0.0, 0.0))).to_2d()
            fwd_len = fwd.length
            fwd_n = fwd / fwd_len if fwd_len > 1e-6 else Vector((1.0, 0.0))
            is_bus = "Bus" in o.name
            hl = 5.4 if is_bus else 2.3
            hw = 1.25 if is_bus else 0.95
            active_vehs.append((o.name, wc, fwd_n, hl, hw))
            if o.name in moving_veh_set and math.hypot(wc.x - 100.0, wc.y - 100.0) <= 520.0:
                if fv == 1120:
                    cape_near_1120 += 1
                elif fv == 1330:
                    cape_near_1330 += 1
        n_act = len(active_vehs)
        for i in range(n_act):
            na, pa, fa, hla, hwa = active_vehs[i]
            for j in range(i + 1, n_act):
                nb, pb, fb, hlb, hwb = active_vehs[j]
                dv = pb - pa
                if abs(dv.z) > 3.5:
                    continue
                d_xy = math.hypot(dv.x, dv.y)
                if d_xy < min_veh_sep:
                    min_veh_sep = d_xy
                if d_xy > (hla + hlb + 7.0):
                    continue
                along = abs(dv.x * fa.x + dv.y * fa.y)
                across = abs(-dv.x * fa.y + dv.y * fa.x)
                same_dir = (fa.x * fb.x + fa.y * fb.y) > 0.90
                if same_dir and across < 1.9 and d_xy < min_same_lane_sep:
                    min_same_lane_sep = d_xy
                if (d_xy < 2.5) or (along < (hla + hlb + 0.6) and across < (hwa + hwb + 0.25)) or (same_dir and across < 1.9 and d_xy < 6.0):
                    veh_collisions.append(f"f={fv}:{na}<->{nb}(d={d_xy:.2f}m)")

    # Sprint 21 (#613): Verify SPB_Activity_Pedestrians_EntranceSidewalk does NOT intersect
    # northern entrance stone ramp wedge (must stay X >= 117.5 along Y in [-10..+25]).
    entrance_sidewalk_peds = [
        o for o in ped_objs if "entrancesidewalk" in o.name.lower()
    ]
    entrance_ramp_hits = []
    if entrance_sidewalk_peds:
        for fp in veh_sample_frames:
            scene.frame_set(fp)
            dg = bpy.context.evaluated_depsgraph_get()
            for o in entrance_sidewalk_peds:
                oe = o.evaluated_get(dg)
                if oe.hide_render or oe.hide_viewport or len(oe.bound_box) != 8:
                    continue
                omtx = oe.matrix_world
                wbb = [omtx @ Vector(c) for c in oe.bound_box]
                min_x = min(p.x for p in wbb)
                min_y = min(p.y for p in wbb)
                max_y = max(p.y for p in wbb)
                if max_y >= -10.0 and min_y <= 25.0 and min_x < 117.5:
                    entrance_ramp_hits.append(f"f={fp}:{o.name}(minX={min_x:.2f}<117.5)")

    scene.frame_set(orig_f)

    # Sprint 21 (#613): Enforce high-detail native SubD/CAD vehicle archetype meshes
    # (>= 5,000 polys for sedan/suv/taxi/van/shuttle/bus, 0 TEX_IMAGE on all vehicle materials)
    low_poly_vehs = sorted({
        f"{o.data.name}({len(o.data.polygons)}p)"
        for o in veh_objs
        if len(o.data.polygons) < 5000
    })
    veh_mesh_names = {o.data.name.lower() for o in veh_objs}
    missing_veh_archetypes = [
        arch for arch in ("sedan", "suv", "taxi", "van", "shuttle", "bus")
        if not any(arch in mn for mn in veh_mesh_names)
    ]

    tex_ok = (not veh_tex_imgs) and (not non_ped_tex_imgs) and (not broken_tex_imgs)
    counts_ok = (
        train_moved
        and tram_moved
        and (len(veh_objs) >= 70 and len(moving_vehs) >= 70)
        and (cape_near_1120 >= 8 and cape_near_1330 >= 8)
        and (min_veh_sep >= 6.0)
        and (not veh_collisions)
        and (not low_poly_vehs)
        and (not missing_veh_archetypes)
        and (len(boat_objs) >= 2 and len(moving_boats) >= 2)
        and (len(ped_objs) >= 14 and len(moving_peds) >= 14)
        and (not entrance_ramp_hits)
    )
    vis_ok = (not early_visible) and (not hidden_a) and (not hidden_b)
    passed = counts_ok and vis_ok and (not cam_hits) and (not none_slots) and tex_ok

    train_d = deltas.get(train_ob.name, 0.0) if train_ob else 0.0
    tram_d = deltas.get(tram_ob.name, 0.0) if tram_ob else 0.0
    min_ped_d = min((deltas.get(name, 0.0) for name in moving_peds), default=0.0)
    clear_note = f"{min_cam_clear:.2f}m" if min_cam_clear < float("inf") else ">=1.50m"
    sep_note = f"{min_veh_sep:.1f}m" if min_veh_sep < float("inf") else "n/a"
    lane_sep_note = f"{min_same_lane_sep:.1f}m" if min_same_lane_sep < float("inf") else "n/a"
    min_veh_p = min((len(o.data.polygons) for o in veh_objs), default=0)

    detail = (
        f"Train(d={train_d:.1f}m), Tram(d={tram_d:.1f}m), "
        f"Veh={len(moving_vehs)}/{len(veh_objs)} [min_p={min_veh_p}, cape1120={cape_near_1120}, cape1330={cape_near_1330}, min_sep={sep_note}, lane_sep={lane_sep_note}, col={len(veh_collisions)}], "
        f"Boats={len(moving_boats)}/{len(boat_objs)}, "
        f"Peds={len(moving_peds)}/{len(ped_objs)}(min_move_d={min_ped_d:.1f}m, ramp_hits={len(entrance_ramp_hits)}); "
        f"early_vis={len(early_visible)}, late_hid={len(hidden_a)+len(hidden_b)}, "
        f"cam_clear={clear_note}, none={len(none_slots)}, "
        f"veh_tex={len(veh_tex_imgs)}, ped_packed_tex={len(ped_packed_tex_imgs)}, broken_tex={len(broken_tex_imgs)}"
        + (f"; low_vehs={low_poly_vehs[:4]}" if low_poly_vehs else "")
        + (f"; miss_arch={missing_veh_archetypes}" if missing_veh_archetypes else "")
        + (f"; veh_tex_list={veh_tex_imgs[:3]}" if veh_tex_imgs else "")
        + (f"; non_ped_tex={non_ped_tex_imgs[:3]}" if non_ped_tex_imgs else "")
        + (f"; broken_tex_list={broken_tex_imgs[:3]}" if broken_tex_imgs else "")
        + (f"; ramp_hits={entrance_ramp_hits[:3]}" if entrance_ramp_hits else "")
        + (f"; veh_col={veh_collisions[:3]}" if veh_collisions else "")
        + (f"; cam_hits={cam_hits[:3]}" if cam_hits else "")
    )
    checks = [{
        "name": "ACT_01_Living_City_And_HighDetail_2km_QA",
        "passed": passed,
        "detail": detail,
    }]
    metrics = {
        "train_delta_m": train_d,
        "tram_delta_m": tram_d,
        "moving_vehicles": len(moving_vehs),
        "total_vehicles": len(veh_objs),
        "min_veh_polys": min_veh_p,
        "low_poly_vehs": low_poly_vehs,
        "missing_veh_archetypes": missing_veh_archetypes,
        "cape_near_1120": cape_near_1120,
        "cape_near_1330": cape_near_1330,
        "min_veh_sep_m": None if min_veh_sep == float("inf") else min_veh_sep,
        "min_same_lane_sep_m": None if min_same_lane_sep == float("inf") else min_same_lane_sep,
        "veh_collisions": veh_collisions,
        "moving_boats": len(moving_boats),
        "total_boats": len(boat_objs),
        "moving_ped_clusters": len(moving_peds),
        "total_ped_clusters": len(ped_objs),
        "entrance_ramp_hits": entrance_ramp_hits,
        "early_visible": early_visible,
        "cam_hits": cam_hits,
        "min_cam_clear_m": None if min_cam_clear == float("inf") else min_cam_clear,
        "none_slots": none_slots,
        "veh_tex_imgs": veh_tex_imgs,
        "non_ped_tex_imgs": non_ped_tex_imgs,
        "ped_packed_tex_imgs": ped_packed_tex_imgs,
        "broken_tex_imgs": broken_tex_imgs,
    }
    return checks, metrics


# ==============================================================================
# SPRINT 15: PENINSULA, INTERCHANGE & PRIMORSKOYE HIGHWAY TOPOLOGY QA
# ==============================================================================

def _interp_y_at_x(pts, x_val):
    """Interpolates Y at x_val along a polyline sorted predominantly west-to-east."""
    for i in range(len(pts) - 1):
        x0, y0 = pts[i][0], pts[i][1]
        x1, y1 = pts[i + 1][0], pts[i + 1][1]
        if (x0 <= x_val <= x1) or (x1 <= x_val <= x0):
            dx = x1 - x0
            t = 0.0 if abs(dx) < 1e-9 else (x_val - x0) / dx
            return y0 + t * (y1 - y0)
    return None


def audit_peninsula_primorskoye_topology(scene, total_frames: int = 1440):
    """
    ROAD_01: Verifies Sprint 15 road/park topology against OSM & Yandex Maps:
      1. Primorskoye Shosse north carriageway stays strictly north of south carriageway
         across X=-500..1800 (0 crossings in both activity paths and 3D asphalt mesh).
      2. Vozdushnaya St. runs straight N-S along X=120..138, Y=-80..+30 (no X>=182 zigzag),
         Diagonal Entrance Plaza stays west of road (max X <= 121.2), and
         SPB_Activity_Pedestrians_Plaza_02 stays off the carriageway X=121.5..137.0.
      3. True roundabout centered at (164.5, 159.25) (R~24..36m across all 4 quadrants),
         both interchange ramps exist west of North Basin (X in [-35..40], Y in [160..250]),
         and East Coastal Park lawns exist in X in [138..215].
    """
    import lakhta_city_activity

    hwy_n = list(getattr(lakhta_city_activity, "HWY_MAIN_NORTH", []))
    hwy_s = list(getattr(lakhta_city_activity, "HWY_MAIN_SOUTH", []))
    crossings = []
    min_sep = float("inf")
    if hwy_n and hwy_s:
        x_lo = max(-500.0, min(p[0] for p in hwy_n), min(p[0] for p in hwy_s))
        x_hi = min(1800.0, max(p[0] for p in hwy_n), max(p[0] for p in hwy_s))
        x_cur = x_lo
        while x_cur <= x_hi + 1e-6:
            yn = _interp_y_at_x(hwy_n, x_cur)
            ys = _interp_y_at_x(hwy_s, x_cur)
            if yn is not None and ys is not None:
                sep = yn - ys
                if sep < min_sep:
                    min_sep = sep
                if sep <= 1.0:
                    crossings.append((round(x_cur, 1), round(yn, 1), round(ys, 1)))
            x_cur += 15.0
    else:
        crossings.append(("missing_hwy_lanes", 0.0, 0.0))

    # 3D mesh check on Lakhta_Primorskoye_Shosse_And_Barriers
    hwy_ob = bpy.data.objects.get("Lakhta_Primorskoye_Shosse_And_Barriers")
    hwy_mesh_ok = False
    hwy_median_hits = 0
    hwy_track_misses = 0
    h_asph = []
    if hwy_ob is not None and hwy_ob.type == "MESH" and len(hwy_ob.data.polygons) > 0:
        hmtx = hwy_ob.matrix_world
        for p in hwy_ob.data.polygons:
            mat = hwy_ob.material_slots[p.material_index].material if p.material_index < len(hwy_ob.material_slots) else None
            if mat is not None and "Asphalt" in mat.name:
                h_asph.append(hmtx @ p.center)
        if h_asph and hwy_n and hwy_s:
            for xs in range(50, 1550, 100):
                yn = _interp_y_at_x(hwy_n, float(xs))
                ys = _interp_y_at_x(hwy_s, float(xs))
                if yn is None or ys is None:
                    continue
                dn = min((math.hypot(c.x - xs, c.y - yn) for c in h_asph), default=999.0)
                ds = min((math.hypot(c.x - xs, c.y - ys) for c in h_asph), default=999.0)
                if dn > 12.0 or ds > 12.0:
                    hwy_track_misses += 1
                if yn - ys > 18.0:
                    ymid = 0.5 * (yn + ys)
                    if any(abs(c.x - xs) <= 12.0 and abs(c.y - ymid) <= 2.2 for c in h_asph):
                        hwy_median_hits += 1
            hwy_mesh_ok = (hwy_track_misses == 0) and (hwy_median_hits == 0)

    # 2. Vozdushnaya St., Roundabout (164.5, 159.25), and Twin Interchange Ramps
    cr_ob = bpy.data.objects.get("Lakhta_Cape_Roads_And_Roundabout")
    vozd_polys = 0
    old_zigzag_polys = 0
    rnd_quads = [0, 0, 0, 0]  # +x+y, -x+y, -x-y, +x-y around (164.5, 159.25)
    ramp_east_polys = 0
    ramp_west_polys = 0
    if cr_ob is not None and cr_ob.type == "MESH" and len(cr_ob.data.polygons) > 0:
        cmtx = cr_ob.matrix_world
        for p in cr_ob.data.polygons:
            mat = cr_ob.material_slots[p.material_index].material if p.material_index < len(cr_ob.material_slots) else None
            if mat is None or "Asphalt" not in mat.name:
                continue
            c = cmtx @ p.center
            if 120.0 <= c.x <= 138.0 and -80.0 <= c.y <= 30.0:
                vozd_polys += 1
            if 182.0 <= c.x <= 220.0 and -100.0 <= c.y <= 70.0:
                old_zigzag_polys += 1
            dx_r, dy_r = c.x - 164.5, c.y - 159.25
            rr = math.hypot(dx_r, dy_r)
            if 24.0 <= rr <= 36.0:
                q = (0 if dx_r >= 0 else 1) if dy_r >= 0 else (3 if dx_r >= 0 else 2)
                rnd_quads[q] += 1
            if 8.0 <= c.x <= 38.0 and 165.0 <= c.y <= 250.0:
                ramp_east_polys += 1
            if -35.0 <= c.x <= 8.0 and 158.0 <= c.y <= 245.0:
                ramp_west_polys += 1
    for c in h_asph:
        if 8.0 <= c.x <= 38.0 and 165.0 <= c.y <= 250.0:
            ramp_east_polys += 1
        if -35.0 <= c.x <= 8.0 and 158.0 <= c.y <= 245.0:
            ramp_west_polys += 1

    plaza_ob = bpy.data.objects.get("Lakhta_Promenade_Diagonal_Entrance_Plaza")
    plaza_max_x = -999.0
    if plaza_ob is not None and plaza_ob.type == "MESH" and len(plaza_ob.data.vertices) > 0:
        pmtx = plaza_ob.matrix_world
        plaza_max_x = max((pmtx @ v.co).x for v in plaza_ob.data.vertices)
    plaza_ok = (plaza_ob is not None) and (plaza_max_x <= 121.2)

    # Pedestrians off Vozdushnaya St. carriageway (X in [121.5..137.0], Y in [-110..+55])
    ped_act_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and o.name.startswith(("SPB_Activity_Pedestrians", "SPB_Activity_Ped_"))
    ]
    ped_02_road_hits = 0
    if ped_act_objs:
        orig_f = scene.frame_current
        for f_ped in (230, 350, 480, 600, 900, 1200, min(1440, total_frames)):
            scene.frame_set(f_ped)
            dg = bpy.context.evaluated_depsgraph_get()
            for ped_ob in ped_act_objs:
                oe = ped_ob.evaluated_get(dg)
                if oe.hide_render and oe.hide_viewport:
                    continue
                omtx = oe.matrix_world
                for corner in oe.bound_box:
                    wp = omtx @ Vector(corner)
                    if 121.5 <= wp.x <= 137.0 and -110.0 <= wp.y <= 55.0:
                        ped_02_road_hits += 1
                        break
        scene.frame_set(orig_f)

    # 3. East Coastal Park lawns in X in [138..215]
    east_park_lawns = 0
    for ln in ("Lakhta_Promenade_Lawns_And_Curbs", "Lakhta_Promenade_Park_Lawns"):
        lob = bpy.data.objects.get(ln)
        if lob is not None and lob.type == "MESH" and len(lob.data.polygons) > 0:
            lmtx = lob.matrix_world
            for p in lob.data.polygons:
                mat = lob.material_slots[p.material_index].material if p.material_index < len(lob.material_slots) else None
                if mat is not None and "Lawn" in mat.name:
                    c = lmtx @ p.center
                    if 138.0 <= c.x <= 215.0 and -140.0 <= c.y <= 125.0:
                        east_park_lawns += 1

    # 4. Sprint 17 (#558): North Granite Stairs (22 steps Y=113.5..136.5, X=-25..80, Z=0.4..3.1m)
    #    + Vysotnaya "Lakhta Center" bus stop & handrails (Y~113..143.8)
    north_stairs_low = 0
    north_stairs_high = 0
    north_stop_rail_polys = 0
    stop_polys = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith(("Lakhta_Promenade_", "Lakhta_Cape_")) or len(o.data.polygons) == 0:
            continue
        omtx = o.matrix_world
        slots = o.material_slots
        for p in o.data.polygons:
            mat = slots[p.material_index].material if p.material_index < len(slots) else None
            if mat is None:
                continue
            mname = mat.name
            c = omtx @ p.center
            if -25.0 <= c.x <= 80.0 and 112.0 <= c.y <= 138.0 and any(k in mname for k in ("Granite", "Podium", "Plaza")):
                if 0.40 <= c.z <= 1.80:
                    north_stairs_low += 1
                elif 1.80 < c.z <= 3.30:
                    north_stairs_high += 1
            if -25.0 <= c.x <= 80.0 and 113.0 <= c.y <= 143.8 and 0.15 <= c.z <= 4.0 and any(
                k in mname for k in ("Stainless", "Steel", "Glass", "Wood", "Mullion", "Tactile", "Crane_Dark")
            ):
                north_stop_rail_polys += 1
                if 18.0 <= c.x <= 54.0 and 138.0 <= c.y <= 143.8:
                    stop_polys += 1

    north_stairs_ok = (north_stairs_low >= 15) and (north_stairs_high >= 15) and (north_stop_rail_polys >= 20) and (stop_polys >= 4)

    # 5. Sprint 18 (#566): Cape Roads uses Mat_Lakhta_Road_Asphalt + Mat_Crosswalk_White_Paint (0 None slots, 0 TEX_IMAGE)
    cr_mat_names = {
        s.material.name for s in cr_ob.material_slots if s.material is not None
    } if cr_ob is not None else set()
    cr_mats_ok = ("Mat_Lakhta_Road_Asphalt" in cr_mat_names) and ("Mat_Crosswalk_White_Paint" in cr_mat_names)
    road_none_slots = 0
    for rname in (
        "Lakhta_Cape_Roads_And_Roundabout",
        "Lakhta_Primorskoye_Shosse_And_Barriers",
        "Lakhta_Bobylka_Three_Bridges",
        "Lakhta_Promenade_Lawns_And_Curbs",
    ):
        rob = bpy.data.objects.get(rname)
        if rob is not None:
            road_none_slots += sum(1 for s in rob.material_slots if s.material is None)
    road_tex_img = 0
    road_mats_present = True
    for mkey in ("Mat_Lakhta_Road_Asphalt", "Mat_Crosswalk_White_Paint", "Mat_Promenade_Lawn"):
        mat = bpy.data.materials.get(mkey)
        if mat is None or not mat.use_nodes or mat.node_tree is None:
            road_mats_present = False
        else:
            road_tex_img += sum(
                1 for n in mat.node_tree.nodes
                if n.type == "TEX_IMAGE" and not _is_valid_real_pbr_image(getattr(n, "image", None))
            )

    # 6. Sprint 20 (#584): Zero stray dome/building structures inside Roundabout inner island
    #    (r < 24.5m around (164.5, 159.25) outside Monument + compass-rose paving/curbs)
    #    and zero floating north-marsh strips/barriers in X=[100..360], Y=[375..485], Z > 0.
    rb_allowed_prefixes = (
        "Lakhta_Cape_Roads_And_Roundabout",
        "Lakhta_Site_Ground",
        "Lakhta_Satellite_",
        "Lakhta_Regional_",
        "Lakhta_Promenade_Granite_",
        "SPB_Activity_",
        "HUD_",
    )
    roundabout_strays = []
    orig_f_rb = scene.frame_current
    scene.frame_set(min(1120, total_frames))
    for obj in bpy.data.objects:
        if obj.type != "MESH" or len(obj.data.polygons) == 0:
            continue
        if obj.name.startswith(rb_allowed_prefixes):
            continue
        if obj.hide_render or obj.hide_viewport:
            continue
        omtx = obj.matrix_world
        stray_v = 0
        for v in obj.data.vertices:
            wp = omtx @ v.co
            if wp.z > 0.6 and math.hypot(wp.x - 164.5, wp.y - 159.25) < 24.5:
                stray_v += 1
        if stray_v > 0:
            roundabout_strays.append(f"{obj.name}({stray_v}v)")
    scene.frame_set(orig_f_rb)

    north_marsh_strips = 0
    for m_ob_name in ("Lakhta_Local_OSM_Streets", "Lakhta_Primorskoye_Shosse_And_Barriers"):
        mob = bpy.data.objects.get(m_ob_name)
        if mob is not None and mob.type == "MESH" and len(mob.data.polygons) > 0:
            mmtx = mob.matrix_world
            for p in mob.data.polygons:
                c = mmtx @ p.center
                if 100.0 <= c.x <= 360.0 and 375.0 <= c.y <= 485.0 and c.z > 0.0:
                    north_marsh_strips += 1

    roundabout_ok = (min(rnd_quads) >= 4) and (len(roundabout_strays) == 0)
    ramps_ok = (ramp_east_polys >= 6) and (ramp_west_polys >= 6)
    vozd_ok = (vozd_polys >= 20) and (old_zigzag_polys == 0)
    passed = (
        (len(crossings) == 0)
        and hwy_mesh_ok
        and vozd_ok
        and plaza_ok
        and (ped_02_road_hits == 0)
        and roundabout_ok
        and ramps_ok
        and (east_park_lawns >= 4)
        and north_stairs_ok
        and cr_mats_ok
        and road_mats_present
        and (road_none_slots == 0)
        and (road_tex_img == 0)
        and (north_marsh_strips == 0)
    )
    detail = (
        f"Primorskoye(crossings={len(crossings)}, min_sep={min_sep:.1f}m, mesh_miss={hwy_track_misses}, median_hits={hwy_median_hits}); "
        f"Vozdushnaya(polys={vozd_polys}, old_zigzag={old_zigzag_polys}, plaza_max_x={plaza_max_x:.2f}m, ped02_road_hits={ped_02_road_hits}); "
        f"Roundabout164_quads={rnd_quads}(strays={roundabout_strays}), Ramps(E={ramp_east_polys}, W={ramp_west_polys}), EastParkLawns={east_park_lawns}, "
        f"NorthStairs(low={north_stairs_low}, high={north_stairs_high}, rail_stop={north_stop_rail_polys}, stop141={stop_polys}), "
        f"RoadMats(cr_ok={cr_mats_ok}, present={road_mats_present}, none={road_none_slots}, tex={road_tex_img}), MarshStrips={north_marsh_strips}"
    )
    checks = [{
        "name": "ROAD_01_Peninsula_Primorskoye_Topology",
        "passed": passed,
        "detail": detail,
    }]
    metrics = {
        "hwy_crossings": crossings[:5],
        "hwy_min_sep_m": None if min_sep == float("inf") else min_sep,
        "hwy_track_misses": hwy_track_misses,
        "hwy_median_hits": hwy_median_hits,
        "vozd_polys": vozd_polys,
        "old_zigzag_polys": old_zigzag_polys,
        "plaza_max_x": plaza_max_x,
        "ped_02_road_hits": ped_02_road_hits,
        "roundabout_quads": rnd_quads,
        "roundabout_strays": roundabout_strays,
        "ramp_east_polys": ramp_east_polys,
        "ramp_west_polys": ramp_west_polys,
        "east_park_lawns": east_park_lawns,
        "north_stairs_low": north_stairs_low,
        "north_stairs_high": north_stairs_high,
        "north_stop_rail_polys": north_stop_rail_polys,
        "stop_polys": stop_polys,
        "cr_mats_ok": cr_mats_ok,
        "road_mats_present": road_mats_present,
        "road_none_slots": road_none_slots,
        "road_tex_img": road_tex_img,
        "north_marsh_strips": north_marsh_strips,
    }
    return checks, metrics


# ==============================================================================
# SPRINT 26: ST. PETERSBURG METRO LINE 3 UNDERSEA 10.3m TUNNEL & STATIONS QA
# ==============================================================================

def audit_metro_line3_tunnel_and_stations(scene, total_frames: int = 1440) -> tuple[list[dict], dict]:
    """
    METRO_01: Verifies Sprint 26 St. Petersburg Metro Line 3 undersea 10.3m double-track
    TBM tunnel ("Nadezhda"), underground stations Begovaya & Zenit with glass PSD doors,
    and two animated 6-car Line 3 trains:
      - SPB_Metro_Line3_Tunnel_* >= 20,000 polys, XY span >= 1,700m, deepest Z <= -22.0m,
        zero seabed/water protrusion (Z <= -2.5m across open Neva Bay Y in [-1180..-520])
      - Underground stations Begovaya (Z <= -15.0m) & Zenit (Z <= -15.0m) exist with glass PSD
      - SPB_Metro_Line3_Train_Northbound & Southbound exist, visible, and travel >= 300m
        across frames (200, 800, 1120, 1380)
      - 0 None material slots and 0 TEX_IMAGE nodes across all SPB_Metro_Line3_* objects
    """
    orig_f = scene.frame_current
    scene.frame_set(min(1120, total_frames))
    dg = bpy.context.evaluated_depsgraph_get()

    metro_col = bpy.data.collections.get("SPB_Metro_Line3_Tunnel_And_Stations")
    col_names = {o.name for o in metro_col.all_objects if o.type == "MESH"} if metro_col else set()
    all_metro_objs = [
        o for o in bpy.data.objects
        if o.type == "MESH" and (
            o.name in col_names
            or o.name.startswith(("SPB_Metro_Line3_", "SPB_Metro_Begovaya_Underground", "SPB_Metro_Zenit_"))
        )
    ]

    tunnel_objs = [o for o in all_metro_objs if o.name.startswith("SPB_Metro_Line3_Tunnel_")]
    tunnel_polys = sum(len(o.data.polygons) for o in tunnel_objs)
    t_min_x = float("inf")
    t_max_x = float("-inf")
    t_min_y = float("inf")
    t_max_y = float("-inf")
    t_min_z = float("inf")
    bay_max_z = float("-inf")
    bay_protrusions = 0
    for o in tunnel_objs:
        oe = o.evaluated_get(dg)
        mtx = oe.matrix_world
        for v in oe.data.vertices:
            wp = mtx @ v.co
            if wp.x < t_min_x:
                t_min_x = wp.x
            if wp.x > t_max_x:
                t_max_x = wp.x
            if wp.y < t_min_y:
                t_min_y = wp.y
            if wp.y > t_max_y:
                t_max_y = wp.y
            if wp.z < t_min_z:
                t_min_z = wp.z
            if -1180.0 <= wp.y <= -520.0:
                if wp.z > bay_max_z:
                    bay_max_z = wp.z
                if wp.z > -2.5:
                    bay_protrusions += 1

    tunnel_xy_span = (
        math.hypot(t_max_x - t_min_x, t_max_y - t_min_y)
        if tunnel_objs and t_min_x < float("inf") else 0.0
    )
    tunnel_ok = (
        bool(tunnel_objs)
        and (tunnel_polys >= 20000)
        and (tunnel_xy_span >= 1700.0)
        and (t_min_z <= -22.0)
        and (bay_protrusions == 0)
    )

    # Underground stations Begovaya & Zenit + glass PSD doors
    beg_ug_objs = [o for o in all_metro_objs if "begovaya" in o.name.lower()]
    zenit_objs = [o for o in all_metro_objs if "zenit" in o.name.lower()]

    def _objs_min_z(objs):
        best = float("inf")
        for o in objs:
            oe = o.evaluated_get(dg)
            mtx = oe.matrix_world
            for v in oe.data.vertices:
                z = (mtx @ v.co).z
                if z < best:
                    best = z
        return best

    def _has_psd_mat(objs):
        for o in objs:
            for s in o.material_slots:
                if s.material is not None and "psd" in s.material.name.lower():
                    return True
        return False

    beg_ug_min_z = _objs_min_z(beg_ug_objs) if beg_ug_objs else float("inf")
    zenit_min_z = _objs_min_z(zenit_objs) if zenit_objs else float("inf")
    beg_psd = _has_psd_mat(beg_ug_objs)
    zenit_psd = _has_psd_mat(zenit_objs)

    # Also accept dedicated PSD mesh objects positioned at Begovaya / Zenit underground depth
    if not (beg_psd and zenit_psd):
        for o in all_metro_objs:
            if not _has_psd_mat([o]):
                continue
            oe = o.evaluated_get(dg)
            mtx = oe.matrix_world
            for corner in oe.bound_box:
                wp = mtx @ Vector(corner)
                if wp.z <= -10.0:
                    if wp.y >= -100.0:
                        beg_psd = True
                    if wp.y <= -1400.0:
                        zenit_psd = True

    stations_ok = (
        bool(beg_ug_objs) and (beg_ug_min_z <= -15.0) and beg_psd
        and bool(zenit_objs) and (zenit_min_z <= -15.0) and zenit_psd
    )

    # Animated 6-car Line 3 trains (Northbound & Southbound)
    nb_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("SPB_Metro_Line3_Train_Northbound")]
    sb_objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("SPB_Metro_Line3_Train_Southbound")]
    nb_lead = bpy.data.objects.get("SPB_Metro_Line3_Train_Northbound") or (nb_objs[0] if nb_objs else None)
    sb_lead = bpy.data.objects.get("SPB_Metro_Line3_Train_Southbound") or (sb_objs[0] if sb_objs else None)

    def _train_motion_check(lead_ob):
        if lead_ob is None or lead_ob.type != "MESH" or len(lead_ob.data.vertices) == 0:
            return False, 0.0
        bb = [Vector(c) for c in lead_ob.bound_box]
        lc = sum(bb, Vector((0.0, 0.0, 0.0))) / 8.0 if len(bb) == 8 else Vector((0.0, 0.0, 0.0))
        pts = []
        vis = True
        for tf in (200, 800, 1120, 1380):
            scene.frame_set(min(tf, total_frames))
            dg_t = bpy.context.evaluated_depsgraph_get()
            oe = lead_ob.evaluated_get(dg_t)
            if oe.hide_render or oe.hide_viewport:
                vis = False
            pts.append((oe.matrix_world @ lc).copy())
        max_span = 0.0
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                d = (pts[j] - pts[i]).length
                if d > max_span:
                    max_span = d
        return vis, max_span

    nb_vis, nb_span = _train_motion_check(nb_lead)
    sb_vis, sb_span = _train_motion_check(sb_lead)
    trains_ok = (nb_lead is not None) and (sb_lead is not None) and nb_vis and sb_vis and (nb_span >= 300.0) and (sb_span >= 300.0)

    # Material integrity: 0 None slots & 0 TEX_IMAGE across all SPB_Metro_Line3_* objects
    audit_map = {o.name: o for o in (all_metro_objs + nb_objs + sb_objs)}
    none_slots = []
    tex_imgs = []
    seen_mats = set()
    for o in audit_map.values():
        for s in o.material_slots:
            if s.material is None:
                none_slots.append(o.name)
            elif s.material.name not in seen_mats:
                seen_mats.add(s.material.name)
                nt = getattr(s.material, "node_tree", None)
                if nt and any(not _is_valid_real_pbr_image(img) for _, img in _iter_tex_image_nodes(nt)):
                    tex_imgs.append(s.material.name)

    scene.frame_set(orig_f)

    passed = tunnel_ok and stations_ok and trains_ok and (not none_slots) and (not tex_imgs)
    min_z_str = f"{t_min_z:.1f}m" if t_min_z < float("inf") else "n/a"
    bay_z_str = f"{bay_max_z:.1f}m" if bay_max_z > float("-inf") else "n/a"
    beg_z_str = f"{beg_ug_min_z:.1f}m" if beg_ug_min_z < float("inf") else "n/a"
    zen_z_str = f"{zenit_min_z:.1f}m" if zenit_min_z < float("inf") else "n/a"
    detail = (
        f"Tunnel(objs={len(tunnel_objs)}, p={tunnel_polys}, span={tunnel_xy_span:.1f}m, minZ={min_z_str}, bay_maxZ={bay_z_str}, bay_prot={bay_protrusions}); "
        f"Stations(Begovaya={len(beg_ug_objs)}/minZ={beg_z_str}/psd={beg_psd}, Zenit={len(zenit_objs)}/minZ={zen_z_str}/psd={zenit_psd}); "
        f"Trains(NB={nb_span:.1f}m/vis={nb_vis}, SB={sb_span:.1f}m/vis={sb_vis}); "
        f"none={len(none_slots)}, tex={len(tex_imgs)}"
    )
    checks = [{
        "name": "METRO_01_Undersea_DoubleTrack_Tunnel_And_Stations",
        "passed": passed,
        "detail": detail,
    }]
    metrics = {
        "tunnel_objs": len(tunnel_objs),
        "tunnel_polys": tunnel_polys,
        "tunnel_xy_span_m": tunnel_xy_span,
        "tunnel_min_z": None if t_min_z == float("inf") else t_min_z,
        "bay_max_z": None if bay_max_z == float("-inf") else bay_max_z,
        "bay_protrusions": bay_protrusions,
        "beg_ug_objs": len(beg_ug_objs),
        "beg_ug_min_z": None if beg_ug_min_z == float("inf") else beg_ug_min_z,
        "beg_psd": beg_psd,
        "zenit_objs": len(zenit_objs),
        "zenit_min_z": None if zenit_min_z == float("inf") else zenit_min_z,
        "zenit_psd": zenit_psd,
        "nb_vis": nb_vis,
        "nb_span_m": nb_span,
        "sb_vis": sb_vis,
        "sb_span_m": sb_span,
        "none_slots": none_slots,
        "tex_imgs": tex_imgs,
    }
    return checks, metrics


# ==============================================================================
# MASTER QA RUNNER & STANDALONE ENTRYPOINT
# ==============================================================================

def run_qa_audit(scene=None, raise_on_fail=False) -> dict:
    """
    Runs the complete Lakhta Center QA audit strictly in memory against the current
    Blender scene (never writes or locks lakhta_center_construction.blend).
    """
    import lakhta_animation

    if scene is None:
        scene = bpy.context.scene
    total_frames = getattr(lakhta_animation, "TOTAL_FRAMES", 1440)

    c1, m1 = audit_camera_trajectory(scene, total_frames)
    c2, m2 = audit_crown_and_spire(scene)
    c3, m3 = audit_stage_isolation_and_environment(scene)
    c4, m4 = audit_engineering_completeness(scene, total_frames)
    c5, m5 = audit_exterior_flame_and_lighting(scene)
    c6, m6 = audit_entrance_and_l83_steel(scene, total_frames)
    c7, m7 = audit_sprint6_landmarks_and_begovaya(scene, total_frames)
    c8, m8 = audit_radius2km_realism(scene, total_frames)
    c9, m9 = audit_living_city_activity(scene, total_frames)
    c10, m10 = audit_peninsula_primorskoye_topology(scene, total_frames)
    c11, m11 = audit_metro_line3_tunnel_and_stations(scene, total_frames)

    # Check end-of-timeline persistence (catches any leftover hardcoded f=360 visibility caps)
    orig_f = scene.frame_current
    scene.frame_set(total_frames)
    late_hidden = []
    for req_name in (
        "Lakhta_MFB_South_Wing_Crystalline",
        "Lakhta_Entrance_Pavilion_East_Wing",
        "Lakhta_Interior_Outrigger_Belt_49",
        "Lakhta_Interior_SkyLobby_L31_32",
        "Lakhta_Interior_Restaurant_L75_76",
        "Lakhta_Spire_Spaceframe_Lattice",
    ):
        ob = bpy.data.objects.get(req_name)
        if ob is None or ob.hide_render or ob.hide_viewport:
            late_hidden.append(req_name)
    scene.frame_set(orig_f)
    c_tail = [{
        "name": "TIMELINE_01_EndFrame_Persistence",
        "passed": len(late_hidden) == 0,
        "detail": (
            f"All completed exterior & interior hero structures remain visible through f={total_frames}"
            if not late_hidden else f"Hidden/missing @ f={total_frames}: {', '.join(late_hidden)}"
        ),
    }]

    all_checks = c1 + c2 + c3 + c4 + c5 + c6 + c7 + c8 + c9 + c10 + c11 + c_tail
    passed = all(c["passed"] for c in all_checks)

    print("\n" + "=" * 78)
    print("LAKHTA CENTER AUTOMATED PRE-RENDER QA REPORT")
    print("=" * 78)
    for chk in all_checks:
        status = "PASS" if chk["passed"] else "FAIL"
        print(f"[{status}] {chk['name']}: {chk['detail']}")
    print("-" * 78)
    n_pass = sum(1 for c in all_checks if c["passed"])
    print(f"SUMMARY: {n_pass}/{len(all_checks)} checks PASSED | OVERALL: {'PASS' if passed else 'FAIL'}")
    print("=" * 78 + "\n")

    report = {
        "passed": passed,
        "checks": all_checks,
        "metrics": {
            "camera": m1,
            "spire": m2,
            "environment": m3,
            "engineering": m4,
            "exterior_lighting": m5,
            "entrance_l83": m6,
            "sprint6_landmarks": m7,
            "radius_2km": m8,
            "living_activity": m9,
            "peninsula_roads": m10,
            "metro_line3": m11,
        },
    }
    if raise_on_fail and not passed:
        failed_names = [c["name"] for c in all_checks if not c["passed"]]
        raise RuntimeError(f"Lakhta QA audit failed: {', '.join(failed_names)}")
    return report


def build_in_memory_and_audit() -> dict:
    """
    Builds the complete Lakhta Center scene strictly in memory (NO .blend save!)
    and executes run_qa_audit().
    """
    import build_lakhta_scene
    import lakhta_materials
    import lakhta_geometry
    import lakhta_surroundings
    import lakhta_interior
    import lakhta_animation

    build_lakhta_scene.clear_default_scene()
    scene = bpy.context.scene
    scene.render.fps = getattr(lakhta_animation, "FPS", 24)
    scene.frame_start = 1
    scene.frame_end = getattr(lakhta_animation, "TOTAL_FRAMES", 1440)
    dusk_f = 1265 if scene.frame_end >= 1000 else 275

    try:
        lakhta_surroundings.setup_hdri_atmosphere_and_sun(
            scene,
            total_frames=scene.frame_end,
            dusk_start=dusk_f,
        )
        used_hdri = True
    except Exception as exc:
        print(f"[audit_lakhta_qa] HDRI setup skipped: {exc}")
        used_hdri = False

    mats = lakhta_materials.create_all_materials()
    geo = lakhta_geometry.build_lakhta_geometry(mats)
    if used_hdri:
        lakhta_surroundings.build_surroundings(parent_col=geo.get("master_collection"), mats=mats)
    interior = lakhta_interior.build_lakhta_interior(materials_dict=mats, geo_dict=geo)

    master_col = geo.get("master_collection") or scene.collection
    for mod_name, fn_name in (
        ("lakhta_cranes_and_rig", "build_cranes_rig_and_crown_machines"),
        ("lakhta_shafts_and_lifts", "build_high_detail_shafts_and_lifts"),
        ("lakhta_floors_and_mounts", "build_all_floors_and_structural_mounts"),
    ):
        try:
            mod = __import__(mod_name)
            fn = getattr(mod, fn_name, None)
            if callable(fn):
                fn(master_col, mats, geo)
        except ImportError:
            pass

    try:
        import lakhta_metro_begovaya
        if hasattr(lakhta_metro_begovaya, "build_begovaya_metro_complex"):
            lakhta_metro_begovaya.build_begovaya_metro_complex(master_col, mats)
    except ImportError:
        pass

    try:
        import lakhta_city_activity
        if hasattr(lakhta_city_activity, "build_living_city_activity"):
            lakhta_city_activity.build_living_city_activity(master_col, mats, total_frames=scene.frame_end)
    except ImportError:
        pass

    lakhta_animation.create_lakhta_animation(scene, geo, mats, interior_dict=interior)

    try:
        import lakhta_facade_lighting
        if hasattr(lakhta_facade_lighting, "build_and_configure_facade_lighting"):
            lakhta_facade_lighting.build_and_configure_facade_lighting(master_col, mats, geo, scene=scene)
        if hasattr(lakhta_facade_lighting, "animate_facade_lighting_showcase"):
            lakhta_facade_lighting.animate_facade_lighting_showcase(
                scene, dusk_start=dusk_f, total_frames=scene.frame_end
            )
    except ImportError:
        pass

    return run_qa_audit(scene=scene, raise_on_fail=False)


if __name__ == "__main__":
    res = build_in_memory_and_audit()
    sys.exit(0 if res["passed"] else 1)
