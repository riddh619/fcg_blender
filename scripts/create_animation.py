"""Build the 7-act presentation animation scene for The Waste Cube (MP4 export ready)."""

import bpy
from mathutils import Vector
from .common import (
    COLORS,
    add_rounded_card,
    add_text,
    configure_scene_render,
    create_camera,
    get_or_create_collection,
    link_exclusively,
    load_dataset,
    make_flat_material,
    normalize_product,
    parent_cube_to_pivot,
    setup_studio_lighting,
)
from .create_2d_chart import build_2d_chart_group
from .create_axes import build_axes
from .create_grid import build_grid
from .create_sku_markers import build_sku_markers
from .create_waste_cube import build_waste_cube


def _kf_loc(obj, frame, loc):
    obj.location = Vector(loc)
    obj.keyframe_insert(data_path="location", frame=frame)


def _kf_scale(obj, frame, scale):
    if isinstance(scale, (int, float)):
        obj.scale = (scale, scale, scale)
    else:
        obj.scale = scale
    obj.keyframe_insert(data_path="scale", frame=frame)


def _kf_rot(obj, frame, rot):
    obj.rotation_euler = rot
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def _kf_visibility(obj, frame_ranges):
    """Toggle hide_render / hide_viewport cleanly on obj AND all descendants."""
    scene_start, scene_end = 1, 600
    events = {scene_start: True}
    for s, e in frame_ranges:
        if s > scene_start:
            events[s - 1] = True
        events[s] = False
        if e < scene_end:
            events[e] = False
            events[e + 1] = True

    targets = [obj] + list(obj.children_recursive)
    for target in targets:
        for fr in sorted(events.keys()):
            hidden = events[fr]
            target.hide_viewport = hidden
            target.hide_render = hidden
            target.keyframe_insert(data_path="hide_viewport", frame=fr)
            target.keyframe_insert(data_path="hide_render", frame=fr)


def _kf_visibility_single(obj, frame_ranges):
    """Toggle hide_render / hide_viewport only on a single object (no recursion)."""
    scene_start, scene_end = 1, 600
    events = {scene_start: True}
    for s, e in frame_ranges:
        if s > scene_start:
            events[s - 1] = True
        events[s] = False
        if e < scene_end:
            events[e] = False
            events[e + 1] = True
    for fr in sorted(events.keys()):
        hidden = events[fr]
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert(data_path="hide_viewport", frame=fr)
        obj.keyframe_insert(data_path="hide_render", frame=fr)


def _build_overlay_card(col, name, title, body, badge="", center=(0, -3.2, 0), width=5.6, height=2.6, mat_title=None, mat_muted=None, mat_bg=None, mat_border=None, mat_badge=None):
    root = bpy.data.objects.new(name, None)
    root.location = Vector(center)
    link_exclusively(root, col)

    b = add_rounded_card(col, f"{name}_Border", width + 0.04, height + 0.04, (0, 0.02, 0), mat_border, rotation_euler=(1.5707963, 0, 0), radius=0.08)
    c = add_rounded_card(col, f"{name}_BG", width, height, (0, 0.01, 0), mat_bg, rotation_euler=(1.5707963, 0, 0), radius=0.07)
    t = add_text(col, f"{name}_Title", title, (0, -0.02, height * (0.04 if height < 1.2 else 0.20)), size=0.145 if height < 1.2 else 0.22, mat=mat_title, font_style="bold", rotation_euler=(1.5707963, 0, 0), align_x="CENTER", space_line=1.22)
    d = add_text(col, f"{name}_Body", body, (0, -0.02, -height * (0.28 if height < 1.2 else 0.14)), size=0.098 if height < 1.2 else 0.115, mat=mat_muted, rotation_euler=(1.5707963, 0, 0), align_x="CENTER", space_line=1.42)
    for o in (b, c, t, d):
        o.parent = root

    # Adjust S5 card inner spacing slightly if height < 1.2
    pass

    if badge:
        bt = add_text(col, f"{name}_Badge", badge, (0, -0.02, height * 0.37), size=0.088 if height < 1.2 else 0.095, mat=mat_badge, font_style="bold", rotation_euler=(1.5707963, 0, 0), align_x="CENTER")
        bt.parent = root
    return root


def _parent_prefix_to_pivot(scene, prefix, pivot):
    for o in list(scene.objects):
        if o.name.startswith(prefix) and o is not pivot and o.parent is None:
            wm = o.matrix_world.copy()
            o.parent = pivot
            o.matrix_parent_inverse = pivot.matrix_world.inverted()
            o.matrix_world = wm


