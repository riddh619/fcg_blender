"""Shared utilities, constants, data loaders, and material builders for The Waste Cube."""

import json
import math
import os
import bpy
from mathutils import Vector, Matrix

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")
RENDERS_DIR = os.path.join(PROJECT_ROOT, "renders")
ANIM_DIR = os.path.join(PROJECT_ROOT, "animation")
BLEND_PATH = os.path.join(PROJECT_ROOT, "WasteCube.blend")

FONT_REGULAR_PATH = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD_PATH = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_MONO_PATH = r"C:\Windows\Fonts\consola.ttf"

# Academic color palette (sRGB 0-1)
COLORS = {
    "bg": (0.955, 0.961, 0.970, 1.0),          # Soft off-white #F4F5F7
    "panel_bg": (0.992, 0.994, 0.998, 1.0),    # Crisp white card
    "panel_alt": (0.925, 0.935, 0.952, 1.0),   # Subtle header tint
    "panel_border": (0.76, 0.79, 0.84, 1.0),   # Muted border grey
    "ink": (0.10, 0.12, 0.16, 1.0),            # Primary dark charcoal text
    "ink_muted": (0.36, 0.40, 0.47, 1.0),      # Secondary muted slate text
    "edge": (0.28, 0.32, 0.38, 1.0),           # Cube frame edge
    "grid": (0.70, 0.74, 0.80, 1.0),           # Subtle interior grid
    "cube_face_back": (0.87, 0.90, 0.94, 0.28),
    "cube_face_floor": (0.88, 0.91, 0.95, 0.38),
    "cube_face_front": (0.92, 0.94, 0.97, 0.05),
    "axis_x": (0.753, 0.224, 0.169, 1.0),      # Restrained Crimson (Stock)
    "axis_y": (0.153, 0.525, 0.302, 1.0),      # Restrained Forest Green (Expiry)
    "axis_z": (0.157, 0.404, 0.659, 1.0),      # Restrained Cobalt Blue (Waste)
    "na_grey": (0.66, 0.69, 0.74, 1.0),        # Missing / N/A indicator
    "research_badge": (0.106, 0.478, 0.365, 1.0),  # Teal research badge
    "demo_badge": (0.816, 0.427, 0.078, 1.0),      # Amber simulated badge
    "rail_bg": (0.90, 0.91, 0.93, 0.65),
    "highlight": (0.95, 0.74, 0.14, 1.0),      # Soft academic gold ring
}

PRODUCT_ORDER = ["A", "B", "C", "D", "E"]
AUX_NA_Y = -0.26  # Clearly outside [0,1] Y axis so missing expiry is never confused with Y=0


def parent_cube_to_pivot(scene, prefix, pivot):
    """Parent all top-level objects starting with prefix cleanly around cube center (0.5,0.5,0.5)."""
    from mathutils import Vector
    center = Vector((0.5, 0.5, 0.5))
    objs = [o for o in list(scene.objects) if o.name.startswith(prefix) and o is not pivot and o.parent is None]
    for o in objs:
        o.location = o.location - center
        o.parent = pivot
        o.matrix_parent_inverse.identity()


