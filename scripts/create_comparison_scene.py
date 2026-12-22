"""Create the side-by-side Comparison_2D_vs_3D scene with balanced academic analysis."""

import bpy
from .common import (
    COLORS,
    add_rounded_card,
    add_text,
    configure_scene_render,
    create_camera,
    get_or_create_collection,
    make_flat_material,
    parent_cube_to_pivot,
    setup_studio_lighting,
)
from .create_2d_chart import build_2d_chart_group
from .create_axes import build_axes
from .create_grid import build_grid
from .create_sku_markers import build_sku_markers
from .create_waste_cube import build_waste_cube


def build_comparison_scene(scene_name="Comparison_2D_vs_3D"):
    """Build dedicated side-by-side 2D Bar Chart vs 3D Waste Cube comparison scene."""
    if scene_name in bpy.data.scenes:
        scene = bpy.data.scenes[scene_name]
    else:
        scene = bpy.data.scenes.new(scene_name)

    prev_scene = bpy.context.window.scene
    bpy.context.window.scene = scene

    configure_scene_render(scene, width=2200, height=1240, samples=28)
    root_col = get_or_create_collection(scene, "Comparison_Root")

    # Shared orthographic camera looking straight along +Y so flat cards and 2D chart stay razor-sharp
    cam = create_camera(
        scene,
        root_col,
        "Comparison_Camera",
        location=(0.0, -8.5, 0.0),
        target=(0.0, 0.0, 0.0),
        ortho_scale=11.4,
    )
    scene.camera = cam

    setup_studio_lighting(scene, root_col, target=(2.4, 0.0, 0.35))

    mat_ink = make_flat_material("CMP_Mat_Ink", COLORS["ink"])
    mat_muted = make_flat_material("CMP_Mat_Muted", COLORS["ink_muted"])
    mat_card = make_flat_material("CMP_Mat_Card", COLORS["panel_bg"])
    mat_border = make_flat_material("CMP_Mat_Border", COLORS["panel_border"])
    mat_teal = make_flat_material("CMP_Mat_Teal", COLORS["research_badge"])
    mat_amber = make_flat_material("CMP_Mat_Amber", COLORS["demo_badge"])

    # Main Title Banner
    add_text(
        scene.collection, "CMP_MainTitle",
        "2D Inventory Visualization vs 3D Inventory-State Visualization",
        (0.0, -0.2, 2.75), size=0.31, mat=mat_ink, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    add_text(
        scene.collection, "CMP_MainSub",
        "Investigating whether a unit-cube RGB metaphor communicates joint SKU state (Stock, Expiry, Waste) more effectively than a grouped 2D bar chart",
        (0.0, -0.2, 2.40), size=0.125, mat=mat_muted,
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )

    # LEFT column label + 2D Bar Chart (Mode A Research Data)
    add_rounded_card(root_col, "CMP_LeftBadge", 3.45, 0.28, (-2.85, -0.05, 2.08), mat_teal, rotation_euler=(1.5707963, 0, 0), radius=0.05)
    add_text(
        root_col, "CMP_LeftBadgeTxt",
        "LEFT: 2D BAR CHART (RESEARCH DATA - EP. 499)",
        (-2.85, -0.08, 2.08), size=0.102, mat=make_flat_material("CMP_Mat_White", (1, 1, 1, 1)),
        font_style="bold", rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    build_2d_chart_group(scene, parent_col=root_col, origin=(-4.72, 0.0, -0.60), scale=0.71, prefix="CMP2D", show_notes=False)
    add_text(
        root_col, "CMP_LeftCaption",
        "Displays category totals per product clearly.\nExact bar heights are easy to read; joint 3-axis state is implicit.",
        (-2.85, -0.05, -1.42), size=0.105, mat=mat_muted,
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER", space_line=1.35,
    )

    # RIGHT column label + 3D Waste Cube (Mode B SIMULATED DEMO so all 3 axes are visibly populated)
    add_rounded_card(root_col, "CMP_RightBadge", 3.75, 0.28, (2.68, -0.05, 2.08), mat_amber, rotation_euler=(1.5707963, 0, 0), radius=0.05)
    add_text(
        root_col, "CMP_RightBadgeTxt",
        "RIGHT: 3D WASTE CUBE (SIMULATED DEMO DATA)",
        (2.68, -0.08, 2.08), size=0.102, mat=make_flat_material("CMP_Mat_White", (1, 1, 1, 1)),
        font_style="bold", rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )

    # Soft backing card behind the 3D Waste Cube
    add_rounded_card(root_col, "CMP_CubeBorder", 4.92, 3.04, (2.68, 1.55, 0.34), mat_border, rotation_euler=(1.5707963, 0, 0), radius=0.06)
    add_rounded_card(root_col, "CMP_CubeBG", 4.88, 3.00, (2.68, 1.53, 0.34), mat_card, rotation_euler=(1.5707963, 0, 0), radius=0.05)

    # Build rotated Waste Cube parented cleanly around its geometric center (0.5, 0.5, 0.5)
    cube_col = get_or_create_collection(scene, "CMP3D_Wrapper", root_col)
    build_waste_cube(scene, parent_col=cube_col, face_camera=cam, include_na_rail=False, prefix="CMP3D")
    build_grid(scene, parent_col=cube_col, steps=5, prefix="CMP3D")
    build_axes(scene, parent_col=cube_col, face_camera=cam, prefix="CMP3D", steps=5, include_ticks=True)
    build_sku_markers(scene, parent_col=cube_col, face_camera=cam, mode_id="demo", selected_id="B", prefix="CMP3D")

    pivot = bpy.data.objects.new("CMP3D_Pivot", None)
    cube_col.objects.link(pivot)
    parent_cube_to_pivot(scene, "CMP3D_", pivot)
    pivot.location = (2.68, 0.0, 0.28)
    # Classic three-quarter view facing -Y camera: Z up, X right-back, Y left-back
    pivot.rotation_euler = (0.44, 0.0, 0.56)
    pivot.scale = (1.32, 1.32, 1.32)

    add_text(
        root_col, "CMP_RightCaption",
        "Encodes Stock (X), Expiry (Y), and Waste (Z) simultaneously as spatial coordinates.\nUses SIMULATED expiry/waste only to illustrate 3D capability (paper lacks expiry data).",
        (2.68, -0.05, -1.42), size=0.102, mat=mat_muted,
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER", space_line=1.35,
    )

    # Bottom Balanced Research Comparison Card
    card_z = -2.28
    add_rounded_card(root_col, "CMP_NotesBorder", 10.64, 1.06, (0.0, -0.04, card_z), mat_border, rotation_euler=(1.5707963, 0, 0), radius=0.05)
    add_rounded_card(root_col, "CMP_NotesBG", 10.60, 1.02, (0.0, -0.06, card_z), mat_card, rotation_euler=(1.5707963, 0, 0), radius=0.045)

    add_text(
        root_col, "CMP_NotesTitle",
        "BALANCED RESEARCH EVALUATION  -  2D BAR CHART vs 3D WASTE CUBE",
        (0.0, -0.09, card_z + 0.36), size=0.120, mat=mat_ink, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )

    left_notes = (
        "Multidimensionality:  2D separates categories into side-by-side bars; 3D unifies 3 axes into one point.\n"
        "SKU Identification:   2D isolates products cleanly along X; 3D clusters SKUs by joint risk state.\n"
        "Visual Clarity:       2D avoids depth clutter; 3D requires careful styling and color/drop-line cues."
    )
    right_notes = (
        "Data Interpretation:  2D excels at exact unit reading; 3D aids rapid spatial risk comparison.\n"
        "Occlusion Limits:     3D markers can overlap or hide behind peers from fixed camera angles.\n"
        "Coordinate Precision: Reading exact 3D values is harder without drop-lines or an interactive panel."
    )
    add_text(
        root_col, "CMP_NotesLeft", left_notes, (-5.05, -0.09, card_z - 0.08),
        size=0.096, mat=mat_ink, rotation_euler=(1.5707963, 0, 0), align_x="LEFT", space_line=1.42,
    )
    add_text(
        root_col, "CMP_NotesRight", right_notes, (0.25, -0.09, card_z - 0.08),
        size=0.096, mat=mat_ink, rotation_euler=(1.5707963, 0, 0), align_x="LEFT", space_line=1.42,
    )

    bpy.context.window.scene = prev_scene
    return scene
