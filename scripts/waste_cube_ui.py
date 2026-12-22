"""Interactive Blender-native UI panel, mode switcher, SKU selector, and viewport selection sync."""

import os
import sys
import bpy
from bpy.app.handlers import persistent

# Ensure scripts directory is importable even when run from inside Blender text editor
_SCRIPTS_FALLBACK = r"C:\Users\riddh\Downloads\WasteCube"
if os.path.isdir(_SCRIPTS_FALLBACK) and _SCRIPTS_FALLBACK not in sys.path:
    sys.path.insert(0, _SCRIPTS_FALLBACK)

from scripts.common import PRODUCT_ORDER, load_dataset, normalize_product
from scripts.create_information_panel import update_info_panel
from scripts.create_sku_markers import apply_sku_state, update_legend_card

_is_updating = False
_last_active_sku = None


def _sync_banner(mode_id, prefix="WC"):
    """Update the main title badge if present in the scene."""
    dataset = load_dataset(mode_id)
    badge = bpy.data.objects.get(f"{prefix}_Title_ModeBadge")
    if badge and badge.type == "FONT":
        if dataset.get("is_simulated"):
            badge.data.body = "MODE B  |  DEMONSTRATION DATA (SIMULATED - NOT PAPER RESULTS)"
        else:
            badge.data.body = "MODE A  |  RESEARCH DATA (Episode 499 - Expiry N/A)"


def _apply_from_props(scene, prefix="WC"):
    global _is_updating
    if _is_updating:
        return
    _is_updating = True
    try:
        mode_id = scene.wc_data_mode
        sku_id = scene.wc_selected_sku
        apply_sku_state(mode_id=mode_id, selected_id=sku_id, prefix=prefix)
        update_info_panel(mode_id=mode_id, selected_id=sku_id, prefix=prefix)
        update_legend_card(mode_id=mode_id, prefix=prefix)
        _sync_banner(mode_id=mode_id, prefix=prefix)
    finally:
        _is_updating = False


def _on_prop_update(self, context):
    if context and context.scene:
        _apply_from_props(context.scene)


def _select_sku_object_in_viewport(context, sku_id, prefix="WC"):
    obj = bpy.data.objects.get(f"{prefix}_SKU_{sku_id}")
    if obj is None or context.view_layer is None:
        return
    try:
        for o in context.selected_objects:
            o.select_set(False)
        obj.select_set(True)
        context.view_layer.objects.active = obj
    except Exception:
        pass


class WC_OT_PrevSKU(bpy.types.Operator):
    bl_idname = "wastecube.prev_sku"
    bl_label = "Previous SKU"
    bl_description = "Select the previous product marker"

    def execute(self, context):
        idx = PRODUCT_ORDER.index(context.scene.wc_selected_sku)
        new_id = PRODUCT_ORDER[(idx - 1) % len(PRODUCT_ORDER)]
        context.scene.wc_selected_sku = new_id
        _select_sku_object_in_viewport(context, new_id)
        return {"FINISHED"}


class WC_OT_NextSKU(bpy.types.Operator):
    bl_idname = "wastecube.next_sku"
    bl_label = "Next SKU"
    bl_description = "Select the next product marker"

    def execute(self, context):
        idx = PRODUCT_ORDER.index(context.scene.wc_selected_sku)
        new_id = PRODUCT_ORDER[(idx + 1) % len(PRODUCT_ORDER)]
        context.scene.wc_selected_sku = new_id
        _select_sku_object_in_viewport(context, new_id)
        return {"FINISHED"}


class WC_OT_FocusMarker(bpy.types.Operator):
    bl_idname = "wastecube.focus_marker"
    bl_label = "Highlight & Select in Viewport"
    bl_description = "Select the active SKU marker object in the 3D Viewport"

    def execute(self, context):
        _select_sku_object_in_viewport(context, context.scene.wc_selected_sku)
        _apply_from_props(context.scene)
        return {"FINISHED"}


class WC_OT_RefreshScene(bpy.types.Operator):
    bl_idname = "wastecube.refresh_scene"
    bl_label = "Refresh Waste Cube"
    bl_description = "Re-sync markers and information panel from JSON datasets"

    def execute(self, context):
        _apply_from_props(context.scene)
        self.report({"INFO"}, f"Updated: {context.scene.wc_data_mode.upper()} / Product {context.scene.wc_selected_sku}")
        return {"FINISHED"}


