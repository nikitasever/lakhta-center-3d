# Lakhta Center 3D Production QA Checklist

Permanent pre-render guardrails to prevent trajectory whips, unglazed spires, Stage 1 isolation leaks, and terrain/ortho regressions.

## 1. Automated Pre-Render Gate
Run strictly in memory before any long Cycles HIP batch render (never overwrites `.blend`):
```powershell
& "E:\Program Files\Blender\blender.exe" -b --factory-startup --python "e:\проекты с ИИ\lakhta_construction\audit_lakhta_qa.py"
```
Or call from `build_lakhta_scene.py` right before `save_as_mainfile()`:
```python
import audit_lakhta_qa
audit_lakhta_qa.run_qa_audit(scene=scene, raise_on_fail=True)
```

## 2. Camera Trajectory Guardrails (Anti-Whip)
- **Pre-flight check** before full build: run `audit_lakhta_qa.validate_camera_keyframe_plan(cam_keyframes, target_keyframes)`.
- **Mid/Close-range speed (`r < 120m`)**: Keep linear step `<= 10.5 m/frame` (at 24 fps, `<= 252 m/s`). Never place sparse keyframes across large radial/azimuthal jumps around frames `120..200` (5–8s).
- **Angular whip**: Keep evaluated `TRACK_TO` view rotation `<= 6.0 deg/frame` across all `1..TOTAL_FRAMES`. Keep `Camera_Target_Lakhta` Z transitions monotonic or gently sloped (`<= 3 m/frame`).
- **Clearance**: Maintain `r_xy > r_star_envelope(z) + 0.5m` and `r_xy > r_core(z) + 0.5m` (no clipping into core or perimeter columns).
- **Curve handles**: Always apply `AUTO_CLAMPED` Bezier handles (`apply_fcurve_interpolation(..., "BEZIER")`) to avoid spline overshoot.

## 3. Crown & Spire Glazing Guardrails (`+361.2m -> +462.0m`)
- **L87–L90 Transition Crown (`+361.2m -> +377.35m`)**: Verify `>= 89` `Lakhta_Facade_F*` rings reaching `>= 376.0m`.
- **Spire Louver Glazing (`+377.35m -> +446.5m`)**: Verify `Lakhta_Spire_Crown_Louver_Glazing` exists, spans `<= 378m` up to `>= 445m`, has a `UVMap` (for vertical metallic louver stripes), and uses a translucent glass BSDF (`Transmission Weight > 0` or `Alpha < 1.0`).
- **Spire Lattice & Beacons**: Verify `Lakhta_Spire_Spaceframe_Lattice`, `Lakhta_Spire_Crown_Beacon_Slits`, and `Lakhta_Spire_Pinnacle_Cone_13m` are non-empty and visible across Stage 4–5 (`frames 248..360`). Check `BUILD` modifier finish frames (`frame_start + frame_duration <= 250` if Stage 4 showcase frame `248` must show full spire glazing).

## 4. Stage Isolation & Environment / Ortho Guardrails
- **Exact Name-Tag Parity**: Every finished-complex object in `lakhta_geometry.py` (`Lakhta_Entrance_Pavilion_East_Wing`, `Lakhta_MFB_*`, `Lakhta_Planetarium_*`, `Lakhta_Grand_Entrance_Arch`, `Lakhta_Plaza_Pit_Cap`, `Lakhta_Promenade_*`) and `lakhta_surroundings.py` (`Lakhta_3DGS_*`) MUST match a tag in `lakhta_animation.py` stage-gating (e.g., use `"Pavilion"` / `"Entrance_Pavilion"` rather than `"East_Entrance_Pavilion"`). Never exempt `"3DGS"` if any splats lie inside the MFB/hero peninsula.
- **No Flat Procedural Ground Over Ortho**: Never leave an untextured `Z = 0.0m` mesh (`Lakhta_Site_Ground`) covering the peninsula while pushing `Lakhta_Satellite_Peninsula_30cm_z18` / `z19` down to `Z = -2.8m`. Project `z18`/`z19` UVs onto the hero peninsula (excluding the pit cutout) or raise the UV-mapped ortho above water (`Z > -0.6m`).
- **Coastline Continuity**: Never displace terrain across water (`Z = -0.6m`) with a binary `45m` grid step (`dz > 2m` over `16..54m` quads); use smooth coastal polygon/water-mask contours to eliminate jagged sawtooth shoreline triangles.
- **3DGS Splat Scale & Separation**: Split indoor Atrium Ficus splats (Stage 3+) from park/mainland splats, and clamp `scale_0..2` so `exp(scale)` matches real tree crowns (`~0.5..1.5m`) instead of `3..6m` blurry puffs.
