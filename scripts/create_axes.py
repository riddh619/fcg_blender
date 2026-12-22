"""Create coordinate axes, arrow cones, tick marks, numeric markings (0.0-1.0), and semantic labels."""

from .common import (
    COLORS,
    add_cone_at,
    add_cylinder_between,
    add_text,
    get_or_create_collection,
    make_flat_material,
)


def build_axes(scene, parent_col=None, face_camera=None, prefix="WC", steps=5, include_ticks=True):
    """Build X (STOCK LEVEL), Y (EXPIRY SAFETY), and Z (WASTE LEVEL) axes on the unit cube."""
    col = get_or_create_collection(scene, f"{prefix}_Axes", parent_col)

    mat_x = make_flat_material(f"{prefix}_Mat_AxisX", COLORS["axis_x"])
    mat_y = make_flat_material(f"{prefix}_Mat_AxisY", COLORS["axis_y"])
    mat_z = make_flat_material(f"{prefix}_Mat_AxisZ", COLORS["axis_z"])
    mat_ink = make_flat_material(f"{prefix}_Mat_AxisInk", COLORS["ink"])
    mat_muted = make_flat_material(f"{prefix}_Mat_AxisMuted", COLORS["ink_muted"])

    axis_r = 0.0085
    ext = 0.09  # Arrow shaft extension beyond 1.0

    # Primary axes
    add_cylinder_between(col, f"{prefix}_Axis_X", (0, 0, 0), (1.0 + ext, 0, 0), axis_r, mat_x, vertices=14)
    add_cone_at(col, f"{prefix}_Arrow_X", (1.0 + ext, 0, 0), (1, 0, 0), 0.022, 0.065, mat_x)

    add_cylinder_between(col, f"{prefix}_Axis_Y", (0, 0, 0), (0, 1.0 + ext, 0), axis_r, mat_y, vertices=14)
    add_cone_at(col, f"{prefix}_Arrow_Y", (0, 1.0 + ext, 0), (0, 1, 0), 0.022, 0.065, mat_y)

    add_cylinder_between(col, f"{prefix}_Axis_Z", (0, 0, 0), (0, 0, 1.0 + ext), axis_r, mat_z, vertices=14)
    add_cone_at(col, f"{prefix}_Arrow_Z", (0, 0, 1.0 + ext), (0, 0, 1), 0.022, 0.065, mat_z)

    # Tick marks & numerical labels (0.0 to 1.0)
    tick_col = get_or_create_collection(scene, f"{prefix}_Ticks_Labels", col)
    if include_ticks:
        for i in range(steps + 1):
            t = i / steps
            lbl_txt = f"{t:.1f}"

            # X-axis ticks (along front edge Z=0, Y=0)
            add_cylinder_between(
                tick_col, f"{prefix}_TickX_{i}", (t, 0.0, 0.0), (t, -0.028, 0.0), 0.0032, mat_x, vertices=8
            )
            add_text(
                tick_col,
                f"{prefix}_NumX_{i}",
                lbl_txt,
                (t, -0.082, 0.012),
                size=0.032,
                mat=mat_ink,
                font_style="bold",
                face_camera=face_camera,
            )

            # Y-axis ticks (along left edge Z=0, X=0)
            if i > 0:
                add_cylinder_between(
                    tick_col, f"{prefix}_TickY_{i}", (0.0, t, 0.0), (-0.028, t, 0.0), 0.0032, mat_y, vertices=8
                )
                add_text(
                    tick_col,
                    f"{prefix}_NumY_{i}",
                    lbl_txt,
                    (-0.075, t, 0.005),
                    size=0.032,
                    mat=mat_ink,
                    font_style="bold",
                    face_camera=face_camera,
                )

            # Z-axis ticks (along front-left edge X=0, Y=0)
            if i > 0:
                add_cylinder_between(
                    tick_col, f"{prefix}_TickZ_{i}", (0.0, 0.0, t), (-0.028, 0.0, t), 0.0032, mat_z, vertices=8
                )
                add_text(
                    tick_col,
                    f"{prefix}_NumZ_{i}",
                    lbl_txt,
                    (-0.082, -0.015, t),
                    size=0.032,
                    mat=mat_ink,
                    font_style="bold",
                    face_camera=face_camera,
                )

    # Semantic axis labels
    lbl_x = add_text(
        col,
        f"{prefix}_Label_X",
        "X: STOCK LEVEL",
        (1.22, -0.04, -0.01),
        size=0.046,
        mat=mat_x,
        font_style="bold",
        align_x="LEFT",
        face_camera=face_camera,
    )
    lbl_x_sub = add_text(
        col,
        f"{prefix}_Sub_X",
        "(0 = None, 1 = Max)",
        (1.22, -0.04, -0.068),
        size=0.028,
        mat=mat_muted,
        font_style="bold",
        align_x="LEFT",
        face_camera=face_camera,
    )

    lbl_y = add_text(
        col,
        f"{prefix}_Label_Y",
        "Y: EXPIRY SAFETY",
        (-0.06, 1.24, 0.04),
        size=0.046,
        mat=mat_y,
        font_style="bold",
        align_x="RIGHT",
        face_camera=face_camera,
    )
    lbl_y_sub = add_text(
        col,
        f"{prefix}_Sub_Y",
        "(0 = Expired, 1 = Fresh)",
        (-0.06, 1.24, -0.022),
        size=0.028,
        mat=mat_muted,
        font_style="bold",
        align_x="RIGHT",
        face_camera=face_camera,
    )

    lbl_z = add_text(
        col,
        f"{prefix}_Label_Z",
        "Z: WASTE LEVEL",
        (0.0, 0.0, 1.30),
        size=0.046,
        mat=mat_z,
        font_style="bold",
        align_x="CENTER",
        face_camera=face_camera,
    )
    lbl_z_sub = add_text(
        col,
        f"{prefix}_Sub_Z",
        "(0 = Zero Waste, 1 = Max)",
        (0.0, 0.0, 1.235),
        size=0.028,
        mat=mat_muted,
        font_style="bold",
        align_x="CENTER",
        face_camera=face_camera,
    )

    return {
        "collection": col,
        "tick_collection": tick_col,
        "labels": {"x": lbl_x, "y": lbl_y, "z": lbl_z, "x_sub": lbl_x_sub, "y_sub": lbl_y_sub, "z_sub": lbl_z_sub},
    }
