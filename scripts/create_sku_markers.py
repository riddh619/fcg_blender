"""Create SKU 3D markers, Mode A uncertainty guides, Mode B drop-lines, labels, and legend."""

import bpy
from mathutils import Vector
from .common import (
    AUX_NA_Y,
    COLORS,
    PRODUCT_ORDER,
    add_cylinder_between,
    add_dashed_line,
    add_rounded_card,
    add_sphere,
    add_text,
    get_or_create_collection,
    link_exclusively,
    load_dataset,
    make_flat_material,
    make_principled_material,
    normalize_product,
)

# Staggered label offsets in Mode A (research) to prevent overlap (especially E=0.453 vs A=0.497)
MODE_A_LABEL_OFFSETS = {
    "A": (0.045, 0.0, 0.215),
    "B": (0.025, 0.0, 0.165),
    "C": (-0.015, 0.0, 0.165),
    "D": (0.015, 0.0, 0.165),
    "E": (-0.055, 0.0, 0.165),
}

MODE_B_LABEL_OFFSETS = {
    "A": (0.0, 0.0, 0.072),
    "B": (0.0, 0.0, 0.072),
    "C": (-0.02, 0.0, 0.072),
    "D": (0.0, 0.0, 0.072),
    "E": (0.0, 0.0, 0.072),
}


def _create_highlight_ring(col, name, radius, mat):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=40,
        minor_segments=12,
        major_radius=radius,
        minor_radius=0.0055,
        location=(0, 0, 0),
    )
    ring = bpy.context.active_object
    ring.name = name
    bpy.ops.object.shade_smooth()
    ring.data.materials.append(mat)
    ring.visible_shadow = False
    link_exclusively(ring, col)
    return ring


def _set_dashed_segment(col, name, p1, p2, radius, mat, existing=None):
    """Replace or create a dashed guide mesh object."""
    if existing is not None:
        old_mesh = existing.data
        bpy.data.objects.remove(existing, do_unlink=True)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    return add_dashed_line(col, name, p1, p2, radius, mat, dash_len=0.028, gap_len=0.022)


def build_sku_markers(scene, parent_col=None, face_camera=None, mode_id="research", selected_id="C", prefix="WC"):
    """Build SKU spheres, labels, guides, highlight ring, and legend; position them per mode_id."""
    col = get_or_create_collection(scene, f"{prefix}_SKU_Markers", parent_col)
    guides_col = get_or_create_collection(scene, f"{prefix}_SKU_Guides", col)
    labels_col = get_or_create_collection(scene, f"{prefix}_SKU_Labels", col)

    dataset = load_dataset(mode_id)
    norm_cfg = dataset["normalization"]
    mat_ring = make_flat_material(f"{prefix}_Mat_HighlightRing", COLORS["highlight"])
    mat_leader = make_flat_material(f"{prefix}_Mat_LabelLeader", COLORS["ink_muted"], alpha=0.75)

    marker_objs = {}
    for p in dataset["products"]:
        pid = p["id"]
        mat_sku = make_principled_material(
            f"{prefix}_Mat_SKU_{pid}",
            tuple(p["color"]),
            roughness=0.22,
            metallic=0.05,
        )
        sphere = add_sphere(col, f"{prefix}_SKU_{pid}", (0, 0, 0), 0.032, mat_sku, segments=28, rings=16, cast_shadow=True)
        sphere["wc_sku_id"] = pid
        sphere["wc_prefix"] = prefix
        marker_objs[pid] = sphere

        mat_lbl = make_flat_material(f"{prefix}_Mat_SKULabel_{pid}", tuple(p["color"]))
        lbl = add_text(
            labels_col,
            f"{prefix}_SKULabel_{pid}",
            pid,
            (0, 0, 0),
            size=0.040,
            mat=mat_lbl,
            font_style="bold",
            align_x="CENTER",
            face_camera=face_camera,
        )
        lbl["wc_sku_id"] = pid

    ring = _create_highlight_ring(col, f"{prefix}_SKU_HighlightRing", 0.052, mat_ring)
    if face_camera is not None:
        ring.rotation_euler = face_camera.rotation_euler.copy()
        con = ring.constraints.new(type="COPY_ROTATION")
        con.target = face_camera

    # Create placeholder guide objects collection reference
    apply_sku_state(mode_id=mode_id, selected_id=selected_id, prefix=prefix, guides_col=guides_col, face_camera=face_camera)
    return {"collection": col, "guides_collection": guides_col, "labels_collection": labels_col, "markers": marker_objs, "ring": ring, "mat_leader": mat_leader}


