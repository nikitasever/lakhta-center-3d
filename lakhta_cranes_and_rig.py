"""
Lakhta Center - High-Detail Liebherr Climbing Cranes, Peri ACS Rig & Crown L87-L90 Machines
=========================================================================================
Production-grade procedural engineering module for Blender 5.3+:
1. Upgrades `geo_dict["cranes"]` in-place (preserving exact object names & hierarchy for
   `lakhta_animation.py` climb, slewing, luffing & hook-tracking keyframes):
   - 3x Liebherr 710 HC-L 32/64 Litronic exterior climbing luffing-jib cranes (K-1..K-3)
   - 1x Liebherr 357 HC-L internal climbing luffing-jib crane (K-4)
   - True 3D K-truss lattice masts (2.4x2.4m chords, diagonal lacings, internal ladders &
     rest platforms, bolted clevis splice lugs), hydraulic external climbing cages,
     heavy steel Tower Tie-In Collars & 3-strut telescopic braces (~25.2m intervals,
     per-tier visibility synced with crane climb & dismantle!), machined slewing rings,
     Litronic panoramic glass operator cabs + catwalks, dual grooved hoist/luffing
     winch drums, A-frame gantries, stacked precast concrete ballast slabs, 54m lattice
     luffing booms, dynamically tracked luffing pendant cables, 4-fall hoist wire ropes,
     and yellow/black hazard-striped 4-sheave hook blocks with forged steel hooks.
2. Upgrades `geo_dict["formwork"]` (`Lakhta_ACS_Formwork_Rig`) in-place:
   - Peri ACS self-climbing hydraulic rig with 16 red hydraulic climbing rails, wall
     climbing-cone anchor brackets, 4-level bar-grate decks, safety handrails, ribbed
     blue weather screens, and articulated 4-arm red concrete placing boom.
3. Constructs Crown L87-L90 permanent engineering machines (strictly clear of `CAM_03`):
   - L88 (+371..377m) 300-Ton Pendulum Tuned Mass Damper (TMD) suspended on 8 wire-rope
     hangers + 4 inclined hydraulic viscous dampers + overhead suspension ring truss.
   - L87-L90 3 Permanent Rooftop BMU (СОФ) Facade Cranes on circular twin-rail ring tracks
     + 3-stage telescoping booms + exterior suspended BMU cradle engaged on Wing k=2
     twin guide rails via 4 articulated wind-restraint pins.
"""

from __future__ import annotations

import math
import os
import sys

import bmesh
import bpy
import mathutils
from mathutils import Matrix, Vector

_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if _PROJECT_DIR not in sys.path:
    sys.path.insert(0, _PROJECT_DIR)

import lakhta_geometry as lg


# ==============================================================================
# TIMELINE & ANIMATION HELPERS (BLENDER 5.3 SLOTTED ACTIONS COMPATIBLE)
# ==============================================================================

def _resolve_total_frames() -> int:
    try:
        import lakhta_animation as _la
        return max(1440, int(getattr(_la, "TOTAL_FRAMES", 1440)))
    except Exception:
        return 1440


def _get_action_fcurves(action) -> list:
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


def _animate_visibility(obj: bpy.types.Object, visible_ranges: list[tuple[int, int]], total_frames: int) -> None:
    """Animates hide_viewport and hide_render with CONSTANT interpolation."""
    if not obj:
        return
    if obj.animation_data and obj.animation_data.action:
        for fc in _get_action_fcurves(obj.animation_data.action):
            if "hide" in fc.data_path:
                fc.keyframe_points.clear()

    key_frames = {1, total_frames}
    for start, end in visible_ranges:
        key_frames.add(max(1, start))
        key_frames.add(min(total_frames, end))
        if start > 1:
            key_frames.add(start - 1)
        if end < total_frames:
            key_frames.add(end + 1)

    for f in sorted(key_frames):
        is_vis = any(start <= f <= end for start, end in visible_ranges)
        obj.hide_viewport = not is_vis
        obj.hide_render = not is_vis
        obj.keyframe_insert("hide_viewport", frame=f)
        obj.keyframe_insert("hide_render", frame=f)

    if obj.animation_data and obj.animation_data.action:
        for fc in _get_action_fcurves(obj.animation_data.action):
            if "hide" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"


def _crane_z_at_frame(frame: float, top_z: float) -> float:
    """Piecewise linear height of crane root matching `lakhta_animation.py`."""
    keys = [(88.0, 0.0), (208.0, 180.0), (332.0, 340.0), (418.0, top_z), (458.0, top_z)]
    if frame <= keys[0][0]:
        return keys[0][1]
    for i in range(len(keys) - 1):
        f0, z0 = keys[i]
        f1, z1 = keys[i + 1]
        if frame <= f1:
            t = (frame - f0) / max(1e-6, f1 - f0)
            return z0 + t * (z1 - z0)
    return top_z


def _frame_crane_reaches_z(target_root_z: float, top_z: float) -> int:
    """Finds earliest frame in 88..418 where crane root reaches `target_root_z`."""
    keys = [(88.0, 0.0), (208.0, 180.0), (332.0, 340.0), (418.0, top_z)]
    if target_root_z <= 0.0:
        return 88
    for i in range(len(keys) - 1):
        f0, z0 = keys[i]
        f1, z1 = keys[i + 1]
        if target_root_z <= z1:
            t = (target_root_z - z0) / max(1e-6, z1 - z0)
            return int(math.ceil(f0 + t * (f1 - f0)))
    return 418


def _slab_start_frame(fl: int, num_slabs: int = 86) -> int:
    """Exact slab pour start frame matching `lakhta_animation.py`."""
    idx = max(0, min(num_slabs - 1, fl - 1))
    if idx < 45:
        return int(93 + (idx / 45.0) * (208 - 93))
    return int(209 + ((idx - 45) / max(1, num_slabs - 45)) * (336 - 209))


# ==============================================================================
# MATERIAL RESOLUTION (ZERO NONE SLOTS, ZERO TEX_IMAGE FALLBACKS)
# ==============================================================================

