"""Main orchestrator to build, validate, save, and render The Waste Cube project in Blender 5.3+."""

import os
import sys
import bpy

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from scripts.common import (
    BLEND_PATH,
    COLORS,
    RENDERS_DIR,
    ANIM_DIR,
    add_text,
    configure_scene_render,
    create_camera,
    get_or_create_collection,
    make_flat_material,
    setup_studio_lighting,
)
from scripts.create_waste_cube import build_waste_cube
from scripts.create_grid import build_grid
from scripts.create_axes import build_axes
from scripts.create_sku_markers import apply_sku_state, build_legend_card, build_sku_markers, update_legend_card
from scripts.create_information_panel import build_information_panel, update_info_panel
from scripts.create_2d_chart import build_2d_chart_scene
from scripts.create_comparison_scene import build_comparison_scene
from scripts.create_animation import build_animation_scene
from scripts import waste_cube_ui


def clear_default_objects():
    """Clear existing scene objects/collections safely WITHOUT resetting MCP addons."""
    keep_scene = bpy.context.scene
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for sc in list(bpy.data.scenes):
        if sc is not keep_scene:
            bpy.data.scenes.remove(sc)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for curve in list(bpy.data.curves):
        if curve.users == 0:
            bpy.data.curves.remove(curve)
    for cam in list(bpy.data.cameras):
        if cam.users == 0:
            bpy.data.cameras.remove(cam)
    for light in list(bpy.data.lights):
        if light.users == 0:
            bpy.data.lights.remove(light)


def build_main_waste_cube_scene(mode_id="research", selected_id="C"):
    scene = bpy.context.scene
    scene.name = "WasteCube_Main"
    configure_scene_render(scene, width=1920, height=1080, samples=32)

    root_col = get_or_create_collection(scene, "WasteCube_Root")
    setup_studio_lighting(scene, root_col, target=(0.5, 0.5, 0.5))

    # Multiple camera configurations (generous framing so titles & axes have clean margins)
    cam_main = create_camera(
        scene, root_col, "Camera_Main_ThreeQuarter",
        location=(-1.05, -2.75, 1.54),
        target=(0.72, 0.36, 0.56),
        ortho_scale=3.26,
    )
    create_camera(
        scene, root_col, "Camera_Front_Axis",
        location=(0.55, -3.10, 0.50),
        target=(0.55, 0.50, 0.50),
        ortho_scale=1.95,
    )
    create_camera(
        scene, root_col, "Camera_Presentation",
        location=(-1.65, -2.45, 1.55),
        target=(0.50, 0.50, 0.50),
        ortho_scale=2.25,
    )
    scene.camera = cam_main

    # Build unit cube, grid, axes, SKU markers, legend, and on-scene info panel
    build_waste_cube(scene, parent_col=root_col, face_camera=cam_main, include_na_rail=True, prefix="WC")
    build_grid(scene, parent_col=root_col, steps=5, prefix="WC")
    build_axes(scene, parent_col=root_col, face_camera=cam_main, prefix="WC", steps=5, include_ticks=True)
    build_sku_markers(scene, parent_col=root_col, face_camera=cam_main, mode_id=mode_id, selected_id=selected_id, prefix="WC")

    legend_col = get_or_create_collection(scene, "WC_Legend", root_col)
    build_legend_card(legend_col, center=(1.88, 0.30, 0.14), face_camera=cam_main, mode_id=mode_id, prefix="WC", scale=0.96)

    build_information_panel(
        scene, parent_col=root_col,
        center=(1.88, 0.30, 0.78), face_camera=cam_main,
        mode_id=mode_id, selected_id=selected_id, prefix="WC", scale=0.88,
    )

    # Academic title & mode badge positioned in camera screen-space so they never clip or skew
    title_col = get_or_create_collection(scene, "WC_Titles", root_col)
    mat_ink = make_flat_material("WC_Mat_TitleInk", COLORS["ink"])
    mat_muted = make_flat_material("WC_Mat_TitleMuted", COLORS["ink_muted"])
    mat_teal = make_flat_material("WC_Mat_TitleBadge", COLORS["research_badge"])

    t_main = add_text(
        title_col, "WC_Title_Main",
        "THE WASTE CUBE: 3D INVENTORY-STATE VISUALIZATION",
        (0.0, 0.80, -2.0), size=0.088, mat=mat_ink, font_style="bold",
        align_x="CENTER",
    )
    t_badge = add_text(
        title_col, "WC_Title_ModeBadge",
        "MODE A  |  RESEARCH DATA (Episode 499 - Expiry N/A)",
        (0.0, 0.715, -2.0), size=0.044, mat=mat_teal, font_style="bold",
        align_x="CENTER",
    )
    t_ref = add_text(
        title_col, "WC_Title_Ref",
        "Adapted from Nigam, Mathew, Maity & Pathrose  |  Normalized unit cube: [0, 1]^3",
        (0.0, 0.655, -2.0), size=0.032, mat=mat_muted,
        align_x="CENTER",
    )
    for t_obj in (t_main, t_badge, t_ref):
        t_obj.parent = cam_main
        t_obj.matrix_parent_inverse.identity()
    return scene


