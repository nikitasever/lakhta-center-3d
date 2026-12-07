"""
Renders 7 1920x1080 Cycles HIP GPU Sprint-5 Entrance Arch Walk-Through & 5-Photo
Fidelity verification frames into renders_arch_entrance/ from
lakhta_center_construction.blend without modifying the saved .blend file.
"""

import math
import os
import sys
import bpy

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT_DIR, "renders_arch_entrance")
os.makedirs(OUT_DIR, exist_ok=True)


def configure_hip_56_samples(scene):
    scene.render.engine = "CYCLES"
    cycles_pref = bpy.context.preferences.addons.get("cycles")
    if cycles_pref:
        cprefs = cycles_pref.preferences
        cprefs.compute_device_type = "HIP"
        cprefs.get_devices()
        for dev in cprefs.devices:
            dev.use = (dev.type == "HIP")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if hasattr(scene.cycles, "denoising_use_gpu"):
        scene.cycles.denoising_use_gpu = False
    if hasattr(scene.cycles, "denoising_quality"):
        scene.cycles.denoising_quality = "BALANCED"
    if hasattr(scene.cycles, "denoising_prefilter"):
        scene.cycles.denoising_prefilter = "FAST"
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.render.use_persistent_data = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = False
    scene.render.image_settings.file_format = "PNG"