def build_animation_scene(scene_name="Animation_Presentation"):
    """Build the complete 7-scene presentation animation (600 frames @ 24 fps = 25s)."""
    if scene_name in bpy.data.scenes:
        scene = bpy.data.scenes[scene_name]
    else:
        scene = bpy.data.scenes.new(scene_name)

    prev_scene = bpy.context.window.scene
    bpy.context.window.scene = scene

    configure_scene_render(scene, width=1280, height=720, samples=16)
    scene.frame_start = 1
    scene.frame_end = 600
    scene.render.fps = 24

    root_col = get_or_create_collection(scene, "Anim_Root")
    setup_studio_lighting(scene, root_col, target=(0.0, 0.0, 0.0))

    cam = create_camera(
        scene, root_col, "Anim_Camera",
        location=(0.0, -7.2, 0.0), target=(0.0, 0.0, 0.0),
        ortho_scale=6.8,
    )
    scene.camera = cam

    mat_ink = make_flat_material("ANIM_Mat_Ink", COLORS["ink"])
    mat_muted = make_flat_material("ANIM_Mat_Muted", COLORS["ink_muted"])
    mat_bg = make_flat_material("ANIM_Mat_BG", COLORS["panel_bg"])
    mat_border = make_flat_material("ANIM_Mat_Border", COLORS["panel_border"])
    mat_teal = make_flat_material("ANIM_Mat_Teal", COLORS["research_badge"])
    mat_amber = make_flat_material("ANIM_Mat_Amber", COLORS["demo_badge"])

    # --- SCENE 1 (1-75): INTRODUCTION ---
    intro_card = _build_overlay_card(
        root_col, "ANIM_S1_Intro",
        "THE WASTE CUBE\n3D Inventory-State Visualization",
        "Reframing retail waste management from a 2D bar chart (Episode 499)\nto a normalized unit cube: Stock (X), Expiry Safety (Y), and Waste (Z).\n\nReference: Nigam, Mathew, Maity & Pathrose",
        badge="COLLEGE RESEARCH PROJECT PRESENTATION",
        center=(0.0, -2.0, 0.0), width=5.9, height=2.95,
        mat_title=mat_ink, mat_muted=mat_muted, mat_bg=mat_bg, mat_border=mat_border, mat_badge=mat_teal,
    )
    _kf_visibility(intro_card, [(1, 75)])
    _kf_scale(intro_card, 1, 0.94)
    _kf_scale(intro_card, 18, 1.0)
    _kf_scale(intro_card, 75, 1.0)

    # --- SHARED 3D WASTE CUBE FOR SCENES 2, 3, 4, 5, 6 ---
    cube_col = get_or_create_collection(scene, "ANIM_Cube_Group", root_col)
    build_waste_cube(scene, parent_col=cube_col, face_camera=cam, include_na_rail=False, prefix="ANIMC")
    grid_col = build_grid(scene, parent_col=cube_col, steps=5, prefix="ANIMC")
    axes_info = build_axes(scene, parent_col=cube_col, face_camera=cam, prefix="ANIMC", steps=5, include_ticks=True)
    sku_info = build_sku_markers(scene, parent_col=cube_col, face_camera=cam, mode_id="demo", selected_id="B", prefix="ANIMC")

    pivot = bpy.data.objects.new("ANIMC_Pivot", None)
    cube_col.objects.link(pivot)
    parent_cube_to_pivot(scene, "ANIMC_", pivot)

    # Cube visible from Act 2 through Act 6 (76-525)
    tick_names = set(obj.name for obj in axes_info["tick_collection"].objects)
    # Hide Waste Cube semantic labels during RGB intro (76-120), show RGB labels instead!
    wc_lbl_names = {obj.name for obj in axes_info["labels"].values() if obj is not None}
    for o in list(scene.objects):
        if o.name.startswith("ANIMC_"):
            if o.name.startswith("ANIMC_Grid_") or o.name in tick_names:
                _kf_visibility_single(o, [(166, 525)])
            elif o.name == "ANIMC_SKU_HighlightRing":
                _kf_visibility_single(o, [(331, 435)])
            elif o.name.startswith("ANIMC_SKU") or o.name.startswith("ANIMC_Drop") or o.name.startswith("ANIMC_Floor") or o.name.startswith("ANIMC_Back"):
                _kf_visibility_single(o, [(241, 525)])
            elif o.name in wc_lbl_names:
                _kf_visibility_single(o, [(121, 525)])
            else:
                _kf_visibility_single(o, [(76, 525)])

    # Add temporary RGB axis labels (visible ONLY during Act 2a: frames 76-120)
    rgb_x = add_text(cube_col, "ANIMRGB_X", "X: RED", (1.22, -0.04, -0.01), size=0.052, mat=make_flat_material("ANIM_Mat_Red", COLORS["axis_x"]), font_style="bold", align_x="LEFT", face_camera=cam)
    rgb_y = add_text(cube_col, "ANIMRGB_Y", "Y: GREEN", (-0.06, 1.24, 0.04), size=0.052, mat=make_flat_material("ANIM_Mat_Green", COLORS["axis_y"]), font_style="bold", align_x="RIGHT", face_camera=cam)
    rgb_z = add_text(cube_col, "ANIMRGB_Z", "Z: BLUE", (0.0, 0.0, 1.30), size=0.052, mat=make_flat_material("ANIM_Mat_Blue", COLORS["axis_z"]), font_style="bold", align_x="CENTER", face_camera=cam)
    for ro in (rgb_x, rgb_y, rgb_z):
        ro.location = ro.location - Vector((0.5, 0.5, 0.5))
        ro.parent = pivot
        ro.matrix_parent_inverse.identity()
        _kf_visibility_single(ro, [(76, 120)])

    # Pivot smooth rotation & move right for Scene 6 side-by-side comparison
    _kf_loc(pivot, 76, (0.0, 0.0, -0.08))
    _kf_rot(pivot, 76, (0.44, 0.0, 0.50))
    _kf_scale(pivot, 76, 1.62)

    _kf_loc(pivot, 165, (0.0, 0.0, -0.08))
    _kf_rot(pivot, 165, (0.46, 0.0, 0.72))
    _kf_scale(pivot, 165, 1.62)

    _kf_loc(pivot, 240, (0.0, 0.0, -0.06))
    _kf_rot(pivot, 240, (0.44, 0.0, 0.56))
    _kf_scale(pivot, 240, 1.68)

    _kf_loc(pivot, 435, (0.0, 0.0, -0.06))
    _kf_rot(pivot, 435, (0.44, 0.0, 0.64))
    _kf_scale(pivot, 435, 1.68)

    # Shift smoothly into side-by-side comparison (Act 6: 436-525)
    _kf_loc(pivot, 465, (1.62, 0.0, -0.08))
    _kf_rot(pivot, 465, (0.44, 0.0, 0.56))
    _kf_scale(pivot, 465, 1.15)
    _kf_loc(pivot, 525, (1.62, 0.0, -0.08))
    _kf_rot(pivot, 525, (0.44, 0.0, 0.56))
    _kf_scale(pivot, 525, 1.15)

    # --- SCENE 2 (76-165): RGB CUBE -> WASTE CUBE SEMANTICS ---
    s2_banner_rgb = add_text(
        root_col, "ANIM_S2_RGBBanner",
        "Traditional RGB Unit Cube:  X = Red   |   Y = Green   |   Z = Blue",
        (0.0, -2.1, 1.62), size=0.145, mat=mat_ink, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    _kf_visibility(s2_banner_rgb, [(76, 120)])

    s2_banner_wc = add_text(
        root_col, "ANIM_S2_WCBanner",
        "Geometry Retained  ->  X = Stock   |   Y = Expiry Safety   |   Z = Waste Level",
        (0.0, -2.1, 1.62), size=0.145, mat=mat_teal, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    _kf_visibility(s2_banner_wc, [(121, 165)])

    # --- SCENE 3 (166-240): GRID & NUMERICAL MARKINGS ---
    s3_banner = add_text(
        root_col, "ANIM_S3_Banner",
        "Normalized Unit Cube [0.0 - 1.0]: Internal Grid, Ticks & Coordinate Scales",
        (0.0, -2.1, 1.62), size=0.142, mat=mat_ink, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    _kf_visibility(s3_banner, [(166, 240)])

    # --- SCENE 4 (241-330): SKU MARKERS ANIMATE FROM ORIGIN TO COORDINATES ---
    s4_banner = add_text(
        root_col, "ANIM_S4_Banner",
        "SKU Markers Moving to Normalized Coordinates  (SIMULATED DEMO DATA)",
        (0.0, -2.1, 1.62), size=0.140, mat=mat_amber, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    _kf_visibility(s4_banner, [(241, 330)])

    demo_ds = load_dataset("demo")
    norm_cfg = demo_ds["normalization"]
    demo_positions = {}
    for p in demo_ds["products"]:
        np = normalize_product(p, norm_cfg)
        pid = np["id"]
        target = Vector((np["norm_s"] - 0.5, np["norm_e"] - 0.5, np["norm_w"] - 0.5))
        origin_local = Vector((-0.5, -0.5, -0.5))
        demo_positions[pid] = (target, np)
        sphere = bpy.data.objects.get(f"ANIMC_SKU_{pid}")
        if sphere:
            # Animate from origin (0,0,0) in cube-local space to normalized coordinate inside Act 4
            _kf_loc(sphere, 241, origin_local)
            _kf_scale(sphere, 241, 0.25)
            _kf_loc(sphere, 295, target)
            _kf_scale(sphere, 295, 1.0)
            _kf_loc(sphere, 600, target)
        lbl = bpy.data.objects.get(f"ANIMC_SKULabel_{pid}")
        if lbl:
            lbl.location = target + Vector((0.0, 0.0, 0.075))
            _kf_visibility_single(lbl, [(280, 525)])

    # --- SCENE 5 (331-435): SKU ANALYSIS HIGHLIGHTS (A, B, C) ---
    s5_banner = add_text(
        root_col, "ANIM_S5_Banner",
        "Individual SKU State Analysis  (SIMULATED DEMO DATA)",
        (0.0, -2.1, 1.62), size=0.142, mat=mat_ink, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    _kf_visibility(s5_banner, [(331, 435)])

    ring = bpy.data.objects.get("ANIMC_SKU_HighlightRing")
    if ring:
        _kf_visibility_single(ring, [(331, 435)])
    spotlight_windows = [
        ("A", 331, 365),
        ("B", 366, 400),
        ("C", 401, 435),
    ]
    for pid, f0, f1 in spotlight_windows:
        pos, np = demo_positions[pid]
        if ring:
            _kf_loc(ring, f0, pos)
            _kf_loc(ring, f1, pos)
        card = _build_overlay_card(
            root_col, f"ANIM_S5_Card_{pid}",
            f"{np['name'].upper()} - {np['state_tag']}",
            f"Stock: {np['stock']:.2f} ({np['norm_s']:.2f})   |   Expiry: {np['expiry_days']:.1f}d ({np['norm_e']:.2f})   |   Waste: {np['waste']:.2f} ({np['norm_w']:.2f})",
            badge="SIMULATED DEMO COORDINATES",
            center=(0.0, -2.1, -1.56), width=5.9, height=0.66,
            mat_title=mat_ink, mat_muted=mat_muted, mat_bg=mat_bg, mat_border=mat_border, mat_badge=mat_amber,
        )
        _kf_visibility(card, [(f0, f1)])

    # --- SCENE 6 (436-525): 2D CHART vs 3D WASTE CUBE SIDE-BY-SIDE ---
    s6_banner = add_text(
        root_col, "ANIM_S6_Banner",
        "2D Bar Chart (Research Data - Ep. 499)   vs   3D Waste Cube (Simulated Demo)",
        (0.0, -2.1, 1.62), size=0.138, mat=mat_ink, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    _kf_visibility(s6_banner, [(436, 525)])

    chart_root = build_2d_chart_group(scene, parent_col=root_col, origin=(-2.95, 0.0, -0.78), scale=0.50, prefix="ANIM2D", show_notes=False)
    _kf_visibility(chart_root, [(440, 525)])

    # --- SCENE 7 (526-600): CONCLUSION ---
    outro_card = _build_overlay_card(
        root_col, "ANIM_S7_Outro",
        "The Waste Cube: Exploring a Three-Dimensional\nRepresentation of Retail Inventory State.",
        "Main Research Question:\nCan an RGB-inspired unit cube (Stock, Expiry, Waste) communicate joint\nSKU state more clearly than a 2D bar chart — while managing occlusion & precision?",
        badge="CONCLUSION",
        center=(0.0, -2.0, 0.0), width=6.0, height=2.95,
        mat_title=mat_ink, mat_muted=mat_muted, mat_bg=mat_bg, mat_border=mat_border, mat_badge=mat_teal,
    )
    _kf_visibility(outro_card, [(526, 600)])
    _kf_scale(outro_card, 526, 0.94)
    _kf_scale(outro_card, 545, 1.0)
    _kf_scale(outro_card, 600, 1.0)

    # Configure MP4 output (Blender 5.3 media_type API)
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = r"C:\Users\riddh\Downloads\WasteCube\animation\waste_cube_animation.mp4"

    bpy.context.window.scene = prev_scene
    return scene