def embed_ui_script():
    """Embed waste_cube_ui.py inside the .blend file so it opens cleanly with interactive controls."""
    ui_path = os.path.join(PROJECT_ROOT, "scripts", "waste_cube_ui.py")
    if not os.path.exists(ui_path):
        return
    with open(ui_path, "r", encoding="utf-8") as f:
        code = f.read()
    name = "waste_cube_ui.py"
    if name in bpy.data.texts:
        txt = bpy.data.texts[name]
        txt.clear()
    else:
        txt = bpy.data.texts.new(name)
    txt.write(code)
    txt.use_module = True


def render_stills():
    os.makedirs(RENDERS_DIR, exist_ok=True)
    main_scene = bpy.data.scenes["WasteCube_Main"]

    # 1. Mode A Research Data render
    bpy.context.window.scene = main_scene
    main_scene.wc_data_mode = "research"
    main_scene.wc_selected_sku = "C"
    apply_sku_state("research", "C", prefix="WC")
    update_info_panel("research", "C", prefix="WC")
    update_legend_card("research", prefix="WC")
    make_flat_material("WC_Mat_TitleBadge", COLORS["research_badge"])
    main_scene.render.filepath = os.path.join(RENDERS_DIR, "waste_cube.png")
    bpy.ops.render.render(write_still=True)

    # 2. Mode B Demonstration Data render (clearly labelled SIMULATED)
    main_scene.wc_data_mode = "demo"
    main_scene.wc_selected_sku = "B"
    apply_sku_state("demo", "B", prefix="WC")
    update_info_panel("demo", "B", prefix="WC")
    update_legend_card("demo", prefix="WC")
    make_flat_material("WC_Mat_TitleBadge", COLORS["demo_badge"])
    main_scene.render.filepath = os.path.join(RENDERS_DIR, "waste_cube_demo.png")
    bpy.ops.render.render(write_still=True)

    # Restore Mode A as default saved state (research integrity first!)
    main_scene.wc_data_mode = "research"
    main_scene.wc_selected_sku = "C"
    apply_sku_state("research", "C", prefix="WC")
    update_info_panel("research", "C", prefix="WC")
    update_legend_card("research", prefix="WC")
    make_flat_material("WC_Mat_TitleBadge", COLORS["research_badge"])

    # 3. 2D Chart render
    chart_scene = bpy.data.scenes["Chart_2D"]
    bpy.context.window.scene = chart_scene
    chart_scene.render.filepath = os.path.join(RENDERS_DIR, "2d_chart.png")
    bpy.ops.render.render(write_still=True)

    # 4. Comparison render
    cmp_scene = bpy.data.scenes["Comparison_2D_vs_3D"]
    bpy.context.window.scene = cmp_scene
    cmp_scene.render.filepath = os.path.join(RENDERS_DIR, "comparison.png")
    bpy.ops.render.render(write_still=True)

    bpy.context.window.scene = main_scene


def render_animation():
    os.makedirs(ANIM_DIR, exist_ok=True)
    anim_scene = bpy.data.scenes["Animation_Presentation"]
    bpy.context.window.scene = anim_scene
    anim_scene.render.filepath = os.path.join(ANIM_DIR, "waste_cube_animation.mp4")
    bpy.ops.render.render(animation=True)
    bpy.context.window.scene = bpy.data.scenes["WasteCube_Main"]


def build_all(do_render_stills=True, do_render_animation=False):
    os.makedirs(RENDERS_DIR, exist_ok=True)
    os.makedirs(ANIM_DIR, exist_ok=True)

    clear_default_objects()
    main_scene = build_main_waste_cube_scene(mode_id="research", selected_id="C")
    build_2d_chart_scene("Chart_2D")
    build_comparison_scene("Comparison_2D_vs_3D")
    build_animation_scene("Animation_Presentation")

    bpy.context.window.scene = main_scene
    waste_cube_ui.register()
    embed_ui_script()
    main_scene.wc_data_mode = "research"
    main_scene.wc_selected_sku = "C"

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

    if do_render_stills:
        render_stills()
    if do_render_animation:
        render_animation()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Project built and saved to:", BLEND_PATH)


if __name__ == "__main__":
    build_all(do_render_stills=False, do_render_animation=False)