def apply_sku_state(mode_id="research", selected_id="C", prefix="WC", guides_col=None, face_camera=None):
    """Update all SKU marker positions, guides (N/A bars vs drop-lines), labels, and highlight ring."""
    dataset = load_dataset(mode_id)
    norm_cfg = dataset["normalization"]
    is_research = mode_id == "research"

    if guides_col is None:
        guides_col = bpy.data.collections.get(f"{prefix}_SKU_Guides")
    if guides_col is not None:
        # Clear previous dynamic guides cleanly
        for obj in list(guides_col.objects):
            data = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if data and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Curve):
                    bpy.data.curves.remove(data)

    # Toggle Mode A auxiliary N/A rail visibility
    rail_col = bpy.data.collections.get(f"{prefix}_NA_Reference_Rail")
    if rail_col is not None:
        for obj in rail_col.objects:
            obj.hide_viewport = not is_research
            obj.hide_render = not is_research

    mat_na = make_flat_material(f"{prefix}_Mat_GuideNA", COLORS["na_grey"], alpha=0.80)
    mat_drop_z = make_flat_material(f"{prefix}_Mat_DropZ", COLORS["axis_z"], alpha=0.65)
    mat_drop_x = make_flat_material(f"{prefix}_Mat_DropX", COLORS["axis_x"], alpha=0.45)
    mat_drop_y = make_flat_material(f"{prefix}_Mat_DropY", COLORS["axis_y"], alpha=0.45)
    mat_leader = make_flat_material(f"{prefix}_Mat_LabelLeader", COLORS["ink_muted"], alpha=0.70)

    ring = bpy.data.objects.get(f"{prefix}_SKU_HighlightRing")
    selected_pos = None

    for p in dataset["products"]:
        np = normalize_product(p, norm_cfg)
        pid = np["id"]
        sx = np["norm_s"]
        ey = np["norm_e"] if np["norm_e"] is not None else AUX_NA_Y
        wz = np["norm_w"] if np["norm_w"] is not None else 0.0

        pos = Vector((sx, ey, wz))
        sphere = bpy.data.objects.get(f"{prefix}_SKU_{pid}")
        if sphere is not None:
            sphere.location = pos
            is_sel = pid == selected_id
            scale = 1.18 if is_sel else 1.0
            sphere.scale = (scale, scale, scale)
            sphere["stock_raw"] = float(np["stock"]) if np["stock"] is not None else -1.0
            sphere["stock_norm"] = float(sx)
            sphere["expiry_raw"] = float(np["expiry_days"]) if np["expiry_days"] is not None else -1.0
            sphere["expiry_norm"] = float(np["norm_e"]) if np["norm_e"] is not None else -1.0
            sphere["waste_raw"] = float(np["waste"]) if np["waste"] is not None else -1.0
            sphere["waste_norm"] = float(wz)
            sphere["data_mode"] = mode_id

        lbl = bpy.data.objects.get(f"{prefix}_SKULabel_{pid}")
        offset_map = MODE_A_LABEL_OFFSETS if is_research else MODE_B_LABEL_OFFSETS
        off = Vector(offset_map.get(pid, (0.0, 0.0, 0.08)))
        if lbl is not None:
            lbl.location = pos + off
            lbl.data.body = f"{pid}*" if (is_research and pid == "C") else pid
            lbl.data.size = 0.044 if pid == selected_id else 0.036

        if guides_col is not None:
            mat_p = make_flat_material(f"{prefix}_Mat_Guide_{pid}", np["color"], alpha=0.60)
            if is_research:
                # Honest missing-expiry guide: line spans full Y in [0, 1] at exact (S_norm, y, 0.0)
                add_dashed_line(
                    guides_col,
                    f"{prefix}_UncertaintyY_{pid}",
                    (sx, 0.0, 0.0),
                    (sx, 1.0, 0.0),
                    0.0038,
                    mat_p,
                    dash_len=0.035,
                    gap_len=0.025,
                )
                # Subtle connector from rail marker to Y=0 edge
                add_cylinder_between(
                    guides_col,
                    f"{prefix}_RailConn_{pid}",
                    (sx, AUX_NA_Y + 0.032, 0.0),
                    (sx, 0.0, 0.0),
                    0.0022,
                    mat_na,
                    vertices=6,
                )
                # Leader line to staggered label
                add_cylinder_between(
                    guides_col,
                    f"{prefix}_LblLead_{pid}",
                    pos + Vector((0.0, 0.0, 0.030)),
                    pos + off - Vector((0.0, 0.0, 0.022)),
                    0.0018,
                    mat_leader,
                    vertices=6,
                )
                # Small dot on floor midpoint indicating line covers entire Y range
                add_cylinder_between(
                    guides_col,
                    f"{prefix}_NA_EndTick_{pid}",
                    (sx, 1.0, 0.0),
                    (sx, 1.0, 0.022),
                    0.0035,
                    mat_p,
                    vertices=8,
                )
            else:
                # Mode B drop-lines: project marker cleanly onto Z=0 floor, X=1 wall, and Y=1 wall
                add_dashed_line(
                    guides_col, f"{prefix}_DropZ_{pid}", (sx, ey, wz), (sx, ey, 0.0), 0.0028, mat_drop_z
                )
                add_dashed_line(
                    guides_col, f"{prefix}_DropY_{pid}", (sx, ey, 0.0), (0.0, ey, 0.0), 0.0020, mat_drop_x
                )
                add_dashed_line(
                    guides_col, f"{prefix}_DropX_{pid}", (sx, ey, 0.0), (sx, 0.0, 0.0), 0.0020, mat_drop_y
                )
                # Floor shadow dot directly under marker
                add_sphere(guides_col, f"{prefix}_FloorDot_{pid}", (sx, ey, 0.004), 0.014, mat_p, segments=12, rings=8, cast_shadow=False)
                # Back-wall subtle markers for Y=1 and X=1 depth reading
                if pid == selected_id:
                    add_dashed_line(
                        guides_col, f"{prefix}_BackY_{pid}", (sx, ey, wz), (sx, 1.0, wz), 0.0026, mat_drop_y
                    )
                    add_dashed_line(
                        guides_col, f"{prefix}_BackX_{pid}", (sx, ey, wz), (1.0, ey, wz), 0.0026, mat_drop_x
                    )

        if pid == selected_id:
            selected_pos = pos

    if ring is not None and selected_pos is not None:
        ring.location = selected_pos


