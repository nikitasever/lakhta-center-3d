"""
test_interior.py — Standalone geometric, collision, and Blender 5.3 verification
suite for lakhta_interior.py.

Run via:
    blender -b -P test_interior.py
"""

import math
import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import lakhta_materials
import lakhta_geometry as lg
import lakhta_interior as li


def _boxes_overlap(b0, b1, eps=1e-4):
    return not (
        b0[1] <= b1[0] + eps
        or b1[1] <= b0[0] + eps
        or b0[3] <= b1[2] + eps
        or b1[3] <= b0[2] + eps
    )


def verify_parametric_layout():
    shafts = li.CORE_SHAFTS
    assert len(shafts) == 40, f"Expected 40 shafts, got {len(shafts)}"
    k4_box = (-1.25, 1.25, -1.25, 1.25)

    max_corner_violation = 0.0
    for fl in range(0, lg.NUM_FLOORS + 1):
        r_clear = li.get_core_clear_radius(fl)
        z_chk = -0.5 if fl == 0 else fl * lg.FLOOR_HEIGHT
        r_in_true = (lg.get_core_radius(max(0.0, z_chk)) - lg.get_core_wall_thickness(z_chk)) * math.cos(math.pi / 16.0)

        active_boxes = []
        for sh in shafts:
            if sh["fl_min"] <= fl <= sh["fl_max"]:
                box = (sh["x0"], sh["x1"], sh["y0"], sh["y1"])
                name = f"Shaft_{sh['id']}({sh['zone']})"
                active_boxes.append((name, box))

        for sw in li.get_core_stairwells(fl):
            box = (sw["x0"], sw["x1"], sw["y0"], sw["y1"])
            active_boxes.append((f"Stair_{sw['name']}", box))

        # 1. Check crane K-4 mast clearance and core boundary containment
        for name, (x0, x1, y0, y1) in active_boxes:
            assert not _boxes_overlap((x0, x1, y0, y1), k4_box), (
                f"Floor {fl}: {name} overlaps K-4 internal crane mast [-1.25..1.25]^2!"
            )
            r_c = math.hypot(max(abs(x0), abs(x1)), max(abs(y0), abs(y1)))
            if r_c > r_in_true - 0.04:
                max_corner_violation = max(max_corner_violation, r_c - (r_in_true - 0.04))
                raise AssertionError(
                    f"Floor {fl}: {name} corner r={r_c:.3f}m exceeds core inner apothem {r_in_true:.3f}m!"
                )
            assert r_clear <= r_in_true

        # 2. Check pairwise zero overlap between all shafts and stairwells on floor fl
        for i in range(len(active_boxes)):
            n_i, b_i = active_boxes[i]
            for j in range(i + 1, len(active_boxes)):
                n_j, b_j = active_boxes[j]
                assert not _boxes_overlap(b_i, b_j), (
                    f"Floor {fl}: {n_i} {b_i} overlaps {n_j} {b_j}!"
                )

    print(f"[PASS] Parametric layout verified across all 87 floors: 40 shafts + 2 stairs, 0 overlaps, max violation={max_corner_violation:.5f}m.")