def srgb_to_linear(c):
    """Convert a single sRGB channel [0,1] to scene-linear."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def rgba_linear(rgba):
    """Convert an RGBA tuple in sRGB to scene-linear RGBA for Blender shader sockets."""
    return (
        srgb_to_linear(rgba[0]),
        srgb_to_linear(rgba[1]),
        srgb_to_linear(rgba[2]),
        rgba[3] if len(rgba) > 3 else 1.0,
    )


def load_dataset(mode_id="research"):
    """Load dataset JSON for 'research' (Mode A) or 'demo' (Mode B)."""
    filename = "research_data.json" if mode_id == "research" else "demonstration_data.json"
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def clamp01(val):
    return max(0.0, min(1.0, float(val)))


def normalize_product(product, norm_cfg):
    """Return dict with raw and clamped normalized coordinates for a product."""
    s_max = float(norm_cfg["stock_max"])
    e_max = float(norm_cfg["expiry_max"])
    w_max = float(norm_cfg["waste_max"])

    raw_s = product.get("stock")
    raw_e = product.get("expiry_days")
    raw_w = product.get("waste")

    norm_s = clamp01(raw_s / s_max) if raw_s is not None and s_max > 0 else None
    norm_e = clamp01(raw_e / e_max) if raw_e is not None and e_max > 0 else None
    norm_w = clamp01(raw_w / w_max) if raw_w is not None and w_max > 0 else None

    return {
        "id": product["id"],
        "name": product["name"],
        "stock": raw_s,
        "expiry_days": raw_e,
        "waste": raw_w,
        "discounted_25": product.get("discounted_25"),
        "norm_s": norm_s,
        "norm_e": norm_e,
        "norm_w": norm_w,
        "color": tuple(product["color"]),
        "color_hex": product.get("color_hex", "#333333"),
        "state_tag": product.get("state_tag", ""),
        "notes": product.get("notes", ""),
    }


def load_font(style="regular"):
    """Load and cache crisp system font into bpy.data.fonts."""
    path_map = {
        "regular": FONT_REGULAR_PATH,
        "bold": FONT_BOLD_PATH,
        "mono": FONT_MONO_PATH,
    }
    path = path_map.get(style, FONT_REGULAR_PATH)
    if not os.path.exists(path):
        return None
    name = f"WC_Font_{style}"
    if name in bpy.data.fonts:
        return bpy.data.fonts[name]
    font = bpy.data.fonts.load(path)
    font.name = name
    return font


def get_or_create_collection(scene, name, parent=None):
    """Get or create a collection linked under parent (or scene root)."""
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
    else:
        col = bpy.data.collections.new(name)
    target = parent if parent is not None else scene.collection
    if col.name not in target.children:
        target.children.link(col)
    return col


def link_exclusively(obj, col):
    """Link object exclusively to col."""
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_flat_material(name, rgba, alpha=None):
    """Create an unshaded crisp academic material (Emission 1.0, exact hex color under Standard CM)."""
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    a = rgba[3] if alpha is None else alpha
    lin = rgba_linear((rgba[0], rgba[1], rgba[2], 1.0))

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)

    if a < 0.999:
        mat.surface_render_method = "BLENDED"
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        trans.location = (-100, 80)
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.location = (-100, -80)
        emit.inputs["Color"].default_value = lin
        emit.inputs["Strength"].default_value = 1.0
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.location = (120, 0)
        mix.inputs["Fac"].default_value = a
        nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
        nt.links.new(emit.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        mat.surface_render_method = "DITHERED"
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.location = (50, 0)
        emit.inputs["Color"].default_value = lin
        emit.inputs["Strength"].default_value = 1.0
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])

    mat.diffuse_color = (lin[0], lin[1], lin[2], a)
    return mat


def make_principled_material(name, rgba, roughness=0.35, metallic=0.0, alpha=None, emission_strength=0.0):
    """Create a soft-lit Principled BSDF material for 3D markers and sculptural elements."""
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    a = rgba[3] if alpha is None else alpha
    lin = rgba_linear((rgba[0], rgba[1], rgba[2], 1.0))

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = lin
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = a
    if emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = lin
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat.surface_render_method = "BLENDED" if a < 0.999 else "DITHERED"
    mat.diffuse_color = (lin[0], lin[1], lin[2], a)
    return mat


def configure_scene_render(scene, width=1920, height=1080, samples=32):
    """Configure crisp academic EEVEE rendering with Standard color management."""
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False

    scene.eevee.taa_render_samples = samples
    scene.eevee.taa_samples = 16
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False

    # Standard view transform keeps white backgrounds crisp and hex colors accurate
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    # Clean off-white academic world background
    world_name = f"World_{scene.name}"
    if world_name in bpy.data.worlds:
        world = bpy.data.worlds[world_name]
    else:
        world = bpy.data.worlds.new(world_name)
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = rgba_linear(COLORS["bg"])
    bg.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def setup_studio_lighting(scene, col, target=(0.5, 0.5, 0.5)):
    """Create soft, even academic lighting around target."""
    t = Vector(target)
    lights = [
        ("Key_Light", (2.6, -2.8, 3.6), 45.0, 2.8, (1.0, 0.99, 0.97)),
        ("Fill_Light", (-3.2, -1.8, 2.2), 28.0, 3.5, (0.95, 0.97, 1.0)),
        ("Rim_Light", (0.8, 3.2, 2.8), 20.0, 3.0, (0.98, 0.99, 1.0)),
    ]
    created = []
    for name, loc, energy, size, color in lights:
        ld = bpy.data.lights.new(name=f"{scene.name}_{name}", type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name=f"{scene.name}_{name}", object_data=ld)
        lo.location = loc
        aim_object_at(lo, t)
        link_exclusively(lo, col)
        created.append(lo)
    return created


def aim_object_at(obj, target):
    """Point object's local -Z axis toward target with +Y up."""
    direction = Vector(target) - obj.location
    if direction.length < 1e-6:
        return
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def create_camera(scene, col, name, location, target, ortho_scale=None, lens=50.0):
    """Create an orthographic or perspective camera aimed cleanly at target."""
    cd = bpy.data.cameras.new(name=name)
    if ortho_scale is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho_scale
    else:
        cd.type = "PERSP"
        cd.lens = lens
    cd.clip_start = 0.01
    cd.clip_end = 100.0
    co = bpy.data.objects.new(name=name, object_data=cd)
    co.location = Vector(location)
    aim_object_at(co, Vector(target))
    link_exclusively(co, col)
    return co


def add_cylinder_between(col, name, p1, p2, radius, mat, vertices=12, cast_shadow=False):
    """Create a cylinder spanning directly between p1 and p2."""
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-6:
        return None
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=length,
        location=(v1 + v2) * 0.5,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = diff.to_track_quat("Z", "Y")
    obj.rotation_mode = "XYZ"
    obj.data.materials.append(mat)
    obj.visible_shadow = cast_shadow
    link_exclusively(obj, col)
    return obj