def build_legend_card(col, center, face_camera, mode_id="research", prefix="WC", scale=1.0):
    """Build a crisp academic product legend panel facing the camera."""
    dataset = load_dataset(mode_id)
    w = 0.72 * scale
    h = 0.50 * scale
    mat_bg = make_flat_material(f"{prefix}_Mat_LegendBG", COLORS["panel_bg"])
    mat_border = make_flat_material(f"{prefix}_Mat_LegendBorder", COLORS["panel_border"])
    mat_ink = make_flat_material(f"{prefix}_Mat_LegendInk", COLORS["ink"])
    mat_muted = make_flat_material(f"{prefix}_Mat_LegendMuted", COLORS["ink_muted"])

    root = bpy.data.objects.new(f"{prefix}_Legend_Root", None)
    root.location = Vector(center)
    if face_camera is not None:
        root.rotation_euler = face_camera.rotation_euler.copy()
        con = root.constraints.new(type="COPY_ROTATION")
        con.target = face_camera
    link_exclusively(root, col)

    border = add_rounded_card(col, f"{prefix}_Legend_Border", w + 0.014 * scale, h + 0.014 * scale, (0, 0, -0.003), mat_border, radius=0.02 * scale)
    bg = add_rounded_card(col, f"{prefix}_Legend_BG", w, h, (0, 0, 0), mat_bg, radius=0.018 * scale)
    border.parent = root
    bg.parent = root

    title = add_text(
        col,
        f"{prefix}_Legend_Title",
        "PRODUCT LEGEND",
        (-w * 0.44, h * 0.39, 0.003),
        size=0.032 * scale,
        mat=mat_ink,
        font_style="bold",
        align_x="LEFT",
    )
    title.parent = root

    y_start = h * 0.23
    y_step = 0.062 * scale
    for idx, p in enumerate(dataset["products"]):
        yy = y_start - idx * y_step
        mat_sw = make_flat_material(f"{prefix}_Mat_LegendSW_{p['id']}", tuple(p["color"]))
        sw = add_rounded_card(col, f"{prefix}_Legend_SW_{p['id']}", 0.036 * scale, 0.036 * scale, (-w * 0.40, yy, 0.003), mat_sw, radius=0.016 * scale)
        sw.parent = root
        txt = add_text(
            col,
            f"{prefix}_Legend_Txt_{p['id']}",
            p["name"],
            (-w * 0.32, yy, 0.003),
            size=0.026 * scale,
            mat=mat_ink,
            font_style="bold",
            align_x="LEFT",
        )
        txt.parent = root

    foot = add_text(
        col,
        f"{prefix}_Legend_Foot",
        "",
        (-w * 0.44, -h * 0.41, 0.003),
        size=0.020 * scale,
        mat=mat_muted,
        font_style="bold",
        align_x="LEFT",
    )
    foot.parent = root
    update_legend_card(mode_id=mode_id, prefix=prefix)
    return root


def update_legend_card(mode_id="research", prefix="WC"):
    """Update product legend labels and footnote to match Mode A or Mode B."""
    dataset = load_dataset(mode_id)
    for p in dataset["products"]:
        txt = bpy.data.objects.get(f"{prefix}_Legend_Txt_{p['id']}")
        if txt and txt.type == "FONT":
            extra = "  (*+5 disc. 25%)" if (mode_id == "research" and p["id"] == "C") else ""
            if mode_id == "demo" and p.get("state_tag"):
                extra = f"  -  {p['state_tag']}"
            txt.data.body = f"{p['name']}{extra}"
    foot = bpy.data.objects.get(f"{prefix}_Legend_Foot")
    if foot and foot.type == "FONT":
        foot.data.body = (
            "*Mode A: dashed lines span Y=[0,1] (expiry N/A)."
            if mode_id == "research"
            else "Mode B: SIMULATED illustrative values only."
        )
