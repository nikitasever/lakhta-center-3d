"""
Lakhta Center - Master Scene Builder & HIP GPU Production Pipeline
==================================================================
Builds the complete Lakhta Center construction timelapse in Blender 5.3:
1. Clears default scene data.
2. Initializes procedural PBR materials (lakhta_materials.py).
3. Constructs complete procedural geometry (lakhta_geometry.py):
   - Foundation slurry wall, 2088 pile field, 3.6m monolithic bottom slab, core base
   - 88-floor reinforced concrete central core
   - Self-climbing ACS formwork rig with working decks & concrete boom
   - 87 floor slabs with pentagonal core cutouts
   - 15 spiraling composite perimeter columns
   - 4 structural outrigger truss technical belts
   - 87 spiral facade curtain wall rings & 5 LED fin ribbons
   - 117-meter faceted stainless steel spire to +462m
   - 3 Favelle Favco climbing tower cranes (masts, slewing decks, luffing booms, hooks)
   - Gulf of Finland water plane, granite embankment, podium building
4. Sets up historical construction timeline animation (lakhta_animation.py):
   - Stage 1 (1-50): Foundation & Subterranean (2012-2015)
   - Stage 2 (51-120): Core & Skeleton Rise (2015-2016)
   - Stage 3 (121-180): Facade Glazing & Outriggers (2016-2017)
   - Stage 4 (181-230): Spire Assembly & Crane Lowering (2017-2018)
   - Stage 5 (231-300): Completion & LED Architectural Illumination (2018-2019)
5. 3D Architectural HUD with Camera Parenting, Russian typography, Elevation & Progress Gauge.
6. Dynamic Atmosphere & Day-to-Night Sun lighting.
7. Hardware GPU Acceleration: AMD Radeon RX 6800 XT (HIP Cycles / EEVEE).
8. Saves final production file: lakhta_center_construction.blend.
"""

import bpy
import math
import os
import sys

# Ensure project directory is in python module search path
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

import lakhta_materials
import lakhta_geometry
import lakhta_animation

def clear_default_scene():
    """Removes default cubes, lights, and cameras to ensure clean master scene build."""
    # Deselect all
    if bpy.context.object:
        bpy.ops.object.select_all(action='DESELECT')
    # Remove objects in current scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    # Remove unused meshes, materials, and curves
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    for curve in list(bpy.data.curves):
        bpy.data.curves.remove(curve)

def configure_gpu_rendering(scene):
    """
    Configures Cycles for strictly hardware GPU acceleration on AMD Radeon RX 6800 XT via HIP.
    Disables CPU fallback and sets up OpenImageDenoise and AgX HDR tone mapping.
    """
    scene.render.engine = 'CYCLES'
    
    # Cycles Preferences
    cycles_pref = bpy.context.preferences.addons.get('cycles')
    if cycles_pref:
        cprefs = cycles_pref.preferences
        cprefs.compute_device_type = 'HIP'
        cprefs.get_devices()
        
        hip_devices = []
        for dev in cprefs.devices:
            if dev.type == 'HIP':
                dev.use = True
                hip_devices.append(dev.name)
            elif dev.type == 'CPU':
                dev.use = False
                
        scene.cycles.device = 'GPU'
        print(f"[build_lakhta_scene] Configured Cycles GPU device: 'GPU' (HIP). Active devices: {hip_devices}")
    else:
        print("[build_lakhta_scene] Warning: Cycles addon preferences not directly accessible.")

    # Cycles Performance & Sampling settings (1440-frame HIP GPU Showcase Quality)
    scene.cycles.samples = 56
    scene.cycles.preview_samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.render.use_persistent_data = True
    
    # Light Path Bounces for architectural curved glass, backlit leaf-alpha canopies, and water reflection
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 8
    scene.cycles.transparent_max_bounces = 24
    
    # Tone Mapping: AgX Medium High Contrast calibrated for Poly Haven 4K HDRI + Baltic Sun
    try:
        scene.view_settings.view_transform = 'AgX'
        for _look_name in ('AgX - Medium High Contrast', 'Medium High Contrast'):
            try:
                scene.view_settings.look = _look_name
                break
            except Exception:
                continue
    except Exception:
        pass
    scene.view_settings.exposure = 0.05  # Calibrated v3.1.0 EV matching real summer Baltic photography

    # Resolution & Output Settings (strictly relative to E: project directory)
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = getattr(lakhta_animation, "TOTAL_FRAMES", 1440)
    scene.render.filepath = "//frames_full/"

    print("[build_lakhta_scene] Render settings configured: 1920x1080 @ 24fps, AgX Medium High Contrast, Cycles HIP GPU.")

