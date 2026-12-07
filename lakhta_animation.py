"""
Lakhta Center - 60s Multi-Act Showcase Animation & Camera Choreography (Director's Cut)
=======================================================================================
Blender 5.3+ Animation Controller:
- 1,440 frames @ 24 fps (60.0 seconds), 1920x1080 Full HD, Cycles HIP GPU.
- Multi-Act Historical Construction + Flagship Interiors & Landmarks Tour + 2 km Waterfront Finale:
    Act I   (Frames    1-90):  2012-2015 Foundation Pit, 264 Piles, Box KF & Core Base
    Act II  (Frames   91-210): 2015-2016 Core B80 Rise (0->189m), 15 Columns, ACS & 4 Cranes
    Act III (Frames  211-350): 2016-2017 Glazing, Outriggers, Open Portal 9 Sky-Lobby L31-32 Cutaway
    Act IV  (Frames  351-470): 2017-2018 Crown L87-90, 118m Spire & Crane Dismantling
    Acts V-XI (471-1085):      Stage 5 Flagship Interiors & Landmarks Tour (with 3D Russian HUD):
                               - Beat  5 (471-555): Entrance 13 Passage & PA PA POWER COFFEE Pod
                               - Beat  6 (556-645): 1-to-1 MFB Atrium, Ficus Gardens & Ø19m Planetarium
                               - Beat  7 (646-730): Tower F42 Executive Lounge & Boardroom (+178m)
                               - Beat  8 (731-815): Metro Line 3 Station "Zenit" PSD & NeVa Train (-15.6m)
                               - Beat  9 (816-905): Observation Deck L83-86 (+346m) & 2km Living City Panorama
                               - Beat 10 (906-990): Macro 87-90F Spire (+415..462m) & Yuntolovo/Olgino Forests
                               - Beat 11 (991-1085): 68,000-Seat Gazprom Arena Bowl & Closing Retractable Roof
    Acts XII-XV (1086-1440):   Full-Bleed 16:9 Exterior 2km Cluster & Night Finale (HUD hidden):
                               - Beat 12 (1086-1175): Lakhta SW Waterfront Pavilion, Wave Wall, Gardens & Plaza
                               - Beat 13 (1176-1260): Park 300, Piterland, Tri Vetra, Yachtenny Bridge, ZSD & Arena
                               - Beat 14 (1261-1345): Golden Hour 179.5m 3-Flag Ensemble & Lakhta Tower Echelon
                               - Beat 15 (1346-1440): Blue Hour -> Sapphire-Ice Night Harbor Orbit Finale
- Camera-parented 3D Russian HUD (`HUD_Root` @ z=-0.22m) dynamically scaled to focal length.
"""

import bpy
import math
import os
from mathutils import Vector, Euler

# Total frames, FPS, and silky-smooth 11-cut Director's Cut structure (60.0s @ 24fps)
TOTAL_FRAMES = 1440
FPS = 24
CUT_FRAMES = [471, 556, 646, 731, 816, 906, 991, 1086, 1176, 1261, 1346]
INTERIOR_TOUR_RANGE = (471, 1085)

# Historical & Showcase Stage Boundaries
STAGE_RANGES = {
    1: (1, 90),      # Foundation & 264 Piles: 2012-2015
    2: (91, 210),    # Core, 15 Columns & Skeleton: 2015-2016
    3: (211, 350),   # Glazing, Outriggers, Portal 9 Cutaway, MFB & Waterfront: 2016-2017
    4: (351, 470),   # Crown L87-90 & 118m Louvered Spire: 2017-2018
    5: (471, 1440),  # Completed Interior Tour + Golden Hour / Blue Hour / Night Finale: 2018-2025
}


def get_action_fcurves(action):
    """Safely extracts all F-Curves from an Action across Blender 2.8 through 5.3+ (Slotted Actions)."""
    if not action:
        return []
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    fcurves = []
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                if hasattr(strip, "channelbags"):
                    for cb in strip.channelbags:
                        fcurves.extend(list(cb.fcurves))
    return fcurves


def set_keyframe_interp(fcurve, interp="BEZIER", cut_frames=None):
    """
    Sets interpolation mode for all keyframes in an F-Curve.
    On `f_cut - 1` frames (last frame before a cut), sets CONSTANT interpolation so
    shots snap cleanly at `f_cut` without phantom easing across cuts.
    On `f_cut` frames (first frame of a new shot), uses VECTOR handles so the preceding
    pre-cut coordinate never pulls the outgoing Bezier slope off trajectory.
    """
    cut_set = set(cut_frames) if cut_frames else set()
    cut_end_set = {c - 1 for c in cut_set}

    for kp in fcurve.keyframe_points:
        kf = int(round(kp.co.x))
        if kf in cut_end_set:
            kp.interpolation = "CONSTANT"
        elif interp == "BEZIER":
            kp.interpolation = "BEZIER"
            if kf in cut_set:
                # Zero pre-cut tangent bleed and smooth ease-in from every cut start
                kp.handle_left_type = "FREE"
                kp.handle_right_type = "FREE"
                kp.handle_left.y = kp.co.y
                kp.handle_right.y = kp.co.y
            else:
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
        else:
            kp.interpolation = interp


def apply_fcurve_interpolation(owner, interp="BEZIER", cut_frames=None):
    """Applies interpolation to all fcurves on an Object or Camera data-block."""
    if owner and owner.animation_data and owner.animation_data.action:
        for fc in get_action_fcurves(owner.animation_data.action):
            set_keyframe_interp(fc, interp, cut_frames=cut_frames)


def animate_obj_visibility(obj, visible_ranges):
    """
    Animates hide_viewport and hide_render based on a list of active (start, end) frame ranges.
    Transitions are set with CONSTANT interpolation.
    """
    if not obj:
        return

    key_frames = set([1, TOTAL_FRAMES])
    for start, end in visible_ranges:
        key_frames.add(max(1, start))
        key_frames.add(min(TOTAL_FRAMES, end))
        if start > 1:
            key_frames.add(start - 1)
        if end < TOTAL_FRAMES:
            key_frames.add(end + 1)

    sorted_frames = sorted(list(key_frames))
    for f in sorted_frames:
        is_visible = any(start <= f <= end for start, end in visible_ranges)
        obj.hide_viewport = not is_visible
        obj.hide_render = not is_visible
        obj.keyframe_insert("hide_viewport", frame=f)
        obj.keyframe_insert("hide_render", frame=f)

    if obj.animation_data and obj.animation_data.action:
        for fc in get_action_fcurves(obj.animation_data.action):
            if "hide" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


# ==============================================================================
# 1. CAMERA CHOREOGRAPHY
# ==============================================================================