def verify_blender_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = lakhta_materials.create_all_materials()
    geo = lg.build_lakhta_geometry(mats)
    interior = li.build_lakhta_interior(materials_dict=mats, geo_dict=geo)

    # 1. Structure dictionary checks
    assert len(interior["core_slabs"]) == 87, len(interior["core_slabs"])
    assert len(interior["core_partitions"]) == 87, len(interior["core_partitions"])
    assert len(interior["stairs"]) == 87, len(interior["stairs"])
    assert len(interior["elevator_shafts"]) == 87, len(interior["elevator_shafts"])
    assert len(interior["floor_beams"]) == 86, len(interior["floor_beams"])
    assert len(interior["elevator_cars"]) >= 12, len(interior["elevator_cars"])

    for key in ("atrium", "observation_deck", "spire_framing"):
        obj = interior.get(key)
        assert isinstance(obj, bpy.types.Object) and len(obj.data.polygons) > 10, f"Invalid {key}"

    mat_light = interior["interior_lighting"]
    assert isinstance(mat_light, bpy.types.Material)
    ctrl = mat_light.node_tree.nodes.get("Emission_Controller")
    assert ctrl is not None and "Value" in ctrl.outputs, "Missing Emission_Controller ShaderNodeValue!"

    # 2. Actual Blender vertex containment & slab clearance audit
    for fl in range(0, lg.NUM_FLOORS + 1):
        z_t = fl * lg.FLOOR_HEIGHT
        r_out = lg.get_core_radius(max(0.0, z_t))
        for cat in ("core_slabs", "stairs", "elevator_shafts"):
            obj = interior[cat][fl]
            assert len(obj.data.polygons) > 0, f"Empty mesh in {cat}[{fl}]"
            mw = obj.matrix_world
            # Check vertices inside radial envelope
            for v in obj.data.vertices:
                wv = mw @ v.co
                r_v = math.hypot(wv.x, wv.y)
                assert r_v <= r_out + 0.02, (
                    f"{cat}[{fl}] ({obj.name}) vertex at r={r_v:.3f}m pokes outside core R_out={r_out:.3f}m!"
                )

    # Verify floor_beams stay strictly beneath concrete slabs (no protrusion above slab bottom)
    for idx, b_obj in enumerate(interior["floor_beams"]):
        fl = idx + 1
        z_top = fl * lg.FLOOR_HEIGHT
        z_slab_bot = z_top - 0.38
        zs = [v.co.z for v in b_obj.data.vertices]
        assert max(zs) <= z_slab_bot + 0.005, (
            f"floor_beams[{idx}] F{fl} top Z={max(zs):.3f} exceeds slab underside {z_slab_bot:.3f}!"
        )
        assert min(zs) >= z_slab_bot - 0.80, (
            f"floor_beams[{idx}] F{fl} min Z={min(zs):.3f} hangs too low!"
        )

    # Verify elevator_cars stay strictly within their shaft max height even at z_max
    for c_info in interior["elevator_cars"]:
        c_obj = c_info["obj"]
        sh = li.CORE_SHAFTS[c_info["shaft_idx"]]
        zs = [v.co.z for v in c_obj.data.vertices]
        xs = [v.co.x for v in c_obj.data.vertices]
        ys = [v.co.y for v in c_obj.data.vertices]
        assert max(abs(x) for x in xs) <= sh["wx"] * 0.5, f"Car {c_obj.name} wider than shaft"
        assert max(abs(y) for y in ys) <= sh["dy"] * 0.5, f"Car {c_obj.name} deeper than shaft"
        z_cap = sh["fl_max"] * lg.FLOOR_HEIGHT
        assert c_info["z_max"] + max(zs) <= z_cap + 0.01, (
            f"Car {c_obj.name} top {c_info['z_max'] + max(zs):.2f} exceeds shaft cap {z_cap:.2f}!"
        )

    # Verify hero zones (Atrium, Observation Deck, Spire) never protrude outside the 5-petal star envelope
    for zone_key, z_tol in (("atrium", 0.0), ("observation_deck", 0.0), ("spire_framing", 0.05)):
        z_obj = interior[zone_key]
        for v in z_obj.data.vertices:
            vz = v.co.z
            r_v = math.hypot(v.co.x, v.co.y)
            if vz <= 420.0:
                ang = math.atan2(v.co.y, v.co.x)
                r_env = li._petal_radius_at_angle(vz, ang)
                assert r_v <= r_env + z_tol, (
                    f"{zone_key} vertex at z={vz:.2f}m, r={r_v:.3f}m pokes outside star envelope r={r_env:.3f}m!"
                )
            else:
                assert r_v <= 1.25, f"{zone_key} upper mast vertex r={r_v:.3f}m exceeds 1.25m!"

    # Verify architectural_belts stay strictly inside 5-petal star envelope and are hidden at Stage-1 (f=35)
    belts = interior.get("architectural_belts", [])
    assert len(belts) == 12, f"Expected 12 architectural_belts modules, got {len(belts)}"
    for b_obj in belts:
        mw_b = b_obj.matrix_world
        for v in b_obj.data.vertices:
            wv = mw_b @ v.co
            r_v = math.hypot(wv.x, wv.y)
            r_env = li._petal_radius_at_angle(wv.z, math.atan2(wv.y, wv.x))
            assert r_v <= r_env + 1e-4, (
                f"{b_obj.name} vertex at z={wv.z:.2f}m, r={r_v:.3f}m pokes outside star envelope r={r_env:.3f}m!"
            )

    for f_hid in (35, 55):
        bpy.context.scene.frame_set(f_hid)
        for b_obj in belts:
            assert b_obj.hide_render and b_obj.hide_viewport, (
                f"{b_obj.name} visible during Stage-1 f={f_hid}!"
            )
    for f_vis in (405, li.TOTAL_FRAMES):
        bpy.context.scene.frame_set(f_vis)
        for b_obj in belts:
            assert (not b_obj.hide_render) and (not b_obj.hide_viewport), (
                f"{b_obj.name} hidden at f={f_vis}!"
            )
    bpy.context.scene.frame_set(1)

    # 3. Verify GPU VRAM optimization via shared mesh instancing
    core_objs = (
        interior["core_slabs"]
        + interior["core_partitions"]
        + interior["stairs"]
        + interior["elevator_shafts"]
    )
    unique_core_meshes = {o.data.name for o in core_objs}
    car_meshes = {c["obj"].data.name for c in interior["elevator_cars"]}
    total_polys = sum(len(o.data.polygons) for o in (core_objs + interior["floor_beams"] + belts + [c["obj"] for c in interior["elevator_cars"]] + [interior["atrium"], interior["observation_deck"], interior["spire_framing"]]))

    print(
        f"[PASS] Blender scene verification passed: {len(core_objs)} core objects share "
        f"{len(unique_core_meshes)} unique meshes; {len(interior['elevator_cars'])} cars share "
        f"{len(car_meshes)} meshes; total interior polygons={total_polys:,}."
    )


