"""Create subtle internal reference grid lines across the Waste Cube planes."""

import bmesh
import bpy
from mathutils import Matrix, Vector
from .common import COLORS, get_or_create_collection, link_exclusively, make_flat_material


def _add_segment(bm, p1, p2, radius):
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-6:
        return
    mid = (v1 + v2) * 0.5
    rot = diff.to_track_quat("Z", "Y").to_matrix().to_4x4()
    xform = Matrix.Translation(mid) @ rot
    bmesh.ops.create_cone(
        bm,
        cap_ends=False,
        segments=6,
        radius1=radius,
        radius2=radius,
        depth=length,
        matrix=xform,
    )


def build_grid(scene, parent_col=None, steps=5, prefix="WC"):
    """Create crisp merged grid mesh on Z=0 floor, Y=1 back wall, and X=1 right wall."""
    col = get_or_create_collection(scene, f"{prefix}_Internal_Grid", parent_col)
    mat_grid = make_flat_material(f"{prefix}_Mat_Grid", COLORS["grid"], alpha=0.65)
    mat_grid_inner = make_flat_material(f"{prefix}_Mat_GridInner", COLORS["grid"], alpha=0.22)

    bm = bmesh.new()
    r = 0.0018
    for i in range(1, steps):
        t = i / steps
        # Floor Z = 0
        _add_segment(bm, (t, 0.0, 0.0), (t, 1.0, 0.0), r)
        _add_segment(bm, (0.0, t, 0.0), (1.0, t, 0.0), r)
        # Back wall Y = 1
        _add_segment(bm, (t, 1.0, 0.0), (t, 1.0, 1.0), r)
        _add_segment(bm, (0.0, 1.0, t), (1.0, 1.0, t), r)
        # Right wall X = 1
        _add_segment(bm, (1.0, t, 0.0), (1.0, t, 1.0), r)
        _add_segment(bm, (1.0, 0.0, t), (1.0, 1.0, t), r)

    mesh = bpy.data.meshes.new(f"{prefix}_Grid_Faces")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{prefix}_Grid_Faces", mesh)
    obj.data.materials.append(mat_grid)
    obj.visible_shadow = False
    link_exclusively(obj, col)

    # Subtle internal midpoint plane cross-guides at 0.5 for visual depth perception
    bm_in = bmesh.new()
    ri = 0.0014
    _add_segment(bm_in, (0.5, 0.0, 0.5), (0.5, 1.0, 0.5), ri)
    _add_segment(bm_in, (0.0, 0.5, 0.5), (1.0, 0.5, 0.5), ri)
    _add_segment(bm_in, (0.5, 0.5, 0.0), (0.5, 0.5, 1.0), ri)
    mesh_in = bpy.data.meshes.new(f"{prefix}_Grid_CenterCross")
    bm_in.to_mesh(mesh_in)
    bm_in.free()
    obj_in = bpy.data.objects.new(f"{prefix}_Grid_CenterCross", mesh_in)
    obj_in.data.materials.append(mat_grid_inner)
    obj_in.visible_shadow = False
    link_exclusively(obj_in, col)

    return col
