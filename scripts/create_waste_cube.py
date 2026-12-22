"""Create the mathematically accurate [0, 1]^3 unit cube geometry and Mode A N/A rail."""

from .common import (
    AUX_NA_Y,
    COLORS,
    add_cylinder_between,
    add_quad_plane,
    add_sphere,
    add_text,
    get_or_create_collection,
    make_flat_material,
    make_principled_material,
)


def build_waste_cube(scene, parent_col=None, face_camera=None, include_na_rail=True, prefix="WC"):
    """Build the [0, 1]^3 Waste Cube faces, edges, corner nodes, and optional Expiry-N/A rail."""
    col = get_or_create_collection(scene, f"{prefix}_Cube_Geometry", parent_col)

    mat_face_floor = make_flat_material(f"{prefix}_Mat_FaceFloor", COLORS["cube_face_floor"], alpha=0.45)
    mat_face_back = make_flat_material(f"{prefix}_Mat_FaceBack", COLORS["cube_face_back"], alpha=0.30)
    mat_face_front = make_flat_material(f"{prefix}_Mat_FaceFront", COLORS["cube_face_front"], alpha=0.05)
    mat_edge = make_flat_material(f"{prefix}_Mat_CubeEdge", COLORS["edge"])
    mat_corner = make_principled_material(f"{prefix}_Mat_Corner", COLORS["edge"], roughness=0.4)
    mat_origin = make_principled_material(f"{prefix}_Mat_Origin", COLORS["ink"], roughness=0.3)

    # Back / floor faces (opaque enough to anchor the 3D space without obscuring markers)
    add_quad_plane(col, f"{prefix}_Face_Floor_Z0", (0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), mat_face_floor)
    add_quad_plane(col, f"{prefix}_Face_Back_Y1", (0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1), mat_face_back)
    add_quad_plane(col, f"{prefix}_Face_Side_X1", (1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1), mat_face_back)

    # Ultra-subtle glass faces on the open sides so the unit cube reads cleanly as an enclosed volume
    add_quad_plane(col, f"{prefix}_Face_Top_Z1", (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1), mat_face_front)
    add_quad_plane(col, f"{prefix}_Face_Front_Y0", (0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1), mat_face_front)
    add_quad_plane(col, f"{prefix}_Face_Side_X0", (0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), mat_face_front)

    # 12 unit cube edges (primary axes drawn separately by create_axes.py, so draw subtle frame edges)
    edges = [
        # Top square (Z=1)
        ((0, 0, 1), (1, 0, 1)),
        ((1, 0, 1), (1, 1, 1)),
        ((1, 1, 1), (0, 1, 1)),
        ((0, 1, 1), (0, 0, 1)),
        # Outer bottom edges (excluding primary X/Y axes along 0->1)
        ((1, 0, 0), (1, 1, 0)),
        ((0, 1, 0), (1, 1, 0)),
        # Vertical edges (excluding primary Z axis at (0,0))
        ((1, 0, 0), (1, 0, 1)),
        ((1, 1, 0), (1, 1, 1)),
        ((0, 1, 0), (0, 1, 1)),
    ]
    edge_r = 0.0045
    for idx, (a, b) in enumerate(edges):
        add_cylinder_between(col, f"{prefix}_Edge_{idx}", a, b, edge_r, mat_edge, vertices=10)

    # Clearly distinguishable corner nodes at all 8 unit cube vertices
    for ix in (0, 1):
        for iy in (0, 1):
            for iz in (0, 1):
                is_origin = (ix, iy, iz) == (0, 0, 0)
                r = 0.016 if is_origin else 0.011
                m = mat_origin if is_origin else mat_corner
                add_sphere(col, f"{prefix}_Corner_{ix}{iy}{iz}", (ix, iy, iz), r, m, segments=16, rings=10, cast_shadow=False)

    # Auxiliary reference rail for Mode A (Research Data) missing Expiry coordinates
    rail_objs = []
    if include_na_rail:
        rail_col = get_or_create_collection(scene, f"{prefix}_NA_Reference_Rail", col)
        mat_rail = make_flat_material(f"{prefix}_Mat_NARail", COLORS["na_grey"], alpha=0.35)
        mat_rail_edge = make_flat_material(f"{prefix}_Mat_NARailEdge", COLORS["na_grey"], alpha=0.85)
        mat_ink = make_flat_material(f"{prefix}_Mat_NAInk", COLORS["ink_muted"])

        strip = add_quad_plane(
            rail_col,
            f"{prefix}_NA_Strip",
            (0.0, AUX_NA_Y - 0.045, 0.0),
            (1.0, AUX_NA_Y - 0.045, 0.0),
            (1.0, AUX_NA_Y + 0.045, 0.0),
            (0.0, AUX_NA_Y + 0.045, 0.0),
            mat_rail,
        )
        line_main = add_cylinder_between(
            rail_col,
            f"{prefix}_NA_RailLine",
            (0.0, AUX_NA_Y, 0.0),
            (1.0, AUX_NA_Y, 0.0),
            0.004,
            mat_rail_edge,
            vertices=10,
        )
        line_l = add_cylinder_between(
            rail_col,
            f"{prefix}_NA_CapL",
            (0.0, AUX_NA_Y - 0.045, 0.0),
            (0.0, AUX_NA_Y + 0.045, 0.0),
            0.003,
            mat_rail_edge,
            vertices=8,
        )
        line_r = add_cylinder_between(
            rail_col,
            f"{prefix}_NA_CapR",
            (1.0, AUX_NA_Y - 0.045, 0.0),
            (1.0, AUX_NA_Y + 0.045, 0.0),
            0.003,
            mat_rail_edge,
            vertices=8,
        )
        lbl = add_text(
            rail_col,
            f"{prefix}_NA_Label",
            "EXPIRY: N/A RAIL (Research Data - not positioned as Y=0)",
            (0.50, AUX_NA_Y - 0.135, -0.02),
            size=0.027,
            mat=mat_ink,
            font_style="bold",
            align_x="CENTER",
            align_y="CENTER",
            face_camera=face_camera,
        )
        rail_objs = [strip, line_main, line_l, line_r, lbl, rail_col]

    return col, rail_objs
