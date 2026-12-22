"""Create and dynamically update the on-scene 3D SKU Information Panel."""

import bpy
from mathutils import Vector
from .common import (
    COLORS,
    add_rounded_card,
    add_text,
    get_or_create_collection,
    link_exclusively,
    load_dataset,
    make_flat_material,
    normalize_product,
)


def _format_panel_lines(dataset, product_norm):
    """Build clean lines for the on-scene SKU panel."""
    norm = dataset["normalization"]
    is_sim = dataset.get("is_simulated", False)

    s_raw = f"{product_norm['stock']:.2f} {norm['stock_unit']}" if product_norm["stock"] is not None else "Unavailable"
    s_norm = f"{product_norm['norm_s']:.3f}" if product_norm["norm_s"] is not None else "N/A"

    if product_norm["expiry_days"] is not None:
        e_raw = f"{product_norm['expiry_days']:.1f} {norm['expiry_unit']}"
        e_norm = f"{product_norm['norm_e']:.3f}"
    else:
        e_raw = "Not available in research data"
        e_norm = "N/A"

    w_raw = f"{product_norm['waste']:.2f} {norm['waste_unit']}" if product_norm["waste"] is not None else "Unavailable"
    w_norm = f"{product_norm['norm_w']:.3f}" if product_norm["norm_w"] is not None else "N/A"

    disc = product_norm.get("discounted_25")
    disc_line = f"{disc:.0f} units at 25%" if (disc is not None and disc > 0) else ("0 units" if is_sim else "Not reported")

    lines = [
        ("Stock (X)", f"{s_raw}   [norm: {s_norm}]"),
        ("Expiry (Y)", f"{e_raw}   [norm: {e_norm}]"),
        ("Waste (Z)", f"{w_raw}   [norm: {w_norm}]"),
        ("Disc. 25%", disc_line),
    ]
    if is_sim:
        source_txt = "SIMULATED / DEMO DATA\n(Illustrative only - NOT paper results)"
    else:
        source_txt = "RESEARCH DATA (Episode 499)\nNigam et al. - reported values"
    norm_txt = f"Limits: S_max={norm['stock_max']:.0f}, E_max={norm['expiry_max']:.0f}d, W_max={norm['waste_max']:.0f}"
    return lines, source_txt, norm_txt


