"""Recreate Figure 3 ('Product Status - Episode 499') as a crisp academic 2D bar chart in Blender."""

import bpy
from mathutils import Vector
from .common import (
    COLORS,
    add_cylinder_between,
    add_rounded_card,
    add_text,
    configure_scene_render,
    create_camera,
    get_or_create_collection,
    link_exclusively,
    load_dataset,
    make_flat_material,
)

# Academic colorblind-safe category palette for Figure 3
CAT_SPECS = [
    ("Present", "stock", (0.122, 0.416, 0.647, 1.0)),         # Steel Blue
    ("Expired", "expired", (0.580, 0.240, 0.240, 1.0)),       # Muted Maroon
    ("Discount 25%", "discounted_25", (0.851, 0.561, 0.098, 1.0)),  # Ochre Gold
    ("Discount 50%", "discounted_50", (0.851, 0.373, 0.008, 1.0)),  # Burnt Orange
    ("Discount 75%", "discounted_75", (0.773, 0.227, 0.369, 1.0)),  # Crimson Rose
    ("Donated", "donated", (0.106, 0.620, 0.467, 1.0)),       # Teal Green
    ("Wasted", "waste", (0.280, 0.320, 0.380, 1.0)),          # Slate Charcoal
]


def build_2d_chart_group(scene, parent_col=None, origin=(0.0, 0.0, 0.0), scale=1.0, prefix="C2D", show_notes=True):
    """Build Figure 3 ('Product Status - Episode 499') lying in the XZ plane facing -Y."""
    col = get_or_create_collection(scene, f"{prefix}_Chart_2D", parent_col)
    root = bpy.data.objects.new(f"{prefix}_Root", None)
    root.location = Vector(origin)
    root.scale = (scale, scale, scale)
    link_exclusively(root, col)

    dataset = load_dataset("research")
    products = dataset["products"]

    chart_w = 5.4
    chart_h = 2.65
    y_max = 15.0

    # Background card
    mat_bg = make_flat_material(f"{prefix}_Mat_BG", COLORS["panel_bg"])
    mat_border = make_flat_material(f"{prefix}_Mat_Border", COLORS["panel_border"])
    mat_ink = make_flat_material(f"{prefix}_Mat_Ink", COLORS["ink"])
    mat_muted = make_flat_material(f"{prefix}_Mat_Muted", COLORS["ink_muted"])
    mat_grid = make_flat_material(f"{prefix}_Mat_Grid", COLORS["grid"], alpha=0.80)
    mat_na = make_flat_material(f"{prefix}_Mat_NA", COLORS["na_grey"], alpha=0.45)
    mat_zero = make_flat_material(f"{prefix}_Mat_Zero", COLORS["research_badge"])
    mat_axis = make_flat_material(f"{prefix}_Mat_Axis", COLORS["edge"])

    card_w = chart_w + 1.30
    card_h = chart_h + 1.55
    cx = chart_w * 0.5 - 0.12
    cz = chart_h * 0.5 + 0.10

    border = add_rounded_card(col, f"{prefix}_CardBorder", card_w + 0.04, card_h + 0.04, (cx, 0.025, cz), mat_border, rotation_euler=(1.5707963, 0, 0), radius=0.08)
    bg = add_rounded_card(col, f"{prefix}_CardBG", card_w, card_h, (cx, 0.015, cz), mat_bg, rotation_euler=(1.5707963, 0, 0), radius=0.07)
    border.parent = root
    bg.parent = root

    # Title & subtitle
    title = add_text(
        col, f"{prefix}_Title", "Product Status - Episode 499",
        (cx, -0.01, chart_h + 0.56), size=0.21, mat=mat_ink, font_style="bold",
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    sub = add_text(
        col, f"{prefix}_Subtitle", "Recreated from Nigam et al., Figure 3 (p. 4)  |  Reported values shown; unavailable bars marked N/A (not fabricated)",
        (cx, -0.01, chart_h + 0.34), size=0.082, mat=mat_muted,
        rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
    )
    title.parent = root
    sub.parent = root

    # Axes
    ax_x = add_cylinder_between(col, f"{prefix}_AxisX", (0, 0, 0), (chart_w, 0, 0), 0.012, mat_axis, vertices=8)
    ax_y = add_cylinder_between(col, f"{prefix}_AxisY", (0, 0, 0), (0, 0, chart_h), 0.012, mat_axis, vertices=8)
    ax_x.parent = root
    ax_y.parent = root

    # Horizontal gridlines + Y labels (0, 3, 6, 9, 12, 15)
    for yv in (0, 3, 6, 9, 12, 15):
        zz = (yv / y_max) * chart_h
        if yv > 0:
            gl = add_cylinder_between(col, f"{prefix}_GridY_{yv}", (0, 0.005, zz), (chart_w, 0.005, zz), 0.005, mat_grid, vertices=6)
            gl.parent = root
        yl = add_text(
            col, f"{prefix}_TickY_{yv}", f"{yv}", (-0.11, -0.01, zz),
            size=0.095, mat=mat_muted, rotation_euler=(1.5707963, 0, 0), align_x="RIGHT",
        )
        yl.parent = root

    y_axis_lbl = add_text(
        col, f"{prefix}_YAxisLabel", "Units", (-0.43, -0.01, chart_h * 0.5),
        size=0.115, mat=mat_ink, font_style="bold", rotation_euler=(1.5707963, -1.5707963, 0), align_x="CENTER",
    )
    y_axis_lbl.parent = root

    # Category materials
    cat_mats = {}
    for label, _, rgba in CAT_SPECS:
        cat_mats[label] = make_flat_material(f"{prefix}_Mat_Cat_{label.replace(' ', '_').replace('%', 'pct')}", rgba)

    # Grouped bars for Products A-E
    n_prod = len(products)
    n_cats = len(CAT_SPECS)
    group_span = chart_w / n_prod
    bar_cluster_w = group_span * 0.80
    bar_step = bar_cluster_w / n_cats
    bar_w = bar_step * 0.84

    for p_idx, prod in enumerate(products):
        group_center_x = (p_idx + 0.5) * group_span
        start_x = group_center_x - bar_cluster_w * 0.5 + bar_step * 0.5

        # Product label on X-axis
        pl = add_text(
            col, f"{prefix}_ProdLbl_{prod['id']}", f"Product {prod['id']}",
            (group_center_x, -0.01, -0.17), size=0.105, mat=mat_ink, font_style="bold",
            rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
        )
        pl.parent = root

        # Subtle group divider
        if p_idx > 0:
            dx = p_idx * group_span
            div = add_cylinder_between(col, f"{prefix}_Div_{p_idx}", (dx, 0.006, 0), (dx, 0.006, chart_h * 0.06), 0.004, mat_border, vertices=6)
            div.parent = root

        for c_idx, (cat_label, key, rgba) in enumerate(CAT_SPECS):
            bx = start_x + c_idx * bar_step
            val = prod.get(key)
            if val is None:
                # Unavailable value: honest muted stub + tiny vertical '?' / 'N/A' tick
                stub_h = 0.085
                bar = add_rounded_card(
                    col, f"{prefix}_Bar_{prod['id']}_{c_idx}", bar_w, stub_h,
                    (bx, -0.006, stub_h * 0.5), mat_na,
                    rotation_euler=(1.5707963, 0, 0), radius=0.006,
                )
                bar.parent = root
            elif val == 0:
                # Explicitly reported ZERO (Wasted = 0 in final episode)
                bar = add_rounded_card(
                    col, f"{prefix}_Bar_{prod['id']}_{c_idx}", bar_w, 0.036,
                    (bx, -0.008, 0.018), cat_mats["Wasted"],
                    rotation_euler=(1.5707963, 0, 0), radius=0.004,
                )
                bar.parent = root
                vl = add_text(
                    col, f"{prefix}_Val_{prod['id']}_{c_idx}", "0",
                    (bx, -0.012, 0.115), size=0.068, mat=cat_mats["Wasted"], font_style="bold",
                    rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
                )
                vl.parent = root
            else:
                bh = (float(val) / y_max) * chart_h
                bar = add_rounded_card(
                    col, f"{prefix}_Bar_{prod['id']}_{c_idx}", bar_w, bh,
                    (bx, -0.008, bh * 0.5), cat_mats[cat_label],
                    rotation_euler=(1.5707963, 0, 0), radius=0.008,
                )
                bar.parent = root
                vl = add_text(
                    col, f"{prefix}_Val_{prod['id']}_{c_idx}", f"{float(val):.2f}".rstrip("0").rstrip("."),
                    (bx, -0.012, bh + 0.09), size=0.072, mat=mat_ink, font_style="bold",
                    rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
                )
                vl.parent = root

    # Compact category legend strip below X-axis
    leg_items = list(CAT_SPECS) + [("Unavailable (N/A)", None, COLORS["na_grey"])]
    leg_cols = 4
    leg_dx = 1.38
    leg_dz = -0.175
    leg_x0 = 0.05
    leg_z0 = -0.40
    for idx, (lbl, _, rgba) in enumerate(leg_items):
        ci = idx % leg_cols
        ri = idx // leg_cols
        lx = leg_x0 + ci * leg_dx
        lz = leg_z0 + ri * leg_dz
        sw_mat = mat_na if lbl.startswith("Unavailable") else cat_mats[lbl]
        sw = add_rounded_card(col, f"{prefix}_LegSW_{idx}", 0.11, 0.09, (lx, -0.01, lz), sw_mat, rotation_euler=(1.5707963, 0, 0), radius=0.015)
        lt = add_text(
            col, f"{prefix}_LegTxt_{idx}", lbl, (lx + 0.09, -0.01, lz),
            size=0.078, mat=mat_ink, rotation_euler=(1.5707963, 0, 0), align_x="LEFT",
        )
        sw.parent = root
        lt.parent = root

    if show_notes:
        note = add_text(
            col, f"{prefix}_Note",
            "Note: Solid bars show reported measurements (Present stock; Product C Discount 25% = 5 units). Wasted = 0 across A-E (charcoal baseline). Grey stubs = unreported in provided data.",
            (cx, -0.01, -0.62), size=0.060, mat=mat_muted,
            rotation_euler=(1.5707963, 0, 0), align_x="CENTER",
        )
        note.parent = root

    return root


def build_2d_chart_scene(scene_name="Chart_2D"):
    """Create the standalone Chart_2D scene with orthographic camera and clean render config."""
    if scene_name in bpy.data.scenes:
        scene = bpy.data.scenes[scene_name]
    else:
        scene = bpy.data.scenes.new(scene_name)

    # Set active scene temporarily for clean primitive creation
    prev_scene = bpy.context.window.scene
    bpy.context.window.scene = scene

    configure_scene_render(scene, width=1920, height=1080, samples=24)
    root_col = get_or_create_collection(scene, "Chart_2D_Root")

    build_2d_chart_group(scene, parent_col=root_col, origin=(-2.58, 0.0, -1.25), scale=1.0, prefix="C2D", show_notes=True)

    cam = create_camera(
        scene,
        root_col,
        "Chart2D_Camera",
        location=(0.0, -6.5, 0.16),
        target=(0.0, 0.0, 0.16),
        ortho_scale=8.15,
    )
    scene.camera = cam

    bpy.context.window.scene = prev_scene
    return scene