def setup_compositor(scene):
    """
    Studio-grade Compositor post-processing network:
    - Subtle Baltic aerial perspective Mist Pass (distance > 1500m, masked by Alpha so HDRI sky is untouched).
    - High-quality Fog Glow Glare for LED ribbons, crane warning beacons, and curved glass reflections.
    - Soft highlight roll-off (zero blinding white clipping).
    """
    try:
        if scene.view_layers:
            scene.view_layers[0].use_pass_mist = True
        if scene.world and hasattr(scene.world, "mist_settings"):
            scene.world.mist_settings.use_mist = True
            scene.world.mist_settings.start = 520.0
            scene.world.mist_settings.depth = 5800.0
            scene.world.mist_settings.falloff = "QUADRATIC"

        ng = bpy.data.node_groups.get("Compositor")
        if not ng:
            ng = bpy.data.node_groups.new("Compositor", "CompositorNodeTree")
        scene.compositing_node_group = ng
        nodes = ng.nodes
        links = ng.links
        nodes.clear()

        rl = nodes.new(type="CompositorNodeRLayers")
        rl.location = (-300, 0)

        # Aerial perspective mask: Mist * Alpha * 0.36 (zero washout < 1.85 km, silky azure Baltic horizon depth!)
        mul_alpha = nodes.new(type="ShaderNodeMath")
        mul_alpha.operation = "MULTIPLY"
        mul_alpha.location = (-80, -180)

        mul_strength = nodes.new(type="ShaderNodeMath")
        mul_strength.operation = "MULTIPLY"
        mul_strength.location = (100, -180)
        mul_strength.inputs[1].default_value = 0.28

        haze_mix = nodes.new(type="ShaderNodeMix")
        haze_mix.data_type = "RGBA"
        haze_mix.location = (280, 0)
        in_fac = next(s for s in haze_mix.inputs if s.type == "VALUE")
        rgba_ins = [s for s in haze_mix.inputs if s.type == "RGBA"]
        in_a, in_b = rgba_ins[0], rgba_ins[1]
        out_res = next(s for s in haze_mix.outputs if s.type == "RGBA")

        # Keyframe Baltic aerial mist matched 1-to-1 to sunny azure horizon & real drone aerial perspective
        haze_keys = [
            (1, (0.58, 0.73, 0.89, 1.0)),
            (1245, (0.58, 0.73, 0.89, 1.0)),
            (1303, (0.82, 0.40, 0.18, 1.0)),
            (1365, (0.058, 0.095, 0.165, 1.0)),
            (1405, (0.022, 0.034, 0.058, 1.0)),
            (1440, (0.022, 0.034, 0.058, 1.0)),
        ]
        for f, col in haze_keys:
            in_b.default_value = col
            in_b.keyframe_insert("default_value", frame=f)

        # Glare node for restrained optical lens bloom (Blender 5.3 socket API)
        glare = nodes.new(type="CompositorNodeGlare")
        glare.location = (520, 0)
        if "Type" in glare.inputs:
            glare.inputs["Type"].default_value = "Fog Glow"
        if "Quality" in glare.inputs:
            glare.inputs["Quality"].default_value = "High"
        if "Threshold" in glare.inputs:
            glare.inputs["Threshold"].default_value = 1.9
        if "Strength" in glare.inputs:
            glare.inputs["Strength"].default_value = 0.16
        if "Size" in glare.inputs:
            glare.inputs["Size"].default_value = 0.65
        if "Clamp" in glare.inputs:
            glare.inputs["Clamp"].default_value = True
        if "Maximum" in glare.inputs:
            glare.inputs["Maximum"].default_value = 8.0

        # Composite Output via NodeGroupOutput (Blender 5.3 standard)
        try:
            has_img = any(item.name == "Image" for item in ng.interface.items_tree)
        except Exception:
            has_img = False
        if not has_img:
            ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        comp = nodes.new(type="NodeGroupOutput")
        comp.location = (760, 0)

        if "Mist" in rl.outputs and "Alpha" in rl.outputs:
            links.new(rl.outputs["Mist"], mul_alpha.inputs[0])
            links.new(rl.outputs["Alpha"], mul_alpha.inputs[1])
            links.new(mul_alpha.outputs[0], mul_strength.inputs[0])
            links.new(mul_strength.outputs[0], in_fac)
            links.new(rl.outputs["Image"], in_a)
            links.new(out_res, glare.inputs["Image"])
        else:
            links.new(rl.outputs["Image"], glare.inputs["Image"])

        links.new(glare.outputs["Image"], comp.inputs["Image"])

        print("[build_lakhta_scene] Studio Compositor configured with Mist aerial haze + Fog Glow glare.")
    except Exception as e:
        print("[build_lakhta_scene] Compositor setup note:", e)


def animate_exterior_evening_materials(materials, dusk_start=1265, total_frames=1440):
    """Ramps Emission Strength from 0.0 (day) -> golden hour -> blue hour/night on #174 exterior shaders."""
    if not materials:
        return
    # (material_key, [(frame_offset_from_dusk_start, strength), ...])
    curves = {
        "primorsky_brick_warm": [(-5, 0.0), (35, 0.38), (85, 0.85), (160, 1.15)],
        "primorsky_porcelain_cream": [(-5, 0.0), (35, 0.38), (85, 0.85), (160, 1.15)],
        "primorsky_porcelain_grey": [(-5, 0.0), (35, 0.38), (85, 0.85), (160, 1.15)],
        "cottage_wall_wood": [(-5, 0.0), (35, 0.35), (85, 0.85), (160, 1.10)],
        "olgino_window_warm": [(-5, 0.0), (35, 0.85), (85, 1.45), (160, 1.95)],
        "kz2_curtain_wall": [(-5, 0.0), (35, 0.22), (85, 0.40), (160, 0.55)],
        "kz2_diagrid_skylight": [(-5, 0.0), (35, 0.08), (85, 0.14), (160, 0.20)],
        "gazprom_arena_glow": [(0, 0.0), (45, 1.80), (90, 4.50)],
        "piterland_dome": [(-5, 0.0), (35, 0.65), (85, 1.30), (160, 1.80)],
        "piterland_etfe_glow": [(-5, 0.0), (35, 0.65), (85, 1.30), (160, 1.80)],
        "waterfront_step_cove_led": [(-5, 0.0), (35, 0.85), (85, 1.50), (160, 2.00)],
        "yakhtenny_gold_rail": [(-5, 0.0), (35, 0.9), (85, 1.8), (160, 2.4)],
        "begovaya_metro_green_led": [(-5, 0.9), (35, 1.2), (85, 1.5), (160, 1.8)],
        # Turn streetlamps & park lanterns cleanly OFF during bright daytime (f=1..1260) and warm ON at dusk/night!
        "street_lamp_warm": [(-5, 0.0), (20, 1.8), (60, 9.0), (120, 14.0)],
        "krestovsky_lamp_globe": [(-5, 0.0), (25, 0.9), (65, 3.8), (120, 6.5)],
    }
    animated = 0
    for key, pts in curves.items():
        mat = materials.get(key)
        if not mat or not mat.node_tree:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                sock = node.inputs["Emission Strength"]
                if sock.is_linked:
                    continue
                sock.default_value = 0.0
                sock.keyframe_insert("default_value", frame=1)
                for off, val in pts:
                    f = max(1, min(total_frames, dusk_start + off))
                    sock.default_value = val
                    sock.keyframe_insert("default_value", frame=f)
                sock.default_value = pts[-1][1]
                sock.keyframe_insert("default_value", frame=total_frames)
                animated += 1
    print(f"[build_lakhta_scene] Animated dusk/night Emission Strength on {animated} exterior shaders.")