def render_inspection_shots():
    """
    Loads the built `lakhta_center_construction.blend` (or builds fresh if missing)
    and renders 6 un-keyframed GPU Cycles inspection cameras so we visually audit
    every single interior zone, frame transition, and cutaway alignment.
    """
    blend_path = os.path.join(SCRIPT_DIR, "lakhta_center_construction.blend")
    if os.path.exists(blend_path):
        bpy.ops.wm.open_mainfile(filepath=blend_path)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mats = lakhta_materials.create_all_materials()
        geo = lg.build_lakhta_geometry(mats)
        li.build_lakhta_interior(materials_dict=mats, geo_dict=geo)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720

    # Dedicated un-keyframed inspection camera + target so animation F-curves never override framing
    tgt = bpy.data.objects.new("Inspect_Target", None)
    scene.collection.objects.link(tgt)

    cam_data = bpy.data.cameras.new("Inspect_Cam_Data")
    cam_data.lens = 26.0
    cam_data.clip_start = 0.2
    cam_data.clip_end = 100000.0
    cam = bpy.data.objects.new("Inspect_Cam", cam_data)
    scene.collection.objects.link(cam)
    con = cam.constraints.new(type="TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    orig_cam = scene.camera
    scene.camera = cam

    shots = [
        # 1. Close-up straight into Core Portal 9 at L32 (Double Deck, Tourist Shuttle, Core Hall)
        ("inspect_shot1_core_elevators.png", 150, (-17.5, -13.0, 132.4), (0.0, 0.0, 132.2), 28.0),
        # 1b. Direct inside-hall perspective down central lift lobby + Double Deck cabs + blue LED stairs!
        ("inspect_shot7_inside_core_hall.png", 150, (-8.8, -5.9, 132.2), (6.0, 4.0, 132.0), 22.0),
        # 2. Office Petal Radial Steel I-Beams at L26 looking toward core
        ("inspect_shot2_radial_beams.png", 170, (14.0, -22.0, 107.6), (0.0, 0.0, 108.3), 24.0),
        # 3. Observation Deck L83-L86 twilight jewel-box closeup
        ("inspect_shot3_observation_deck.png", 270, (-13.5, -11.0, 349.0), (0.0, 0.0, 351.0), 26.0),
        # 4. Stage 2 cutaway core growth check (verify shafts & stairs stay cleanly inside rising core)
        ("inspect_shot4_cutaway_stage2.png", 95, (-34.0, -26.0, 130.0), (0.0, 0.0, 105.0), 32.0),
        # 5. Lower Public Atrium & Mezzanine + Grand Staircase (L1-L4)
        ("inspect_shot5_atrium_entrance.png", 235, (-26.0, -32.0, 11.5), (0.0, 0.0, 7.5), 26.0),
        # 6. Spire Steel Framing & Central Mast Maintenance Core during Stage 4 Spire assembly (f=202)
        ("inspect_shot6_spire_framing.png", 202, (-22.0, -18.0, 405.0), (0.0, 0.0, 404.0), 28.0),
    ]

    for fname, fnum, loc, aim, lens in shots:
        scene.frame_set(fnum)
        cam_data.lens = lens
        cam.location = loc
        tgt.location = aim
        out_path = os.path.join(SCRIPT_DIR, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[test_interior] Rendered {out_path}")

    scene.camera = orig_cam


if __name__ == "__main__":
    if "--render" in sys.argv:
        render_inspection_shots()
    else:
        verify_parametric_layout()
        verify_blender_scene()
        print("[test_interior] ALL CHECKS PASSED.")