def build_information_panel(scene, parent_col=None, center=(1.88, 0.35, 0.62), face_camera=None, mode_id="research", selected_id="C", prefix="WC", scale=1.0):
    """Build a crisp academic SKU information board beside the Waste Cube."""
    col = get_or_create_collection(scene, f"{prefix}_Info_Panel", parent_col)
    w = 0.86 * scale
    h = 0.68 * scale

    mat_bg = make_flat_material(f"{prefix}_Mat_InfoBG", COLORS["panel_bg"])
    mat_hdr = make_flat_material(f"{prefix}_Mat_InfoHeader", COLORS["panel_alt"])
    mat_border = make_flat_material(f"{prefix}_Mat_InfoBorder", COLORS["panel_border"])
    mat_ink = make_flat_material(f"{prefix}_Mat_InfoInk", COLORS["ink"])
    mat_muted = make_flat_material(f"{prefix}_Mat_InfoMuted", COLORS["ink_muted"])
    mat_badge = make_flat_material(f"{prefix}_Mat_InfoBadge", COLORS["research_badge"])
    mat_white = make_flat_material(f"{prefix}_Mat_InfoWhite", (1.0, 1.0, 1.0, 1.0))
    mat_swatch = make_flat_material(f"{prefix}_Mat_InfoSwatch", COLORS["axis_x"])

    root = bpy.data.objects.new(f"{prefix}_InfoPanel_Root", None)
    root.location = Vector(center)
    if face_camera is not None:
        root.rotation_euler = face_camera.rotation_euler.copy()
        con = root.constraints.new(type="COPY_ROTATION")
        con.target = face_camera
    link_exclusively(root, col)

    border = add_rounded_card(col, f"{prefix}_Info_Border", w + 0.014 * scale, h + 0.014 * scale, (0, 0, -0.004), mat_border, radius=0.024 * scale)
    bg = add_rounded_card(col, f"{prefix}_Info_BG", w, h, (0, 0, 0), mat_bg, radius=0.020 * scale)
    hdr = add_rounded_card(col, f"{prefix}_Info_HeaderBG", w, 0.145 * scale, (0, h * 0.5 - 0.0725 * scale, 0.002), mat_hdr, radius=0.018 * scale)
    badge_bar = add_rounded_card(col, f"{prefix}_Info_BadgeBar", w - 0.08 * scale, 0.068 * scale, (0, -h * 0.5 + 0.092 * scale, 0.002), mat_badge, radius=0.010 * scale)
    swatch = add_rounded_card(col, f"{prefix}_Info_Swatch", 0.044 * scale, 0.044 * scale, (-w * 0.41, h * 0.5 - 0.0725 * scale, 0.005), mat_swatch, radius=0.022 * scale)
    for o in (border, bg, hdr, badge_bar, swatch):
        o.parent = root

    title = add_text(
        col, f"{prefix}_Info_Title", "PRODUCT C", (-w * 0.33, h * 0.5 - 0.056 * scale, 0.005),
        size=0.044 * scale, mat=mat_ink, font_style="bold", align_x="LEFT",
    )
    subtitle = add_text(
        col, f"{prefix}_Info_Subtitle", "SELECTED SKU DETAILS", (-w * 0.33, h * 0.5 - 0.104 * scale, 0.005),
        size=0.022 * scale, mat=mat_muted, font_style="bold", align_x="LEFT",
    )
    body_lbl = add_text(
        col, f"{prefix}_Info_BodyLabels", "", (-w * 0.44, 0.10 * scale, 0.005),
        size=0.029 * scale, mat=mat_muted, font_style="bold", align_x="LEFT", align_y="TOP", space_line=1.60,
    )
    body_val = add_text(
        col, f"{prefix}_Info_BodyValues", "", (-w * 0.16, 0.10 * scale, 0.005),
        size=0.029 * scale, mat=mat_ink, font_style="bold", align_x="LEFT", align_y="TOP", space_line=1.60,
    )
    badge_txt = add_text(
        col, f"{prefix}_Info_BadgeTxt", "", (0.0, -h * 0.5 + 0.092 * scale, 0.005),
        size=0.022 * scale, mat=mat_white, font_style="bold", align_x="CENTER", align_y="CENTER", space_line=1.18,
    )
    norm_txt = add_text(
        col, f"{prefix}_Info_NormTxt", "", (0.0, -h * 0.5 + 0.030 * scale, 0.005),
        size=0.020 * scale, mat=mat_muted, font_style="bold", align_x="CENTER", align_y="CENTER",
    )
    for o in (title, subtitle, body_lbl, body_val, badge_txt, norm_txt):
        o.parent = root

    update_info_panel(mode_id=mode_id, selected_id=selected_id, prefix=prefix)
    return root


def update_info_panel(mode_id="research", selected_id="C", prefix="WC"):
    """Refresh on-scene 3D SKU information board text, product swatch, and mode badge."""
    dataset = load_dataset(mode_id)
    product = next((p for p in dataset["products"] if p["id"] == selected_id), dataset["products"][0])
    np = normalize_product(product, dataset["normalization"])
    lines, source_txt, norm_txt = _format_panel_lines(dataset, np)

    title = bpy.data.objects.get(f"{prefix}_Info_Title")
    if title:
        title.data.body = np["name"].upper()

    sub = bpy.data.objects.get(f"{prefix}_Info_Subtitle")
    if sub:
        sub.data.body = np["state_tag"].upper() if np.get("state_tag") else "SELECTED SKU DETAILS"

    bl = bpy.data.objects.get(f"{prefix}_Info_BodyLabels")
    if bl:
        bl.data.body = "\n".join(k + ":" for k, _ in lines)

    bv = bpy.data.objects.get(f"{prefix}_Info_BodyValues")
    if bv:
        bv.data.body = "\n".join(v for _, v in lines)

    bt = bpy.data.objects.get(f"{prefix}_Info_BadgeTxt")
    if bt:
        bt.data.body = source_txt

    nt_obj = bpy.data.objects.get(f"{prefix}_Info_NormTxt")
    if nt_obj:
        nt_obj.data.body = norm_txt

    badge_col = COLORS["demo_badge"] if dataset.get("is_simulated") else COLORS["research_badge"]
    make_flat_material(f"{prefix}_Mat_InfoBadge", badge_col)
    make_flat_material(f"{prefix}_Mat_InfoSwatch", np["color"])