def _make_procedural_fallback(
    mat_name: str,
    base_color: tuple[float, float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.45,
    transmission: float = 0.0,
    emission_color: tuple[float, float, float, float] | None = None,
    emission_strength: float = 0.0,
    hazard_stripes: bool = False,
) -> bpy.types.Material:
    existing = bpy.data.materials.get(mat_name)
    if existing and existing.use_nodes and existing.node_tree:
        return existing
    mat = existing or bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if hazard_stripes:
        tc = nodes.new("ShaderNodeTexCoord")
        tc.location = (-680, 0)
        mp = nodes.new("ShaderNodeMapping")
        mp.location = (-480, 0)
        mp.inputs["Rotation"].default_value = (0.785398, 0.0, 0.785398)
        links.new(tc.outputs["Object"], mp.inputs["Vector"])
        wv = nodes.new("ShaderNodeTexWave")
        wv.location = (-260, 0)
        wv.wave_type = "BANDS"
        wv.bands_direction = "X"
        wv.inputs["Scale"].default_value = 3.5
        links.new(mp.outputs["Vector"], wv.inputs["Vector"])
        cr = nodes.new("ShaderNodeValToRGB")
        cr.location = (-40, 0)
        cr.color_ramp.elements[0].position = 0.45
        cr.color_ramp.elements[0].color = (0.025, 0.025, 0.028, 1.0)
        cr.color_ramp.elements[1].position = 0.55
        cr.color_ramp.elements[1].color = (0.88, 0.62, 0.03, 1.0)
        links.new(wv.outputs["Fac"], cr.inputs["Fac"])
        links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.15
        bsdf.inputs["Roughness"].default_value = 0.36
        return mat

    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def _resolve_material_palette(materials_dict: dict | None) -> dict[str, bpy.types.Material]:
    md = materials_dict or {}

    def pick(keys: list[str], fallback_fn) -> bpy.types.Material:
        for k in keys:
            m = md.get(k)
            if isinstance(m, bpy.types.Material):
                return m
        return fallback_fn()

    palette = {
        "liebherr_yellow": pick(
            ["liebherr_yellow", "crane_yellow"],
            lambda: _make_procedural_fallback("Mat_Liebherr_Yellow_Fallback", (0.86, 0.58, 0.02, 1.0), metallic=0.18, roughness=0.36),
        ),
        "liebherr_hazard_stripe": pick(
            ["liebherr_hazard_stripe"],
            lambda: _make_procedural_fallback("Mat_Liebherr_Hazard_Stripe_Fallback", (0.86, 0.58, 0.02, 1.0), hazard_stripes=True),
        ),
        "crane_dark": pick(
            ["crane_dark", "hall_rigging_steel"],
            lambda: _make_procedural_fallback("Mat_Crane_Dark_Fallback", (0.08, 0.09, 0.10, 1.0), metallic=0.82, roughness=0.42),
        ),
        "histar_primer_steel": pick(
            ["histar_primer_steel", "steel_columns", "crane_dark"],
            lambda: _make_procedural_fallback("Mat_HISTAR_Primer_Fallback", (0.20, 0.25, 0.30, 1.0), metallic=0.72, roughness=0.46),
        ),
        "machined_guide_rail_steel": pick(
            ["machined_guide_rail_steel", "brushed_stainless", "steel_spire"],
            lambda: _make_procedural_fallback("Mat_Machined_Steel_Fallback", (0.72, 0.75, 0.78, 1.0), metallic=0.95, roughness=0.18),
        ),
        "cast_aluminum_bracket": pick(
            ["cast_aluminum_bracket", "brushed_stainless", "mullion"],
            lambda: _make_procedural_fallback("Mat_Cast_Alu_Fallback", (0.62, 0.65, 0.68, 1.0), metallic=0.86, roughness=0.34),
        ),
        "peri_acs_red": pick(
            ["peri_acs_red", "watermist_pipe_red"],
            lambda: _make_procedural_fallback("Mat_Peri_ACS_Red_Fallback", (0.66, 0.05, 0.04, 1.0), metallic=0.22, roughness=0.38),
        ),
        "acs_blue": pick(
            ["acs_blue"],
            lambda: _make_procedural_fallback("Mat_Peri_ACS_Blue_Fallback", (0.04, 0.18, 0.48, 1.0), metallic=0.12, roughness=0.44),
        ),
        "catwalk_grating_steel": pick(
            ["catwalk_grating_steel", "brushed_stainless", "steel_columns"],
            lambda: _make_procedural_fallback("Mat_Catwalk_Grating_Fallback", (0.36, 0.38, 0.42, 1.0), metallic=0.88, roughness=0.42),
        ),
        "brushed_stainless": pick(
            ["brushed_stainless", "steel_spire"],
            lambda: _make_procedural_fallback("Mat_Stainless_Fallback", (0.76, 0.78, 0.81, 1.0), metallic=0.94, roughness=0.22),
        ),
        "glass": pick(
            ["atrium_clear_glass", "glass"],
            lambda: _make_procedural_fallback("Mat_Cab_Glass_Fallback", (0.70, 0.85, 0.92, 1.0), metallic=0.0, roughness=0.05, transmission=0.88),
        ),
        "concrete_slab": pick(
            ["concrete_slab", "concrete_foundation"],
            lambda: _make_procedural_fallback("Mat_Ballast_Concrete_Fallback", (0.42, 0.43, 0.44, 1.0), metallic=0.0, roughness=0.82),
        ),
        "beacon": pick(
            ["beacon"],
            lambda: _make_procedural_fallback(
                "Mat_Crane_Beacon_Fallback",
                (1.0, 0.08, 0.05, 1.0),
                roughness=0.15,
                emission_color=(1.0, 0.10, 0.06, 1.0),
                emission_strength=24.0,
            ),
        ),
        "tmd_mass_gold_steel": pick(
            ["tmd_mass_gold_steel", "liebherr_yellow"],
            lambda: _make_procedural_fallback("Mat_TMD_Gold_Steel_Fallback", (0.72, 0.54, 0.16, 1.0), metallic=0.85, roughness=0.28),
        ),
        "hall_rigging_steel": pick(
            ["hall_rigging_steel", "crane_dark"],
            lambda: _make_procedural_fallback("Mat_Hall_Rigging_Fallback", (0.12, 0.13, 0.15, 1.0), metallic=0.86, roughness=0.38),
        ),
    }
    return palette


# ==============================================================================
# BATCHED BMESH BUILDER
# ==============================================================================

class _BMeshBuilder:
    """High-speed batched BMesh builder supporting multi-material & smooth flags."""

    def __init__(self):
        self.bm = bmesh.new()
        self._z_up = Vector((0.0, 0.0, 1.0))

    def _tag_faces(self, verts: list[bmesh.types.BMVert], mat_idx: int, smooth: bool) -> None:
        vset = set(verts)
        for f in self.bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = mat_idx
                f.smooth = smooth

    def add_box(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        mat_idx: int = 0,
        smooth: bool = False,
    ) -> None:
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        cz = 0.5 * (z0 + z1)
        sx = max(1e-4, abs(x1 - x0))
        sy = max(1e-4, abs(y1 - y0))
        sz = max(1e-4, abs(z1 - z0))
        mat = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
        self._tag_faces(ret["verts"], mat_idx, smooth)

    def add_oriented_box(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        height: float,
        mat_idx: int = 0,
        smooth: bool = False,
        up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
    ) -> None:
        v0 = Vector(p0)
        v1 = Vector(p1)
        seg = v1 - v0
        length = seg.length
        if length < 1e-4:
            return
        x_ax = seg / length
        up = Vector(up_hint)
        if abs(x_ax.dot(up)) > 0.98:
            up = Vector((1.0, 0.0, 0.0))
        y_ax = up.cross(x_ax).normalized()
        z_ax = x_ax.cross(y_ax).normalized()

        rot = Matrix((
            (x_ax.x, y_ax.x, z_ax.x, 0.0),
            (x_ax.y, y_ax.y, z_ax.y, 0.0),
            (x_ax.z, y_ax.z, z_ax.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        mid = 0.5 * (v0 + v1)
        mat = Matrix.Translation(mid) @ rot @ Matrix.Diagonal((length, max(1e-4, width), max(1e-4, height), 1.0))
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
        self._tag_faces(ret["verts"], mat_idx, smooth)

    def add_tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        sides: int = 8,
        mat_idx: int = 0,
        cap: bool = True,
        smooth: bool = True,
        radius2: float | None = None,
    ) -> None:
        v0 = Vector(p0)
        v1 = Vector(p1)
        seg = v1 - v0
        length = seg.length
        if length < 1e-4:
            return
        z_ax = seg / length
        quat = self._z_up.rotation_difference(z_ax)
        mid = 0.5 * (v0 + v1)
        mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
        r2 = radius if radius2 is None else radius2
        ret = bmesh.ops.create_cone(
            self.bm,
            cap_ends=cap,
            cap_tris=False,
            segments=sides,
            radius1=max(1e-4, radius),
            radius2=max(1e-4, r2),
            depth=length,
            matrix=mat,
        )
        self._tag_faces(ret["verts"], mat_idx, smooth)

    def add_quad_ring(
        self,
        pts_bot: list[tuple[float, float, float]],
        pts_top: list[tuple[float, float, float]],
        mat_idx: int = 0,
        smooth: bool = False,
        closed: bool = True,
    ) -> None:
        n = len(pts_bot)
        vb = [self.bm.verts.new(p) for p in pts_bot]
        vt = [self.bm.verts.new(p) for p in pts_top]
        limit = n if closed else n - 1
        for i in range(limit):
            inext = (i + 1) % n
            try:
                f = self.bm.faces.new((vb[i], vb[inext], vt[inext], vt[i]))
                f.material_index = mat_idx
                f.smooth = smooth
            except ValueError:
                pass

    def add_face(self, pts: list[tuple[float, float, float]], mat_idx: int = 0, smooth: bool = False) -> None:
        bvs = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(bvs)
            f.material_index = mat_idx
            f.smooth = smooth
        except ValueError:
            pass

    def build_mesh(
        self,
        mesh_name: str,
        materials: list[bpy.types.Material],
        recalc_normals: bool = True,
        auto_smooth_deg: float = 38.0,
    ) -> bpy.types.Mesh:
        if any(m is None for m in materials):
            raise ValueError(f"Material list for {mesh_name} contains None slot!")
        if recalc_normals and len(self.bm.faces) > 0:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        if auto_smooth_deg > 0.0 and len(self.bm.edges) > 0:
            thresh = math.radians(auto_smooth_deg)
            sharp_edges = [
                e for e in self.bm.edges
                if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > thresh
            ]
            if sharp_edges:
                bmesh.ops.split_edges(self.bm, edges=sharp_edges)
        mesh = bpy.data.meshes.new(mesh_name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for m in materials:
            mesh.materials.append(m)
        mesh.update(calc_edges=True)
        return mesh


def _swap_object_mesh(obj: bpy.types.Object, new_mesh: bpy.types.Mesh) -> None:
    """Replaces an object's mesh in-place, removing legacy modifiers and orphan mesh data."""
    for mod_name in ("Mast_Truss_Lattice", "Boom_Truss_Lattice"):
        mod = obj.modifiers.get(mod_name)
        if mod:
            obj.modifiers.remove(mod)
    old_mesh = obj.data if isinstance(obj.data, bpy.types.Mesh) else None
    obj.data = new_mesh
    if old_mesh and old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)


# ==============================================================================
# PART 1: 4 HIGH-DETAIL LIEBHERR CLIMBING CRANES (3x 710 HC-L + 1x 357 HC-L)
# ==============================================================================

def _build_crane_mast_mesh(
    name: str,
    mats: dict[str, bpy.types.Material],
    mast_w: float,
    mast_bot_z: float,
    mast_top_z: float,
) -> bpy.types.Mesh:
    """K-truss lattice mast: corner chords, horizontal frames, K-lacings, clevis lugs, ladder & platforms."""
    mat_list = [
        mats["liebherr_yellow"],        # 0: main chords, battens, K-braces
        mats["crane_dark"],             # 1: clevis splice lugs & pins
        mats["catwalk_grating_steel"],  # 2: internal rest platforms every 8m
        mats["brushed_stainless"],      # 3: internal safety-caged access ladder
    ]
    bb = _BMeshBuilder()
    hw = mast_w * 0.5
    sec_h = 4.0
    num_secs = int(round((mast_top_z - mast_bot_z) / sec_h))

    chord_r = 0.11 if mast_w >= 2.3 else 0.092
    batten_r = 0.062 if mast_w >= 2.3 else 0.052
    brace_r = 0.052 if mast_w >= 2.3 else 0.044

    corners = [(-hw, -hw), (+hw, -hw), (+hw, +hw), (-hw, +hw)]

    # Continuous 4 vertical corner chords
    for cx, cy in corners:
        bb.add_tube((cx, cy, mast_bot_z), (cx, cy, mast_top_z), radius=chord_r, sides=6, mat_idx=0, cap=True, smooth=True)

    for s in range(num_secs):
        z0 = mast_bot_z + s * sec_h
        z1 = z0 + sec_h
        zm = 0.5 * (z0 + z1)

        # Horizontal perimeter frame battens at top of each 4m module + bolted corner clevis splice lugs
        for j in range(4):
            jn = (j + 1) % 4
            c0 = corners[j]
            c1 = corners[jn]
            bb.add_tube((c0[0], c0[1], z1), (c1[0], c1[1], z1), radius=batten_r, sides=6, mat_idx=0, cap=False, smooth=True)

            # K-truss chevron diagonals on each face: bottom corners -> top mid-batten, plus mid-tier strut
            mx = 0.5 * (c0[0] + c1[0])
            my = 0.5 * (c0[1] + c1[1])
            if s % 2 == 0:
                bb.add_tube((c0[0], c0[1], z0), (mx, my, z1), radius=brace_r, sides=6, mat_idx=0, cap=False, smooth=True)
                bb.add_tube((c1[0], c1[1], z0), (mx, my, z1), radius=brace_r, sides=6, mat_idx=0, cap=False, smooth=True)
            else:
                bb.add_tube((c0[0], c0[1], z1), (mx, my, z0), radius=brace_r, sides=6, mat_idx=0, cap=False, smooth=True)
                bb.add_tube((c1[0], c1[1], z1), (mx, my, z0), radius=brace_r, sides=6, mat_idx=0, cap=False, smooth=True)
            # Mid-section horizontal stabilizer & secondary strut above ground
            if z1 >= -30.0:
                bb.add_tube((c0[0], c0[1], zm), (c1[0], c1[1], zm), radius=brace_r * 0.85, sides=6, mat_idx=0, cap=False, smooth=True)

        # Corner clevis splice lug collars at every section boundary (4m)
        if z1 >= -40.0:
            for cx, cy in corners:
                bb.add_box(cx - chord_r * 1.45, cx + chord_r * 1.45, cy - chord_r * 1.45, cy + chord_r * 1.45, z1 - 0.14, z1 + 0.14, mat_idx=1, smooth=False)

        # Internal rest platform & safety-caged ladder inside mast every 8m (visible above -20m)
        if z1 >= -20.0:
            if s % 2 == 1:
                plat_w = hw - 0.18
                # Leave ladder hatch cutout on -X half
                bb.add_box(0.05, plat_w, -plat_w, plat_w, z1 - 0.06, z1, mat_idx=2, smooth=False)
                bb.add_box(-plat_w, 0.05, 0.18, plat_w, z1 - 0.06, z1, mat_idx=2, smooth=False)
                # Internal guardrail around hatch
                bb.add_tube((0.05, -plat_w, z1 + 0.95), (0.05, 0.18, z1 + 0.95), radius=0.024, sides=6, mat_idx=3)
                bb.add_tube((0.05, 0.18, z1 + 0.95), (-plat_w, 0.18, z1 + 0.95), radius=0.024, sides=6, mat_idx=3)
            # Vertical ladder stringers + rungs
            lx = -hw * 0.42
            for ly in (-0.22, +0.22):
                bb.add_tube((lx, ly, z0), (lx, ly, z1), radius=0.022, sides=6, mat_idx=3, cap=False)
            for r_i in range(6):
                rz = z0 + 0.35 + r_i * 0.62
                bb.add_tube((lx, -0.22, rz), (lx, +0.22, rz), radius=0.015, sides=6, mat_idx=3, cap=False)

    return bb.build_mesh(f"Mesh_{name}_Mast_KTruss", mat_list)


def _build_crane_climbing_cage_mesh(
    name: str,
    mats: dict[str, bpy.types.Material],
    mast_w: float,
) -> bpy.types.Mesh:
    """Hydraulic external climbing cage (`обойма самоподъёма`) wrapping mast at z=25.4..35.2m."""
    mat_list = [
        mats["liebherr_yellow"],           # 0: outer cage lattice & monorail
        mats["crane_dark"],                # 1: guide rollers, hydraulic cylinder barrels, power pack
        mats["machined_guide_rail_steel"], # 2: bright chrome hydraulic jack piston rods
        mats["catwalk_grating_steel"],     # 3: climbing operator platform decks
        mats["brushed_stainless"],         # 4: platform guardrails
    ]
    bb = _BMeshBuilder()
    ch = mast_w * 0.5 + 0.46  # Outer frame half-width
    z_bot = 25.4
    z_top = 35.1
    z_mid = 30.2

    corners = [(-ch, -ch), (+ch, -ch), (+ch, +ch), (-ch, +ch)]
    # 4 vertical cage box columns + 3 horizontal ring collars + X-diagonals
    for cx, cy in corners:
        bb.add_box(cx - 0.11, cx + 0.11, cy - 0.11, cy + 0.11, z_bot, z_top, mat_idx=0)
    for zr in (z_bot, z_mid, z_top):
        for j in range(4):
            jn = (j + 1) % 4
            p0, p1 = corners[j], corners[jn]
            bb.add_oriented_box((p0[0], p0[1], zr), (p1[0], p1[1], zr), 0.18, 0.24, mat_idx=0)
    for zb_s, zt_s in ((z_bot, z_mid), (z_mid, z_top)):
        for j in range(4):
            jn = (j + 1) % 4
            p0, p1 = corners[j], corners[jn]
            bb.add_tube((p0[0], p0[1], zb_s), (p1[0], p1[1], zt_s), radius=0.055, sides=6, mat_idx=0, cap=False)
            bb.add_tube((p1[0], p1[1], zb_s), (p0[0], p0[1], zt_s), radius=0.055, sides=6, mat_idx=0, cap=False)

    # 8 guide roller shoes pressing against mast chords
    mh = mast_w * 0.5
    for zr in (z_bot + 0.25, z_top - 0.25):
        for sx in (-1.0, +1.0):
            for sy in (-1.0, +1.0):
                gx = sx * (mh + 0.16)
                gy = sy * (mh + 0.16)
                bb.add_box(gx - 0.14, gx + 0.14, gy - 0.14, gy + 0.14, zr - 0.18, zr + 0.18, mat_idx=1)

    # Twin hydraulic jacking cylinders (barrel + chrome piston rod) on -X and +X faces
    for sx in (-1.0, +1.0):
        hx = sx * (ch + 0.22)
        bb.add_tube((hx, 0.0, z_bot + 0.4), (hx, 0.0, z_mid + 1.1), radius=0.14, sides=10, mat_idx=1, cap=True)
        bb.add_tube((hx, 0.0, z_mid + 1.0), (hx, 0.0, z_top - 0.2), radius=0.085, sides=10, mat_idx=2, cap=True)
        # Upper & lower jacking yoke brackets
        bb.add_box(min(sx * ch, hx) - 0.12, max(sx * ch, hx) + 0.12, -0.22, 0.22, z_bot + 0.2, z_bot + 0.55, mat_idx=1)
        bb.add_box(min(sx * ch, hx) - 0.12, max(sx * ch, hx) + 0.12, -0.22, 0.22, z_top - 0.35, z_top, mat_idx=1)

    # Hydraulic power pack cabinet on +Y face
    bb.add_box(-0.65, 0.65, ch + 0.08, ch + 0.68, z_bot + 0.9, z_bot + 2.0, mat_idx=1)

    # Climbing operator catwalk platform & guardrails around -Y and +X/-X at z_bot + 0.85
    z_deck = z_bot + 0.85
    dw = 0.82
    bb.add_box(-ch - dw, ch + dw, -ch - dw, -ch - 0.05, z_deck - 0.06, z_deck, mat_idx=3)
    bb.add_box(-ch - dw, -ch - 0.05, -ch - 0.05, ch + 0.4, z_deck - 0.06, z_deck, mat_idx=3)
    # Perimeter handrails around operator catwalk
    rail_pts = [
        (-ch - dw, ch + 0.4),
        (-ch - dw, -ch - dw),
        (ch + dw, -ch - dw),
        (ch + dw, -ch - 0.05),
    ]
    for i in range(len(rail_pts) - 1):
        p0, p1 = rail_pts[i], rail_pts[i + 1]
        for rz in (z_deck + 0.52, z_deck + 1.05):
            bb.add_tube((p0[0], p0[1], rz), (p1[0], p1[1], rz), radius=0.024, sides=6, mat_idx=4, cap=False)
        bb.add_tube((p0[0], p0[1], z_deck), (p0[0], p0[1], z_deck + 1.08), radius=0.024, sides=6, mat_idx=4, cap=True)
    bb.add_tube((rail_pts[-1][0], rail_pts[-1][1], z_deck), (rail_pts[-1][0], rail_pts[-1][1], z_deck + 1.08), radius=0.024, sides=6, mat_idx=4, cap=True)

    # Side monorail mast-section insert beam extending -Y
    bb.add_oriented_box((0.0, -ch, z_top - 0.35), (0.0, -ch - 2.65, z_top - 0.35), 0.22, 0.30, mat_idx=0)
    bb.add_box(-0.25, 0.25, -ch - 2.45, -ch - 1.95, z_top - 0.65, z_top - 0.38, mat_idx=1)

    return bb.build_mesh(f"Mesh_{name}_Climbing_Cage", mat_list)


def _build_crane_slew_deck_mesh(
    name: str,
    mats: dict[str, bpy.types.Material],
    is_internal: bool,
) -> bpy.types.Mesh:
    """Slewing ring, machinery deck, catwalks, Litronic glass cab, dual winches, A-frame, concrete ballast."""
    mat_list = [
        mats["liebherr_yellow"],           # 0: main slew chassis, cab frame, A-frame legs
        mats["crane_dark"],                # 1: slewing ring, winches, backstay bars, cab console
        mats["glass"],                     # 2: Litronic panoramic cab glazing
        mats["concrete_slab"],             # 3: stacked concrete ballast slabs
        mats["catwalk_grating_steel"],     # 4: machinery deck catwalks
        mats["brushed_stainless"],         # 5: safety handrails & ladder rungs
        mats["machined_guide_rail_steel"], # 6: slewing gear teeth ring & winch drum flanges
        mats["liebherr_hazard_stripe"],    # 7: rear ballast hazard bumper
        mats["beacon"],                    # 8: A-frame aviation obstruction beacon
    ]
    bb = _BMeshBuilder()

    deck_w = 2.80 if is_internal else 3.30
    deck_l = 7.40 if is_internal else 8.80
    hw = deck_w * 0.5
    af_h = 7.60 if is_internal else 8.80

    # 1. Heavy Machined Slewing Ring & Turntable Base (z = -0.65 .. +0.35)
    bb.add_tube((0.0, 0.0, -0.65), (0.0, 0.0, -0.18), radius=1.35 if is_internal else 1.52, sides=20, mat_idx=1, cap=True)
    bb.add_tube((0.0, 0.0, -0.18), (0.0, 0.0, +0.06), radius=1.40 if is_internal else 1.58, sides=24, mat_idx=6, cap=True)
    bb.add_tube((0.0, 0.0, +0.06), (0.0, 0.0, +0.35), radius=1.35 if is_internal else 1.52, sides=20, mat_idx=1, cap=True)

    # 2. Main Slew Machinery Spine + Galvanized Perimeter Catwalks + Handrails
    bb.add_box(-hw * 0.72, hw * 0.72, -deck_l, 1.85, 0.05, 0.52, mat_idx=0)
    # Boom heel clevis ears at (0, 1.2, 0.8)
    for sx in (-0.65, +0.65):
        bb.add_box(sx - 0.14, sx + 0.14, 0.75, 1.55, 0.45, 1.15, mat_idx=1)

    cat_out = hw + 0.52
    bb.add_box(-cat_out, -hw * 0.72, -deck_l + 0.4, 1.4, 0.24, 0.32, mat_idx=4)
    bb.add_box(hw * 0.72, cat_out, -deck_l + 0.4, 1.4, 0.24, 0.32, mat_idx=4)
    bb.add_box(-cat_out, cat_out, -deck_l - 0.35, -deck_l + 0.4, 0.24, 0.32, mat_idx=4)

    # Handrails around machinery catwalk
    for sx in (-cat_out + 0.04, +cat_out - 0.04):
        bb.add_tube((sx, -deck_l - 0.30, 0.82), (sx, 1.35, 0.82), radius=0.022, sides=6, mat_idx=5, cap=False)
        bb.add_tube((sx, -deck_l - 0.30, 1.36), (sx, 1.35, 1.36), radius=0.025, sides=6, mat_idx=5, cap=False)
        for py in (-deck_l - 0.30, -deck_l * 0.65, -deck_l * 0.30, -0.2, 1.35):
            bb.add_tube((sx, py, 0.30), (sx, py, 1.38), radius=0.024, sides=6, mat_idx=5, cap=True)
    for rz in (0.82, 1.36):
        bb.add_tube((-cat_out + 0.04, -deck_l - 0.30, rz), (cat_out - 0.04, -deck_l - 0.30, rz), radius=0.024, sides=6, mat_idx=5, cap=False)

    # 3. Litronic Panoramic Glass Operator Cab (+X side)
    cx0, cx1 = hw * 0.76, hw * 0.76 + 1.85
    cy0, cy1 = 0.25, 2.85
    cz0, cz1 = 0.12, 2.65
    # Cab base floor, rear wall, roof cap & structural corner mullions
    bb.add_box(cx0, cx1, cy0, cy1, cz0, cz0 + 0.16, mat_idx=0)
    bb.add_box(cx0, cx1, cy0, cy1, cz1 - 0.16, cz1, mat_idx=0)
    bb.add_box(cx0, cx1, cy0, cy0 + 0.14, cz0 + 0.16, cz1 - 0.16, mat_idx=0)
    # Cab roof HVAC unit
    bb.add_box(cx0 + 0.25, cx1 - 0.25, cy0 + 0.25, cy0 + 1.15, cz1, cz1 + 0.28, mat_idx=1)
    # Corner window pillars
    for px in (cx0 + 0.05, cx1 - 0.05):
        for py in (cy0 + 0.08, cy1 - 0.05):
            bb.add_box(px - 0.05, px + 0.05, py - 0.05, py + 0.05, cz0 + 0.14, cz1 - 0.14, mat_idx=0)
    # Panoramic tinted glazing panes (front, outer side, inner side)
    bb.add_box(cx0 + 0.10, cx1 - 0.10, cy1 - 0.06, cy1 - 0.01, cz0 + 0.16, cz1 - 0.16, mat_idx=2)
    bb.add_box(cx1 - 0.06, cx1 - 0.01, cy0 + 0.14, cy1 - 0.06, cz0 + 0.16, cz1 - 0.16, mat_idx=2)
    bb.add_box(cx0 + 0.01, cx0 + 0.06, cy0 + 0.14, cy1 - 0.06, cz0 + 0.16, cz1 - 0.16, mat_idx=2)
    # Internal operator seat & dual joystick console
    bb.add_box(cx0 + 0.55, cx1 - 0.55, cy0 + 0.70, cy0 + 1.40, cz0 + 0.18, cz0 + 0.72, mat_idx=1)
    bb.add_box(cx0 + 0.55, cx1 - 0.55, cy0 + 0.65, cy0 + 0.85, cz0 + 0.72, cz0 + 1.42, mat_idx=1)
    for jx in (cx0 + 0.42, cx1 - 0.42):
        bb.add_box(jx - 0.10, jx + 0.10, cy0 + 1.15, cy0 + 1.65, cz0 + 0.18, cz0 + 0.88, mat_idx=1)

    # 4. Dual Hoist & Luffing Winch Drums + Gearboxes + Wire-Rope Grooves
    winch_specs = [
        (-1.95, 0.56, 1.55),  # Luffing winch drum (forward)
        (-3.65, 0.62, 1.75),  # Main hoist winch drum (aft)
    ]
    for wy, wr, ww in winch_specs:
        wz = 0.52 + wr + 0.10
        # Main grooved wire-rope drum + side cheek flanges
        bb.add_tube((-ww * 0.5, wy, wz), (+ww * 0.5, wy, wz), radius=wr * 0.88, sides=16, mat_idx=1, cap=True)
        for sx in (-1.0, +1.0):
            fx = sx * (ww * 0.5 + 0.05)
            bb.add_tube((fx - 0.04, wy, wz), (fx + 0.04, wy, wz), radius=wr * 1.08, sides=16, mat_idx=6, cap=True)
            # Winch bearing pillow-block stanchion
            bb.add_box(fx - 0.08, fx + 0.08, wy - 0.28, wy + 0.28, 0.48, wz + 0.12, mat_idx=0)
        # Electric drive motor & planetary gearbox on -X side
        bb.add_tube((-ww * 0.5 - 0.72, wy, wz), (-ww * 0.5 - 0.08, wy, wz), radius=wr * 0.58, sides=12, mat_idx=1, cap=True)
        # Rope coil ribs on drum
        for c_i in range(6):
            rx = -ww * 0.42 + c_i * (ww * 0.84 / 5.0)
            bb.add_tube((rx - 0.025, wy, wz), (rx + 0.025, wy, wz), radius=wr * 0.92, sides=14, mat_idx=6, cap=False)

    # 5. Stacked Precast Concrete Counterweight Ballast Slabs (6 individual slabs + tie rods)
    n_slabs = 6
    slab_h = 0.44
    slab_gap = 0.04
    bw_half = hw * 0.88
    by_back = -deck_l + 0.18
    by_front = -deck_l + (2.55 if is_internal else 3.05)
    for si in range(n_slabs):
        sz0 = 0.54 + si * (slab_h + slab_gap)
        sz1 = sz0 + slab_h
        bb.add_box(-bw_half, bw_half, by_back, by_front, sz0, sz1, mat_idx=3)
    # Vertical steel ballast clamping rods + rear hazard bumper plate
    for tx in (-bw_half + 0.22, +bw_half - 0.22):
        for ty in (by_back + 0.28, by_front - 0.28):
            bb.add_tube((tx, ty, 0.48), (tx, ty, 0.54 + n_slabs * (slab_h + slab_gap) + 0.14), radius=0.045, sides=6, mat_idx=1)
    bb.add_box(-bw_half - 0.04, bw_half + 0.04, by_back - 0.10, by_back + 0.02, 0.52, 1.35, mat_idx=7)

    # 6. A-Frame Machine Gantry + Apex 4-Sheave Head + Backstay Tension Bars + Aviation Beacon
    apex_y = -2.60
    for sx in (-1.0, +1.0):
        # Twin inclined box legs
        bb.add_oriented_box((sx * hw * 0.78, -1.10, 0.45), (sx * 0.42, apex_y, af_h), 0.34, 0.38, mat_idx=0)
        # Rear diagonal stabilizer strut
        bb.add_oriented_box((sx * 0.42, apex_y, af_h), (sx * 0.78, -deck_l + 0.65, 0.54 + n_slabs * (slab_h + slab_gap)), 0.10, 0.14, mat_idx=1)
    # Crosshead pulley housing & 4 luffing sheaves at apex
    bb.add_box(-0.62, 0.62, apex_y - 0.35, apex_y + 0.42, af_h - 0.32, af_h + 0.38, mat_idx=0)
    for sh_i in range(4):
        shx = -0.30 + sh_i * 0.20
        bb.add_tube((shx - 0.04, apex_y + 0.15, af_h + 0.05), (shx + 0.04, apex_y + 0.15, af_h + 0.05), radius=0.32, sides=14, mat_idx=6, cap=True)
    # Red aviation warning beacon on A-frame crown
    bb.add_tube((0.0, apex_y, af_h + 0.38), (0.0, apex_y, af_h + 0.85), radius=0.04, sides=6, mat_idx=1)
    bb.add_tube((0.0, apex_y, af_h + 0.85), (0.0, apex_y, af_h + 1.12), radius=0.14, sides=10, mat_idx=8)

    return bb.build_mesh(f"Mesh_{name}_Slew_Deck", mat_list)


def _build_crane_boom_mesh(
    name: str,
    mats: dict[str, bpy.types.Material],
    is_internal: bool,
) -> bpy.types.Mesh:
    """54.0m triangular 3-chord lattice luffing jib with heel clevises, tip sheaves & pendant bridle."""
    mat_list = [
        mats["liebherr_yellow"],           # 0: lattice chords & diagonal webbing
        mats["crane_dark"],                # 1: heel clevis lugs, tip cheek plates, bridle spreader
        mats["machined_guide_rail_steel"], # 2: tip sheaves & axle pins
        mats["beacon"],                    # 3: boom-tip red aviation beacon
    ]
    bb = _BMeshBuilder()

    boom_len = 54.0  # Exact match to lakhta_animation.py line 1002
    base_w = 1.85 if is_internal else 2.25
    n_bays = 18
    dy_bay = boom_len / n_bays

    # Heel clevis pivot frame at y = 0
    for sx in (-0.65, +0.65):
        bb.add_box(sx - 0.12, sx + 0.12, -0.22, 0.38, -0.22, 0.28, mat_idx=1)

    ring_pts = []
    for s in range(n_bays + 1):
        y = s * dy_bay
        t = s / n_bays
        w_half = 0.5 * base_w * (1.0 - 0.56 * t)
        h_tri = base_w * (1.0 - 0.56 * t) * 0.866
        ring_pts.append(((-w_half, y, 0.0), (+w_half, y, 0.0), (0.0, y, h_tri)))

    for s in range(n_bays):
        p0_l, p0_r, p0_t = ring_pts[s]
        p1_l, p1_r, p1_t = ring_pts[s + 1]
        r_chord = (0.075 if is_internal else 0.088) * (1.0 - 0.22 * (s / n_bays))
        r_web = 0.044 if is_internal else 0.050

        # 3 main chords
        bb.add_tube(p0_l, p1_l, radius=r_chord, sides=6, mat_idx=0, cap=True)
        bb.add_tube(p0_r, p1_r, radius=r_chord, sides=6, mat_idx=0, cap=True)
        bb.add_tube(p0_t, p1_t, radius=r_chord, sides=6, mat_idx=0, cap=True)

        # Transverse triangular frame ring at s+1
        bb.add_tube(p1_l, p1_r, radius=r_web, sides=6, mat_idx=0, cap=False)
        bb.add_tube(p1_r, p1_t, radius=r_web, sides=6, mat_idx=0, cap=False)
        bb.add_tube(p1_t, p1_l, radius=r_web, sides=6, mat_idx=0, cap=False)

        # Alternating diagonal truss webbing on all 3 faces
        if s % 2 == 0:
            bb.add_tube(p0_l, p1_r, radius=r_web * 0.88, sides=6, mat_idx=0, cap=False)
            bb.add_tube(p0_l, p1_t, radius=r_web * 0.88, sides=6, mat_idx=0, cap=False)
            bb.add_tube(p0_r, p1_t, radius=r_web * 0.88, sides=6, mat_idx=0, cap=False)
        else:
            bb.add_tube(p0_r, p1_l, radius=r_web * 0.88, sides=6, mat_idx=0, cap=False)
            bb.add_tube(p0_t, p1_l, radius=r_web * 0.88, sides=6, mat_idx=0, cap=False)
            bb.add_tube(p0_t, p1_r, radius=r_web * 0.88, sides=6, mat_idx=0, cap=False)

    # Luffing pendant anchor lug at y = 44.0m + upper bridle bars to tip (53.5m)
    bb.add_box(-0.36, 0.36, 43.75, 44.30, 0.85, 1.40, mat_idx=1)
    for sx in (-0.28, +0.28):
        bb.add_tube((sx, 44.0, 1.25), (sx, 53.6, 0.90), radius=0.032, sides=6, mat_idx=1, cap=True)

    # Boom-tip head sheave assembly at y = 54.0m
    bb.add_box(-0.52, 0.52, 53.55, 54.42, -0.35, 0.95, mat_idx=1)
    for sh_i in range(4):
        shx = -0.27 + sh_i * 0.18
        bb.add_tube((shx - 0.035, 54.0, 0.15), (shx + 0.035, 54.0, 0.15), radius=0.42, sides=14, mat_idx=2, cap=True)
    # Boom-tip red aviation beacon
    bb.add_tube((0.0, 54.15, 0.95), (0.0, 54.15, 1.35), radius=0.035, sides=6, mat_idx=1)
    bb.add_tube((0.0, 54.15, 1.35), (0.0, 54.15, 1.58), radius=0.12, sides=10, mat_idx=3)

    return bb.build_mesh(f"Mesh_{name}_Boom_Lattice", mat_list)


def _build_crane_luffing_pendants_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Unit-length (+Y = 0..1.0) multi-reeved luffing pendant cables driven by STRETCH_TO."""
    mat_list = [
        mats["crane_dark"],                # 0: steel wire pendant ropes
        mats["machined_guide_rail_steel"], # 1: spreader clevis bar
    ]
    bb = _BMeshBuilder()
    for sx in (-0.26, -0.09, +0.09, +0.26):
        bb.add_tube((sx, 0.0, 0.0), (sx, 1.0, 0.0), radius=0.028, sides=6, mat_idx=0, cap=True)
    bb.add_box(-0.36, 0.36, 0.96, 1.0, -0.08, 0.08, mat_idx=1)
    return bb.build_mesh(f"Mesh_{name}_Luffing_Pendants", mat_list)


def _build_crane_hoist_cables_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """4-fall steel hoist wire ropes dropping from boom tip (ang=58 deg) to hook block."""
    mat_list = [mats["crane_dark"]]
    bb = _BMeshBuilder()
    boom_len = 54.0
    ang = math.radians(58.0)
    tip_y = 1.2 + boom_len * math.cos(ang)
    tip_z = 0.8 + boom_len * math.sin(ang)
    hook_top_z = tip_z - 12.0

    for sx in (-0.22, +0.22):
        for sy in (-0.16, +0.16):
            bb.add_tube((sx, tip_y + sy, tip_z), (sx, tip_y + sy, hook_top_z), radius=0.024, sides=6, mat_idx=0, cap=True)
    # Anti-twist cable spreader collar mid-drop
    bb.add_box(-0.30, 0.30, tip_y - 0.24, tip_y + 0.24, tip_z - 0.45, tip_z - 0.32, mat_idx=0)
    return bb.build_mesh(f"Mesh_{name}_Hoist_Cables", mat_list)


def _build_crane_hook_mesh(name: str, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """Yellow/black hazard-striped 4-sheave hook block with grooved pulleys, swivel & forged hook."""
    mat_list = [
        mats["liebherr_hazard_stripe"],    # 0: diagonal yellow/black hazard cheek plates
        mats["crane_dark"],                # 1: forged hook, swivel clevis, side bolts
        mats["machined_guide_rail_steel"], # 2: 4 recessed steel sheaves & axle pin
        mats["liebherr_yellow"],           # 3: hook safety latch & crown bumper
    ]
    bb = _BMeshBuilder()
    boom_len = 54.0
    ang = math.radians(58.0)
    hy = 1.2 + boom_len * math.cos(ang)
    hz = 0.8 + boom_len * math.sin(ang) - 12.0

    hw = 0.52
    hl = 0.68
    hh = 1.32

    # Hazard-striped outer cheek plates (left & right heavy side blocks, leaving sheave rims visible front/back)
    for sx in (-1.0, +1.0):
        x0 = sx * 0.28 - (0.20 if sx < 0 else 0.0)
        x1 = sx * 0.28 + (0.20 if sx > 0 else 0.0)
        bb.add_box(min(x0, x1), max(x0, x1), hy - hl * 0.5, hy + hl * 0.5, hz - hh, hz - 0.06, mat_idx=0)
    # Top slotted rope-entry cap + lower clevis crossbeam
    bb.add_box(-hw, hw, hy - hl * 0.5, hy + hl * 0.5, hz - 0.08, hz + 0.05, mat_idx=3)
    bb.add_box(-hw * 0.85, hw * 0.85, hy - hl * 0.42, hy + hl * 0.42, hz - hh - 0.14, hz - hh, mat_idx=1)

    # 4 recessed grooved steel sheaves + heavy axle pin (radius 0.37m peeks cleanly fore/aft!)
    for sh_i in range(4):
        sx = -0.21 + sh_i * 0.14
        bb.add_tube((sx - 0.032, hy, hz - hh * 0.50), (sx + 0.032, hy, hz - hh * 0.50), radius=0.37, sides=18, mat_idx=2, cap=True)
    bb.add_tube((-hw - 0.06, hy, hz - hh * 0.50), (+hw + 0.06, hy, hz - hh * 0.50), radius=0.085, sides=12, mat_idx=1, cap=True)

    # Thrust-bearing swivel shank
    bb.add_tube((0.0, hy, hz - hh - 0.14), (0.0, hy, hz - hh - 0.42), radius=0.14, sides=12, mat_idx=1, cap=True)

    # Continuous lofted smooth forged steel C-hook + spring safety latch
    # Parametric C-curve in YZ plane from shank (0, hy, hz-hh-0.40) through bottom belly to tip
    c_center_y = hy + 0.06
    c_center_z = hz - hh - 0.88
    c_arc_r = 0.34
    hook_spine = [(0.0, hy, hz - hh - 0.38)]
    hook_rads = [0.105]
    n_arc = 12
    for ai in range(n_arc + 1):
        # Angle sweeps from 125 deg (top-back) -> 180 deg (back) -> 270 deg (bottom) -> 375 deg (front tip)
        ang_c = math.radians(125.0 + (250.0 * ai / n_arc))
        py = c_center_y + c_arc_r * math.cos(ang_c)
        pz = c_center_z + c_arc_r * math.sin(ang_c)
        hook_spine.append((0.0, py, pz))
        t_a = ai / n_arc
        # Thicker belly (t~0.55), tapered tip (t=1.0)
        rad_c = 0.105 + 0.045 * math.sin(math.pi * min(1.0, t_a * 1.15)) - 0.055 * (t_a ** 2.2)
        hook_rads.append(max(0.045, rad_c))

    n_prof = 10
    rings_h = []
    for i, pt in enumerate(hook_spine):
        vp = Vector(pt)
        if i == 0:
            tang = (Vector(hook_spine[1]) - vp).normalized()
        elif i == len(hook_spine) - 1:
            tang = (vp - Vector(hook_spine[-2])).normalized()
        else:
            tang = (Vector(hook_spine[i + 1]) - Vector(hook_spine[i - 1])).normalized()
        n_x = Vector((1.0, 0.0, 0.0))
        n_yz = tang.cross(n_x).normalized()
        r_cur = hook_rads[i]
        ring = []
        for s in range(n_prof):
            ga = s * (2.0 * math.pi / n_prof)
            off = n_x * (r_cur * math.cos(ga)) + n_yz * (r_cur * math.sin(ga))
            ring.append(tuple(vp + off))
        rings_h.append(ring)

    for i in range(len(rings_h) - 1):
        bb.add_quad_ring(rings_h[i], rings_h[i + 1], mat_idx=1, smooth=True, closed=True)
    bb.add_face(list(reversed(rings_h[0])), mat_idx=1, smooth=False)
    bb.add_face(rings_h[-1], mat_idx=1, smooth=False)

    # Spring safety latch closing hook throat
    tip_pt = hook_spine[-1]
    bb.add_tube((0.0, hy - 0.05, hz - hh - 0.50), (0.0, tip_pt[1] - 0.02, tip_pt[2] - 0.02), radius=0.024, sides=6, mat_idx=3, cap=True)

    return bb.build_mesh(f"Mesh_{name}_Hook_4Sheave", mat_list)


def _build_tie_in_tier_mesh(
    name: str,
    mats: dict[str, bpy.types.Material],
    cx: float,
    cy: float,
    z_tie: float,
    mast_w: float,
    is_internal: bool,
) -> bpy.types.Mesh:
    """
    Heavy steel Tower Tie-In Collar & 3-strut telescopic braces (`пристёжки / крепления кранов`)
    with bolted core/slab anchor brackets (`закладные`).
    """
    mat_list = [
        mats["liebherr_yellow"],           # 0: tie-in collar box frame & telescopic insert tubes
        mats["histar_primer_steel"],       # 1: outer telescopic sleeve tubes & gusset plates
        mats["crane_dark"],                # 2: bolted clamp pads, flange collars, anchor plates, pins
        mats["machined_guide_rail_steel"], # 3: clevis pins & anchor bolt studs
    ]
    bb = _BMeshBuilder()

    ch = mast_w * 0.5 + 0.38
    z0 = z_tie - 0.24
    z1 = z_tie + 0.24
    corners = [(cx - ch, cy - ch), (cx + ch, cy - ch), (cx + ch, cy + ch), (cx - ch, cy + ch)]

    # 1. Heavy welded steel Tie-In Collar wrapping the 4 mast chords
    for j in range(4):
        jn = (j + 1) % 4
        p0, p1 = corners[j], corners[jn]
        bb.add_oriented_box((p0[0], p0[1], z_tie), (p1[0], p1[1], z_tie), 0.26, 0.48, mat_idx=0)
    # 4 corner diagonal clamp jaws pressing against mast chords
    mh = mast_w * 0.5
    for sx in (-1.0, +1.0):
        for sy in (-1.0, +1.0):
            px = cx + sx * (mh + 0.14)
            py = cy + sy * (mh + 0.14)
            bb.add_box(px - 0.16, px + 0.16, py - 0.16, py + 0.16, z0, z1, mat_idx=2)

    def _add_telescopic_strut(p_collar: tuple[float, float, float], p_wall: tuple[float, float, float], wall_normal: tuple[float, float, float]):
        vc = Vector(p_collar)
        vw = Vector(p_wall)
        vn = Vector(wall_normal).normalized()
        seg = vw - vc
        slen = seg.length
        if slen < 0.3:
            return
        vmid = vc + seg * 0.58

        # Clevis fork on crane collar
        bb.add_box(vc.x - 0.16, vc.x + 0.16, vc.y - 0.16, vc.y + 0.16, vc.z - 0.20, vc.z + 0.20, mat_idx=2)
        bb.add_tube((vc.x, vc.y, vc.z - 0.24), (vc.x, vc.y, vc.z + 0.24), radius=0.055, sides=8, mat_idx=3)

        # Outer sleeve (from collar to 58%) + inner telescoping tube (58% to wall) + bolted splice collar
        bb.add_tube(tuple(vc), tuple(vmid), radius=0.145, sides=8, mat_idx=1, cap=True)
        bb.add_tube(tuple(vmid), tuple(vw), radius=0.105, sides=8, mat_idx=0, cap=True)
        bb.add_tube(tuple(vmid - seg.normalized() * 0.14), tuple(vmid + seg.normalized() * 0.14), radius=0.185, sides=10, mat_idx=2, cap=True)

        # Wall anchor bracket (`закладная пластина` + clevis ears + 4 anchor bolt studs)
        p_plate_in = vw - vn * 0.08
        p_plate_out = vw + vn * 0.10
        bb.add_oriented_box(tuple(p_plate_in), tuple(p_plate_out), 0.72, 0.68, mat_idx=2)
        # Anchor clevis ears + pin
        bb.add_box(vw.x - 0.15, vw.x + 0.15, vw.y - 0.15, vw.y + 0.15, vw.z - 0.18, vw.z + 0.18, mat_idx=1)
        bb.add_tube((vw.x, vw.y, vw.z - 0.24), (vw.x, vw.y, vw.z + 0.24), radius=0.055, sides=8, mat_idx=3)
        # 4 corner anchor bolts protruding cleanly
        perp = vn.cross(Vector((0.0, 0.0, 1.0)))
        if perp.length < 1e-4:
            perp = Vector((1.0, 0.0, 0.0))
        perp.normalize()
        for su in (-0.26, +0.26):
            for sz in (-0.22, +0.22):
                bp0 = vw - vn * 0.10 + perp * su + Vector((0.0, 0.0, sz))
                bp1 = vw + vn * 0.16 + perp * su + Vector((0.0, 0.0, sz))
                bb.add_tube(tuple(bp0), tuple(bp1), radius=0.032, sides=6, mat_idx=3, cap=True)

    if is_internal:
        # Internal K-4 braces from 2.55m collar outward to core shaft steel frame / interior core wall
        r_anchor = min(2.75, max(2.15, lg.get_core_inner_radius(z_tie) - 0.35))
        for ang_deg in (33.75, 153.75, 273.75):
            ang = math.radians(ang_deg)
            ux, uy = math.cos(ang), math.sin(ang)
            pc = (cx + ch * ux, cy + ch * uy, z_tie)
            pw = (r_anchor * ux, r_anchor * uy, z_tie)
            _add_telescopic_strut(pc, pw, (-ux, -uy, 0.0))
    else:
        # Exterior cranes K-1..K-3 at r=16.5m braced inward by 3 telescopic struts to the core wall
        phi_c = math.atan2(cy, cx)
        r_core = lg.get_core_radius(z_tie)
        ux, uy = math.cos(phi_c), math.sin(phi_c)
        tx, ty = -uy, ux

        # 1) Central radial strut + 2) Left & Right triangulated diagonal struts
        strut_defs = [
            ((cx - ch * ux, cy - ch * uy, z_tie), phi_c),
            ((cx - ch * ux - 0.95 * tx, cy - ch * uy - 0.95 * ty, z_tie), phi_c - 0.30),
            ((cx - ch * ux + 0.95 * tx, cy - ch * uy + 0.95 * ty, z_tie), phi_c + 0.30),
        ]
        for p_col, ang_w in strut_defs:
            wx, wy = math.cos(ang_w), math.sin(ang_w)
            pw = (r_core * wx, r_core * wy, z_tie)
            _add_telescopic_strut(p_col, pw, (wx, wy, 0.0))

    return bb.build_mesh(f"Mesh_{name}", mat_list)


def _upgrade_cranes(
    master_col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    geo_dict: dict,
    total_frames: int,
) -> tuple[list[dict], list[bpy.types.Object]]:
    col_cranes = lg.get_or_create_collection("Lakhta_Cranes", master_col)
    col_tieins = lg.get_or_create_collection("Lakhta_Crane_TieIns", col_cranes)

    cranes = geo_dict.get("cranes") or []
    if not cranes:
        # Recover from scene if caller passed partial geo_dict
        for idx in range(4):
            prefix = f"Lakhta_Crane_{idx+1}_Liebherr" + ("_Internal" if idx == 3 else "")
            root = bpy.data.objects.get(f"{prefix}_Root")
            if root:
                cranes.append({
                    "root": root,
                    "mast": bpy.data.objects.get(f"{prefix}_Mast"),
                    "slew": bpy.data.objects.get(f"{prefix}_Slew_Deck"),
                    "boom": bpy.data.objects.get(f"{prefix}_Boom"),
                    "hook": bpy.data.objects.get(f"{prefix}_Hook"),
                    "cables": bpy.data.objects.get(f"{prefix}_Hoist_Cables"),
                })
        geo_dict["cranes"] = cranes

    tie_in_objs: list[bpy.types.Object] = []

    for idx, crane in enumerate(cranes):
        if not isinstance(crane, dict):
            continue
        c_root = crane.get("root")
        c_mast = crane.get("mast")
        c_slew = crane.get("slew")
        c_boom = crane.get("boom")
        c_hook = crane.get("hook")
        c_cables = crane.get("cables")
        if not c_root:
            continue

        base_name = c_root.name[:-5] if c_root.name.endswith("_Root") else f"Lakhta_Crane_{idx+1}_Liebherr"
        is_internal = (idx == 3) or ("Internal" in base_name)
        mast_w = 2.00 if is_internal else 2.40
        mast_bot_z = -24.0 if is_internal else -420.0
        mast_top_z = 36.0
        end_frame = 362 if is_internal else 458
        top_z = 372.0 if is_internal else 345.0

        # 1. K-Truss Lattice Mast
        if c_mast:
            _swap_object_mesh(c_mast, _build_crane_mast_mesh(base_name, mats, mast_w, mast_bot_z, mast_top_z))

        # 2. Hydraulic External Climbing Cage (parented to c_root)
        cage_name = f"{base_name}_Climbing_Cage"
        cage_obj = bpy.data.objects.get(cage_name)
        cage_mesh = _build_crane_climbing_cage_mesh(base_name, mats, mast_w)
        if cage_obj:
            _swap_object_mesh(cage_obj, cage_mesh)
        else:
            cage_obj = bpy.data.objects.new(cage_name, cage_mesh)
            col_cranes.objects.link(cage_obj)
        cage_obj.parent = c_root
        cage_obj.location = (0.0, 0.0, 0.0)
        crane["climbing_cage"] = cage_obj

        # 3. Slewing Unit + Cab + Winches + A-Frame + Ballast
        if c_slew:
            _swap_object_mesh(c_slew, _build_crane_slew_deck_mesh(base_name, mats, is_internal))
            c_slew.location = (0.0, 0.0, mast_top_z)

        # 4. 54m Lattice Luffing Boom
        if c_boom:
            _swap_object_mesh(c_boom, _build_crane_boom_mesh(base_name, mats, is_internal))
            c_boom.location = (0.0, 1.2, 0.8)
            c_boom.rotation_euler = (math.radians(58.0), 0.0, 0.0)

        # 5. Dynamic Luffing Pendant Cables (STRETCH_TO from A-frame apex to boom bridle target)
        if c_slew and c_boom:
            af_h = 7.60 if is_internal else 8.80
            tgt_name = f"{base_name}_Bridle_Target"
            tgt_obj = bpy.data.objects.get(tgt_name)
            if not tgt_obj:
                tgt_obj = bpy.data.objects.new(tgt_name, None)
                tgt_obj.empty_display_type = "PLAIN_AXES"
                tgt_obj.empty_display_size = 0.5
                col_cranes.objects.link(tgt_obj)
            tgt_obj.parent = c_boom
            tgt_obj.location = (0.0, 44.0, 1.25)

            pend_name = f"{base_name}_Luffing_Pendants"
            pend_obj = bpy.data.objects.get(pend_name)
            pend_mesh = _build_crane_luffing_pendants_mesh(base_name, mats)
            if pend_obj:
                _swap_object_mesh(pend_obj, pend_mesh)
            else:
                pend_obj = bpy.data.objects.new(pend_name, pend_mesh)
                col_cranes.objects.link(pend_obj)
            pend_obj.parent = c_slew
            pend_obj.location = (0.0, -2.60, af_h)
            for con in list(pend_obj.constraints):
                pend_obj.constraints.remove(con)
            con = pend_obj.constraints.new(type="STRETCH_TO")
            con.target = tgt_obj
            con.rest_length = 1.0
            con.bulge = 0.0
            con.volume = "NO_VOLUME"
            con.keep_axis = "PLANE_Z"
            crane["luffing_pendants"] = pend_obj

        # 6. Hoist Wire Ropes & 4-Sheave Hazard-Striped Hook Block
        if c_cables:
            _swap_object_mesh(c_cables, _build_crane_hoist_cables_mesh(base_name, mats))
        if c_hook:
            _swap_object_mesh(c_hook, _build_crane_hook_mesh(base_name, mats))

        # 7. Tower Tie-In Collars & 3-Strut Telescopic Braces every 25.2m (6 floors)
        # Named `Lakhta_TieIn_Crane_*` (NOT `Lakhta_Crane_*`) so per-tier climb visibility
        # is preserved when `lakhta_animation.py` sweeps `Lakhta_Crane_*`.
        cx, cy = c_root.location.x, c_root.location.y
        tier_floors = list(range(6, 84, 6)) if is_internal else list(range(6, 85, 6))
        crane_ties = []
        for t_idx, fl in enumerate(tier_floors, start=1):
            z_tie = fl * lg.FLOOR_HEIGHT
            t_name = f"Lakhta_TieIn_Crane_{idx+1}_Tier_{t_idx:02d}"
            t_mesh = _build_tie_in_tier_mesh(t_name, mats, cx, cy, z_tie, mast_w, is_internal)
            t_obj = bpy.data.objects.get(t_name)
            if t_obj:
                _swap_object_mesh(t_obj, t_mesh)
            else:
                t_obj = bpy.data.objects.new(t_name, t_mesh)
                col_tieins.objects.link(t_obj)
            t_obj["stage"] = 2 if z_tie <= 189.0 else 3
            t_obj["crane_index"] = idx + 1
            t_obj["tie_elevation"] = z_tie

            # Sync visibility with both slab pour and crane climbing cage passing z_tie
            f_slab = _slab_start_frame(fl)
            f_climb = _frame_crane_reaches_z(max(0.0, z_tie - 18.0), top_z)
            f_on = max(88, min(end_frame - 2, max(f_slab + 2, f_climb)))
            _animate_visibility(t_obj, [(f_on, end_frame)], total_frames)
            crane_ties.append(t_obj)
            tie_in_objs.append(t_obj)
        crane["tie_ins"] = crane_ties

    return cranes, tie_in_objs


# ==============================================================================
# PART 2: PERI ACS SELF-CLIMBING RIG & ARTICULATED 4-ARM CONCRETE PLACING BOOM
# ==============================================================================

def _build_peri_acs_mesh(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """
    High-detail Peri ACS hydraulic self-climbing formwork enclosure & 4-arm concrete placing boom.
    Preserves exact local Z footprint (-7.2m..+4.8m) so `Lakhta_ACS_Formwork_Rig` climb works 100%.
    """
    mat_list = [
        mats["acs_blue"],                  # 0: 4-level ribbed wind-shield weather screens
        mats["peri_acs_red"],              # 1: 16 red hydraulic climbing rails, jacks & concrete placing boom
        mats["cast_aluminum_bracket"],     # 2: wall climbing-cone anchor brackets & tie plates
        mats["catwalk_grating_steel"],     # 3: 4-level galvanized working decks
        mats["brushed_stainless"],         # 4: perimeter handrails & access ladders
        mats["crane_dark"],                # 5: climbing shoes, rubber hose, slewing turret & hoses
        mats["machined_guide_rail_steel"], # 6: chrome hydraulic jack pistons & steel concrete delivery pipe
        mats["histar_primer_steel"],       # 7: horizontal steel perimeter wale girders
    ]
    bb = _BMeshBuilder()

    num_sides = 32
    r_shroud = 13.90
    r_rail = 13.42
    r_core_wall = 13.05
    r_deck_in = 10.65

    # 1. 4 Working Platform Levels (z = -6.8, -3.2, +0.4, +4.0m) with bar-grate decks & handrails
    deck_levels = [-6.8, -3.2, +0.4, +4.0]
    for d_idx, zd in enumerate(deck_levels):
        for s in range(num_sides):
            a0 = s * (2.0 * math.pi / num_sides)
            a1 = (s + 1) * (2.0 * math.pi / num_sides)
            # Deck annular sector
            pts_b = [
                (r_deck_in * math.cos(a0), r_deck_in * math.sin(a0), zd - 0.08),
                (r_shroud * math.cos(a0), r_shroud * math.sin(a0), zd - 0.08),
                (r_shroud * math.cos(a1), r_shroud * math.sin(a1), zd - 0.08),
                (r_deck_in * math.cos(a1), r_deck_in * math.sin(a1), zd - 0.08),
            ]
            pts_t = [(p[0], p[1], zd) for p in pts_b]
            bb.add_face(pts_t, mat_idx=3)
            bb.add_face(list(reversed(pts_b)), mat_idx=7)

            # Outer horizontal steel wale girder backing the weather screen
            bb.add_oriented_box(
                ((r_shroud - 0.14) * math.cos(a0), (r_shroud - 0.14) * math.sin(a0), zd - 0.18),
                ((r_shroud - 0.14) * math.cos(a1), (r_shroud - 0.14) * math.sin(a1), zd - 0.18),
                0.22, 0.24, mat_idx=7,
            )

            # Inner & outer safety guardrails + toe-boards
            for rr in (r_deck_in + 0.05, r_shroud - 0.12):
                if rr == r_shroud - 0.12 and d_idx < len(deck_levels) - 1:
                    continue  # Lower decks enclosed by exterior shroud
                p0 = (rr * math.cos(a0), rr * math.sin(a0))
                p1 = (rr * math.cos(a1), rr * math.sin(a1))
                bb.add_tube((p0[0], p0[1], zd), (p0[0], p0[1], zd + 1.10), radius=0.024, sides=6, mat_idx=4)
                bb.add_tube((p0[0], p0[1], zd + 0.55), (p1[0], p1[1], zd + 0.55), radius=0.022, sides=6, mat_idx=4, cap=False)
                bb.add_tube((p0[0], p0[1], zd + 1.08), (p1[0], p1[1], zd + 1.08), radius=0.026, sides=6, mat_idx=4, cap=False)

    # Inter-level access ladders on 2 opposite sides
    for lad_ang in (math.radians(95.0), math.radians(275.0)):
        lx, ly = 11.45 * math.cos(lad_ang), 11.45 * math.sin(lad_ang)
        tx, ty = -math.sin(lad_ang) * 0.24, math.cos(lad_ang) * 0.24
        for sgn in (-1.0, +1.0):
            bb.add_tube((lx + sgn * tx, ly + sgn * ty, -6.8), (lx + sgn * tx, ly + sgn * ty, +4.05), radius=0.024, sides=6, mat_idx=4)
        for rz in [(-6.5 + k * 0.45) for k in range(24)]:
            bb.add_tube((lx - tx, ly - ty, rz), (lx + tx, ly + ty, rz), radius=0.015, sides=6, mat_idx=4, cap=False)

    # 2. 4-Level Ribbed Protective Blue Weather Screens (z = -7.2 .. +4.8m)
    z_scr_b = -7.2
    z_scr_t = +4.8
    for s in range(num_sides):
        a0 = s * (2.0 * math.pi / num_sides)
        a1 = (s + 1) * (2.0 * math.pi / num_sides)
        # Main exterior protective panel skin (double-faced via slight thickness)
        for t_i, z_lo, z_hi in ((0, -7.2, -3.3), (1, -3.2, +0.3), (2, +0.4, +3.9), (3, +4.0, +4.8)):
            p0_o = (r_shroud * math.cos(a0), r_shroud * math.sin(a0))
            p1_o = (r_shroud * math.cos(a1), r_shroud * math.sin(a1))
            bb.add_oriented_box((p0_o[0], p0_o[1], 0.5 * (z_lo + z_hi)), (p1_o[0], p1_o[1], 0.5 * (z_lo + z_hi)), 0.08, z_hi - z_lo - 0.04, mat_idx=0)
        # 3 crisp vertical corrugated stiffening ribs per panel bay
        for sub in (0.2, 0.5, 0.8):
            am = a0 + sub * (a1 - a0)
            rx, ry = (r_shroud + 0.06) * math.cos(am), (r_shroud + 0.06) * math.sin(am)
            bb.add_box(rx - 0.05, rx + 0.05, ry - 0.05, ry + 0.05, z_scr_b, z_scr_t, mat_idx=0)

    # 3. 16 Red Hydraulic Climbing Rails, Self-Climbing Jacks & Wall Climbing-Cone Anchor Brackets
    num_rails = 16
    for k in range(num_rails):
        ang = k * (2.0 * math.pi / num_rails) + math.radians(11.25)
        ux, uy = math.cos(ang), math.sin(ang)
        tx, ty = -uy, ux

        # Twin-channel red Peri ACS vertical climbing mast rail (z = -8.2 .. +5.2m)
        for side in (-0.11, +0.11):
            rx = r_rail * ux + side * tx
            ry = r_rail * uy + side * ty
            bb.add_box(rx - 0.06, rx + 0.06, ry - 0.06, ry + 0.06, -8.2, +5.2, mat_idx=1)
        # Climbing pawl ladder rungs inside twin channels every 0.45m
        for rz in [(-7.8 + r_i * 0.45) for r_i in range(29)]:
            p0 = (r_rail * ux - 0.11 * tx, r_rail * uy - 0.11 * ty, rz)
            p1 = (r_rail * ux + 0.11 * tx, r_rail * uy + 0.11 * ty, rz)
            bb.add_tube(p0, p1, radius=0.022, sides=6, mat_idx=6, cap=False)

        # Hydraulic 100 kN self-climbing jack cylinder mounted on each rail (z = -2.8 .. +0.8m)
        jx, jy = (r_rail + 0.18) * ux, (r_rail + 0.18) * uy
        bb.add_tube((jx, jy, -2.6), (jx, jy, -0.8), radius=0.095, sides=8, mat_idx=1, cap=True)
        bb.add_tube((jx, jy, -0.8), (jx, jy, +0.65), radius=0.055, sides=8, mat_idx=6, cap=True)
        bb.add_box(jx - 0.16, jx + 0.16, jy - 0.16, jy + 0.16, -2.8, -2.45, mat_idx=5)
        bb.add_box(jx - 0.16, jx + 0.16, jy - 0.16, jy + 0.16, +0.55, +0.85, mat_idx=5)

        # Wall Climbing-Cone Anchor Brackets (`крепления опалубки`) at 3 core-wall tiers
        for z_anc in (-6.2, -2.0, +0.5):
            # Heavy steel climbing shoe gripping rail & wall
            p_wall = (r_core_wall * ux, r_core_wall * uy, z_anc)
            p_rail = ((r_rail + 0.08) * ux, (r_rail + 0.08) * uy, z_anc)
            bb.add_oriented_box(p_wall, p_rail, 0.38, 0.46, mat_idx=5)
            # Bolted circular/square cast-aluminum wall anchor plate & climbing cone embedded in core
            p_cone_in = ((r_core_wall - 0.22) * ux, (r_core_wall - 0.22) * uy, z_anc)
            p_cone_out = ((r_core_wall + 0.10) * ux, (r_core_wall + 0.10) * uy, z_anc)
            bb.add_tube(p_cone_in, p_cone_out, radius=0.14, radius2=0.22, sides=10, mat_idx=2, cap=True)
            # Anchor plate bolt studs
            for sz in (-0.18, +0.18):
                for st in (-0.15, +0.15):
                    bx = (r_core_wall + 0.04) * ux + st * tx
                    by = (r_core_wall + 0.04) * uy + st * ty
                    bb.add_tube((bx - 0.08 * ux, by - 0.08 * uy, z_anc + sz), (bx + 0.09 * ux, by + 0.09 * uy, z_anc + sz), radius=0.022, sides=6, mat_idx=6)

    # 4. Articulated 4-Arm Red Concrete Placing Boom (SW deck r=11.4m, angle=220 deg, clear of K-4 at (0,0)!)
    ang_pb = math.radians(220.0)
    pb_x = 11.40 * math.cos(ang_pb)
    pb_y = 11.40 * math.sin(ang_pb)
    z_pb = 4.0

    # Cross-brace pedestal + octagonal column mast + slewing turret + counterweight box
    for d_ang in (0.0, math.pi * 0.5, math.pi, 1.5 * math.pi):
        ox = pb_x + 1.45 * math.cos(ang_pb + d_ang)
        oy = pb_y + 1.45 * math.sin(ang_pb + d_ang)
        bb.add_oriented_box((pb_x, pb_y, z_pb + 0.14), (ox, oy, z_pb + 0.14), 0.26, 0.26, mat_idx=1)
        bb.add_tube((ox, oy, z_pb), (ox, oy, z_pb + 0.34), radius=0.14, sides=8, mat_idx=5, cap=True)
    bb.add_tube((pb_x, pb_y, z_pb + 0.15), (pb_x, pb_y, z_pb + 3.60), radius=0.38, sides=10, mat_idx=1, cap=True)
    bb.add_tube((pb_x, pb_y, z_pb + 3.60), (pb_x, pb_y, z_pb + 4.35), radius=0.52, sides=12, mat_idx=5, cap=True)

    # Aim boom inward toward core pour zone (direction toward origin + 15 deg)
    aim = Vector((-math.cos(ang_pb + 0.22), -math.sin(ang_pb + 0.22), 0.0)).normalized()
    side_v = Vector((-aim.y, aim.x, 0.0))

    # Rear counterweight & hydraulic pump pack on turret
    p_tur = Vector((pb_x, pb_y, z_pb + 4.35))
    p_cw = p_tur - aim * 2.10
    bb.add_oriented_box(tuple(p_tur), tuple(p_cw), 0.85, 0.85, mat_idx=1)

    # 4 Articulated Red Boom Arms (box girders + knuckle clevises + hydraulic cylinders + delivery pipe)
    p0 = p_tur + Vector((0.0, 0.0, 0.35))
    p1 = p0 + aim * 4.20 + Vector((0.0, 0.0, 6.20))   # Arm 1 (~7.5m rising)
    p2 = p1 + aim * 6.40 + Vector((0.0, 0.0, -0.60))  # Arm 2 (~6.4m reaching across core)
    p3 = p2 + aim * 4.40 + Vector((0.0, 0.0, -3.80))  # Arm 3 (~5.8m angling down)
    p4 = p3 + aim * 1.40 + Vector((0.0, 0.0, -3.60))  # Arm 4 (~3.9m pouring arm)

    arm_joints = [(p0, p1, 0.38), (p1, p2, 0.32), (p2, p3, 0.26), (p3, p4, 0.20)]
    for ja, jb, aw in arm_joints:
        bb.add_oriented_box(tuple(ja), tuple(jb), aw, aw * 1.15, mat_idx=1)
        # Clevis knuckle drum at joint
        bb.add_tube(tuple(jb - side_v * (aw * 0.65)), tuple(jb + side_v * (aw * 0.65)), radius=aw * 0.55, sides=10, mat_idx=5, cap=True)
        # Side Ø125mm steel concrete delivery pipeline clamped alongside arm
        po = side_v * (aw * 0.68) + Vector((0.0, 0.0, 0.08))
        bb.add_tube(tuple(ja + po), tuple(jb + po), radius=0.075, sides=8, mat_idx=6, cap=True)

    # Hydraulic luffing cylinders driving Arms 1, 2, 3
    bb.add_tube(tuple(p0 - aim * 0.5 + Vector((0, 0, -0.4))), tuple(p0 + (p1 - p0) * 0.45), radius=0.11, sides=8, mat_idx=5, cap=True)
    bb.add_tube(tuple(p1 - (p1 - p0) * 0.22), tuple(p1 + (p2 - p1) * 0.35), radius=0.09, sides=8, mat_idx=6, cap=True)
    bb.add_tube(tuple(p2 - (p2 - p1) * 0.20), tuple(p2 + (p3 - p2) * 0.35), radius=0.08, sides=8, mat_idx=6, cap=True)

    # Flexible black rubber end-hose (`хобот`) dropping from Arm 4 tip to pour deck
    p_hose_top = p4 + side_v * 0.14
    p_hose_mid = p_hose_top + Vector((0.0, 0.0, -1.9)) + aim * 0.25
    p_hose_bot = p_hose_mid + Vector((0.0, 0.0, -1.8)) - aim * 0.15
    bb.add_tube(tuple(p_hose_top), tuple(p_hose_mid), radius=0.072, sides=8, mat_idx=5, cap=True)
    bb.add_tube(tuple(p_hose_mid), tuple(p_hose_bot), radius=0.072, sides=8, mat_idx=5, cap=True)

    return bb.build_mesh("Mesh_Lakhta_ACS_Formwork_Rig_Peri", mat_list)


def _upgrade_formwork(
    master_col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    geo_dict: dict,
) -> bpy.types.Object:
    col_core = lg.get_or_create_collection("Lakhta_Core", master_col)
    fw_obj = geo_dict.get("formwork") or bpy.data.objects.get("Lakhta_ACS_Formwork_Rig")
    fw_mesh = _build_peri_acs_mesh(mats)
    if fw_obj:
        _swap_object_mesh(fw_obj, fw_mesh)
    else:
        fw_obj = bpy.data.objects.new("Lakhta_ACS_Formwork_Rig", fw_mesh)
        col_core.objects.link(fw_obj)
    geo_dict["formwork"] = fw_obj
    return fw_obj


# ==============================================================================
# PART 3: CROWN L87-L90 MACHINES (300T PENDULUM TMD + 3 BMU CRANES + CRADLE)
# ==============================================================================

def _petal_radius_at_angle(z: float, ang: float) -> float:
    """Exact 5-petal star envelope radius matching `lakhta_geometry.py`."""
    theta = lg.get_twist_angle(z)
    r_tip, r_val = lg.get_radii(z)
    d_petal = 2.0 * math.pi / 5.0
    rel = ((ang - theta + 0.5 * d_petal) % d_petal) - 0.5 * d_petal
    cos_factor = (math.cos(2.5 * rel)) ** 1.8 if abs(rel) <= 0.5 * d_petal else 0.0
    return r_val + (r_tip - r_val) * cos_factor


def _build_l88_tmd_mesh(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """
    L88 (+371..377m) 300-Ton Pendulum Tuned Mass Damper (TMD):
    - Segmented 8-plate steel pendulum mass (`tmd_mass_gold_steel` + dark bolted clamps)
    - 8 heavy wire-rope hanger cables from overhead L88 suspension ring truss
    - 4 inclined hydraulic viscous dampers anchored to floor reaction pedestals
    """
    mat_list = [
        mats["tmd_mass_gold_steel"],       # 0: 300-ton segmented steel pendulum plates
        mats["hall_rigging_steel"],        # 1: overhead suspension truss, clamping rings & base pedestals
        mats["machined_guide_rail_steel"], # 2: 8 wire-rope hangers, tie bolts & chrome damper piston rods
        mats["peri_acs_red"],              # 3: 4 hydraulic viscous damper cylinder housings
        mats["catwalk_grating_steel"],     # 4: lower inspection ring platform
        mats["brushed_stainless"],         # 5: safety guardrails
        mats["liebherr_hazard_stripe"],    # 6: bumper safety ring around TMD mass
    ]
    bb = _BMeshBuilder()

    z_sus = 376.45      # Overhead suspension ring elevation (clear beneath L88 beams at 376.6..377.35m)
    z_top_mass = 373.95 # Top of segmented TMD mass
    z_bot_mass = 371.55 # Bottom of segmented TMD mass
    z_floor = 370.75    # Damper pedestal reaction floor ring

    # 1. Overhead Suspension Ring Girder & 10 Radial Tie Struts into L88 Perimeter Ring
    r_sus = 2.55
    r_outer_ring = 4.25
    n_h = 8
    for i in range(n_h):
        a0 = i * (2.0 * math.pi / n_h)
        a1 = (i + 1) * (2.0 * math.pi / n_h)
        bb.add_oriented_box((r_sus * math.cos(a0), r_sus * math.sin(a0), z_sus + 0.18),
                            (r_sus * math.cos(a1), r_sus * math.sin(a1), z_sus + 0.18), 0.34, 0.42, mat_idx=1)
        bb.add_oriented_box((r_outer_ring * math.cos(a0), r_outer_ring * math.sin(a0), z_sus + 0.18),
                            (r_outer_ring * math.cos(a1), r_outer_ring * math.sin(a1), z_sus + 0.18), 0.30, 0.38, mat_idx=1)
        bb.add_oriented_box((r_sus * math.cos(a0), r_sus * math.sin(a0), z_sus + 0.18),
                            (r_outer_ring * math.cos(a0), r_outer_ring * math.sin(a0), z_sus + 0.18), 0.26, 0.36, mat_idx=1)

    # 2. Segmented 300-Ton Steel Pendulum Mass (8 stacked octagonal/16-sided steel mass plates)
    n_plates = 8
    plate_h = 0.24
    plate_gap = 0.045
    r_mass = 2.28
    for p_i in range(n_plates):
        pz0 = z_bot_mass + 0.12 + p_i * (plate_h + plate_gap)
        pz1 = pz0 + plate_h
        bb.add_tube((0.0, 0.0, pz0), (0.0, 0.0, pz1), radius=r_mass, sides=16, mat_idx=0, cap=True)
        if p_i < n_plates - 1:
            bb.add_tube((0.0, 0.0, pz1), (0.0, 0.0, pz1 + plate_gap), radius=r_mass - 0.06, sides=16, mat_idx=1, cap=False)

    # Top & bottom heavy dark clamping rings + hazard-striped mid bumper ring + 16 perimeter tension tie-bolts
    bb.add_tube((0.0, 0.0, z_bot_mass), (0.0, 0.0, z_bot_mass + 0.12), radius=r_mass + 0.08, sides=16, mat_idx=1, cap=True)
    bb.add_tube((0.0, 0.0, z_top_mass - 0.12), (0.0, 0.0, z_top_mass), radius=r_mass + 0.08, sides=16, mat_idx=1, cap=True)
    bb.add_tube((0.0, 0.0, 0.5 * (z_bot_mass + z_top_mass) - 0.16), (0.0, 0.0, 0.5 * (z_bot_mass + z_top_mass) + 0.16),
                radius=r_mass + 0.05, sides=16, mat_idx=6, cap=False)

    for b_i in range(16):
        ba = b_i * (2.0 * math.pi / 16.0)
        bx, by = (r_mass + 0.02) * math.cos(ba), (r_mass + 0.02) * math.sin(ba)
        bb.add_tube((bx, by, z_bot_mass - 0.06), (bx, by, z_top_mass + 0.06), radius=0.042, sides=6, mat_idx=2, cap=True)

    # 3. 8 Heavy Steel Wire-Rope Hanger Cables + Upper & Lower Gimbal Clevises
    r_lug = 2.08
    for i in range(n_h):
        ang = i * (2.0 * math.pi / n_h) + (math.pi / n_h)
        p_up = (r_sus * math.cos(ang), r_sus * math.sin(ang), z_sus)
        p_dn = (r_lug * math.cos(ang), r_lug * math.sin(ang), z_top_mass + 0.08)
        bb.add_tube(p_up, p_dn, radius=0.052, sides=8, mat_idx=2, cap=True)
        # Upper & lower clevis shackle blocks
        bb.add_box(p_up[0] - 0.14, p_up[0] + 0.14, p_up[1] - 0.14, p_up[1] + 0.14, p_up[2] - 0.12, p_up[2] + 0.16, mat_idx=1)
        bb.add_box(p_dn[0] - 0.14, p_dn[0] + 0.14, p_dn[1] - 0.14, p_dn[1] + 0.14, p_dn[2] - 0.14, p_dn[2] + 0.12, mat_idx=1)

    # 4. Lower Inspection Reaction Ring Platform & 4 Inclined Hydraulic Viscous Dampers
    r_cat_in, r_cat_out = 3.25, 4.30
    for i in range(12):
        a0 = i * (2.0 * math.pi / 12.0)
        a1 = (i + 1) * (2.0 * math.pi / 12.0)
        bb.add_face([
            (r_cat_in * math.cos(a0), r_cat_in * math.sin(a0), z_floor),
            (r_cat_out * math.cos(a0), r_cat_out * math.sin(a0), z_floor),
            (r_cat_out * math.cos(a1), r_cat_out * math.sin(a1), z_floor),
            (r_cat_in * math.cos(a1), r_cat_in * math.sin(a1), z_floor),
        ], mat_idx=4)
        bb.add_oriented_box((0.5 * (r_cat_in + r_cat_out) * math.cos(a0), 0.5 * (r_cat_in + r_cat_out) * math.sin(a0), z_floor - 0.16),
                            (0.5 * (r_cat_in + r_cat_out) * math.cos(a1), 0.5 * (r_cat_in + r_cat_out) * math.sin(a1), z_floor - 0.16),
                            r_cat_out - r_cat_in, 0.28, mat_idx=1)
        # Inner safety guardrail
        q0 = (r_cat_in * math.cos(a0), r_cat_in * math.sin(a0))
        q1 = (r_cat_in * math.cos(a1), r_cat_in * math.sin(a1))
        bb.add_tube((q0[0], q0[1], z_floor), (q0[0], q0[1], z_floor + 1.05), radius=0.022, sides=6, mat_idx=5)
        bb.add_tube((q0[0], q0[1], z_floor + 1.02), (q1[0], q1[1], z_floor + 1.02), radius=0.024, sides=6, mat_idx=5, cap=False)

    for d_k in range(4):
        da = math.radians(45.0 + d_k * 90.0)
        p_base = Vector((4.05 * math.cos(da), 4.05 * math.sin(da), z_floor + 0.18))
        p_mass = Vector((2.28 * math.cos(da), 2.28 * math.sin(da), z_bot_mass + 0.35))
        p_mid = p_base.lerp(p_mass, 0.56)

        # Anchor pedestal block + damper clevis
        bb.add_box(p_base.x - 0.24, p_base.x + 0.24, p_base.y - 0.24, p_base.y + 0.24, z_floor - 0.05, p_base.z + 0.12, mat_idx=1)
        bb.add_box(p_mass.x - 0.18, p_mass.x + 0.18, p_mass.y - 0.18, p_mass.y + 0.18, p_mass.z - 0.16, p_mass.z + 0.16, mat_idx=1)
        # Red hydraulic viscous damper cylinder + bright chrome piston rod
        bb.add_tube(tuple(p_base), tuple(p_mid), radius=0.145, sides=10, mat_idx=3, cap=True)
        bb.add_tube(tuple(p_mid), tuple(p_mass), radius=0.082, sides=10, mat_idx=2, cap=True)

    return bb.build_mesh("Mesh_Lakhta_L88_TMD_300T", mat_list)


def _build_crown_bmu_cranes_mesh(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """
    L87-L90 3 Permanent Rooftop BMU (СОФ) Facade Cranes on circular twin-rail ring tracks:
    - Upper L89-L90 twin-rail circular track (z=377.45m, r=3.15..4.15m) + BMU-1 (deployed SW k=2) & BMU-2 (stowed E k=4)
    - Lower L87 twin-rail circular track (z=361.22m, r=5.45..6.35m) + BMU-3 (stowed S k=3)
    """
    mat_list = [
        mats["hall_rigging_steel"],        # 0: twin circular I-rails, bogie frames, slewing turrets
        mats["machined_guide_rail_steel"], # 1: rail crown wear strips, hydraulic chrome rams, wire ropes
        mats["peri_acs_red"],              # 2: BMU crane counterweight housings & safety markings
        mats["cast_aluminum_bracket"],     # 3: 3-stage telescoping aluminum/steel box booms
        mats["crane_dark"],                # 4: wheels, winch drums, jib sheaves, deployment hatch collar
        mats["brushed_stainless"],         # 5: guardrails & safety grab bars
    ]
    bb = _BMeshBuilder()

    def _add_twin_rail_ring(z_base: float, r_in: float, r_out: float, n_seg: int = 32):
        for s in range(n_seg):
            a0 = s * (2.0 * math.pi / n_seg)
            a1 = (s + 1) * (2.0 * math.pi / n_seg)
            for rr in (r_in, r_out):
                p0 = (rr * math.cos(a0), rr * math.sin(a0))
                p1 = (rr * math.cos(a1), rr * math.sin(a1))
                bb.add_oriented_box((p0[0], p0[1], z_base + 0.14), (p1[0], p1[1], z_base + 0.14), 0.16, 0.24, mat_idx=0)
                bb.add_oriented_box((p0[0], p0[1], z_base + 0.28), (p1[0], p1[1], z_base + 0.28), 0.08, 0.05, mat_idx=1)
            # Radial sleeper tie beam every 2 segments
            if s % 2 == 0:
                bb.add_oriented_box(((r_in - 0.14) * math.cos(a0), (r_in - 0.14) * math.sin(a0), z_base + 0.04),
                                    ((r_out + 0.14) * math.cos(a0), (r_out + 0.14) * math.sin(a0), z_base + 0.04), 0.16, 0.08, mat_idx=0)
            # Conductor power busbar rail inside inner rail
            rc = r_in - 0.16
            bb.add_oriented_box((rc * math.cos(a0), rc * math.sin(a0), z_base + 0.12),
                                (rc * math.cos(a1), rc * math.sin(a1), z_base + 0.12), 0.05, 0.08, mat_idx=2)

    def _add_bmu_unit(z_rail_top: float, r_in: float, r_out: float, ang: float, deployed_tip_r: float | None):
        r_mid = 0.5 * (r_in + r_out)
        ux, uy = math.cos(ang), math.sin(ang)
        tx, ty = -uy, ux

        # 4 rail wheels + wheeled bogie frame spanning r_in..r_out
        for rr in (r_in, r_out):
            for st in (-0.65, +0.65):
                wx = rr * ux + st * tx
                wy = rr * uy + st * ty
                bb.add_tube((wx - 0.10 * ux, wy - 0.10 * uy, z_rail_top + 0.14),
                            (wx + 0.10 * ux, wy + 0.10 * uy, z_rail_top + 0.14), radius=0.14, sides=10, mat_idx=4, cap=True)
        # Bogie crossbeams & central turntable deck
        for st in (-0.65, +0.65):
            bb.add_oriented_box(((r_in - 0.12) * ux + st * tx, (r_in - 0.12) * uy + st * ty, z_rail_top + 0.30),
                                ((r_out + 0.12) * ux + st * tx, (r_out + 0.12) * uy + st * ty, z_rail_top + 0.30), 0.24, 0.24, mat_idx=0)
        bb.add_oriented_box((r_mid * ux - 0.80 * tx, r_mid * uy - 0.80 * ty, z_rail_top + 0.42),
                            (r_mid * ux + 0.80 * tx, r_mid * uy + 0.80 * ty, z_rail_top + 0.42), 1.15, 0.30, mat_idx=0)

        # Slewing turret & red machinery/counterweight housing
        tur_c = Vector((r_mid * ux, r_mid * uy, z_rail_top + 0.57))
        bb.add_tube(tuple(tur_c), tuple(tur_c + Vector((0, 0, 0.38))), radius=0.58, sides=14, mat_idx=4, cap=True)
        p_house_f = tur_c + Vector((0.35 * ux, 0.35 * uy, 0.82))
        p_house_b = tur_c - Vector((1.25 * ux, 1.25 * uy, -0.82))
        bb.add_oriented_box(tuple(p_house_b), tuple(p_house_f), 1.05, 0.92, mat_idx=2)

        # 3-Stage Telescoping Boom
        p_piv = tur_c + Vector((0.20 * ux, 0.20 * uy, 1.18))
        if deployed_tip_r is not None:
            # Extended telescoping boom reaching out over wing tip + upward luff
            reach = deployed_tip_r - r_mid
            p_tip = p_piv + Vector((reach * ux, reach * uy, 2.35))
            p_s1 = p_piv.lerp(p_tip, 0.38)
            p_s2 = p_piv.lerp(p_tip, 0.72)
            bb.add_oriented_box(tuple(p_piv), tuple(p_s1), 0.36, 0.42, mat_idx=3)
            bb.add_oriented_box(tuple(p_s1), tuple(p_s2), 0.28, 0.34, mat_idx=3)
            bb.add_oriented_box(tuple(p_s2), tuple(p_tip), 0.20, 0.26, mat_idx=3)
            # Hydraulic luffing ram
            bb.add_tube(tuple(tur_c + Vector((0.45 * ux, 0.45 * uy, 0.35))), tuple(p_piv.lerp(p_s1, 0.65)), radius=0.085, sides=8, mat_idx=1, cap=True)
            # Boom-head jib spreader & dual hoist sheaves
            bb.add_oriented_box((p_tip.x - 0.45 * tx, p_tip.y - 0.45 * ty, p_tip.z),
                                (p_tip.x + 0.45 * tx, p_tip.y + 0.45 * ty, p_tip.z), 0.22, 0.22, mat_idx=4)
            # Deployment louver portal collar framing where boom exits facade
            r_skin = _petal_radius_at_angle(p_piv.z + 1.4, ang)
            p_skin = Vector((r_skin * ux, r_skin * uy, p_piv.z + (p_tip.z - p_piv.z) * ((r_skin - r_mid) / max(1.0, reach))))
            bb.add_oriented_box((p_skin.x - 0.65 * tx, p_skin.y - 0.65 * ty, p_skin.z - 0.55),
                                (p_skin.x + 0.65 * tx, p_skin.y + 0.65 * ty, p_skin.z - 0.55), 0.24, 0.18, mat_idx=4)
            bb.add_oriented_box((p_skin.x - 0.65 * tx, p_skin.y - 0.65 * ty, p_skin.z + 0.55),
                                (p_skin.x + 0.65 * tx, p_skin.y + 0.65 * ty, p_skin.z + 0.55), 0.24, 0.18, mat_idx=4)

            # Twin vertical hoist wire ropes dropping to exterior BMU cradle at z = 354.85m
            z_cradle_top = 354.85
            phi_cradle = lg.get_twist_angle(354.2) + 2.0 * (2.0 * math.pi / 5.0)
            r_tip_c, _ = lg.get_radii(354.2)
            r_cradle = r_tip_c + 0.65
            ux_c, uy_c = math.cos(phi_cradle), math.sin(phi_cradle)
            tx_c, ty_c = -uy_c, ux_c
            for sgn_c in (-0.42, +0.42):
                p_top_r = (p_tip.x + sgn_c * tx, p_tip.y + sgn_c * ty, p_tip.z - 0.08)
                p_bot_r = (r_cradle * ux_c + sgn_c * tx_c, r_cradle * uy_c + sgn_c * ty_c, z_cradle_top)
                bb.add_tube(p_top_r, p_bot_r, radius=0.018, sides=6, mat_idx=1, cap=True)
        else:
            # Stowed 3-stage retracted telescoping boom parked safely inside wing envelope
            r_tip_st, _ = lg.get_radii(p_piv.z + 0.8)
            reach = max(1.6, min(2.4, r_tip_st - 1.55 - r_mid))
            p_tip = p_piv + Vector((reach * ux, reach * uy, 0.85))
            p_s1 = p_piv.lerp(p_tip, 0.55)
            bb.add_oriented_box(tuple(p_piv), tuple(p_s1), 0.34, 0.38, mat_idx=3)
            bb.add_oriented_box(tuple(p_s1), tuple(p_tip), 0.24, 0.28, mat_idx=3)
            bb.add_tube(tuple(tur_c + Vector((0.40 * ux, 0.40 * uy, 0.35))), tuple(p_piv.lerp(p_s1, 0.65)), radius=0.075, sides=8, mat_idx=1, cap=True)

    # 1. Upper L89-L90 Twin-Rail Circular Track (z=377.45m, r=3.15..4.15m) + BMU-1 (k=2 SW) & BMU-2 (k=4 E)
    z_l89 = lg.L88_ELEVATION + 0.10  # 377.45m
    _add_twin_rail_ring(z_l89, r_in=3.15, r_out=4.15, n_seg=32)

    th_l89 = lg.get_twist_angle(z_l89)
    # BMU-1 deployed out over Wing k=2 (SW, clear of existing stowed bogie at k=0 in lakhta_interior.py!)
    ang_bmu1 = th_l89 + 2.0 * (2.0 * math.pi / 5.0)
    r_tip_89, _ = lg.get_radii(378.5)
    _add_bmu_unit(z_l89 + 0.30, 3.15, 4.15, ang_bmu1, deployed_tip_r=r_tip_89 + 0.65)

    # BMU-2 stowed on L89 ring track at Wing k=4 (East)
    ang_bmu2 = th_l89 + 4.0 * (2.0 * math.pi / 5.0)
    _add_bmu_unit(z_l89 + 0.30, 3.15, 4.15, ang_bmu2, deployed_tip_r=None)

    # 2. Lower L87 Twin-Rail Circular Track (z=361.22m, r=5.45..6.35m) + BMU-3 (stowed at Wing k=3 South)
    z_l87 = lg.NUM_FLOORS * lg.FLOOR_HEIGHT + 0.02  # 361.22m
    _add_twin_rail_ring(z_l87, r_in=5.45, r_out=6.35, n_seg=36)
    ang_bmu3 = lg.get_twist_angle(z_l87 + 0.5) + 3.0 * (2.0 * math.pi / 5.0)
    _add_bmu_unit(z_l87 + 0.30, 5.45, 6.35, ang_bmu3, deployed_tip_r=None)

    return bb.build_mesh("Mesh_Lakhta_Crown_BMU_Cranes", mat_list)


def _build_bmu_exterior_cradle_mesh(mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
    """
    Exterior suspended BMU gondola cradle on Wing k=2 (z=353.5..354.85m)
    engaged directly on the twin vertical facade BMU guide rails (`bmu_off = +/- 0.36`)
    via 4 articulated wind-restraint guide arms & cylindrical wind-restraint pins.
    """
    mat_list = [
        mats["cast_aluminum_bracket"],     # 0: gondola deck frame & wind-restraint arms
        mats["brushed_stainless"],         # 1: tubular safety basket guardrails
        mats["catwalk_grating_steel"],     # 2: non-slip floor grating
        mats["liebherr_hazard_stripe"],    # 3: lower facade safety bumper & warning trim
        mats["machined_guide_rail_steel"], # 4: 4 cylindrical wind-restraint pins clasping guide rails
        mats["crane_dark"],                # 5: twin electric traction hoists & guide rollers
    ]
    bb = _BMeshBuilder()

    z_mid = 354.20
    z_fl = 353.55
    z_top = 354.85
    phi = lg.get_twist_angle(z_mid) + 2.0 * (2.0 * math.pi / 5.0)
    r_tip, _ = lg.get_radii(z_mid)
    ux, uy = math.cos(phi), math.sin(phi)
    tx, ty = -uy, ux

    # Cradle center sits at r_tip + 0.65m (cleanly outside wing tip pocket)
    r_c = r_tip + 0.65
    cx, cy = r_c * ux, r_c * uy
    half_w = 0.96  # 1.92m tangential width
    half_d = 0.42  # 0.84m radial depth

    def _pt(dr: float, dt: float, zz: float) -> tuple[float, float, float]:
        return (cx + dr * ux + dt * tx, cy + dr * uy + dt * ty, zz)

    # Basket floor tray, kickplate & hazard bumper
    bb.add_oriented_box(_pt(0.0, -half_w, z_fl), _pt(0.0, +half_w, z_fl), half_d * 2.0, 0.10, mat_idx=2, up_hint=(0, 0, 1))
    bb.add_oriented_box(_pt(-half_d, -half_w, z_fl + 0.10), _pt(-half_d, +half_w, z_fl + 0.10), 0.12, 0.18, mat_idx=3)
    # 4 corner posts + mid-rails + top guardrails
    for dr in (-half_d, +half_d):
        for dt in (-half_w, +half_w):
            bb.add_tube(_pt(dr, dt, z_fl), _pt(dr, dt, z_top), radius=0.028, sides=6, mat_idx=1)
    for rz in (z_fl + 0.58, z_top - 0.04):
        c_pts = [_pt(-half_d, -half_w, rz), _pt(+half_d, -half_w, rz), _pt(+half_d, +half_w, rz), _pt(-half_d, +half_w, rz)]
        for i in range(4):
            bb.add_tube(c_pts[i], c_pts[(i + 1) % 4], radius=0.025, sides=6, mat_idx=1, cap=False)

    # Top hoist bridle bar & twin electric traction hoists
    for dt in (-0.42, +0.42):
        bb.add_oriented_box(_pt(-half_d, dt, z_top), _pt(+half_d, dt, z_top), 0.10, 0.12, mat_idx=0)
        bb.add_tube(_pt(0.0, dt, z_top - 0.25), _pt(0.0, dt, z_top + 0.08), radius=0.11, sides=8, mat_idx=5, cap=True)

    # 4 Articulated Wind-Restraint Guide Arms & Cylindrical Pins clasping Wing k=2 BMU rails!
    # Exact rail coordinates from `lakhta_geometry.py` lines 696-709:
    # r_rail = r_tip(z) + 0.08, lateral offset b_sc = max(0.35, min(1.0, r_tip(z)/28.0)) * (+/-0.36)
    for z_pin in (z_fl + 0.18, z_top - 0.18):
        phi_z = lg.get_twist_angle(z_pin) + 2.0 * (2.0 * math.pi / 5.0)
        rt_z, _ = lg.get_radii(z_pin)
        ux_z, uy_z = math.cos(phi_z), math.sin(phi_z)
        tx_z, ty_z = -uy_z, ux_z
        scale_z = max(0.35, min(1.0, rt_z / 28.0))
        for bmu_off in (-0.36, +0.36):
            b_sc = scale_z * bmu_off
            # Rail center
            rx_pin = (rt_z + 0.08) * ux_z + b_sc * tx_z
            ry_pin = (rt_z + 0.08) * uy_z + b_sc * ty_z
            # Arm root on cradle inner face
            ax_cr = (r_c - half_d) * ux + b_sc * tx
            ay_cr = (r_c - half_d) * uy + b_sc * ty
            bb.add_oriented_box((ax_cr, ay_cr, z_pin), (rx_pin, ry_pin, z_pin), 0.075, 0.085, mat_idx=0)
            # Vertical cylindrical wind-restraint guide pin + C-shoe clasping the vertical BMU rail!
            bb.add_tube((rx_pin, ry_pin, z_pin - 0.12), (rx_pin, ry_pin, z_pin + 0.12), radius=0.048, sides=10, mat_idx=4, cap=True)
            bb.add_box(rx_pin - 0.06, rx_pin + 0.06, ry_pin - 0.06, ry_pin + 0.06, z_pin - 0.07, z_pin + 0.07, mat_idx=5)

    return bb.build_mesh("Mesh_Lakhta_Crown_BMU_Exterior_Cradle", mat_list)


def _build_crown_machines(
    master_col: bpy.types.Collection,
    mats: dict[str, bpy.types.Material],
    total_frames: int,
) -> dict[str, bpy.types.Object]:
    col_crown = lg.get_or_create_collection("Lakhta_Crown_Machines", master_col)

    def _upsert(name: str, mesh: bpy.types.Mesh, stage: int) -> bpy.types.Object:
        obj = bpy.data.objects.get(name)
        if obj:
            _swap_object_mesh(obj, mesh)
        else:
            obj = bpy.data.objects.new(name, mesh)
            col_crown.objects.link(obj)
        obj["stage"] = stage
        _animate_visibility(obj, [(362, total_frames)], total_frames)
        return obj

    tmd_obj = _upsert("Lakhta_L88_TMD_300T", _build_l88_tmd_mesh(mats), stage=4)
    bmu_obj = _upsert("Lakhta_Crown_BMU_Cranes", _build_crown_bmu_cranes_mesh(mats), stage=4)
    cradle_obj = _upsert("Lakhta_Crown_BMU_Exterior_Cradle", _build_bmu_exterior_cradle_mesh(mats), stage=4)
    return {"tmd": tmd_obj, "bmu_cranes": bmu_obj, "bmu_cradle": cradle_obj}


# ==============================================================================
# PUBLIC ENTRY POINT
# ==============================================================================

def build_cranes_rig_and_crown_machines(
    master_col: bpy.types.Collection | None,
    materials_dict: dict | None,
    geo_dict: dict | None,
) -> dict:
    """
    Upgrades `geo_dict["cranes"]` (4 Liebherr climbing cranes + tie-in collars/braces),
    upgrades `geo_dict["formwork"]` (Peri ACS rig + 4-arm concrete placing boom), and
    builds Crown L87-L90 machines (L88 300-Ton Pendulum TMD + 3 BMU Cranes + exterior cradle).
    """
    if master_col is None:
        master_col = lg.get_or_create_collection("Lakhta_Center_Master")
    if geo_dict is None:
        geo_dict = {}

    total_frames = _resolve_total_frames()
    mats = _resolve_material_palette(materials_dict)

    cranes, tie_ins = _upgrade_cranes(master_col, mats, geo_dict, total_frames)
    formwork_obj = _upgrade_formwork(master_col, mats, geo_dict)
    crown = _build_crown_machines(master_col, mats, total_frames)

    print(
        f"[lakhta_cranes_and_rig] Upgraded {len(cranes)} Liebherr cranes ({len(tie_ins)} tie-in tiers), "
        f"Peri ACS + 4-arm boom ({formwork_obj.name}), L88 300T TMD ({crown['tmd'].name}), "
        f"and Crown BMU cranes + cradle."
    )

    return {
        "cranes": cranes,
        "tie_ins": tie_ins,
        "formwork": formwork_obj,
        "tmd": crown["tmd"],
        "bmu_cranes": crown["bmu_cranes"],
        "bmu_cradle": crown["bmu_cradle"],
    }


if __name__ == "__main__":
    import lakhta_materials
    _mats = lakhta_materials.create_all_materials()
    _geo = lg.build_lakhta_geometry(_mats)
    _res = build_cranes_rig_and_crown_machines(_geo.get("master_collection"), _mats, _geo)
    print(f"Standalone build OK: {len(_res['cranes'])} cranes, {len(_res['tie_ins'])} tie-ins, TMD={_res['tmd'].name}")