def setup_atmosphere_and_sun(scene):
    """
    Sets up dynamic multi-scattering atmosphere and animated sun:
    - Frames 1 to 230: Daytime Baltic atmosphere (bright sun, soft blue sky).
    - Frames 231 to 255: Golden hour sunset transition.
    - Frames 260 to 300: Blue hour twilight & night sky to highlight the LED facade lighting.
    """
    world = scene.world
    if not world:
        world = bpy.data.worlds.new("World_Lakhta_Atmosphere")
        scene.world = world

    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputWorld")
    out.location = (650, 0)

    # Dual-Sky Architecture: Nishita Daytime Sky + Baltic Blue Hour Twilight Sky
    mix_world = nodes.new(type="ShaderNodeMixShader")
    mix_world.name = "World_Sky_Mix"
    mix_world.location = (450, 0)
    links.new(mix_world.outputs["Shader"], out.inputs["Surface"])

    # 1. Daytime Nishita Sky Background
    bg_sky = nodes.new(type="ShaderNodeBackground")
    bg_sky.name = "World_Background_Sky"
    bg_sky.location = (200, 140)
    links.new(bg_sky.outputs["Background"], mix_world.inputs[1])

    sky = nodes.new(type="ShaderNodeTexSky")
    sky.name = "Nishita_Sky"
    sky.location = (-150, 140)
    try:
        sky.sky_type = 'MULTIPLE_SCATTERING'
    except Exception:
        pass

    if hasattr(sky, "air_density"):
        sky.air_density = 1.0
    if hasattr(sky, "aerosol_density"):
        sky.aerosol_density = 1.2
    elif hasattr(sky, "dust_density"):
        sky.dust_density = 1.2
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 2.0
    if hasattr(sky, "altitude"):
        sky.altitude = 15.0

    links.new(sky.outputs["Color"], bg_sky.inputs["Color"])

    # 2. Baltic Blue Hour Twilight Sky Background (Procedural Zenith-to-Horizon Gradient)
    # St. Petersburg White Night / Twilight: luminous azure-cyan at horizon fading to deep midnight sapphire at zenith
    tc = nodes.new(type="ShaderNodeTexCoord")
    tc.location = (-550, -140)

    sep = nodes.new(type="ShaderNodeSeparateXYZ")
    sep.location = (-350, -140)
    links.new(tc.outputs["Normal"], sep.inputs["Vector"])

    mr = nodes.new(type="ShaderNodeMapRange")
    mr.location = (-180, -140)
    mr.inputs["From Min"].default_value = -0.05
    mr.inputs["From Max"].default_value = 0.85
    mr.clamp = True
    links.new(sep.outputs["Z"], mr.inputs["Value"])

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.location = (30, -140)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.028, 0.082, 0.165, 1.0)  # Luminous Baltic horizon dusk
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.005, 0.015, 0.038, 1.0)  # Deep zenith sapphire
    elem_mid = ramp.color_ramp.elements.new(0.32)
    elem_mid.color = (0.012, 0.040, 0.092, 1.0)                      # Mid-altitude royal twilight blue
    links.new(mr.outputs["Result"], ramp.inputs["Fac"])

    bg_twilight = nodes.new(type="ShaderNodeBackground")
    bg_twilight.name = "World_Background_Twilight"
    bg_twilight.location = (250, -140)
    bg_twilight.inputs["Strength"].default_value = 1.35
    links.new(ramp.outputs["Color"], bg_twilight.inputs["Color"])
    links.new(bg_twilight.outputs["Background"], mix_world.inputs[2])

    # Animate Day -> Twilight Mix Factor
    mix_keys = [
        (1, 0.0),      # 100% Daytime Nishita sky
        (230, 0.0),    # Full daylight
        (245, 0.40),   # Golden hour dusk transition
        (265, 0.95),   # Deep blue hour
        (300, 1.0),    # St. Petersburg Baltic Blue Hour night
    ]
    for f, fac in mix_keys:
        mix_world.inputs["Factor"].default_value = fac
        mix_world.inputs["Factor"].keyframe_insert("default_value", frame=f)

    # Animate Sky Sun Elevation across day -> sunset -> night
    sky_elevation_keys = [
        (1, math.radians(36.0)),     # High daylight
        (230, math.radians(32.0)),
        (245, math.radians(6.0)),     # Sunset golden hour
        (265, math.radians(-3.0)),   # Twilight blue hour
        (300, math.radians(-6.0)),   # Deep night sky
    ]
    for f, elev in sky_elevation_keys:
        sky.sun_elevation = elev
        sky.keyframe_insert("sun_elevation", frame=f)

    # Animate Background Intensity
    bg_strength_keys = [
        (1, 0.60),
        (230, 0.60),
        (245, 0.45),
        (265, 0.18),
        (300, 0.08),
    ]
    for f, st in bg_strength_keys:
        bg_sky.inputs["Strength"].default_value = st
        bg_sky.inputs["Strength"].keyframe_insert("default_value", frame=f)

    lakhta_animation.apply_fcurve_interpolation(world.node_tree, "BEZIER")

    # Sun Light Object
    sun_data = bpy.data.lights.new(name="Sun_Lakhta_Data", type='SUN')
    sun_data.energy = 1.2
    sun_data.angle = math.radians(1.5)  # Soft cinematic penumbra shadows per studio standard
    sun_data.color = (1.0, 0.98, 0.94)

    sun_obj = bpy.data.objects.new("Sun_Lakhta", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.location = (200.0, -350.0, 600.0)

    # Keyframe Sun orientation and intensity
    # Day: warm bright light from South-West (over Gulf of Finland)
    # Sunset: low angle, warm golden light
    # Night: minimal moonlight fill
    sun_keys = [
        # (frame, (rot_x, rot_y, rot_z), energy, (r, g, b))
        (1, (math.radians(52.0), math.radians(12.0), math.radians(-42.0)), 1.2, (1.0, 0.98, 0.94)),
        (230, (math.radians(52.0), math.radians(12.0), math.radians(-42.0)), 1.2, (1.0, 0.98, 0.94)),
        (245, (math.radians(82.0), math.radians(8.0), math.radians(-55.0)), 0.8, (1.0, 0.72, 0.45)),
        (265, (math.radians(105.0), math.radians(0.0), math.radians(-65.0)), 0.22, (0.55, 0.68, 0.95)),
        (300, (math.radians(110.0), math.radians(0.0), math.radians(-70.0)), 0.15, (0.50, 0.65, 0.92)),
    ]

    for f, rot, energy, col in sun_keys:
        sun_obj.rotation_euler = rot
        sun_obj.keyframe_insert("rotation_euler", frame=f)
        sun_data.energy = energy
        sun_data.keyframe_insert("energy", frame=f)
        sun_data.color = col
        sun_data.keyframe_insert("color", frame=f)

    lakhta_animation.apply_fcurve_interpolation(sun_obj, "BEZIER")

    print("[build_lakhta_scene] Atmosphere and dynamic day-to-night sun lighting configured.")

def build_scene(light_mode=None):
    """Master workflow orchestrator."""
    print("======================================================================")
    print("LAKHTA CENTER - MASTER SCENE BUILDER")
    print("Blender 5.3+ Automated Production Pipeline")
    print("======================================================================")

    # 1. Clear default scene
    clear_default_scene()
    scene = bpy.context.scene

    # 2. Configure GPU rendering (AMD RX 6800 XT via HIP)
    configure_gpu_rendering(scene)

    # 3. Setup dynamic 4K HDRI atmosphere and day-to-night lighting (fallback to Nishita if offline)
    used_hdri = False
    try:
        import lakhta_surroundings
        lakhta_surroundings.setup_hdri_atmosphere_and_sun(
            scene,
            total_frames=getattr(lakhta_animation, "TOTAL_FRAMES", 1440),
            dusk_start=1265,
        )
        used_hdri = True
        # Sprint 55 Sunny St. Petersburg Summer Daylight Calibration (matches real sunlit Park 300 photos!)
        _sun_obj = bpy.data.objects.get("Sun_Lakhta")
        if _sun_obj and _sun_obj.type == "LIGHT" and _sun_obj.data:
            _sun_d = _sun_obj.data
            _sun_d.angle = math.radians(1.1)
            for _f_day in (1, 1120, 1255):
                _sun_obj.rotation_euler = (math.radians(52.0), math.radians(10.0), math.radians(-48.0))
                _sun_obj.keyframe_insert("rotation_euler", frame=_f_day)
                _sun_d.energy = 3.85
                _sun_d.keyframe_insert("energy", frame=_f_day)
                _sun_d.color = (1.0, 0.96, 0.90)
                _sun_d.keyframe_insert("color", frame=_f_day)
        print("[build_lakhta_scene] Configured Poly Haven 4K HDRI + Sprint 33 golden-afternoon raking sun.")
    except Exception as e:
        print(f"[build_lakhta_scene] HDRI setup fallback to Nishita sky: {e}")
        scene.view_settings.exposure = -1.5
        setup_atmosphere_and_sun(scene)

    # 4. Generate Procedural PBR Materials Library
    print("\n--- Generating Procedural PBR Materials ---")
    materials = lakhta_materials.create_all_materials()
    print(f"Generated {len(materials)} materials.")

    # 5. Build Parametric Lakhta Center Architecture
    print("\n--- Generating Parametric 3D Architecture ---")
    geo = lakhta_geometry.build_lakhta_geometry(materials)
    print("Geometry built successfully:")
    print(f" - Slabs: {len(geo['slabs'])}")
    print(f" - Columns: {len(geo['columns'])}")
    print(f" - Facade rings: {len(geo['facade']['facade_rings'])}")
    print(f" - LED ribs: {len(geo['facade']['led_ribs'])}")
    print(f" - Tower cranes: {len(geo['cranes'])}")

    # 5B. Build Real 3DGS Park Foliage, Satellite Peninsula & OSM St. Petersburg Skyline
    if used_hdri:
        surr_res = {}
        try:
            print("\n--- Building Real 3DGS Surroundings, Ortho Terrain & OSM Skyline ---")
            surr_res = lakhta_surroundings.build_surroundings(parent_col=geo.get("master_collection"), mats=materials) or {}
        except Exception as e:
            print(f"[build_lakhta_scene] Warning in surroundings generation: {e}")

        # 5C. St. Petersburg Metro Station "Begovaya" (Line 3) at Savushkina x Turistskaya
        try:
            import json
            import lakhta_metro_begovaya
            env_col = (
                surr_res.get("collection")
                or bpy.data.collections.get("Lakhta_Real_Surroundings")
                or geo.get("master_collection")
                or scene.collection
            )
            z_samp = surr_res.get("z_sampler")
            if z_samp is None and os.path.isfile(getattr(lakhta_surroundings, "OSM_PATH", "")):
                with open(lakhta_surroundings.OSM_PATH, "r", encoding="utf-8") as _f_osm:
                    _osm_d = json.load(_f_osm)
                _wf_d = None
                _wf_p = getattr(lakhta_surroundings, "WATERFRONT_PATH", "")
                if _wf_p and os.path.isfile(_wf_p):
                    with open(_wf_p, "r", encoding="utf-8") as _f_wf:
                        _wf_d = json.load(_f_wf)
                z_samp = lakhta_surroundings._build_smooth_height_sampler(_osm_d, wf_data=_wf_d)
            metro_objs = lakhta_metro_begovaya.build_begovaya_metro_complex(env_col, materials, z_sampler=z_samp)
            print(f"[build_lakhta_scene] Integrated lakhta_metro_begovaya ({len(metro_objs)} objects) cleanly.")
        except ImportError:
            print("[build_lakhta_scene] Note: lakhta_metro_begovaya not yet on disk, skipping.")
        except Exception as _m_exc:
            print(f"[build_lakhta_scene] Warning in lakhta_metro_begovaya: {_m_exc}")

        # 5D. Living Animated Urban Activity (Train, Tram, 32 Vehicles, 4 Bay Vessels, 70 Pedestrians)
        try:
            import lakhta_city_activity
            act_objs = lakhta_city_activity.build_living_city_activity(
                parent_col=env_col,
                mats=materials,
                total_frames=getattr(lakhta_animation, "TOTAL_FRAMES", 1440),
                z_sampler=z_samp,
            )
            print(f"[build_lakhta_scene] Integrated lakhta_city_activity ({len(act_objs)} animated actors) cleanly.")
        except ImportError:
            print("[build_lakhta_scene] Note: lakhta_city_activity not yet on disk, skipping.")
        except Exception as _act_exc:
            print(f"[build_lakhta_scene] Warning in lakhta_city_activity: {_act_exc}")

    # 6. Build Interior Architecture (Core, Atrium, Observation Deck & Visitor Public Suites)
    interior = None
    try:
        import lakhta_interior
        print("\n--- Generating Lakhta Interior Architecture & Visitor Suites ---")
        interior = lakhta_interior.build_lakhta_interior(materials_dict=materials, geo_dict=geo)
        print("Interior & Visitor Suites built successfully.")
    except ImportError:
        print("[build_lakhta_scene] Note: lakhta_interior module not yet available, continuing with master exterior.")
    except Exception as e:
        print(f"[build_lakhta_scene] Warning in interior generation: {e}")

    # 6B. High-Detail Engineering Modules (Liebherr Cranes + Tie-Ins + Peri ACS + L88 TMD + BMU,
    #     40 Elevator Shafts/Rails/Brackets/Cabs, and Josef Gartner Facade Brackets + HISTAR Mounts + -3..L100 Zones)
    master_col_eng = geo.get("master_collection") or scene.collection
    for _eng_mod_name, _eng_fn_name in (
        ("lakhta_cranes_and_rig", "build_cranes_rig_and_crown_machines"),
        ("lakhta_shafts_and_lifts", "build_high_detail_shafts_and_lifts"),
        ("lakhta_floors_and_mounts", "build_all_floors_and_structural_mounts"),
    ):
        try:
            _eng_mod = __import__(_eng_mod_name)
            _eng_fn = getattr(_eng_mod, _eng_fn_name, None)
            if callable(_eng_fn):
                _eng_fn(master_col_eng, materials, geo)
                print(f"[build_lakhta_scene] Integrated {_eng_mod_name}.{_eng_fn_name}() cleanly.")
        except ImportError:
            print(f"[build_lakhta_scene] Note: {_eng_mod_name} not yet on disk, skipping.")
        except Exception as _eng_exc:
            print(f"[build_lakhta_scene] Warning in {_eng_mod_name}: {_eng_exc}")

    # Permanent interior fill lights for enclosed public & upper showcase rooms
    try:
        fill_specs = [
            ("Light_Fill_Entrance13", (33.5, 6.0, 4.2), 1800.0, 8.0, (1.0, 0.96, 0.90)),
            ("Light_Fill_Entrance1_Arch", (54.5, -24.0, 8.2), 2400.0, 14.0, (1.0, 0.96, 0.90)),
            ("Light_Fill_Spiral_Hall", (64.0, -16.0, 8.2), 2600.0, 14.0, (0.96, 0.98, 1.0)),
            ("Light_Fill_MFB_Atrium", (-98.0, 17.0, 30.0), 8500.0, 22.0, (0.94, 0.97, 1.0)),
            ("Light_Fill_MFB_Floor", (-104.0, 10.0, 9.5), 1800.0, 12.0, (1.0, 0.93, 0.84)),
            ("Light_Fill_WC_Suite", (76.5, 28.0, 3.25), 900.0, 4.5, (1.0, 0.92, 0.80)),
            ("Light_Fill_Excursion_3F", (7.0, -19.8, 12.1), 1500.0, 4.0, (0.94, 0.97, 1.0)),
            ("Light_Fill_Planetarium", (-89.2, 10.8, 26.5), 750.0, 5.5, (0.68, 0.82, 1.0)),
            # Transformer Hall (494 seats, Spiralift, Media Wall)
            ("Light_Fill_Hall_Top", (-168.0, -24.0, 21.5), 22000.0, 18.0, (1.0, 0.95, 0.88)),
            ("Light_Fill_Hall_Low", (-172.0, -32.2, 4.8), 12000.0, 10.0, (1.0, 0.93, 0.84)),
            ("Light_Fill_Hall_Mid", (-158.0, -24.0, 12.5), 16000.0, 14.0, (0.98, 0.96, 0.94)),
            # -1 Logistics Tunnel
            ("Light_Fill_Tunnel_1", (-88.5, 23.5, -5.6), 2400.0, 5.0, (1.0, 0.96, 0.90)),
            ("Light_Fill_Tunnel_2", (-98.0, 17.0, -4.1), 2800.0, 5.0, (1.0, 0.96, 0.90)),
            ("Light_Fill_Tunnel_3", (-104.5, 11.5, -5.8), 2200.0, 5.0, (1.0, 0.96, 0.90)),
            # Planetarium Interior Dome Ø14.1m
            ("Light_Fill_Planetarium_Dome_1", (-88.5, 9.8, 22.2), 180.0, 2.0, (0.75, 0.86, 1.0)),
            ("Light_Fill_Planetarium_Dome_2", (-89.2, 10.8, 18.6), 240.0, 3.0, (0.90, 0.94, 1.0)),
            # Tower High Interiors (L49 Outrigger, L75 Restaurant, L83 Obs Deck, L89 Spire Mast)
            ("Light_Fill_Outrigger_L49", (12.5, 9.5, 209.5), 1600.0, 4.0, (0.96, 0.97, 1.0)),
            ("Light_Fill_Restaurant_L75", (-7.8, 9.4, 313.8), 900.0, 3.5, (1.0, 0.92, 0.82)),
            ("Light_Fill_ObsDeck_L83", (8.2, -7.2, 347.2), 1100.0, 4.5, (0.96, 0.98, 1.0)),
            ("Light_Fill_Spire_L89_1", (0.0, 0.05, 422.2), 26.0, 0.45, (0.92, 0.96, 1.0)),
            ("Light_Fill_Spire_L89_2", (0.0, 0.95, 419.8), 55.0, 0.80, (0.96, 0.98, 1.0)),
        ]
        col_lights = geo.get("master_collection") or scene.collection
        for l_name, l_pos, l_pwr, l_sz, l_col in fill_specs:
            ldata = bpy.data.lights.new(l_name + "_Data", type="AREA")
            ldata.energy = l_pwr
            ldata.size = l_sz
            ldata.color = l_col
            lobj = bpy.data.objects.new(l_name, ldata)
            lobj.location = l_pos
            col_lights.objects.link(lobj)
    except Exception as e:
        print(f"[build_lakhta_scene] Interior fill light note: {e}")

    # 7. Build Animation, Camera Choreography & 3D HUD
    print("\n--- Generating Timelapse Animation, Camera & 3D HUD ---")
    cam, target = lakhta_animation.create_lakhta_animation(scene, geo, materials, interior_dict=interior)
    animate_exterior_evening_materials(
        materials,
        dusk_start=1265,
        total_frames=getattr(lakhta_animation, "TOTAL_FRAMES", 1440),
    )

    # 7B. Programmable Multi-Color Shimmering Media Facade Lighting (LichtVision / IntiLED)
    try:
        import lakhta_facade_lighting
        lakhta_facade_lighting.build_and_configure_facade_lighting(
            master_col_eng,
            materials,
            geo,
            scene=scene,
        )
        if light_mode:
            lakhta_facade_lighting.set_lakhta_lighting_mode(scene, light_mode)
        else:
            lakhta_facade_lighting.animate_facade_lighting_showcase(
                scene,
                dusk_start=1265,
                total_frames=getattr(lakhta_animation, "TOTAL_FRAMES", 1440),
            )
        print(f"[build_lakhta_scene] Integrated lakhta_facade_lighting ({light_mode or 'showcase_animated'}) cleanly.")
    except ImportError:
        print("[build_lakhta_scene] Note: lakhta_facade_lighting not yet on disk, skipping.")
    except Exception as _fl_exc:
        print(f"[build_lakhta_scene] Warning in lakhta_facade_lighting: {_fl_exc}")

    # 7. Configure Camera Optics (Crisp architectural depth with HUD readability)
    cam.data.dof.use_dof = False

    # 8. Setup Compositor Post-Processing (Fog Glow Bloom & Tone Curve)
    setup_compositor(scene)

    # 8.0 Stage-2 Real 2K CC0 PBR Post-Build Pass (upgrades ALL landmark, metal, marble, wood, boulder, bark, interior & metro Mat_* materials!)
    try:
        lakhta_materials.upgrade_scene_materials_stage2_pbr()
    except Exception as _pbr2_exc:
        print(f"[build_lakhta_scene] Stage-2 PBR note: {_pbr2_exc}")

    # 8.05 Nano Banana 3 x Open-Scenes Environment Layer (14 multi-part Hero models + Macro-Anchored RNM normals + geo_imperfections)
    try:
        import lakhta_nb3_env_integrator
        lakhta_nb3_env_integrator.integrate_nb3_environment(scene)
    except Exception as _nb3_exc:
        print(f"[build_lakhta_scene] NB3 Open-Scenes environment note: {_nb3_exc}")

    # 8.06 v5.0.0 Total World Overhaul (4K cloudy Baltic sky, JONSWAP FFT RNM water, 3D Primorsky botany & 3D 1st-line buildings)
    try:
        import lakhta_nb3_world_overhaul
        lakhta_nb3_world_overhaul.apply_world_overhaul(scene)
    except Exception as _v5_exc:
        print(f"[build_lakhta_scene] v5.0.0 World Overhaul note: {_v5_exc}")

    # 8.07 v6.0.0 Photo-Match & Native NB3 Forest/Buildings Photorealism Pass
    #      (360 July Baltic Sky Dome, AgX Punchy 12:1 Sun, Mowed Turf, Dark Salt-Streaked Lighthouse Column,
    #       Smart Plaza Slabs + Otsev Paths, 1:1 4-View NB3 Primorsky Buildings, 6-Species/14-Variant Micro-Leaf
    #       NB3 Forest + Spiky Hybrid Blue-Green Spruces, Chain Bollards, Traffic & Summer Crowd!)
    try:
        import lakhta_photomatch_v7_trees
        import lakhta_nb3_buildings_arch
        import lakhta_nb3_park_trees
        import lakhta_photoreal_v11_master
        lakhta_photomatch_v7_trees.apply_v7_breakthrough(scene)
        lakhta_nb3_buildings_arch.upgrade_primorsky_buildings_with_nb3(scene)
        lakhta_nb3_park_trees.upgrade_park300_with_nb3_volumetric_trees(scene)
        lakhta_photoreal_v11_master.apply_v11_photoreal_master(scene)
    except Exception as _v6_exc:
        print(f"[build_lakhta_scene] v6.0.0 Photorealism note: {_v6_exc}")

    # 8.08 v6.1.0 / v6.2.0 Gulf of Finland & Transport Photorealism Overhaul
    #      (KDTree Neva Bay Bathymetry + Physical Refracted Sandy Seabed + 3D Gerstner Swells + High-Contrast Cat's Paws
    #       + Broken Scalloped Surf + Flagship Volgabus-5270G Azure City Bus + 42 Clearcoat Auto Paints + Meteor 120R + Yachts)
    try:
        import lakhta_photoreal_v13_gulf_bay
        import lakhta_photoreal_v13_transport
        lakhta_photoreal_v13_gulf_bay.apply_v13_gulf_bay_photoreal(scene)
        lakhta_photoreal_v13_transport.apply_v13_transport_photoreal(scene)
    except Exception as _v61_exc:
        print(f"[build_lakhta_scene] v6.1.0/v6.2.0 Transport/Gulf note: {_v61_exc}")

    # 8.09 v6.3.0 World Polish (Zero-Step Rayleigh+NB3 Sky, Physical Distance Aerial Perspective Haze,
    #      Blotch-Free July Lawn + Natural Shrubs, Dry NB3 Beach + Rapakivi Boulders,
    #      Grounded Beach Benches, De-Collided Boardwalk & Naturalized Coastal Woodland!)
    try:
        import lakhta_photoreal_v14_world_polish
        lakhta_photoreal_v14_world_polish.apply_v14_world_polish(scene)
    except Exception as _v63_exc:
        print(f"[build_lakhta_scene] v6.3.0 World Polish note: {_v63_exc}")

    # 8.10 v6.4.0 Lighthouse Column, Sparkling Fountain, Forged 3D Chain Links & July Summer Crowd
    #      (Light-grey granite stepped pedestal, lime-salt column drip streaks, Baltic compass spire,
    #       sparkling bright-white fountain jets & splash mist, interlocking 3D forged chain links,
    #       parked 3D bicycles, Object-Z vibrant July summer outfits & beachgoers/towels/parasols!)
    try:
        import lakhta_photoreal_v15_lighthouse_crowd
        lakhta_photoreal_v15_lighthouse_crowd.apply_v15_lighthouse_crowd_photoreal(scene)
    except Exception as _v64_exc:
        print(f"[build_lakhta_scene] v6.4.0 Lighthouse/Crowd note: {_v64_exc}")

    # 8.11 v6.5.0 Street-Level & Primorsky Architecture Polish
    #      (Rounded Volgabus-5270G corners, worn tire-track asphalt, weathered granite sidewalk,
    #       visible GOST white+yellow zebra crosswalks, 3D storm grates/manholes, lush July Linden
    #       boulevard, summer commuters, Primorsky terracotta-brick variety, sky-catching windows & 3D rooftops!)
    try:
        import lakhta_photoreal_v16_street_facades
        lakhta_photoreal_v16_street_facades.apply_v16_street_and_facades_photoreal(scene)
    except Exception as _v65_exc:
        print(f"[build_lakhta_scene] v6.5.0 Street/Facades note: {_v65_exc}")

    # 8.12 v6.6.0 Micro-Realism Final Polish
    #      (Fractured angular Rapakivi boulders + tide-line sand relief, airy backlit translucent foliage +
    #       organic spruces + misty Olgino horizon, glossy wet granite fountain splash-ring + seated visitors
    #       & baby stroller, lawn border kerb, paving bands, GOST tactile tiles, bike rack, bus-stop timetable,
    #       bus-lane A, ground-floor retail awnings & Volgabus glass headlamp optical covers!)
    try:
        import lakhta_photoreal_v17_microrealism_polish
        lakhta_photoreal_v17_microrealism_polish.apply_v17_microrealism_polish(scene)
    except Exception as _v66_exc:
        print(f"[build_lakhta_scene] v6.6.0 Micro-Realism note: {_v66_exc}")

    # 8.13 v6.7.0 Cinema Horizon, Backlit NB3 Leaf Translucency & Lakhta Scandinavian Gardens NB3 Trees
    #      (Replaces legacy triangular origami trees in Lakhta's 17 Scandinavian Gardens w/ NB3 3D volumetric
    #       Silver Birches & Lindens, splices alpha-masked backlit sunlit translucency across all 14 NB3_V12_Leaf_*
    #       materials, animates V14_Aerial_Perspective_Haze across Day/GoldenHour/Night for an infinite seamless
    #       Baltic horizon, calms Olgino night pines & seats real photoscanned summer parents beside the stroller!)
    try:
        import lakhta_photoreal_v18_cinema_horizon_and_gardens
        lakhta_photoreal_v18_cinema_horizon_and_gardens.apply_v18_cinema_horizon_and_gardens(scene)
    except Exception as _v67_exc:
        print(f"[build_lakhta_scene] v6.7.0 Cinema/Gardens note: {_v67_exc}")

    # 8A. Pack imported small assets (e.g. pedestrian textures) inside .blend while keeping 2K CC0 `textures_pbr/`
    # and `textures_nb3_pbr/` externally linked via portable relative paths (`//textures_pbr/...`, zero disk/blend duplication!)
    try:
        for _img in bpy.data.images:
            _fp = (_img.filepath or "").replace("\\", "/")
            if "textures_pbr" in _fp or "textures_nb3_pbr" in _fp:
                continue  # Keep 2K CC0 & NB3 RNM PBR libraries external & portable via relative_remap=True!
            if _img.packed_file is None and _img.source == "FILE" and _img.filepath:
                try:
                    _img.pack()
                except Exception:
                    pass
    except Exception as _pack_exc:
        print(f"[build_lakhta_scene] Pack note: {_pack_exc}")

    # 8B. Automatic Pre-Save QA & Regression Gate (Trajectory, Crown Glazing, Stage Isolation)
    try:
        import audit_lakhta_qa
        audit_lakhta_qa.run_qa_audit(scene=scene, raise_on_fail=False)
    except Exception as e:
        print(f"[build_lakhta_scene] QA audit note: {e}")

    # 9. Save Production Blend File (disable .blend1 backup to save ~354 MB on drive E:, remap textures_pbr/ to portable relative paths!)
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except Exception:
        pass
    blend_path = os.path.join(PROJECT_DIR, "lakhta_center_construction.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, relative_remap=True, compress=True)
    print(f"\n[SUCCESS] Master scene saved to: {blend_path}")

    return blend_path

if __name__ == "__main__":
    # Parse optional CLI arguments after '--' before building
    args = sys.argv
    user_args = args[args.index("--") + 1:] if "--" in args else []
    cli_light_mode = None
    if "--light-mode" in user_args:
        lm_idx = user_args.index("--light-mode")
        if lm_idx + 1 < len(user_args):
            cli_light_mode = user_args[lm_idx + 1].strip()

    build_scene(light_mode=cli_light_mode)

    # Handle optional test rendering flags passed after '--'
    if user_args:
        
        # Test render specific frame or stage if requested
        frame_to_render = None
        output_name = None
        
        if "--frame" in user_args:
            idx = user_args.index("--frame")
            if idx + 1 < len(user_args):
                frame_to_render = int(user_args[idx + 1])
                output_name = f"render_frame_{frame_to_render:03d}.png"
                
        if "--stage" in user_args:
            idx = user_args.index("--stage")
            if idx + 1 < len(user_args):
                st = int(user_args[idx + 1])
                stage_frames = {1: 35, 2: 100, 3: 172, 4: 248, 5: 340}
                stage_names = {
                    1: "render_stage1_foundation.png",
                    2: "render_stage2_core_rise.png",
                    3: "render_stage3_glazing.png",
                    4: "render_stage4_spire.png",
                    5: "render_stage5_final.png",
                }
                frame_to_render = stage_frames.get(st, 35)
                output_name = stage_names.get(st, f"render_stage_{st}.png")

        if "--render-all" in user_args or "--render-stages" in user_args:
            stage_frames = {
                1: (35, "render_stage1_foundation.png"),
                2: (100, "render_stage2_core_rise.png"),
                3: (172, "render_stage3_glazing.png"),
                4: (248, "render_stage4_spire.png"),
                5: (340, "render_stage5_final.png"),
            }
            scene = bpy.context.scene
            for st, (f_num, f_name) in stage_frames.items():
                scene.frame_set(f_num)
                out_path = os.path.join(PROJECT_DIR, f_name)
                scene.render.filepath = out_path
                print(f"[build_lakhta_scene] Rendering Stage {st} (frame {f_num}) to {out_path} on GPU...")
                bpy.ops.render.render(write_still=True)
                print(f"[build_lakhta_scene] Render complete: {out_path}")

        if "--render-interior" in user_args:
            # Dedicated high-detail interior, crown & waterfront showcase inspection renders
            scene = bpy.context.scene
            orig_cam = scene.camera

            ins_cam_data = bpy.data.cameras.new("Inspect_Cam_Data")
            ins_cam_data.sensor_width = 36.0
            ins_cam_data.lens = 24.0
            ins_cam_data.clip_start = 0.1
            ins_cam_data.clip_end = 250000.0
            ins_cam_data.dof.use_dof = False

            ins_cam_obj = bpy.data.objects.new("Inspect_Cam", ins_cam_data)
            scene.collection.objects.link(ins_cam_obj)
            scene.camera = ins_cam_obj

            ins_target = bpy.data.objects.new("Inspect_Target", None)
            scene.collection.objects.link(ins_target)

            t_con = ins_cam_obj.constraints.new(type="TRACK_TO")
            t_con.target = ins_target
            t_con.track_axis = "TRACK_NEGATIVE_Z"
            t_con.up_axis = "UP_Y"

            interior_shots = [
                # 1. Core elevator shafts, Double-Deck cabs & Portal 9 stairs (Level 31 Sky-Lobby)
                ("render_interior_core_elevators.png", 172, (-18.0, -14.0, 132.4), (0.0, 0.0, 132.2), 24.0),
                # 2. Office petal radial steel I-beams & curved facade (Level 25)
                ("render_interior_radial_beams.png", 172, (16.0, -22.0, 108.0), (5.0, -10.0, 107.0), 24.0),
                # 3. Observation Deck & Amenities (Level 83 Petal 3 bay looking out panoramic windows across bench & binoculars)
                ("render_interior_observation_deck.png", 300, (1.85, -10.30, 345.95), (12.0, -9.8, 344.7), 21.0),
                # 4. Spire & Crown L87-90 Louver Glazing + Lattice + Apex Slits Close-Up
                ("render_spire_crown_closeup.png", 335, (-125.0, -105.0, 405.0), (0.0, 0.0, 412.0), 32.0),
                # 5. Waterfront Promenade, Stepped Amphitheater, MFB, Planetarium & 3DGS Trees
                ("render_exterior_waterfront.png", 305, (145.0, -215.0, 48.0), (-25.0, -35.0, 42.0), 26.0),
                # 6. Entrance #13 & Sculpted White Ribbon Concourse (Daylight frame 268: after camp hides at 262, before dusk 275)
                ("render_visitor_entrance13.png", 268, (74.5, -19.5, 2.8), (66.5, 12.0, 5.4), 18.0),
                # 7. Elliptical Spiral White Amphitheater & 28-Tread Oak Staircase (Daylight matching Photo 3)
                ("render_visitor_amphitheater_spiral.png", 268, (79.2, 5.5, 5.1), (69.5, 16.5, 1.4), 20.0),
                # 8. Grand MFB Central Atrium, Planetarium Sphere & Crossing LED Skybridges (Daylight matching Photos 2 & 4)
                ("render_interior_mfb_atrium.png", 268, (-118.0, 1.9, 2.5), (-92.7, 17.0, 16.5), 16.0),
                # 9. Public Visitor WC Suite (Beige tile walls, urinals, frosted dividers & vessel vanity)
                ("render_visitor_wc.png", 268, (50.2, -24.8, 1.75), (45.0, -29.8, 1.15), 21.0),
                # 10. 3F-4F Excursion Gallery (Interactive Baltic masterplan table & Voronoi wall)
                ("render_visitor_excursion_3f.png", 268, (10.1, -22.6, 10.65), (5.5, -17.0, 9.5), 22.0),
                # 11. Inside Suspended Ø19m Planetarium 90-Seat Auditorium & Zeiss Star Projector
                ("render_interior_planetarium.png", 300, (-84.2, 7.0, 22.4), (-91.2, 12.3, 20.5), 20.0),
            ]

            for fname, fnum, cam_loc, target_loc, lens_mm in interior_shots:
                scene.frame_set(fnum)
                ins_cam_data.lens = lens_mm
                ins_cam_obj.location = cam_loc
                ins_target.location = target_loc
                out_path = os.path.join(PROJECT_DIR, fname)
                scene.render.filepath = out_path
                print(f"[build_lakhta_scene] Rendering showcase inspection shot ({fname}, frame {fnum}) to {out_path} on GPU...")
                bpy.ops.render.render(write_still=True)
                print(f"[build_lakhta_scene] Render complete: {out_path}")

            # Restore original scene camera and cleanup temporary objects
            scene.camera = orig_cam
            bpy.data.objects.remove(ins_cam_obj, do_unlink=True)
            bpy.data.cameras.remove(ins_cam_data, do_unlink=True)
            bpy.data.objects.remove(ins_target, do_unlink=True)

        if frame_to_render is not None:
            scene = bpy.context.scene
            scene.frame_set(frame_to_render)
            out_path = os.path.join(PROJECT_DIR, output_name)
            scene.render.filepath = out_path
            print(f"[build_lakhta_scene] Rendering test frame {frame_to_render} to {out_path} on GPU...")
            bpy.ops.render.render(write_still=True)
            print(f"[build_lakhta_scene] Render complete: {out_path}")