def add_dashed_line(col, name, p1, p2, radius, mat, dash_len=0.032, gap_len=0.024):
    """Create a single merged mesh representing a crisp dashed line segment."""
    import bmesh

    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    total = diff.length
    if total < 1e-6:
        return None
    direction = diff.normalized()
    bm = bmesh.new()
    pos = 0.0
    step = dash_len + gap_len
    while pos < total - 1e-4:
        seg_end = min(pos + dash_len, total)
        seg_len = seg_end - pos
        mid = v1 + direction * (pos + seg_len * 0.5)
        rot = direction.to_track_quat("Z", "Y").to_matrix().to_4x4()
        xform = Matrix.Translation(mid) @ rot
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=8,
            radius1=radius,
            radius2=radius,
            depth=seg_len,
            matrix=xform,
        )
        pos += step

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    link_exclusively(obj, col)
    return obj


def add_cone_at(col, name, base_pos, direction, radius, height, mat, vertices=20):
    """Create an arrow cone whose base sits at base_pos pointing along direction."""
    d = Vector(direction).normalized()
    center = Vector(base_pos) + d * (height * 0.5)
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices,
        radius1=radius,
        radius2=0.0,
        depth=height,
        location=center,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = d.to_track_quat("Z", "Y")
    obj.rotation_mode = "XYZ"
    obj.data.materials.append(mat)
    obj.visible_shadow = False
    link_exclusively(obj, col)
    return obj


def add_sphere(col, name, location, radius, mat, segments=32, rings=16, cast_shadow=True):
    """Create a smooth shaded UV sphere."""
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=rings,
        radius=radius,
        location=Vector(location),
    )
    obj = bpy.context.active_object
    obj.name = name
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    obj.visible_shadow = cast_shadow
    link_exclusively(obj, col)
    return obj


def add_quad_plane(col, name, v0, v1, v2, v3, mat, cast_shadow=False):
    """Create a clean 4-vertex quad face from explicit world corner coordinates."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([v0, v1, v2, v3], [], [(0, 1, 2, 3)])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    obj.visible_shadow = cast_shadow
    link_exclusively(obj, col)
    return obj


def add_rounded_card(col, name, width, height, center, mat, rotation_euler=(0, 0, 0), radius=0.03, cast_shadow=False):
    """Create a flat 2D card mesh lying in local XY plane (normal +Z)."""
    import bmesh

    hw, hh = width * 0.5, height * 0.5
    r = min(radius, hw * 0.25, hh * 0.25)
    bm = bmesh.new()
    verts = []
    if r > 1e-4:
        corners = [
            (hw - r, hh - r, 0.0),
            (-hw + r, hh - r, math.pi * 0.5),
            (-hw + r, -hh + r, math.pi),
            (hw - r, -hh + r, math.pi * 1.5),
        ]
        segs = 6
        for cx, cy, a0 in corners:
            for i in range(segs + 1):
                ang = a0 + (math.pi * 0.5) * (i / segs)
                verts.append(bm.verts.new((cx + math.cos(ang) * r, cy + math.sin(ang) * r, 0.0)))
    else:
        verts = [
            bm.verts.new((-hw, -hh, 0.0)),
            bm.verts.new((hw, -hh, 0.0)),
            bm.verts.new((hw, hh, 0.0)),
            bm.verts.new((-hw, hh, 0.0)),
        ]
    bm.faces.new(verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = rotation_euler
    obj.data.materials.append(mat)
    obj.visible_shadow = cast_shadow
    link_exclusively(obj, col)
    return obj


def add_text(
    col,
    name,
    body,
    location,
    size=0.05,
    mat=None,
    font_style="regular",
    align_x="CENTER",
    align_y="CENTER",
    space_line=1.18,
    rotation_euler=(0.0, 0.0, 0.0),
    extrude=0.0,
    face_camera=None,
):
    """Create crisp flat typography with optional billboard Copy Rotation constraint."""
    cd = bpy.data.curves.new(name=name, type="FONT")
    cd.body = body
    cd.size = size
    cd.align_x = align_x
    cd.align_y = align_y
    cd.space_line = space_line
    cd.extrude = extrude
    font = load_font(font_style)
    if font is not None:
        cd.font = font
    obj = bpy.data.objects.new(name=name, object_data=cd)
    obj.location = Vector(location)
    obj.rotation_euler = rotation_euler
    if mat is not None:
        obj.data.materials.append(mat)
    obj.visible_shadow = False
    link_exclusively(obj, col)

    if face_camera is not None:
        obj.rotation_euler = face_camera.rotation_euler.copy()
        con = obj.constraints.new(type="COPY_ROTATION")
        con.target = face_camera
    return obj


def add_parented_box(col, name, width, depth, height, center, mat, cast_shadow=False):
    """Create a solid rectangular bar centered at center."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=Vector(center))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width, depth, height)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    obj.visible_shadow = cast_shadow
    link_exclusively(obj, col)
    return obj