def main():
    if PROJECT_DIR not in sys.path:
        sys.path.insert(0, PROJECT_DIR)
    import lakhta_geometry as lg

    blend_path = os.path.join(PROJECT_DIR, "lakhta_center_construction.blend")
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    configure_hip_56_samples(scene)

    orig_cam = scene.camera

    cam_data = bpy.data.cameras.new("Arch_Audit_Cam_Data")
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.1
    cam_data.clip_end = 250000.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("Arch_Audit_Cam", cam_data)
    scene.collection.objects.link(cam_obj)

    target_obj = bpy.data.objects.new("Arch_Audit_Target", None)
    scene.collection.objects.link(target_obj)

    con = cam_obj.constraints.new(type="TRACK_TO")
    con.target = target_obj
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    hud_col = bpy.data.collections.get("Lakhta_HUD")
    hud_objs = list(
        {o for o in bpy.data.objects if o.name.startswith("HUD_")}
        | (set(hud_col.all_objects) if hud_col else set())
        | (set(orig_cam.children_recursive) if orig_cam else set())
    )

    # Exact L83 Observation Deck Bay k=1 coordinates looking upward/outward at silver columns & girders
    z_l83 = 82 * lg.FLOOR_HEIGHT  # 344.40m
    th_l83 = lg.get_twist_angle(z_l83 + 0.5)
    ang_b1 = th_l83 + 1 * (2.0 * math.pi / 5.0)
    r_core_l83 = lg.get_core_radius(z_l83)
    r_cam_obs = r_core_l83 + 0.45
    ang_cam_obs = ang_b1 - 0.02
    ang_tgt_obs = ang_b1 + 0.06
    r_tgt_obs = r_core_l83 + 5.60
    obs_cam_loc = (r_cam_obs * math.cos(ang_cam_obs), r_cam_obs * math.sin(ang_cam_obs), z_l83 + 1.55)
    obs_tgt_loc = (r_tgt_obs * math.cos(ang_tgt_obs), r_tgt_obs * math.sin(ang_tgt_obs), z_l83 + 5.00)

    # Sprint 34 L83 Post Office + Core (Bay k=1) & East-SE Living City Panorama (Bay k=4)
    # Note: 10 circular inner columns sit at r = r_core + 1.25 (~11.14m), phi_k +/- 0.14;
    # placing both cameras cleanly OUTWARD at r = 13.2..13.5m gives 100% column-free sightlines!
    ang_post_l83 = ang_b1 + 0.07
    a4_cam = ang_post_l83 - 0.28
    a4_tgt = ang_post_l83 + 0.14
    obs4_cam_loc = (13.35 * math.cos(a4_cam), 13.35 * math.sin(a4_cam), z_l83 + 1.65)
    obs4_tgt_loc = (10.85 * math.cos(a4_tgt), 10.85 * math.sin(a4_tgt), z_l83 + 1.40)

    ang_b4 = th_l83 + 4 * (2.0 * math.pi / 5.0)
    a5_cam = ang_b4 - math.radians(22.0)
    obs5_cam_loc = (12.20 * math.cos(a5_cam), 12.20 * math.sin(a5_cam), z_l83 + 1.75)
    obs5_tgt_loc = (1750.0, -920.0, 20.0)

    # (filename, frame, use_scene_cam, cam_loc, target_loc, lens_mm)
    shots = [
        ("arch_04_vkhod13_walkin_f545.png", 545, True, None, None, None),
        ("arch_13_seq_f475.png", 475, True, None, None, None),
        ("arch_14_seq_f545.png", 545, True, None, None, None),
        ("arch_15_seq_f577.png", 577, True, None, None, None),
        ("arch_16_seq_f614.png", 614, True, None, None, None),
        ("arch_08_gazprom_wall_fcdeab48_match.png", 1120, False, (103.0, -1.5, 2.2), (72.0, -24.0, 3.4), 22.0),
        ("arch_01_plaza_walkthrough_day.png", 1120, False, (136.0, -24.0, 2.8), (72.0, -2.0, 4.0), 20.0),
        ("arch_02_topdown_c0de3c9e_match.png", 1120, False, (85.0, -55.0, 495.0), (12.0, -2.0, 15.0), 22.0),
        ("arch_03_night_plaza_91a0a6b8_match.png", 1330, False, (220.0, -125.0, 44.0), (20.0, -8.0, 18.0), 20.0),
        ("arch_03b_mfb_night_91a0a6b8_match.png", 1330, False, (-155.0, -135.0, 34.0), (-65.0, -20.0, 12.0), 20.0),
        ("arch_05_l83_obs_8bb75583_match.png", 1030, False, obs_cam_loc, obs_tgt_loc, 18.0),
        ("arch_06_mfb_atrium_3c64fd37_match.png", 676, False, (-110.5, 8.2, 3.4), (-91.5, 14.5, 24.5), 15.0),
        ("arch_07_aerial_e382dc7d_match.png", 1120, False, (-395.0, 255.0, 265.0), (30.0, -25.0, 175.0), 17.5),
        ("arch_09_passage_ramp_b11328a7_match.png", 1120, False, (101.0, 12.4, 2.25), (0.0, 2.0, 8.5), 26.0),
        ("arch_10_steps_wedge_435fb5a9_match.png", 1120, False, (134.0, -14.0, 2.8), (88.0, -2.0, 4.5), 22.0),
        ("arch_11_tower_13vkhod_342e53da_match.png", 1120, False, (37.66, 8.00, 2.15), (27.88, 5.93, 2.35), 30.0),
        ("arch_12_waterfront_swings_5df66e60_match.png", 1120, False, (-125.0, -128.0, 5.5), (-205.0, -82.0, 3.0), 22.0),
        ("arch_17_roads_peninsula_topdown_f1120.png", 1120, False, (115.0, 19.9, 440.0), (115.0, 20.0, 0.0), 24.0),
        ("arch_17b_roads_peninsula_topdown_f1240.png", 1240, False, (115.0, 19.9, 440.0), (115.0, 20.0, 0.0), 24.0),
        ("arch_18_interchange_primorskoye_f1120.png", 1120, False, (180.0, 214.9, 560.0), (180.0, 215.0, 0.0), 22.0),
        ("arch_19_vysotnaya_stairs_3080a6bf_match.png", 1120, False, (36.0, 144.8, 1.75), (20.0, 96.0, 9.5), 21.0),
        ("arch_20_vysotnaya_street_7a5c2e7d_match.png", 1120, False, (45.0, 149.5, 1.85), (162.5, 160.5, 9.0), 24.0),
        ("arch_21_closeup_vehicles_peds_f1120.png", 1120, False, (138.8, 14.5, 1.62), (123.8, 4.2, 1.20), 28.0),
        ("arena_01_hero_day_nw_f1120.png", 1120, False, (2088.0, -1350.0, 56.0), (2371.5, -1565.4, 46.0), 25.0),
        ("arena_02_aerial_roof_bowl_f1120.png", 1120, False, (2615.0, -1835.0, 265.0), (2371.5, -1565.4, 34.0), 25.0),
        ("arena_03_hero_night_glow_f1380.png", 1380, False, (2095.0, -1370.0, 48.0), (2371.5, -1565.4, 48.0), 25.0),
        ("arena_04_east_nikolsky_stairs_f1120.png", 1120, False, (2715.0, -1618.0, 32.0), (2420.0, -1570.0, 38.0), 23.0),
        ("arena_02a_roof_open_f800.png", 800, False, (2615.0, -1835.0, 265.0), (2371.5, -1565.4, 34.0), 25.0),
        ("arena_02b_roof_half_f1060.png", 1060, False, (2615.0, -1835.0, 265.0), (2371.5, -1565.4, 34.0), 25.0),
        ("arena_02c_roof_closed_f1220.png", 1220, False, (2615.0, -1835.0, 265.0), (2371.5, -1565.4, 34.0), 25.0),
        ("arena_05_interior_day_open_f800.png", 800, False, (2313.45, -1610.04, 29.5), (2391.91, -1541.25, 29.0), 18.0),
        ("arena_06_interior_day_closed_f1220.png", 1220, False, (2313.45, -1610.04, 29.5), (2391.91, -1541.25, 29.0), 18.0),
        ("arena_07_interior_night_open_f1380.png", 1380, False, (2313.45, -1610.04, 29.5), (2391.91, -1541.25, 29.0), 18.0),
        ("arena_08_night_sign_closeup_f1380.png", 1380, False, (2308.95, -1367.03, 14.20), (2339.20, -1435.87, 34.50), 22.0),
        ("arena_int_01_gate4_turnstiles_f1120.png", 1120, False, (2588.17, -1605.35, 2.55), (2563.90, -1622.60, 3.40), 22.0),
        ("arena_int_02_xray_screening_f1120.png", 1120, False, (2563.89, -1610.25, 2.72), (2560.43, -1625.28, 2.25), 18.0),
        ("arena_int_03_concourse_foyer_2f_f1120.png", 1120, False, (2453.61, -1564.06, 15.75), (2471.92, -1565.83, 16.05), 18.0),
        ("arena_int_04_foodcourt_buffet_f1120.png", 1120, False, (2452.73, -1579.45, 15.80), (2462.96, -1591.08, 15.65), 19.0),
        ("arena_int_05_panoramic_7f_escalator_f1120.png", 1120, False, (2406.66, -1446.70, 47.30), (2369.43, -1446.62, 46.60), 18.0),
        ("arena_int_06_vip_skybox_f1120.png", 1120, False, (2445.70, -1578.92, 31.55), (2435.44, -1569.05, 30.95), 18.0),
        ("arena_int_07_player_tunnel_f1120.png", 1120, False, (2316.45, -1560.10, 15.72), (2335.67, -1561.95, 15.55), 18.0),
        ("metro_01_tunnel_10m_hero_f1120.png", 1120, False, (1561.73, -703.03, -25.85), (1588.26, -757.98, -26.35), 22.0),
        ("metro_02_begovaya_platform_psd_f800.png", 800, False, (1395.87, 198.58, -15.55), (1383.33, 163.61, -15.15), 22.0),
        ("metro_03_zenit_platform_psd_f800.png", 800, False, (1879.45, -1652.83, -15.55), (1881.25, -1696.89, -15.30), 22.0),
        ("metro_04_zenit_surface_canopy_f1120.png", 1120, False, (1848.00, -1622.00, 3.60), (1889.40, -1607.50, 4.20), 26.0),
        ("metro_05_tunnel_cross_section_f1120.png", 1120, False, (1642.23, -863.47, -26.38), (1607.61, -796.38, -26.65), 22.0),
        ("metro_06_neva_salon_interior_f800.png", 800, False, (1374.95, 143.08, -16.58), (1378.75, 157.74, -16.62), 19.0),
        ("metro_07_neva_cab_driver_view_f1120.png", 1120, False, (1578.11, -735.78, -25.87), (1573.95, -727.66, -26.73), 17.0),
        ("corridor_01_piterland_ext_day_f1120.png", 1120, False, (1672.00, -792.00, 14.00), (1772.00, -704.00, 21.00), 22.0),
        ("corridor_02_aquapark_frigate_slides_f1120.png", 1120, False, (1802.40, -732.46, 18.20), (1809.40, -691.96, 13.50), 18.0),
        ("corridor_03_aquapark_pool_oculus_f1120.png", 1120, False, (1789.90, -724.46, 4.40), (1807.40, -690.96, 18.50), 18.0),
        ("corridor_04_park300_lighthouse_day_f1120.png", 1120, False, (1312.00, -650.00, 4.60), (1265.50, -613.50, 11.50), 22.0),
        ("corridor_05_park300_lighthouse_night_f1380.png", 1380, False, (1312.00, -650.00, 4.60), (1265.50, -613.50, 11.50), 22.0),
        ("corridor_06_flagpiers_179m_night_f1380.png", 1380, False, (678.00, -455.00, 16.00), (845.00, -545.00, 14.00), 24.0),
        ("corridor_07_flagstock_promenade_night_f1380.png", 1380, False, (2032.05, -1238.32, 5.20), (2078.20, -1277.50, 2.80), 22.0),
        ("corridor_08_yakhtenny_zsd_day_f1120.png", 1120, False, (1925.05, -897.56, 15.20), (2031.47, -1126.37, 21.11), 22.0),
        ("living_01_lakhta_aerial_bay_f1120.png", 1120, False, (-395.0, 255.0, 265.0), (30.0, -25.0, 175.0), 17.5),
        ("living_02_lakhta_swings_waterfront_f1120.png", 1120, False, (-125.0, -128.0, 5.5), (-205.0, -82.0, 3.0), 22.0),
        ("living_03_arch_plaza_night_f1380.png", 1380, False, (220.0, -125.0, 44.0), (20.0, -8.0, 18.0), 20.0),
        ("living_04_arena_east_kirov_f1120.png", 1120, False, (2715.0, -1618.0, 32.0), (2420.0, -1570.0, 38.0), 23.0),
        ("living_05_arena_night_glow_f1380.png", 1380, False, (2095.0, -1370.0, 48.0), (2371.5, -1565.4, 48.0), 25.0),
        ("living_06_piterland_beach_f1120.png", 1120, False, (1672.00, -792.00, 14.00), (1772.00, -704.00, 21.00), 22.0),
        ("living_07_park300_lighthouse_day_f1120.png", 1120, False, (1312.00, -650.00, 4.60), (1265.50, -613.50, 11.50), 22.0),
        ("living_08_flagpiers_night_f1380.png", 1380, False, (678.00, -455.00, 16.00), (845.00, -545.00, 14.00), 24.0),
        ("living_09_flagstock_evening_f1380.png", 1380, False, (2032.05, -1238.32, 5.20), (2078.20, -1277.50, 2.80), 22.0),
        ("living_10_yakhtenny_zsd_meteor_f1120.png", 1120, False, (1925.05, -897.56, 15.20), (2031.47, -1126.37, 21.11), 22.0),
        ("lakhta_int_01_ent13_phytowall_f1120.png", 1120, False, (65.0, -23.5, 2.50), (64.0, -9.5, 2.70), 18.0),
        ("lakhta_int_02_ent13_reception_security_f1120.png", 1120, False, (61.8, -28.8, 2.15), (49.5, -21.2, 1.65), 18.0),
        ("lakhta_int_03_excursion_3f_model_lace_f1120.png", 1120, False, (10.6, -23.4, 10.60), (5.4, -17.2, 10.00), 18.0),
        ("lakhta_int_04_obs83_post_core_f1120.png", 1120, False, obs4_cam_loc, obs4_tgt_loc, 18.0),
        ("lakhta_int_05_obs83_city_panorama_f1120.png", 1120, False, obs5_cam_loc, obs5_tgt_loc, 18.0),
        ("lakhta_int_06_planetarium_cosmos_f1120.png", 1120, False, (-84.2, 6.8, 21.00), (-90.2, 11.8, 21.60), 16.0),
        ("s35_01_piterland_sign_shore_f1120.png", 1120, False, (1672.00, -792.00, 14.00), (1772.00, -704.00, 21.00), 22.0),
        ("s35_02_park300_fountain_spray_f1120.png", 1120, False, (1312.00, -650.00, 4.60), (1265.50, -613.50, 11.50), 22.0),
        ("s35_03_flagpiers_riprap_night_f1380.png", 1380, False, (678.00, -455.00, 16.00), (845.00, -545.00, 14.00), 24.0),
        ("s35_04_flagstock_flowerbeds_night_f1380.png", 1380, False, (2032.05, -1238.32, 5.20), (2078.20, -1277.50, 2.80), 22.0),
        ("s35_05_yakhtenny_cyclists_day_f1120.png", 1120, False, (1925.05, -897.56, 15.20), (2031.47, -1126.37, 21.11), 22.0),
        ("s35_06_bay_meteor_zsd_hero_f1120.png", 1120, False, (1955.00, -1082.00, 24.00), (2085.00, -1185.00, 10.00), 24.0),
        ("s35_07_obs83_horizon_mist_f1120.png", 1120, False, obs5_cam_loc, obs5_tgt_loc, 18.0),
        ("blockv_01_lakhta_station_overview_f1120.png", 1120, False, (145.0, 145.0, 26.0), (45.0, 218.0, 4.5), 24.0),
        ("blockv_01b_novaya_lakhta_canopy_f1120.png", 1120, False, (-118.0, 284.5, 4.15), (-190.0, 291.8, 3.85), 20.0),
        ("blockv_02_hercules_marina_kz2_f1120.png", 1120, False, (-890.0, -455.0, 58.0), (-660.0, -140.0, 6.0), 20.0),
        ("blockv_03_atlantic_city_plaza_f1120.png", 1120, False, (1115.0, -415.0, 74.0), (1450.0, -60.0, 50.0), 19.0),
        ("blockv_04_primorsky_courtyards_mercury_f1120.png", 1120, False, (1260.0, 190.0, 135.0), (1480.0, 390.0, 15.0), 22.0),
        ("blockv_05_atlantic_night_crown_f1380.png", 1380, False, (1115.0, -415.0, 74.0), (1450.0, -60.0, 54.0), 19.0),
        ("blockg_01_mfb_atrium_islands_sphere_f1120.png", 1120, False, (-111.0, 6.8, 2.4), (-91.5, 16.2, 11.2), 14.5),
        ("blockg_02_lakhta_waterfront_pavilion_gardens_f1120.png", 1120, False, (-125.0, -128.0, 5.5), (-205.0, -82.0, 3.0), 22.0),
        ("blockg_03_lakhta_east_plaza_twilight_gardens_f1380.png", 1380, False, (220.0, -125.0, 44.0), (20.0, -8.0, 18.0), 20.0),
        ("blockg_04_lakhta_plaza_waterfront_complex_f1120.png", 1120, False, (308.0, 92.0, 10.5), (485.0, 106.0, 13.5), 24.0),
        ("blockg_05_metro_zenit_esplanade_f1120.png", 1120, False, (1844.00, -1626.00, 3.60), (1889.40, -1607.50, 4.40), 22.0),
        ("blockg_06_metro_zenit_platform_trophies_f800.png", 800, False, (1879.45, -1652.83, -15.55), (1881.25, -1696.89, -15.30), 22.0),
        ("blockd1_01_tri_vetra_waterfront_f1120.png", 1120, False, (1918.0, -708.0, 18.0), (2058.0, -585.0, 26.0), 20.0),
        ("blockd1_02_tinkoff_arena_day_f1120.png", 1120, False, (548.0, 154.0, 5.5), (572.0, 198.0, 11.0), 20.0),
        ("blockd1_03_tinkoff_arena_night_lakhta_f1380.png", 1380, False, (624.0, 158.0, 6.0), (530.0, 172.0, 32.0), 18.0),
        ("blockd1_04_primorsky_prospekt_lakhta_axis_f1120.png", 1120, False, (1598.0, -365.5, 4.2), (1450.0, -321.5, 14.0), 26.0),
        ("blockd1_05_savushkina_tram_shelter_f1120.png", 1120, False, (1604.0, 134.5, 3.4), (1525.0, 158.0, 3.2), 24.0),
        ("blockd1_06_tri_vetra_twilight_glow_f1380.png", 1380, False, (1918.0, -708.0, 18.0), (2058.0, -585.0, 26.0), 20.0),
        ("blockd2_01_batareynaya_alley_gazprom_f1120.png", 1120, False, (2856.0, -1612.0, 2.7), (2371.5, -1565.4, 34.0), 26.0),
        ("blockd2_02_central_fountain_plaza_f1120.png", 1120, False, (2970.0, -1630.0, 3.8), (2928.9, -1619.1, 6.2), 24.0),
        ("blockd2_03_lebyazhy_pond_rotunda_f1120.png", 1120, False, (3081.0, -1485.0, 2.5), (3125.0, -1395.0, 4.0), 26.0),
        ("blockd2_04_krestovsky_seawall_yakhtenny_f1120.png", 1120, False, (1795.0, -1430.0, 3.3), (1822.0, -1245.0, 5.5), 26.0),
        ("blockd2_05_martynova_embankment_piers_f1120.png", 1120, False, (2870.0, -1287.5, 2.5), (2955.0, -1272.0, 2.2), 24.0),
        ("blockd2_06_batareynaya_twilight_lamps_f1380.png", 1380, False, (2856.0, -1612.0, 2.7), (2371.5, -1565.4, 34.0), 26.0),
        ("blockd3_01_spire_macro_day_f1120.png", 1120, False, (-92.0, -80.0, 415.0), (0.0, 0.0, 428.0), 34.0),
        ("blockd3_02_spire_night_uplight_f1380.png", 1380, False, (-92.0, -80.0, 415.0), (0.0, 0.0, 428.0), 34.0),
        ("blockd3_03_passage_papapower_cafe_f1120.png", 1120, False, (82.8, -3.55, 2.05), (74.8, 0.25, 2.15), 21.0),
        ("blockd3_04_office_f20_openplan_f1120.png", 1120, False, (18.0, -3.5, 85.75), (11.5, 16.5, 85.45), 18.0),
        ("blockd3_05_office_f42_gazprom_lounge_f1120.png", 1120, False, (19.0, 2.5, 178.15), (8.0, 15.5, 177.95), 18.0),
        ("blockd3_06_tower_facade_lit_offices_dusk_f1380.png", 1380, False, (92.0, 62.0, 118.0), (8.0, 8.0, 138.0), 28.0),
        ("s41_01_tinkoff_sculpted_cars_f1120.png", 1120, False, (548.0, 154.0, 5.5), (572.0, 198.0, 11.0), 20.0),
        ("s41_02_hero_vehicles_closeup_f1120.png", 1120, False, (138.8, 14.5, 1.62), (123.8, 4.2, 1.20), 28.0),
        ("s41_03_yuntolovo_forest_spire_f1120.png", 1120, False, (-92.0, -80.0, 415.0), (0.0, 0.0, 428.0), 34.0),
        ("s41_04_martynova_gravel_otsev_f1120.png", 1120, False, (2870.0, -1287.5, 2.5), (2955.0, -1272.0, 2.2), 24.0),
        ("s41_05_krestovsky_seawall_fixed_f1120.png", 1120, False, (1795.0, -1430.0, 3.3), (1822.0, -1245.0, 5.5), 26.0),
        ("s41_06_vysotnaya_birches_signs_f1120.png", 1120, False, (45.0, 149.5, 1.85), (162.5, 160.5, 9.0), 24.0),
        ("s41_07_neva_cab_speedo_f1120.png", 1120, False, (1578.11, -735.78, -25.87), (1573.95, -727.66, -26.73), 17.0),
        # Sprint 42 Director's Cut: REAL main animation camera (`Camera_Lakhta_Cinematic`) across all 11 new beats!
        ("s42_01_b5_passage_papapower_f513.png", 513, True, None, None, None),
        ("s42_02_b6_mfb_atrium_f600.png", 600, True, None, None, None),
        ("s42_03_b7_office_f42_f688.png", 688, True, None, None, None),
        ("s42_04_b8_metro_zenit_neva_f773.png", 773, True, None, None, None),
        ("s42_05_b9_obs83_panorama_f860.png", 860, True, None, None, None),
        ("s42_06_b10_spire_yuntolovo_f948.png", 948, True, None, None, None),
        ("s42_07_b11_gazprom_arena_roof_f1038.png", 1038, True, None, None, None),
        ("s42_08_b12_waterfront_plaza_f1130.png", 1130, True, None, None, None),
        ("s42_09_b13_coastal_corridor_f1218.png", 1218, True, None, None, None),
        ("s42_10_b14_golden_flags_f1303.png", 1303, True, None, None, None),
        ("s42_11_b15_night_finale_f1410.png", 1410, True, None, None, None),
        # Sprint 43: Background City Districts Upgrade (Primorsky, Vasilievsky Namyv VO, Historic Petrogradskaya/VO & Night Windows)
        ("s43_01_obs83_city_skyline_f860.png", 860, True, None, None, None),
        ("s43_02_spire_primorsky_day_f948.png", 948, True, None, None, None),
        ("s43_03_primorsky_districts_aerial_f1120.png", 1120, False, (1850.0, 260.0, 185.0), (2850.0, 320.0, 35.0), 24.0),
        ("s43_04_vasilievsky_petrogradskaya_f1120.png", 1120, False, (2150.0, -2100.0, 185.0), (3250.0, -2850.0, 25.0), 24.0),
        ("s43_05_golden_flags_city_f1303.png", 1303, True, None, None, None),
        ("s43_06_night_city_windows_f1410.png", 1410, True, None, None, None),
        # Sprint 44: Living Vibrant St. Petersburg Audit (Amphitheater Crowds, Boulevards, Namyv VO, ZSD Traffic & Bay Fleet)
        ("s44_01_lakhta_amphitheater_plaza_alive_f1130.png", 1130, True, None, None, None),
        ("s44_02_primorsky_boulevards_alive_f1120.png", 1120, False, (1850.0, 260.0, 185.0), (2850.0, 320.0, 35.0), 24.0),
        ("s44_03_namyv_vo_living_district_f1120.png", 1120, False, (2150.0, -2100.0, 185.0), (3250.0, -2850.0, 25.0), 24.0),
        ("s44_04_yakhtenny_zsd_bay_fleet_f1218.png", 1218, True, None, None, None),
        ("s44_05_golden_flags_bay_alive_f1303.png", 1303, True, None, None, None),
        ("s44_06_night_living_city_f1410.png", 1410, True, None, None, None),
        # Sprint 45: Real St. Petersburg Urban Fabric (Wall-to-Wall Perimeter Courtyards, Malaya Neva, Smolenka, Parks & Landmarks)
        ("s45_01_namyv_vasilievsky_real_spb_f1120.png", 1120, False, (2150.0, -2100.0, 185.0), (3250.0, -2850.0, 25.0), 24.0),
        ("s45_02_malaya_neva_petrogradskaya_f1120.png", 1120, False, (2900.0, -2420.0, 210.0), (4950.0, -3550.0, 30.0), 26.0),
        ("s45_03_obs83_real_spb_panorama_f860.png", 860, True, None, None, None),
        ("s45_04_namyv_vasilievsky_twilight_f1380.png", 1380, False, (2150.0, -2100.0, 185.0), (3250.0, -2850.0, 25.0), 24.0),
        # Sprint 46: Real Neva Delta (Bolshaya/Srednyaya Nevka, Elagin Island CPKiO, 2-Band Malaya Neva Embankments, Yacht Club, Sea Port & Lush Park 300)
        ("s46_01_obs83_elagin_bolshaya_nevka_f860.png", 860, True, None, None, None),
        ("s46_02_elagin_krestovsky_aerial_f1120.png", 1120, False, (1650.0, -680.0, 215.0), (3450.0, -820.0, 18.0), 24.0),
        ("s46_03_malaya_neva_embankment_road_f1120.png", 1120, False, (2150.0, -2100.0, 185.0), (3250.0, -2850.0, 25.0), 24.0),
        ("s46_04_malaya_neva_embankment_twilight_f1380.png", 1380, False, (2150.0, -2100.0, 185.0), (3250.0, -2850.0, 25.0), 24.0),
        ("s46_05_park300_primorsky_lush_f1120.png", 1120, False, (420.0, -240.0, 175.0), (1450.0, -450.0, 15.0), 24.0),
        # Sprint 47: Real GPS Elagin Fairway Open Bay, Continuous ZSD North Viaduct, Dry Primorsky Shore & Unbroken Bolshaya/Srednyaya Nevka
        ("s47_01_elagin_zsd_fixed_exact_f1120.png", 1120, False, (1650.0, -680.0, 215.0), (3450.0, -820.0, 18.0), 24.0),
        ("s47_02_zsd_north_bolshaya_nevka_f1120.png", 1120, False, (2180.0, -1080.0, 195.0), (3550.0, -580.0, 22.0), 24.0),
        ("s47_03_obs83_real_delta_panorama_f860.png", 860, True, None, None, None),
        ("s47_04_elagin_zsd_twilight_f1380.png", 1380, False, (1650.0, -680.0, 215.0), (3450.0, -820.0, 18.0), 24.0),
        ("s47_05_satellite_topdown_match_f1120.png", 1120, False, (3150.0, -1250.0, 3250.0), (3150.0, -950.0, 0.0), 22.0),
        # Sprint 48: Northern ZSD / Planernaya Street Wide Corridor & Primorskiy Interchange Zero-Collision Audit
        ("s48_01_zsd_north_corridor_closeup_f1120.png", 1120, False, (2620.0, -820.0, 125.0), (3140.0, 1100.0, 22.0), 26.0),
        ("s48_02_zsd_interchange_primorets_f1120.png", 1120, False, (2180.0, -1080.0, 195.0), (3550.0, -580.0, 22.0), 24.0),
        ("s48_03_elagin_zsd_exact_f1120.png", 1120, False, (1650.0, -680.0, 215.0), (3450.0, -820.0, 18.0), 24.0),
        ("s48_04_satellite_topdown_zsd_clean_f1120.png", 1120, False, (3150.0, -1250.0, 3250.0), (3150.0, -950.0, 0.0), 22.0),
        # Sprint 49: 1-to-1 Satellite Calibration Match Against All 3 Real St. Petersburg Photos (v1.9.0)
        ("s49_01_sat1_krestovsky_malaya_neva_match_f1120.png", 1120, False, (3280.0, -1900.0, 2250.0), (3280.0, -1720.0, 0.0), 26.0),
        ("s49_02_sat2_primorsky_zsd_elagin_match_f1120.png", 1120, False, (3020.0, -450.0, 2450.0), (3020.0, -280.0, 0.0), 26.0),
        ("s49_03_sat3_park300_flagpoles_match_f1120.png", 1120, False, (1240.0, -680.0, 2250.0), (1240.0, -520.0, 0.0), 26.0),
        ("s49_04_zsd_smooth_curve_closeup_f1120.png", 1120, False, (2520.0, -860.0, 145.0), (3120.0, 800.0, 20.0), 24.0),
        ("s49_05_krestovsky_yachtclub_bridge_aerial_f1120.png", 1120, False, (2350.0, -2420.0, 215.0), (3550.0, -1900.0, 15.0), 24.0),
        # Sprint 50: Photorealistic 1-to-1 Google Maps Satellite Match Audit (v2.0.0)
        ("s50_01_sat3_exact_park300_primorsky_match_f1120.png", 1120, False, (1240.0, -680.0, 2250.0), (1240.0, -520.0, 0.0), 26.0),
        ("s50_02_sat2_exact_primorsky_zsd_match_f1120.png", 1120, False, (3020.0, -450.0, 2450.0), (3020.0, -280.0, 0.0), 26.0),
        ("s50_03_park300_golden_beach_flags_aerial_f1120.png", 1120, False, (520.0, -1080.0, 195.0), (1380.0, -480.0, 25.0), 24.0),
        # Sprint 51: Stage-1 Real 2K CC0 PBR Texture Audit (Satellite + Eye-Level Close-Ups, v2.1.0)
        ("s51_01_sat3_real_pbr_park300_primorsky_f1120.png", 1120, False, (1240.0, -680.0, 2250.0), (1240.0, -520.0, 0.0), 26.0),
        ("s51_02_sat1_real_pbr_krestovsky_malaya_nevka_f1120.png", 1120, False, (3280.0, -1900.0, 2250.0), (3280.0, -1720.0, 0.0), 26.0),
        ("s51_03_closeup_lakhta_plaza_granite_wood_f1130.png", 1130, True, None, None, None),
        ("s51_04_closeup_park300_sand_granite_flags_f1120.png", 1120, False, (520.0, -1080.0, 195.0), (1380.0, -480.0, 25.0), 24.0),
        ("s51_05_closeup_primorsky_streets_roofs_f1120.png", 1120, False, (1750.0, -480.0, 145.0), (2450.0, 180.0, 20.0), 24.0),
        # Sprint 52: Real Gulf of Finland (`Невская губа`) Bathymetry, Wind Lanes, Anisotropic Waves & Surf Foam (v2.2.0)
        ("s52_01_gulf_sat3_bathymetry_windlanes_f1120.png", 1120, False, (1240.0, -680.0, 2250.0), (1240.0, -520.0, 0.0), 26.0),
        ("s52_02_gulf_beach_surf_flags_drone_f1120.png", 1120, False, (520.0, -1080.0, 195.0), (1380.0, -480.0, 25.0), 24.0),
        ("s52_03_gulf_golden_hour_shimmer_f1303.png", 1303, True, None, None, None),
        ("s52_04_gulf_lakhta_waterfront_waves_f1120.png", 1120, False, (-220.0, -280.0, 16.0), (880.0, -680.0, 12.0), 28.0),
        ("s52_05_gulf_night_reflections_f1410.png", 1410, True, None, None, None),
        # Sprint 53: Stage-2 Real 2K CC0 PBR Landmark, Metal, Marble, Wood, Boulder, Bark & Metro Audit (v2.3.0)
        ("s53_01_pbr2_entrance13_marble_oak_bronze_f1120.png", 1120, False, (65.0, -23.5, 2.50), (64.0, -9.5, 2.70), 18.0),
        ("s53_02_pbr2_gazprom_arena_saucer_nikolsky_f1120.png", 1120, False, (2715.0, -1618.0, 32.0), (2420.0, -1570.0, 38.0), 23.0),
        ("s53_03_pbr2_lakhta_waterfront_birches_pavilion_f1120.png", 1120, False, (-125.0, -128.0, 5.5), (-205.0, -82.0, 3.0), 22.0),
        ("s53_04_pbr2_yakhtenny_piterland_trivetra_f1120.png", 1120, False, (1925.05, -897.56, 15.20), (2031.47, -1126.37, 21.11), 22.0),
        ("s53_05_pbr2_metro_zenit_granite_esplanade_f1120.png", 1120, False, (1844.00, -1626.00, 3.60), (1889.40, -1607.50, 4.40), 22.0),
        # Sprint 54: Stage-3 Real Baltic Sky, Perspective Cumulus Clouds, Horizon Mist & Botanical Foliage PBR (v2.4.0)
        ("s54_01_sky_foliage_lakhta_waterfront_day_f1120.png", 1120, False, (-125.0, -128.0, 5.5), (-205.0, -82.0, 3.0), 22.0),
        ("s54_02_sky_foliage_park300_flags_horizon_f1120.png", 1120, False, (520.0, -1080.0, 195.0), (1380.0, -480.0, 25.0), 24.0),
        ("s54_03_sky_golden_hour_flags_tower_f1303.png", 1303, True, None, None, None),
        ("s54_04_sky_foliage_gazprom_arena_birches_f1120.png", 1120, False, (2715.0, -1618.0, 32.0), (2420.0, -1570.0, 38.0), 23.0),
        ("s54_05_sky_night_stars_lakhta_reflections_f1410.png", 1410, True, None, None, None),
        # Sprint 55: 1-to-1 Real Photo Match Audit for Park 300-letiya (Dry Golden Beach, Emerald Lawn, Dense Groves, Sunny Baltic Sky, Daytime Lamps OFF, v2.5.0)
        ("s55_01_park300_photo2_drone_match_f1120.png", 1120, False, (1580.0, -610.0, 95.0), (0.0, 0.0, 115.0), 18.0),
        ("s55_02_park300_photo1_lighthouse_match_f1120.png", 1120, False, (1312.0, -650.0, 3.8), (1265.5, -613.5, 11.5), 22.0),
        ("s55_03_park300_flags_before_after_f1120.png", 1120, False, (520.0, -1080.0, 195.0), (1380.0, -480.0, 25.0), 24.0),
        # Sprint 57: Zoomed Close-Up Audit of User's Cropped Beach / Promenade / Chain Curb / Plaza / Grass Region (v2.7.0)
        ("s57_01_park300_beach_curb_closeup_f1120.png", 1120, False, (1410.0, -695.0, 48.0), (1240.0, -655.0, 0.5), 30.0),
    ]

    only_arg = None
    if "--" in sys.argv:
        uargs = sys.argv[sys.argv.index("--") + 1:]
        if "--only" in uargs:
            idx = uargs.index("--only")
            if idx + 1 < len(uargs):
                only_arg = {s.strip() for s in uargs[idx + 1].split(",") if s.strip()}

    for fname, fnum, use_scene_cam, loc, tgt, lens_mm in shots:
        if only_arg and not any(fname.startswith(p) for p in only_arg):
            continue
        if use_scene_cam:
            scene.frame_set(fnum)
            scene.camera = orig_cam
            if hud_col:
                hud_col.hide_render = False
        else:
            if hud_col:
                hud_col.hide_render = True
            for o in hud_objs:
                if o.animation_data:
                    o.animation_data_clear()
                o.hide_render = True
            scene.frame_set(fnum)
            scene.camera = cam_obj
            cam_data.lens = lens_mm
            cam_obj.location = loc
            target_obj.location = tgt

        out_path = os.path.join(OUT_DIR, fname)
        scene.render.filepath = out_path
        print(f"[arch_audit] Rendering {fname} (f={fnum}, scene_cam={use_scene_cam})...")
        bpy.ops.render.render(write_still=True)
        print(f"[arch_audit] Saved: {out_path}")

    print("[arch_audit] All Sprint-5 Entrance Arch & fidelity frames rendered successfully.")


if __name__ == "__main__":
    main()