def _get_showcase_keyframes():
    """Returns exact collision-verified (cam_keyframes, target_keyframes, lens_keyframes) for 1440 frames."""
    # Exact column-free L83 Observation Deck Bay k=4 East-SE panoramic gallery coordinates
    try:
        import lakhta_geometry as lg
        z_l83 = 82 * lg.FLOOR_HEIGHT  # 344.40m
        th_l83 = lg.get_twist_angle(z_l83 + 0.5)
    except Exception:
        z_l83 = 344.40
        th_l83 = math.radians(82.0 * (90.0 / 87.0))

    ang_b4 = th_l83 + 4 * (2.0 * math.pi / 5.0)
    a5_s = ang_b4 - math.radians(24.0)
    a5_m = ang_b4 - math.radians(20.0)
    a5_e = ang_b4 - math.radians(16.0)
    l83_s = (12.20 * math.cos(a5_s), 12.20 * math.sin(a5_s), z_l83 + 1.75)
    l83_m = (12.20 * math.cos(a5_m), 12.20 * math.sin(a5_m), z_l83 + 1.75)
    l83_e = (12.20 * math.cos(a5_e), 12.20 * math.sin(a5_e), z_l83 + 1.75)

    cam_keyframes = [
        # Acts I-IV: Continuous Historical Construction (f=1..470, max mid speed <= 3.8 m/f, max ang <= 1.6 deg/f)
        (1, (135.0, -95.0, 36.0)),
        (45, (148.0, -112.0, 45.0)),
        (90, (165.0, -135.0, 62.0)),
        (150, (205.0, -175.0, 138.0)),
        (210, (220.0, -200.0, 198.0)),
        (245, (85.0, -165.0, 155.0)),
        (272, (-25.0, -138.0, 138.0)),
        (295, (-86.0, -86.0, 133.0)),
        (312, (-98.0, -65.0, 132.0)),
        (335, (-138.0, -145.0, 212.0)),
        (360, (-178.0, -222.0, 325.0)),
        (395, (-202.0, -200.0, 392.0)),
        (435, (-212.0, -165.0, 438.0)),
        (470, (-255.0, -205.0, 412.0)),

        # Beat 5 (CUT 471..555): Entrance 13 Passage, PA PA POWER COFFEE Pod & Faceted Bronze 2F Soffit
        (471, (84.60, -3.90, 2.08)),
        (513, (82.40, -3.35, 2.05)),
        (555, (79.60, -2.55, 2.05)),

        # Beat 6 (CUT 556..645): 1-to-1 MFB Atrium — Corian Wave Islands, Ficus Trees & Ø19m Planetarium
        (556, (-113.00, 5.40, 2.50)),
        (600, (-109.50, 7.60, 2.85)),
        (645, (-104.50, 10.60, 3.60)),

        # Beat 7 (CUT 646..730): Tower F42 Furnished Office Suite — Gazprom-Blue Executive Lounge (+178m)
        (646, (19.60, 0.80, 178.15)),
        (688, (19.00, 2.50, 178.15)),
        (730, (18.00, 4.40, 178.15)),

        # Beat 8 (CUT 731..815): Metro Line 3 Station "Zenit" — Glass PSDs, Trophies & Arriving/Docked NeVa Train
        (731, (1879.45, -1650.50, -15.55)),
        (773, (1879.45, -1655.50, -15.55)),
        (815, (1879.45, -1660.50, -15.55)),

        # Beat 9 (CUT 816..905): Observation Deck L83-86 (+346m) — Silver Gallery & 2km East-SE Living City Panorama
        (816, l83_s),
        (860, l83_m),
        (905, l83_e),

        # Beat 10 (CUT 906..990): Macro 87-90F Spire (+415..462m) & Yuntolovo/Olgino Baltic Taiga Horizon
        (906, (-104.0, -70.0, 406.0)),
        (948, (-92.0, -80.0, 415.0)),
        (990, (-78.0, -90.0, 426.0)),

        # Beat 11 (CUT 991..1085): 68,000-Seat Gazprom Arena Bowl & Active Retractable Roof Closing Overhead
        # Positioned cleanly +1.5m inside/above tier balustrade so HUD_Root (-0.22m) has zero foreground occlusion
        (991, (2313.5, -1606.0, 31.2)),
        (1038, (2316.0, -1608.5, 30.6)),
        (1085, (2319.5, -1611.5, 30.0)),

        # Beat 12 (CUT 1086..1175, Daylight, HUD OFF): Lakhta SW Waterfront Pavilion, Wave Wall, Gardens & Arch Plaza
        (1086, (-142.0, -138.0, 14.5)),
        (1130, (-12.0, -145.0, 22.0)),
        (1175, (142.0, -132.0, 32.0)),

        # Beat 13 (CUT 1176..1260, Afternoon, HUD OFF): Park 300, Piterland, Tri Vetra, Yachtenny Bridge, ZSD & Arena
        (1176, (1330.0, -735.0, 48.0)),
        (1218, (1665.0, -905.0, 56.0)),
        (1260, (1985.0, -1125.0, 64.0)),

        # Beat 14 (CUT 1261..1345, Golden Hour, HUD OFF): Unobstructed 3x 179.5m Flag Ensemble (full 1km beach spread) + Lakhta Tower Echelon
        (1261, (1480.0, -1420.0, 165.0)),
        (1303, (1120.0, -1240.0, 178.0)),
        (1345, (780.0, -1060.0, 188.0)),

        # Beat 15 (CUT 1346..1440, Blue Hour -> Night Finale, HUD OFF): Full 462.5m Tower + Spire Headroom Orbit
        (1346, (285.0, -720.0, 196.0)),
        (1393, (-45.0, -685.0, 212.0)),
        (1440, (-395.0, -565.0, 206.0)),
    ]

    target_keyframes = [
        # Acts I-IV
        (1, (0.0, 0.0, -5.0)),
        (90, (0.0, 0.0, 2.0)),
        (150, (0.0, 0.0, 75.0)),
        (210, (0.0, 0.0, 128.0)),
        (245, (0.0, 0.0, 132.0)),
        (272, (0.0, 0.0, 131.0)),
        (295, (0.0, 0.0, 130.0)),
        (312, (0.0, 0.0, 130.0)),
        (335, (0.0, 0.0, 210.0)),
        (360, (0.0, 0.0, 290.0)),
        (395, (0.0, 0.0, 365.0)),
        (435, (0.0, 0.0, 418.0)),
        (470, (0.0, 0.0, 395.0)),

        # Beat 5 (Entrance 13 Passage & PA PA POWER COFFEE Pod)
        (471, (74.80, 0.25, 2.15)),
        (513, (74.20, 0.65, 2.15)),
        (555, (73.00, 1.25, 2.20)),

        # Beat 6 (1-to-1 MFB Atrium & Planetarium Ø19m)
        (556, (-91.50, 16.00, 10.80)),
        (600, (-91.00, 16.40, 12.20)),
        (645, (-89.50, 17.50, 14.50)),

        # Beat 7 (Tower F42 Executive Lounge & Boardroom)
        (646, (8.80, 15.00, 177.95)),
        (688, (8.00, 15.50, 177.95)),
        (730, (7.00, 16.20, 177.95)),

        # Beat 8 (Metro Station Zenit Platform PSD & NeVa Train)
        (731, (1881.25, -1696.89, -15.30)),
        (773, (1881.25, -1696.89, -15.30)),
        (815, (1881.25, -1696.89, -15.30)),

        # Beat 9 (Observation Deck L83-86 Panorama over Park 300, Piterland & Gazprom Arena)
        (816, (1750.0, -920.0, 20.0)),
        (860, (1800.0, -950.0, 22.0)),
        (905, (1850.0, -980.0, 24.0)),

        # Beat 10 (Macro 87-90F Spire & Yuntolovo Forest Horizon)
        (906, (0.0, 0.0, 424.0)),
        (948, (0.0, 0.0, 428.0)),
        (990, (0.0, 0.0, 434.0)),

        # Beat 11 (Gazprom Arena Bowl & Closing Retractable Roof)
        (991, (2391.91, -1541.25, 29.0)),
        (1038, (2391.91, -1541.25, 31.0)),
        (1085, (2391.91, -1541.25, 33.5)),

        # Beat 12 (Lakhta Waterfront Pavilion, Gardens, Amphitheater & Arch Plaza)
        (1086, (-192.0, -76.0, 4.5)),
        (1130, (-18.0, -58.0, 20.0)),
        (1175, (60.0, -8.0, 34.0)),

        # Beat 13 (Park 300, Piterland, Tri Vetra, Yachtenny Bridge, ZSD & Gazprom Arena)
        (1176, (1685.0, -675.0, 20.0)),
        (1218, (2025.0, -965.0, 26.0)),
        (1260, (2371.5, -1565.4, 42.0)),

        # Beat 14 (Golden Hour 3-Flag Ensemble & Lakhta Tower Echelon — all 3 spread-out flags + 462.5m spire framed together)
        (1261, (840.0, -580.0, 128.0)),
        (1303, (610.0, -430.0, 148.0)),
        (1345, (360.0, -260.0, 170.0)),

        # Beat 15 (Blue Hour -> Night Harbor Orbit around full 462.5m Lakhta Tower + generous spire headroom)
        (1346, (20.0, -12.0, 212.0)),
        (1393, (0.0, 0.0, 224.0)),
        (1440, (0.0, 0.0, 232.0)),
    ]

    lens_keyframes = [
        (1, 28.0),
        (470, 28.0),
        (471, 20.5),
        (555, 20.5),
        (556, 15.0),
        (645, 15.0),
        (646, 18.0),
        (730, 18.0),
        (731, 22.0),
        (815, 22.0),
        (816, 18.0),
        (905, 18.0),
        (906, 32.0),
        (990, 34.0),
        (991, 18.0),
        (1085, 18.0),
        (1086, 22.0),
        (1175, 23.0),
        (1176, 22.0),
        (1260, 24.0),
        (1261, 18.5),
        (1345, 19.5),
        (1346, 20.5),
        (1440, 21.0),
    ]

    return cam_keyframes, target_keyframes, lens_keyframes


def setup_camera_choreography(scene):
    """
    Creates cinematic camera and target empty with collision-verified multi-act tracking
    across construction stages (1..470), interior tour cuts (471..1085), and exterior/waterfront finale (1086..1440).
    """
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.fps = FPS

    cam_keyframes, target_keyframes, lens_keyframes = _get_showcase_keyframes()

    # 1. Camera Target Empty
    target = bpy.data.objects.get("Camera_Target_Lakhta")
    if not target:
        target = bpy.data.objects.new("Camera_Target_Lakhta", None)
        target.empty_display_type = "SPHERE"
        target.empty_display_size = 5.0
        scene.collection.objects.link(target)
    if target.animation_data:
        target.animation_data_clear()

    for frame, loc in target_keyframes:
        target.location = loc
        target.keyframe_insert("location", frame=frame)
    apply_fcurve_interpolation(target, "BEZIER", cut_frames=CUT_FRAMES)

    # 2. Camera Object
    cam = bpy.data.objects.get("Camera_Lakhta_Cinematic")
    if not cam:
        cam_data = bpy.data.cameras.new("Camera_Lakhta_Cinematic")
        cam = bpy.data.objects.new("Camera_Lakhta_Cinematic", cam_data)
        scene.collection.objects.link(cam)
    if cam.animation_data:
        cam.animation_data_clear()

    scene.camera = cam
    cam_data = cam.data
    if cam_data.animation_data:
        cam_data.animation_data_clear()
    cam_data.sensor_width = 36.0
    cam_data.lens = 28.0
    cam_data.clip_start = 0.08  # Allows Spire Ø1420mm mast & z=-0.22m HUD_Root cleanly
    cam_data.clip_end = 250000.0

    # Ensure Track-To constraint
    track_con = None
    for c in cam.constraints:
        if c.type == "TRACK_TO":
            track_con = c
            break
    if not track_con:
        track_con = cam.constraints.new(type="TRACK_TO")
    track_con.target = target
    track_con.track_axis = "TRACK_NEGATIVE_Z"
    track_con.up_axis = "UP_Y"

    for frame, loc in cam_keyframes:
        cam.location = loc
        cam.keyframe_insert("location", frame=frame)
    apply_fcurve_interpolation(cam, "BEZIER", cut_frames=CUT_FRAMES)

    for frame, lens_val in lens_keyframes:
        cam_data.lens = lens_val
        cam_data.keyframe_insert("lens", frame=frame)
    apply_fcurve_interpolation(cam_data, "BEZIER", cut_frames=CUT_FRAMES)

    print("[lakhta_animation] Multi-act 1440-frame camera choreography & CUT_FRAMES configured.")
    return cam, target