class WC_PT_MainPanel(bpy.types.Panel):
    bl_label = "The Waste Cube"
    bl_idname = "WC_PT_MainPanel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Waste Cube"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # Data mode selector
        box_mode = layout.box()
        box_mode.label(text="Data Mode", icon="DATABASE")
        box_mode.prop(scene, "wc_data_mode", expand=True)

        dataset = load_dataset(scene.wc_data_mode)
        if dataset.get("is_simulated"):
            warn = box_mode.box()
            warn.label(text="SIMULATED / DEMO DATA", icon="ERROR")
            warn.label(text="Illustrative only - NOT paper results")
        else:
            box_mode.label(text="Episode 499 - Actual Stock & Zero Waste", icon="CHECKMARK")

        # Product selector
        box_sel = layout.box()
        box_sel.label(text="Select SKU (or click sphere in 3D)", icon="MESH_UVSPHERE")
        box_sel.prop(scene, "wc_selected_sku", text="Product")
        row = box_sel.row(align=True)
        row.operator("wastecube.prev_sku", text="Prev", icon="TRIA_LEFT")
        row.operator("wastecube.next_sku", text="Next", icon="TRIA_RIGHT")
        box_sel.operator("wastecube.focus_marker", icon="RESTRICT_SELECT_OFF")

        # Selected SKU information panel
        product = next((p for p in dataset["products"] if p["id"] == scene.wc_selected_sku), dataset["products"][0])
        norm_cfg = dataset["normalization"]
        np = normalize_product(product, norm_cfg)

        info = layout.box()
        info.label(text=f"{np['name'].upper()}", icon="INFO")

        col = info.column(align=True)
        col.label(text=f"Stock (X): {np['stock']:.2f} {norm_cfg['stock_unit']}  (norm: {np['norm_s']:.3f})")
        disc = np.get("discounted_25")
        if disc is not None and disc > 0:
            col.label(text=f"Discounted: {disc:.0f} units at 25%")
        elif not dataset.get("is_simulated"):
            col.label(text="Discounted: Not reported")

        if np["expiry_days"] is not None:
            col.label(text=f"Expiry (Y): {np['expiry_days']:.1f} {norm_cfg['expiry_unit']}  (norm: {np['norm_e']:.3f})")
        else:
            col.label(text="Expiry (Y): Not available in research data")

        if np["waste"] is not None:
            col.label(text=f"Waste (Z): {np['waste']:.2f} {norm_cfg['waste_unit']}  (norm: {np['norm_w']:.3f})")
        else:
            col.label(text="Waste (Z): Unavailable")

        col.separator()
        col.label(text=f"Mode: {dataset['mode_label']}")
        if np.get("notes"):
            col.label(text=np["notes"][:58])

        # Normalization limits
        nbox = layout.box()
        nbox.label(text="Normalization Limits (Configurable)", icon="SETTINGS")
        nbox.label(text=f"Stock_max  = {norm_cfg['stock_max']:.1f} {norm_cfg['stock_unit']}")
        nbox.label(text=f"Expiry_max = {norm_cfg['expiry_max']:.1f} {norm_cfg['expiry_unit']}")
        nbox.label(text=f"Waste_max  = {norm_cfg['waste_max']:.1f} {norm_cfg['waste_unit']}")
        nbox.operator("wastecube.refresh_scene", icon="FILE_REFRESH")


@persistent
def _on_depsgraph_update(scene, depsgraph=None):
    """Sync viewport selection of WC_SKU_* markers to the UI panel and 3D info board."""
    global _last_active_sku
    if _is_updating:
        return
    try:
        vl = bpy.context.view_layer
        active = vl.objects.active if vl else None
    except Exception:
        return
    if active is None:
        return
    sku_id = active.get("wc_sku_id")
    if sku_id in PRODUCT_ORDER and sku_id != _last_active_sku:
        _last_active_sku = sku_id
        if scene.wc_selected_sku != sku_id:
            scene.wc_selected_sku = sku_id


_CLASSES = (
    WC_OT_PrevSKU,
    WC_OT_NextSKU,
    WC_OT_FocusMarker,
    WC_OT_RefreshScene,
    WC_PT_MainPanel,
)


def register():
    for cls in _CLASSES:
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
        bpy.utils.register_class(cls)

    bpy.types.Scene.wc_data_mode = bpy.props.EnumProperty(
        name="Data Mode",
        description="Switch between actual research data (Mode A) and simulated demo data (Mode B)",
        items=[
            ("research", "Mode A: Research", "Actual Episode 499 stock & zero waste; expiry marked N/A"),
            ("demo", "Mode B: Demo", "Simulated illustrative values demonstrating full 3D space"),
        ],
        default="research",
        update=_on_prop_update,
    )
    bpy.types.Scene.wc_selected_sku = bpy.props.EnumProperty(
        name="Selected SKU",
        description="Product category displayed in the info panel and highlighted in 3D",
        items=[(pid, f"Product {pid}", f"Inspect Product {pid}") for pid in PRODUCT_ORDER],
        default="C",
        update=_on_prop_update,
    )

    if _on_depsgraph_update not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph_update)


def unregister():
    if _on_depsgraph_update in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_on_depsgraph_update)
    for prop in ("wc_data_mode", "wc_selected_sku"):
        if hasattr(bpy.types.Scene, prop):
            delattr(bpy.types.Scene, prop)
    for cls in reversed(_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass


if __name__ == "__main__":
    register()