# ==============================================================================
# 2. 3D ARCHITECTURAL HUD / TITLE OVERLAY
# ==============================================================================

def get_hud_font():
    """Finds a modern clean Cyrillic font in Windows or defaults to Bfont."""
    candidates = [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                font = bpy.data.fonts.load(p)
                return font
            except Exception:
                pass
    return None


def create_hud_card_material():
    """Clean non-refractive, non-glossy dark translucent backing for HUD card (zero text double-echo)."""
    mat_name = "Mat_HUD_Glass_Card"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (320, 0)
    mix = nodes.new(type="ShaderNodeMixShader")
    mix.location = (120, 0)
    mix.inputs["Fac"].default_value = 0.86
    transp = nodes.new(type="ShaderNodeBsdfTransparent")
    transp.location = (-120, 80)
    diff = nodes.new(type="ShaderNodeBsdfDiffuse")
    diff.location = (-120, -80)
    diff.inputs["Color"].default_value = (0.004, 0.007, 0.012, 1.0)
    diff.inputs["Roughness"].default_value = 1.0

    links.new(transp.outputs["BSDF"], mix.inputs[1])
    links.new(diff.outputs["BSDF"], mix.inputs[2])
    links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def create_hud_text_material(color=(1.0, 1.0, 1.0, 1.0), emission=1.25):
    """Crisp readable text material calibrated below Compositor Fog Glow threshold (zero ghosting)."""
    mat_name = f"Mat_HUD_Text_{int(color[0]*10)}_{int(color[1]*10)}_{int(color[2]*10)}"
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(name=mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputMaterial")
    em = nodes.new(type="ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = emission
    mat.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def setup_3d_hud(scene, cam_obj):
    """
    Creates a studio-grade 3D HUD parented to the camera at local z = -0.22m,
    dynamically scaled by focal length (`s = (0.22 / 1.20) * (28.0 / lens)`).
    Cleanly active across Construction + Interior acts (1..1085), then hidden for
    pure full-bleed 16:9 exterior cinematography across Act IX (1086..1440).
    """
    hud_collection = bpy.data.collections.get("Lakhta_HUD")
    if not hud_collection:
        hud_collection = bpy.data.collections.new("Lakhta_HUD")
        scene.collection.children.link(hud_collection)

    _, _, lens_keyframes = _get_showcase_keyframes()

    hud_root = bpy.data.objects.get("HUD_Root")
    if not hud_root:
        hud_root = bpy.data.objects.new("HUD_Root", None)
        hud_root.parent = cam_obj
        hud_collection.objects.link(hud_root)
    if hud_root.animation_data:
        hud_root.animation_data_clear()

    for frame, lens_val in lens_keyframes:
        # Scale HUD depth with world-origin distance on far beats (Zenit 2.5km, Arena 2.8km)
        # so 3D Cyrillic glyph strokes stay >> float32 ULP while preserving identical screen size.
        if 991 <= frame <= 1085:
            z_hud = 0.72
        elif 731 <= frame <= 815:
            z_hud = 0.48
        else:
            z_hud = 0.22
        s = (z_hud / 1.20) * (28.0 / max(8.0, float(lens_val)))
        hud_root.location = (-0.56 * s, -0.30 * s, -z_hud)
        hud_root.scale = (s, s, s)
        hud_root.keyframe_insert("location", frame=frame)
        hud_root.keyframe_insert("scale", frame=frame)
    apply_fcurve_interpolation(hud_root, "BEZIER", cut_frames=CUT_FRAMES)

    font = get_hud_font()
    mat_card = create_hud_card_material()
    mat_white = create_hud_text_material((1.0, 1.0, 1.0, 1.0), emission=1.25)
    mat_cyan = create_hud_text_material((0.30, 0.88, 1.0, 1.0), emission=1.40)
    mat_gold = create_hud_text_material((1.0, 0.85, 0.40, 1.0), emission=1.35)
    mat_dim = create_hud_text_material((0.82, 0.88, 0.95, 1.0), emission=1.20)
    mat_border = create_hud_text_material((0.25, 0.82, 1.0, 1.0), emission=1.30)

    # Backing plate (Frosted card mesh)
    card_obj = bpy.data.objects.get("HUD_Backing_Card")
    if not card_obj:
        mesh = bpy.data.meshes.new("HUD_Backing_Mesh")
        w, h = 0.48, 0.17
        verts = [(0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0)]
        faces = [(0, 1, 2, 3)]
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        card_obj = bpy.data.objects.new("HUD_Backing_Card", mesh)
        card_obj.parent = hud_root
        card_obj.location = (0.0, 0.0, -0.025)
        card_obj.data.materials.append(mat_card)
        hud_collection.objects.link(card_obj)

    # Emissive accent border around the card
    border_obj = bpy.data.objects.get("HUD_Card_Border")
    if not border_obj:
        mesh = bpy.data.meshes.new("HUD_Card_Border_Mesh")
        w, h = 0.48, 0.17
        bw = 0.0015
        b_verts = [
            (0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0),
            (bw, bw, 0), (w - bw, bw, 0), (w - bw, h - bw, 0), (bw, h - bw, 0)
        ]
        b_faces = [
            [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]
        ]
        mesh.from_pydata(b_verts, [], b_faces)
        mesh.update()
        border_obj = bpy.data.objects.new("HUD_Card_Border", mesh)
        border_obj.parent = hud_root
        border_obj.location = (0.0, 0.0, -0.010)
        border_obj.data.materials.append(mat_border)
        hud_collection.objects.link(border_obj)

    # Static Header: "ЛАХТА ЦЕНТР | САНКТ-ПЕТЕРБУРГ"
    header_obj = bpy.data.objects.get("HUD_Header")
    if not header_obj:
        cu = bpy.data.curves.new("HUD_Header_Curve", type="FONT")
        if font:
            cu.font = font
        cu.body = "ЛАХТА ЦЕНТР  |  САНКТ-ПЕТЕРБУРГ"
        cu.size = 0.012
        header_obj = bpy.data.objects.new("HUD_Header", cu)
        header_obj.parent = hud_root
        header_obj.location = (0.02, 0.145, 0.012)
        header_obj.data.materials.append(mat_cyan)
        hud_collection.objects.link(header_obj)

    # Progress Bar Background and Dynamic Fill
    bg_bar = bpy.data.objects.get("HUD_Progress_Rail")
    if not bg_bar:
        mesh = bpy.data.meshes.new("HUD_Progress_Rail_Mesh")
        mesh.from_pydata([(0, 0, 0), (0.44, 0, 0), (0.44, 0.003, 0), (0, 0.003, 0)], [], [(0, 1, 2, 3)])
        mesh.update()
        bg_bar = bpy.data.objects.new("HUD_Progress_Rail", mesh)
        bg_bar.parent = hud_root
        bg_bar.location = (0.02, 0.015, 0.004)
        bg_bar.data.materials.append(mat_dim)
        hud_collection.objects.link(bg_bar)

    fill_bar = bpy.data.objects.get("HUD_Progress_Fill")
    if not fill_bar:
        mesh = bpy.data.meshes.new("HUD_Progress_Fill_Mesh")
        mesh.from_pydata([(0, 0, 0), (0.44, 0, 0), (0.44, 0.004, 0), (0, 0.004, 0)], [], [(0, 1, 2, 3)])
        mesh.update()
        fill_bar = bpy.data.objects.new("HUD_Progress_Fill", mesh)
        fill_bar.parent = hud_root
        fill_bar.location = (0.02, 0.0145, 0.014)
        fill_bar.data.materials.append(mat_cyan)
        hud_collection.objects.link(fill_bar)

    fill_bar.scale = (0.01, 1.0, 1.0)
    fill_bar.keyframe_insert("scale", frame=1)
    fill_bar.scale = (1.0, 1.0, 1.0)
    fill_bar.keyframe_insert("scale", frame=TOTAL_FRAMES)
    apply_fcurve_interpolation(fill_bar, "LINEAR")

    # 15 Showcase Stage & Tour Act Cards spanning full 1440-frame Director's Cut
    stage_data = [
        (1, 1, 90,
         "ЭТАП 1 / 4: ФУНДАМЕНТ И СВАЙНОЕ ПОЛЕ (2012–2015)",
         "ОТМЕТКА: -17.65 м  →  +0.0 м",
         "264 сваи Ø2.0 м на 65/55 м  •  Коробчатый КФ 16.6 м  •  Плита 19 624 м³"),
        (2, 91, 210,
         "ЭТАП 2 / 4: ЯДРО B80 И КАРКАС (2015–2016)",
         "ОТМЕТКА: +0.0 м  →  +189.0 м",
         "Ядро Ø26.1 м  •  15 колонн «мальтийский крест»  •  Опалубка ACS и 4 крана"),
        (3, 211, 350,
         "ЭТАП 3 / 4: ФАСАД, АУТРИГЕРЫ И SKY-LOBBY (2016–2017)",
         "ОТМЕТКА: +189.0 м  →  +361.2 м",
         "Холодногнутое стекло  •  Открытый Портал 9 (L31–32)  •  МФЗ и Набережная"),
        (4, 351, 470,
         "ЭТАП 4 / 4: КОРОНА L87–90 И 118-М ШПИЛЬ (2017–2018)",
         "ОТМЕТКА: +361.2 м  →  +462.0 м",
         "Проницаемые ламели короны  •  Мачта Ø1420 мм  •  Демонтаж башенных кранов"),
        (5, 471, 555,
         "ТУР 1 / 7: ПАССАЖ ВХОДА №13 И PA PA POWER COFFEE",
         "ОТМЕТКА: +2.05 м  (2-УРОВНЕВАЯ ГАЛЕРЕЯ)",
         "Графитовый овал кофейни  •  Бронзовый софит 2F  •  Ажурная балюстрада"),
        (6, 556, 645,
         "ТУР 2 / 7: АТРИУМ МФЗ И СФЕРА ПЛАНЕТАРИЯ Ø19 м",
         "ОТМЕТКА: +2.5 м  →  +21.0 м",
         "Волновые острова Corian  •  Сады фикусов  •  Мосты со стеклом и Планетарий"),
        (7, 646, 730,
         "ТУР 3 / 7: ПАНОРАМНЫЙ ОФИС БАШНИ (ЭТАЖ 42)",
         "ОТМЕТКА: +178.2 м  (EXECUTIVE LOUNGE)",
         "Лаунж в цветах Газпрома  •  Мраморно-дубовая переговорная  •  Вид на залив"),
        (8, 731, 815,
         "ТУР 4 / 7: МЕТРО ЛИНИЯ 3 — СТАНЦИЯ «ЗЕНИТ» И «НЕВА»",
         "ОТМЕТКА: -15.6 м  (ПОДВОДНЫЙ ТОННЕЛЬ Ø10.3 м)",
         "Стеклянные двери PSD  •  Трофеи и графика Линии 3  •  6-вагонный поезд «НеВа»"),
        (9, 816, 905,
         "ТУР 5 / 7: ОБЗОРНАЯ ПЛОЩАДКА L83–86 (+346 м)",
         "ОТМЕТКА: +346.2 м  →  +361.2 м",
         "Панорамная галерея  •  Парк 300-летия, Питерлэнд, ЗСД и Газпром Арена"),
        (10, 906, 990,
         "ТУР 6 / 7: ШПИЛЬ 87–90F И ЛЕСА ЮНТОЛОВО / ОЛЬГИНО",
         "ОТМЕТКА: +415.0 м  →  +462.5 м",
         "Перфорированная сетка  •  5 рельсов BMU и маяки  •  Балтийская тайга"),
        (11, 991, 1085,
         "ТУР 7 / 7: «ГАЗПРОМ АРЕНА» (68 000 МЕСТ)",
         "ОТМЕТКА: +29.5 м  (РАЗДВИЖНАЯ КРЫША)",
         "Чаша стадиона и выкатное поле  •  Движение сводов крыши в реальном времени"),
        (12, 1086, 1175,
         "ФИНАЛ 1 / 4: НАБЕРЕЖНАЯ ЛАХТЫ, САДЫ И АРКА ПЛОЩАДИ",
         "ДЕНЬ  (2018–2025)",
         "Кафе-павильон и 80-пролётная стена  •  Скандинавские сады  •  3D-трафик"),
        (13, 1176, 1260,
         "ФИНАЛ 2 / 4: ПРИМОРСКИЙ КЛАСТЕР, МОСТ И КРЕСТОВСКИЙ",
         "ПРИБРЕЖНЫЙ ПРОЛЁТ 2 КМ",
         "Маяк Парка 300-летия  •  Питерлэнд и Три ветра  •  Яхтенный мост и ЗСД"),
        (14, 1261, 1345,
         "ФИНАЛ 3 / 4: АНСАМБЛЬ 179.5 м ФЛАГШТОКОВ В ЗОЛОТОМ ЧАСЕ",
         "ЗАКАТ НАД НЕВСКОЙ ГУБОЙ",
         "Три флага на фортах  •  Силуэт башни в контровом свете  •  Яхт-марина"),
        (15, 1346, 1440,
         "ФИНАЛ 4 / 4: НОЧНАЯ ИЛЛЮМИНАЦИЯ ЛАХТА ЦЕНТРА",
         "ВЫСОТА: +462.5 м  (ЗАВЕРШЕНО)",
         "Сапфирово-ледяные рёбра  •  Тёплый свет офисов F20/F42/F68  •  Шпиль"),
    ]

    for st_idx, f_start, f_end, title, elev, desc in stage_data:
        card_name = f"HUD_Stage_{st_idx}_Root"
        st_root = bpy.data.objects.get(card_name)
        if not st_root:
            st_root = bpy.data.objects.new(card_name, None)
            st_root.parent = hud_root
            st_root.location = (0.02, 0.035, 0.008)
            hud_collection.objects.link(st_root)

        t_obj = bpy.data.objects.get(f"HUD_T_{st_idx}")
        if not t_obj:
            cu_t = bpy.data.curves.new(f"HUD_T_Cu_{st_idx}", type="FONT")
            if font:
                cu_t.font = font
            cu_t.body = title
            cu_t.size = 0.0128
            t_obj = bpy.data.objects.new(f"HUD_T_{st_idx}", cu_t)
            t_obj.parent = st_root
            t_obj.location = (0.0, 0.085, 0.004)
            t_obj.data.materials.append(mat_gold if st_idx >= 12 else mat_white)
            hud_collection.objects.link(t_obj)
        else:
            t_obj.data.body = title

        e_obj = bpy.data.objects.get(f"HUD_E_{st_idx}")
        if not e_obj:
            cu_e = bpy.data.curves.new(f"HUD_E_Cu_{st_idx}", type="FONT")
            if font:
                cu_e.font = font
            cu_e.body = elev
            cu_e.size = 0.0155
            e_obj = bpy.data.objects.new(f"HUD_E_{st_idx}", cu_e)
            e_obj.parent = st_root
            e_obj.location = (0.0, 0.052, 0.004)
            e_obj.data.materials.append(mat_cyan)
            hud_collection.objects.link(e_obj)
        else:
            e_obj.data.body = elev

        d_obj = bpy.data.objects.get(f"HUD_D_{st_idx}")
        if not d_obj:
            cu_d = bpy.data.curves.new(f"HUD_D_Cu_{st_idx}", type="FONT")
            if font:
                cu_d.font = font
            cu_d.body = desc
            cu_d.size = 0.0092
            d_obj = bpy.data.objects.new(f"HUD_D_{st_idx}", cu_d)
            d_obj.parent = st_root
            d_obj.location = (0.0, 0.022, 0.004)
            d_obj.data.materials.append(mat_dim)
            hud_collection.objects.link(d_obj)
        else:
            d_obj.data.body = desc

        visible_hud_ranges = [(f_start, min(f_end, 1085))] if f_start <= 1085 else []
        animate_obj_visibility(st_root, visible_hud_ranges)
        animate_obj_visibility(t_obj, visible_hud_ranges)
        animate_obj_visibility(e_obj, visible_hud_ranges)
        animate_obj_visibility(d_obj, visible_hud_ranges)

    # Gate base HUD shell (root + card + border + header + rail + fill) strictly to 1..1085
    # so Act IX Exterior Finale (1086..1440) renders as a clean full-bleed 16:9 cinema reel.
    for base_hud_obj in (hud_root, card_obj, border_obj, header_obj, bg_bar, fill_bar):
        animate_obj_visibility(base_hud_obj, [(1, 1085)])

    # Hide shadows and glossy/diffuse bounce on all HUD meshes/curves to prevent any ghosting
    for h_obj in hud_collection.objects:
        h_obj.visible_shadow = False
        if h_obj.type in ("MESH", "FONT"):
            h_obj.visible_diffuse = False
            h_obj.visible_glossy = False

    print("[lakhta_animation] 3D HUD configured (1.20-1.40 emission, hidden 1086..1440 for pure 16:9 finale).")


# ==============================================================================
# 3. PROCEDURAL CONSTRUCTION GROWTH & CRANE ANIMATION
# ==============================================================================

def _sync_world_hdri_and_sun(scene):
    """
    Synchronizes Poly Haven 4K HDRI day/sunset/blue-hour blending and Sun_Lakhta
    to the 1440-frame showcase schedule (`dusk_start = 1265`):
    - Day:          f=1..1235    (Construction Acts I-IV + Interior Tour + Act 6A Plaza/Waterfront)
    - Golden Hour:  f=1265..1345 (Act 6B/6C: KZ-2, Marina & backlit 179.5m Hero Flags over Gulf)
    - Blue Hour:    f=1350..1385 (Transition across Neva Bay toward Lakhta skyline)
    - Night Finale: f=1390..1440 (Grand harbor orbit under sapphire-ice-blue LED & crown lighting)
    """
    world = scene.world
    if world and world.use_nodes:
        nodes = world.node_tree.nodes
        mix_dn = nodes.get("Mix_Day_Sunset")
        mix_night = nodes.get("Mix_Dusk_Night")
        if mix_dn and "Factor" in mix_dn.inputs:
            if world.node_tree.animation_data:
                for fc in get_action_fcurves(world.node_tree.animation_data.action):
                    if "Mix_Day_Sunset" in fc.data_path or "Mix_Dusk_Night" in fc.data_path:
                        fc.keyframe_points.clear()
            for f, fac in [(1, 0.0), (1235, 0.0), (1280, 0.88), (1325, 1.0), (TOTAL_FRAMES, 1.0)]:
                mix_dn.inputs["Factor"].default_value = fac
                mix_dn.inputs["Factor"].keyframe_insert("default_value", frame=f)
        if mix_night and "Factor" in mix_night.inputs:
            for f, fac in [(1, 0.0), (1320, 0.0), (1365, 0.65), (1405, 0.96), (TOTAL_FRAMES, 0.98)]:
                mix_night.inputs["Factor"].default_value = fac
                mix_night.inputs["Factor"].keyframe_insert("default_value", frame=f)

    sun_obj = bpy.data.objects.get("Sun_Lakhta")
    if sun_obj and sun_obj.data:
        sun_data = sun_obj.data
        if sun_obj.animation_data and sun_obj.animation_data.action:
            for fc in get_action_fcurves(sun_obj.animation_data.action):
                fc.keyframe_points.clear()
        if sun_data.animation_data and sun_data.animation_data.action:
            for fc in get_action_fcurves(sun_data.animation_data.action):
                fc.keyframe_points.clear()
        sun_data.angle = math.radians(1.5)
        sun_keys = [
            (1, (math.radians(40.0), math.radians(10.0), math.radians(-38.0)), 5.80, (1.0, 0.965, 0.89)),
            (1235, (math.radians(40.0), math.radians(10.0), math.radians(-38.0)), 5.80, (1.0, 0.965, 0.89)),
            (1275, (math.radians(82.0), math.radians(8.0), math.radians(-58.0)), 1.45, (1.0, 0.72, 0.40)),
            (1330, (math.radians(88.0), math.radians(5.0), math.radians(-62.0)), 1.05, (1.0, 0.60, 0.32)),
            (1365, (math.radians(100.0), math.radians(2.0), math.radians(-68.0)), 0.30, (0.58, 0.70, 0.95)),
            (1405, (math.radians(108.0), math.radians(0.0), math.radians(-72.0)), 0.14, (0.45, 0.60, 0.90)),
            (TOTAL_FRAMES, (math.radians(108.0), math.radians(0.0), math.radians(-72.0)), 0.14, (0.45, 0.60, 0.90)),
        ]
        for f, rot, energy, col in sun_keys:
            sun_obj.rotation_euler = rot
            sun_obj.keyframe_insert("rotation_euler", frame=f)
            sun_data.energy = energy
            sun_data.keyframe_insert("energy", frame=f)
            sun_data.color = col
            sun_data.keyframe_insert("color", frame=f)


def _facade_ring_start_frame(idx: int, total_count: int) -> int:
    """
    Stage 3 glazing schedule (`f=212..405`) with explicit Portal 9 / Sky-Lobby L31-32
    cutaway window (`rings[26..36]` covering L27-37 delayed until `f=305` so frames
    265..304 frame the open double-deck elevator shafts, beams, and transfer stairs).
    """
    if idx < 26:
        return int(212 + (idx / 25.0) * (255 - 212))
    if 26 <= idx <= 36:
        return 305
    return int(306 + ((idx - 37) / max(1, total_count - 38)) * (405 - 306))


def animate_construction_growth(geo_dict, materials_dict, scene):
    """
    Coordinates historical construction growth (f=1..470), interior showcase continuity
    (f=471..1085), and Golden Hour -> Blue Hour -> Night lighting transitions (f=1086..1440).
    """
    _sync_world_hdri_and_sun(scene)

    # 1. Foundation Elements (Stage 1: f=1..90)
    fdn = geo_dict.get("foundation", {})
    if isinstance(fdn, dict):
        slurry_wall = fdn.get("slurry_wall")
        piles = fdn.get("piles")
        slab = fdn.get("foundation_slab")
        core_base = fdn.get("core_base")
        diaphragms = fdn.get("radial_diaphragms")
        top_slab = fdn.get("top_slab")
        rebar = fdn.get("rebar_grid")

        if slurry_wall:
            animate_obj_visibility(slurry_wall, [(1, TOTAL_FRAMES)])
        if piles:
            animate_obj_visibility(piles, [(1, TOTAL_FRAMES)])
        if rebar:
            animate_obj_visibility(rebar, [(1, 64)])
        if slab:
            animate_obj_visibility(slab, [(32, TOTAL_FRAMES)])
            slab.location.z = -3.6
            slab.keyframe_insert("location", frame=32)
            slab.location.z = 0.0
            slab.keyframe_insert("location", frame=58)
            apply_fcurve_interpolation(slab, "BEZIER")
        if diaphragms:
            animate_obj_visibility(diaphragms, [(36, TOTAL_FRAMES)])
        if top_slab:
            animate_obj_visibility(top_slab, [(66, TOTAL_FRAMES)])
        if core_base:
            animate_obj_visibility(core_base, [(66, TOTAL_FRAMES)])

    for obj in scene.objects:
        if "Top_Foundation_Slab" in obj.name:
            animate_obj_visibility(obj, [(66, TOTAL_FRAMES)])
        elif "Radial_Diaphragm" in obj.name:
            animate_obj_visibility(obj, [(36, TOTAL_FRAMES)])
        elif "Rebar" in obj.name or "rebar" in obj.name:
            animate_obj_visibility(obj, [(1, 64)])

    # 2. Central Core (88 per-floor core segments rising f=90..332)
    core_dict = geo_dict.get("core", {})
    core_floors = core_dict.get("core_floors", []) if isinstance(core_dict, dict) else []
    num_cf = len(core_floors) if core_floors else 88
    if core_floors:
        for i, c_obj in enumerate(core_floors):
            if i < 45:
                f_on = int(90 + (i / 45.0) * (205 - 90))
            else:
                f_on = int(206 + ((i - 45) / max(1, num_cf - 45)) * (332 - 206))
            animate_obj_visibility(c_obj, [(f_on, TOTAL_FRAMES)])

    # 3. Self-Climbing Hydraulic Formwork Rig (ACS: f=90..348)
    formwork = geo_dict.get("formwork")
    if formwork:
        animate_obj_visibility(formwork, [(90, 348)])
        fw_keyframes = []
        for f in range(90, 349, 2):
            if f <= 205:
                fl = int(((f - 90) / (205.0 - 90.0)) * 45)
            elif f <= 332:
                fl = int(45 + ((f - 206.0) / (332.0 - 206.0)) * (num_cf - 45))
            else:
                fl = num_cf
            z_core_top = fl * 4.20
            fw_keyframes.append((f, z_core_top))

        for f, z in fw_keyframes:
            formwork.location.z = z
            formwork.keyframe_insert("location", frame=f)
        apply_fcurve_interpolation(formwork, "LINEAR")

    # 4. Floor Slabs (86 floor slabs: f=93..336)
    slabs = geo_dict.get("slabs", [])
    if slabs:
        num_slabs = len(slabs)
        for i, sl_obj in enumerate(slabs):
            if i < 45:
                f_on = int(93 + (i / 45.0) * (208 - 93))
            else:
                f_on = int(209 + ((i - 45) / max(1, num_slabs - 45)) * (336 - 209))
            animate_obj_visibility(sl_obj, [(f_on, TOTAL_FRAMES)])

    # 5. Perimeter Columns (15 composite columns: f=93..338)
    columns = geo_dict.get("columns", [])
    if columns:
        for col in columns:
            animate_obj_visibility(col, [(93, TOTAL_FRAMES)])
            mod = col.modifiers.get("Col_Growth_Build")
            if not mod:
                mod = col.modifiers.new("Col_Growth_Build", type="BUILD")
            mod.frame_start = 93
            mod.frame_duration = 245

    # 6. Outrigger Belt Trusses (4 structural belts)
    outriggers = geo_dict.get("outriggers", [])
    if outriggers:
        belt_frames = [184, 240, 290, 330]
        for i, ot in enumerate(outriggers):
            f_on = belt_frames[min(i, len(belt_frames) - 1)]
            animate_obj_visibility(ot, [(f_on, TOTAL_FRAMES)])

    # 7. Facade Glazing Rings, Spandrel Transoms, Corner Pockets & LED Ribs
    facade_dict = geo_dict.get("facade", {})
    if isinstance(facade_dict, dict):
        rings = facade_dict.get("facade_rings", [])
        spandrels = facade_dict.get("spandrels", [])
        if rings:
            num_rings = len(rings)
            for i, r_obj in enumerate(rings):
                f_on = _facade_ring_start_frame(i, num_rings)
                animate_obj_visibility(r_obj, [(f_on, TOTAL_FRAMES)])
        if spandrels:
            num_sp = len(spandrels)
            for i, sp_obj in enumerate(spandrels):
                f_on = _facade_ring_start_frame(i, num_sp)
                animate_obj_visibility(sp_obj, [(f_on, TOTAL_FRAMES)])

        corner_pockets = facade_dict.get("corner_pockets", [])
        for pkt in corner_pockets:
            animate_obj_visibility(pkt, [(306, TOTAL_FRAMES)])

        led_ribs = facade_dict.get("led_ribs", [])
        for rib in led_ribs:
            animate_obj_visibility(rib, [(306, TOTAL_FRAMES)])

        beacons = facade_dict.get("beacons")
        if beacons:
            animate_obj_visibility(beacons, [(408, TOTAL_FRAMES)])

    # 8. 118-meter Steel Spire (Stage 4: f=352..445)
    spire_dict = geo_dict.get("spire", {})
    if isinstance(spire_dict, dict):
        mast = spire_dict.get("mast")
        skin = spire_dict.get("skin")
        louver_glazing = spire_dict.get("louver_glazing")
        beacon_slits = spire_dict.get("beacon_slits")
        cone = spire_dict.get("cone")
        if mast:
            animate_obj_visibility(mast, [(352, TOTAL_FRAMES)])
            mod_m = mast.modifiers.get("Mast_Build")
            if not mod_m:
                mod_m = mast.modifiers.new("Mast_Build", type="BUILD")
            mod_m.frame_start = 352
            mod_m.frame_duration = 68
        if louver_glazing:
            animate_obj_visibility(louver_glazing, [(362, TOTAL_FRAMES)])
            mod_lg = louver_glazing.modifiers.get("Louver_Build")
            if not mod_lg:
                mod_lg = louver_glazing.modifiers.new("Louver_Build", type="BUILD")
            mod_lg.frame_start = 362
            mod_lg.frame_duration = 58
        if skin:
            animate_obj_visibility(skin, [(366, TOTAL_FRAMES)])
            mod_s = skin.modifiers.get("Skin_Build")
            if not mod_s:
                mod_s = skin.modifiers.new("Skin_Build", type="BUILD")
            mod_s.frame_start = 366
            mod_s.frame_duration = 64
        if beacon_slits:
            animate_obj_visibility(beacon_slits, [(432, TOTAL_FRAMES)])
        if cone:
            animate_obj_visibility(cone, [(436, TOTAL_FRAMES)])

    # Universal safety sweep ensuring zero rogue floating elements during Stages 1-2
    for obj in scene.objects:
        if obj.name.startswith("Lakhta_Spandrel_F"):
            try:
                fl = int(obj.name.split("_F")[-1])
                f_on = _facade_ring_start_frame(max(0, fl - 1), 90)
                animate_obj_visibility(obj, [(f_on, TOTAL_FRAMES)])
            except Exception:
                animate_obj_visibility(obj, [(212, TOTAL_FRAMES)])
        elif obj.name in ["Lakhta_Aviation_Obstruction_Beacons", "Lakhta_Spire_Pinnacle_Cone_13m", "Lakhta_Spire_Crown_Beacon_Slits"]:
            animate_obj_visibility(obj, [(436, TOTAL_FRAMES)])
        elif obj.name in ["Lakhta_Interior_Spire_Framing", "Lakhta_Spire_Crown_Louver_Glazing"]:
            animate_obj_visibility(obj, [(362, TOTAL_FRAMES)])

    # 9. 4 Climbing Tower Cranes (f=88..458, Crane 4 dismantles at f=362)
    cranes = geo_dict.get("cranes", [])
    for idx, crane in enumerate(cranes):
        c_root = crane.get("root") if isinstance(crane, dict) else crane
        c_mast = crane.get("mast") if isinstance(crane, dict) else None
        c_slew = crane.get("slew") if isinstance(crane, dict) else None
        c_boom = crane.get("boom") if isinstance(crane, dict) else None
        c_hook = crane.get("hook") if isinstance(crane, dict) else None

        end_frame = 362 if idx == 3 else 458
        for part in [c_root, c_mast, c_slew, c_boom, c_hook]:
            if part:
                animate_obj_visibility(part, [(88, end_frame)])

        crane_name_prefix = f"Lakhta_Crane_{idx+1}" if idx < 3 else "Lakhta_Crane_4"
        for obj in scene.objects:
            if obj.name.startswith(crane_name_prefix):
                animate_obj_visibility(obj, [(88, end_frame)])

        if c_root:
            top_z = 372.0 if idx == 3 else 345.0
            crane_z_keys = [
                (88, 0.0),
                (208, 180.0),
                (332, 340.0),
                (418, top_z),
                (458, top_z),
            ]
            for f, z in crane_z_keys:
                c_root.location.z = z
                c_root.keyframe_insert("location", frame=f)
            apply_fcurve_interpolation(c_root, "BEZIER")

        if c_slew:
            angle_offset = idx * (2.0 * math.pi / 3.0) + 0.3
            rot_keys = [
                (90, angle_offset),
                (148, angle_offset + 1.2),
                (208, angle_offset - 0.8),
                (268, angle_offset + 1.6),
                (332, angle_offset - 1.1),
                (398, angle_offset + 0.9),
                (450, angle_offset),
            ]
            for f, rot in rot_keys:
                c_slew.rotation_euler.z = rot
                c_slew.keyframe_insert("rotation_euler", frame=f)
            apply_fcurve_interpolation(c_slew, "BEZIER")

        c_cables = crane.get("cables") if isinstance(crane, dict) else None
        if not c_cables:
            c_cables = bpy.data.objects.get(f"{crane_name_prefix}_Hoist_Cables") or bpy.data.objects.get(f"{crane_name_prefix}_Liebherr_Hoist_Cables")
        if not c_hook:
            c_hook = crane.get("hook") if isinstance(crane, dict) else None
        if not c_hook:
            c_hook = bpy.data.objects.get(f"{crane_name_prefix}_Hook") or bpy.data.objects.get(f"{crane_name_prefix}_Liebherr_Hook")

        if c_boom:
            boom_len = 54.0
            init_ang = math.radians(58.0)
            tip_y_init = 1.2 + boom_len * math.cos(init_ang)
            tip_z_init = 0.8 + boom_len * math.sin(init_ang)

            luff_keys = [
                (90, math.radians(58.0)),
                (165, math.radians(65.0)),
                (245, math.radians(52.0)),
                (332, math.radians(68.0)),
                (418, math.radians(78.0)),
            ]
            for f, ang in luff_keys:
                c_boom.rotation_euler.x = ang
                c_boom.keyframe_insert("rotation_euler", frame=f)

                curr_y = 1.2 + boom_len * math.cos(ang)
                curr_z = 0.8 + boom_len * math.sin(ang)
                dy = curr_y - tip_y_init
                dz = curr_z - tip_z_init
                if c_cables:
                    c_cables.location.y = dy
                    c_cables.location.z = dz
                    c_cables.keyframe_insert("location", frame=f)
                if c_hook:
                    c_hook.location.y = dy
                    c_hook.location.z = dz
                    c_hook.keyframe_insert("location", frame=f)

            apply_fcurve_interpolation(c_boom, "BEZIER")
            if c_cables:
                apply_fcurve_interpolation(c_cables, "BEZIER")
            if c_hook:
                apply_fcurve_interpolation(c_hook, "BEZIER")

    # 10. Multi-Functional Building (MFB), East Pavilion, Waterfront Promenade, Chronological City Staging & Camp
    # Complete well before f=471 Interior Tour start; Construction Camp cleared by f=455.
    for obj in scene.objects:
        if obj.name.startswith("SPB_Activity_") or any(
            c.name == "SPB_Living_City_Activity" for c in obj.users_collection
        ):
            # Living City animated traffic/trains/boats/pedestrians: visibility gate ONLY (never BUILD/scale)
            animate_obj_visibility(obj, [(230, TOTAL_FRAMES)])
        elif "3DGS_Atrium" in obj.name:
            animate_obj_visibility(obj, [(220, TOTAL_FRAMES)])
        elif obj.name.startswith("SPB_Gazprom_Arena"):
            animate_obj_visibility(obj, [(45, TOTAL_FRAMES)])
            if obj.type == "MESH":
                mod = obj.modifiers.get("City_Build")
                if not mod:
                    mod = obj.modifiers.new("City_Build", type="BUILD")
                mod.frame_start = 45
                mod.frame_duration = 130
        elif obj.name.startswith(("SPB_Waterfront_Lakhta_Plaza", "SPB_Waterfront_Tinkoff_Arena")):
            animate_obj_visibility(obj, [(185, TOTAL_FRAMES)])
            if obj.type == "MESH":
                mod = obj.modifiers.get("City_Build")
                if not mod:
                    mod = obj.modifiers.new("City_Build", type="BUILD")
                mod.frame_start = 185
                mod.frame_duration = 100
        elif obj.name.startswith("SPB_Metro_Begovaya") or "Begovaya" in obj.name:
            animate_obj_visibility(obj, [(185, TOTAL_FRAMES)])
            if obj.type == "MESH" and not any(t in obj.name for t in ("Glass", "LED", "Traffic", "Vehicles")):
                mod = obj.modifiers.get("City_Build")
                if not mod:
                    mod = obj.modifiers.new("City_Build", type="BUILD")
                mod.frame_start = 185
                mod.frame_duration = 110
        elif any(tag in obj.name for tag in ["KZ2", "Breakwater", "NW_Harbor"]) or any(
            c.name == "Lakhta_KZ2_And_Harbor" for c in obj.users_collection
        ):
            animate_obj_visibility(obj, [(240, TOTAL_FRAMES)])
            if obj.type == "MESH":
                mod = obj.modifiers.get("City_Build")
                if not mod:
                    mod = obj.modifiers.new("City_Build", type="BUILD")
                mod.frame_start = 240
                mod.frame_duration = 125
        elif obj.name.startswith("SPB_Park300_Flag_Islands_And_Piers"):
            animate_obj_visibility(obj, [(350, TOTAL_FRAMES)])
            if obj.type == "MESH":
                mod = obj.modifiers.get("City_Build")
                if not mod:
                    mod = obj.modifiers.new("City_Build", type="BUILD")
                mod.frame_start = 350
                mod.frame_duration = 95
        elif obj.name == "Lakhta_Grand_Entrance_Arch":
            # Mid-construction internal steel arch truss skeleton ONLY (enclosed inside Kalzip wing once f >= 326)
            animate_obj_visibility(obj, [(180, 325)])
        elif any(tag in obj.name for tag in ["MFB", "Podium", "Planetarium", "Arch", "Gazprom_Arch", "Atrium", "ETFE", "Entrance_Pavilion", "Pavilion", "Entrance1_", "Header_Sign", "Main_Entrance_"]):
            if "Interior" in obj.name or "Visitor" in obj.name or "3DGS" in obj.name:
                continue
            animate_obj_visibility(obj, [(212, TOTAL_FRAMES)])
            if obj.type == "MESH" and "Blue_Cornice" not in obj.name and "Sign" not in obj.name and "Totem" not in obj.name:
                mod = obj.modifiers.get("MFB_Build")
                if not mod:
                    mod = obj.modifiers.new("MFB_Build", type="BUILD")
                mod.frame_start = 212
                mod.frame_duration = 118
        elif any(tag in obj.name for tag in ["Plaza_Pit_Cap", "Plaza_Light_Masts", "Promenade", "Amphitheater", "Feather_And_Chapel", "Park_Lawns", "Flush_Lights", "Prism_Skylights", "Balustrade"]):
            animate_obj_visibility(obj, [(212, TOTAL_FRAMES)])
        elif obj.name.startswith("Lakhta_Fluted_Corner_Pocket_"):
            animate_obj_visibility(obj, [(306, TOTAL_FRAMES)])
        elif any(tag in obj.name for tag in ["Construction_Camp", "Cabins", "Mixers", "Pumps", "Site_Fence", "Camp"]):
            animate_obj_visibility(obj, [(1, 455)])

    # 11. Golden Hour (1265..1345) -> Blue Hour (1350..1385) -> Sapphire-Ice Night Finale (1390..1440)
    mat_led = materials_dict.get("led_rib")
    if mat_led and mat_led.node_tree:
        em_node = mat_led.node_tree.nodes.get("Lakhta_LED_Emission")
        if not em_node:
            for n in mat_led.node_tree.nodes:
                if n.type == "EMISSION":
                    em_node = n
                    break
        if em_node and "Color" in em_node.inputs:
            # Authentic Lakhta Center night LED ribs: crisp ice-white fading to deep sapphire-cyan
            for f, col in [
                (1, (0.48, 0.78, 1.0, 1.0)),
                (1265, (0.48, 0.78, 1.0, 1.0)),
                (1355, (0.38, 0.72, 1.0, 1.0)),
                (TOTAL_FRAMES, (0.34, 0.66, 1.0, 1.0)),
            ]:
                em_node.inputs["Color"].default_value = col
                em_node.inputs["Color"].keyframe_insert("default_value", frame=f)

        val_node = mat_led.node_tree.nodes.get("Emission_Controller") or em_node
        if val_node:
            emission_keys = [
                (1, 0.0),
                (1265, 0.0),
                (1315, 1.4),
                (1355, 3.6),
                (1395, 5.2),
                (TOTAL_FRAMES, 5.6),
            ]
            for f, val in emission_keys:
                if val_node.type == "EMISSION":
                    val_node.inputs["Strength"].default_value = val
                    val_node.inputs["Strength"].keyframe_insert("default_value", frame=f)
                else:
                    val_node.outputs["Value"].default_value = val
                    val_node.outputs["Value"].keyframe_insert("default_value", frame=f)

    evening_mats = [
        ("mfb_interior", 0.55),
        ("etfe_membrane", 0.28),
        ("podium", 0.04),
        ("spire_louver_glass", 0.22),
        ("spire_beacon_slit", 3.60),
        ("plaza_warm_led", 2.40),
        ("plaza_prism_skylight", 0.80),
        ("promenade_blue_led", 2.20),
        ("osm_city_building", 0.72),
    ]
    for m_key, max_str in evening_mats:
        mat_pod = materials_dict.get(m_key)
        if mat_pod and mat_pod.node_tree:
            for n in mat_pod.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED" and "Emission Strength" in n.inputs:
                    sock = n.inputs["Emission Strength"]
                    sock.default_value = 0.0
                    sock.keyframe_insert("default_value", frame=1)
                    sock.keyframe_insert("default_value", frame=1265)
                    sock.default_value = max_str * 0.35
                    sock.keyframe_insert("default_value", frame=1330)
                    sock.default_value = max_str * 0.85
                    sock.keyframe_insert("default_value", frame=1385)
                    sock.default_value = max_str
                    sock.keyframe_insert("default_value", frame=TOTAL_FRAMES)
                elif n.type == "EMISSION":
                    sock = n.inputs["Strength"]
                    sock.default_value = 0.0
                    sock.keyframe_insert("default_value", frame=1)
                    sock.keyframe_insert("default_value", frame=1265)
                    sock.default_value = max_str * 0.35
                    sock.keyframe_insert("default_value", frame=1330)
                    sock.default_value = max_str * 0.85
                    sock.keyframe_insert("default_value", frame=1385)
                    sock.default_value = max_str
                    sock.keyframe_insert("default_value", frame=TOTAL_FRAMES)

    # Spire Red Aircraft Obstruction Beacon at +462.5m (f=465..1440)
    beacon = bpy.data.objects.get("Lakhta_Spire_Aviation_Beacon")
    if not beacon:
        b_mesh = bpy.data.meshes.new("Beacon_Mesh")
        b_verts = [(-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
                   (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (-0.5, 0.5, 0.5)]
        b_faces = [[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]]
        b_mesh.from_pydata(b_verts, [], b_faces)
        b_mesh.update()
        beacon = bpy.data.objects.new("Lakhta_Spire_Aviation_Beacon", b_mesh)
        beacon.location = (0.0, 0.0, 462.5)
        scene.collection.objects.link(beacon)

        mat_b = bpy.data.materials.new("Mat_Lakhta_Spire_Beacon")
        mat_b.use_nodes = True
        nodes = mat_b.node_tree.nodes
        nodes.clear()
        out = nodes.new(type="ShaderNodeOutputMaterial")
        em = nodes.new(type="ShaderNodeEmission")
        em.inputs["Color"].default_value = (1.0, 0.05, 0.05, 1.0)
        em.inputs["Strength"].default_value = 50.0
        mat_b.node_tree.links.new(em.outputs["Emission"], out.inputs["Surface"])
        beacon.data.materials.append(mat_b)

        animate_obj_visibility(beacon, [(465, TOTAL_FRAMES)])
        for f in range(466, TOTAL_FRAMES - 3, 6):
            em.inputs["Strength"].default_value = 50.0
            em.inputs["Strength"].keyframe_insert("default_value", frame=f)
            em.inputs["Strength"].default_value = 2.0
            em.inputs["Strength"].keyframe_insert("default_value", frame=f + 3)

    print("[lakhta_animation] Procedural construction growth and crane choreography configured (1440 frames).")


# ==============================================================================
# 4. INTERIOR CONSTRUCTION GROWTH & ELEVATOR CHOREOGRAPHY
# ==============================================================================

def animate_interior_elements(interior_dict, scene):
    """
    Synchronizes interior architectural elements from lakhta_interior.py across 1440 frames:
    - Radial steel floor beams, core slabs, partitions, stairs & shafts climb f=90..336.
    - Structural belts, outriggers, sky-lobbies, L75 restaurant & brackets stay visible through 1440.
    - Double-deck and express shuttle cabs run continuously f=212..1440 (visible in Portal 9 & L83 Obs).
    - Warm 3200K interior illumination turns on cleanly for Portal 9 (265..304), stays active
      throughout Interior Tour (471..1085), and boosts for the Blue-Hour/Night finale (1360..1440).
    """
    if not interior_dict:
        return

    # 1. Radial Structural Steel Floor Beams (Precede concrete slab pour by 1 frame)
    beams = interior_dict.get("floor_beams", [])
    if beams:
        num_b = len(beams)
        for i, b_obj in enumerate(beams):
            if i < 45:
                f_on = int(91 + (i / 45.0) * (206 - 91))
            else:
                f_on = int(207 + ((i - 45) / max(1, num_b - 45)) * (334 - 207))
            animate_obj_visibility(b_obj, [(f_on, TOTAL_FRAMES)])

    # 2. Internal Core Floor Slabs & Partitions
    core_slabs = interior_dict.get("core_slabs", [])
    if core_slabs:
        num_cs = len(core_slabs)
        for i, cs_obj in enumerate(core_slabs):
            if i < 45:
                f_on = int(90 + (i / 45.0) * (205 - 90))
            else:
                f_on = int(206 + ((i - 45) / max(1, num_cs - 45)) * (332 - 206))
            animate_obj_visibility(cs_obj, [(f_on, TOTAL_FRAMES)])

    core_parts = interior_dict.get("core_partitions", [])
    if core_parts:
        num_cp = len(core_parts)
        for i, cp_obj in enumerate(core_parts):
            if i < 45:
                f_on = int(91 + (i / 45.0) * (206 - 91))
            else:
                f_on = int(207 + ((i - 45) / max(1, num_cp - 45)) * (333 - 207))
            animate_obj_visibility(cp_obj, [(f_on, TOTAL_FRAMES)])

    # 3. Twin Smoke-Free Fire Stairs
    stairs = interior_dict.get("stairs", [])
    if stairs:
        num_st = len(stairs)
        for i, st_obj in enumerate(stairs):
            if i < 45:
                f_on = int(92 + (i / 45.0) * (207 - 92))
            else:
                f_on = int(208 + ((i - 45) / max(1, num_st - 45)) * (335 - 208))
            animate_obj_visibility(st_obj, [(f_on, TOTAL_FRAMES)])

    # 4. Elevator Shafts, Divider Girders & Guide Rails
    shafts = interior_dict.get("elevator_shafts", [])
    if isinstance(shafts, list):
        num_sh = len(shafts)
        for i, s_obj in enumerate(shafts):
            if num_sh > 10:
                if i < 45:
                    f_on = int(91 + (i / 45.0) * (206 - 91))
                else:
                    f_on = int(207 + ((i - 45) / max(1, num_sh - 45)) * (333 - 207))
                animate_obj_visibility(s_obj, [(f_on, TOTAL_FRAMES)])
            else:
                animate_obj_visibility(s_obj, [(94, TOTAL_FRAMES)])
    elif isinstance(shafts, dict):
        for s_obj in shafts.values():
            animate_obj_visibility(s_obj, [(94, TOTAL_FRAMES)])

    # 4B. Architectural Belts, Outriggers, Sky-Lobbies & L75 Restaurant (guarantee 1440 visibility)
    belt_on_map = {
        "Outrigger_Belt_17": 156,
        "Outrigger_Belt_33": 216,
        "Outrigger_Belt_49": 250,
        "Outrigger_Belt_65": 310,
        "Diaphragm_L80": 330,
        "SkyLobby_L31_32": 186,
        "SkyLobby_L51_52": 240,
        "Restaurant_L75_76": 316,
        "Facade_Brackets_T0": 152,
        "Facade_Brackets_T1": 194,
        "Facade_Brackets_T2": 246,
        "Facade_Brackets_T3": 314,
    }
    for b_obj in interior_dict.get("architectural_belts", []):
        if not b_obj:
            continue
        f_on = 180
        for tag, tag_f in belt_on_map.items():
            if tag in b_obj.name:
                f_on = tag_f
                break
        if b_obj.animation_data and b_obj.animation_data.action:
            for fc in get_action_fcurves(b_obj.animation_data.action):
                if "hide" in fc.data_path:
                    fc.keyframe_points.clear()
        animate_obj_visibility(b_obj, [(f_on, TOTAL_FRAMES)])

    # 5. Elevator Cabs - Continuous Vertical Shuttle Trips (f=212..1440)
    cars = interior_dict.get("elevator_cars", [])
    for idx, car_info in enumerate(cars):
        car_obj = car_info.get("obj") if isinstance(car_info, dict) else car_info
        if not car_obj:
            continue

        z_min = car_info.get("z_min", 4.2) if isinstance(car_info, dict) else 4.2
        z_max = car_info.get("z_max", 340.0) if isinstance(car_info, dict) else 340.0

        animate_obj_visibility(car_obj, [(212, TOTAL_FRAMES)])

        phase = (idx * 35) % 80
        z_range = max(10.0, z_max - z_min)
        shuttle_waypoints = [
            (212, z_min),
            (270 + (phase % 25), z_min + z_range * 0.40),
            (340 + (phase % 25), z_min + z_range * 0.85),
            (460 + (phase % 30), z_max),
            (600 + (phase % 30), z_min + z_range * 0.25),
            (760 + (phase % 30), z_min + z_range * 0.78),
            (920 + (phase % 30), z_max),
            (1030 + (phase % 25), z_min + z_range * 0.92),
            (1160 + (phase % 30), z_min + z_range * 0.20),
            (1300 + (phase % 30), z_min + z_range * 0.80),
            (TOTAL_FRAMES, z_min + z_range * 0.50),
        ]
        clamped_points = []
        last_f = 211
        for f, z in shuttle_waypoints:
            cf = max(last_f + 1, min(TOTAL_FRAMES, f))
            clamped_points.append((cf, z))
            last_f = cf

        for f, z in clamped_points:
            car_obj.location.z = z
            car_obj.keyframe_insert("location", frame=f)
        apply_fcurve_interpolation(car_obj, "BEZIER")

    # 6. Public Zones, Upper Engineering & Visitor Suites (cleanly gated past Stage 1 f=55)
    atrium = interior_dict.get("atrium")
    if atrium:
        animate_obj_visibility(atrium, [(220, TOTAL_FRAMES)])

    obs = interior_dict.get("observation_deck")
    if obs:
        animate_obj_visibility(obs, [(354, TOTAL_FRAMES)])

    spire_framing = interior_dict.get("spire_framing")
    if spire_framing:
        animate_obj_visibility(spire_framing, [(362, TOTAL_FRAMES)])

    for v_key, v_start, v_fallback_name in [
        ("visitor_entrance_wc", 230, "Lakhta_Visitor_Entrance13_And_WC"),
        ("visitor_main_entrance", 230, "Lakhta_Tower_Main_Entrance"),
        ("visitor_excursion", 230, "Lakhta_Visitor_Excursion_Zones"),
        ("visitor_planetarium_interior", 230, "Lakhta_Visitor_Planetarium_Interior"),
        ("visitor_obs_amenities", 358, "Lakhta_Visitor_Observation_Amenities"),
    ]:
        v_obj = interior_dict.get(v_key) or bpy.data.objects.get(v_fallback_name)
        if v_obj:
            animate_obj_visibility(v_obj, [(v_start, TOTAL_FRAMES)])

    # 7. Warm 3200K Interior Illumination (Portal 9 cutaway, Interior Tour 471..1085, Night Finale)
    int_lights = interior_dict.get("interior_lighting")
    if int_lights:
        if isinstance(int_lights, list):
            for l_obj in int_lights:
                animate_obj_visibility(l_obj, [(225, TOTAL_FRAMES)])
        elif hasattr(int_lights, "node_tree") and int_lights.node_tree:
            val_node = int_lights.node_tree.nodes.get("Emission_Controller")
            if not val_node:
                for n in int_lights.node_tree.nodes:
                    if n.type == "EMISSION":
                        val_node = n
                        break
            if val_node:
                light_keys = [
                    (1, 0.0),
                    (210, 0.0),
                    (265, 7.0),   # Warm interior glow for Portal 9 Sky-Lobby cutaway
                    (304, 7.0),
                    (340, 4.5),
                    (465, 4.5),
                    (471, 8.5),   # Full Interior Tour illumination
                    (1085, 8.5),
                    (1265, 4.2),  # Daytime exterior -> Golden Hour ramp
                    (1345, 7.0),
                    (1395, 9.2),
                    (TOTAL_FRAMES, 9.5),
                ]
                for f, val in light_keys:
                    if val_node.type == "EMISSION":
                        val_node.inputs["Strength"].default_value = val
                        val_node.inputs["Strength"].keyframe_insert("default_value", frame=f)
                    else:
                        val_node.outputs["Value"].default_value = val
                        val_node.outputs["Value"].keyframe_insert("default_value", frame=f)

    # Gate permanent interior fill lights cleanly so Stage 1 (f=1..90) has zero floating lights
    fill_gate_map = {
        "Light_Fill_Outrigger_L49": 290,
        "Light_Fill_Restaurant_L75": 302,
        "Light_Fill_ObsDeck_L83": 354,
        "Light_Fill_Spire_L89": 362,
    }
    for obj in scene.objects:
        if obj.type == "LIGHT" and obj.name.startswith("Light_Fill_"):
            f_light_on = 230
            for prefix, f_pref in fill_gate_map.items():
                if obj.name.startswith(prefix):
                    f_light_on = f_pref
                    break
            animate_obj_visibility(obj, [(f_light_on, TOTAL_FRAMES)])

    print("[lakhta_animation] Interior elements and elevator choreography configured (1440 frames).")


# ==============================================================================
# MAIN ENTRY POINT
# ==============================================================================

def create_lakhta_animation(scene, geo_dict, materials_dict, interior_dict=None):
    """
    Master entry point for 1440-frame multi-act timeline animation, camera choreography, and 3D HUD.
    """
    print("[lakhta_animation] Initializing Lakhta Center 1440-frame showcase animation system...")
    cam, target = setup_camera_choreography(scene)
    setup_3d_hud(scene, cam)
    animate_construction_growth(geo_dict, materials_dict, scene)
    if interior_dict:
        animate_interior_elements(interior_dict, scene)
    print("[lakhta_animation] All 1440 showcase frames successfully animated.")
    return cam, target
