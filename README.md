# The Waste Cube: A 3D Inventory-State Visualization Model for Retail Waste Management

An editable, interactive, academically styled Blender project exploring whether a normalized **RGB-inspired unit cube** (`[0, 1]^3`) whose axes represent **Stock**, **Expiry Safety**, and **Waste** communicates joint SKU inventory state more effectively than a traditional 2D grouped bar chart.

**Reference Research Paper:**  
*RL-Driven Retail Waste Management: A Multi-Objective Optimization Framework for Sustainable Inventory Control and Carbon Reduction*  
Authors: Meghna Nigam, Lithu Mathew, Rahul Maity, and Anju Pathrose (Figure 3, p. 4: *"Product Status – Episode 499"*).

---

## Folder Structure

```text
WasteCube/
├── WasteCube.blend              # Complete editable Blender project (4 scenes + embedded UI)
├── main.py                      # Master build / render orchestrator script
├── data/
│   ├── research_data.json       # MODE A: Reported Episode 499 stock & zero waste (expiry N/A)
│   └── demonstration_data.json  # MODE B: Clearly labelled SIMULATED illustrative dataset
├── scripts/
│   ├── common.py                # Shared constants, sRGB/linear helpers, data loader, primitives
│   ├── create_waste_cube.py     # [0,1]^3 unit cube faces, edges, corners, Mode A N/A rail
│   ├── create_grid.py           # Subtle internal grid lines & center cross-guides
│   ├── create_axes.py           # Semantic X/Y/Z axes, ticks, 0.0-1.0 numerals, arrows
│   ├── create_sku_markers.py    # SKU spheres, highlight ring, labels, guides, dynamic legend
│   ├── create_information_panel.py # On-scene 3D SKU details card & mode badge
│   ├── create_2d_chart.py       # Recreated Figure 3 ('Product Status - Episode 499')
│   ├── create_comparison_scene.py  # Side-by-side 2D vs 3D scene + balanced evaluation card
│   ├── create_animation.py      # 7-act, 600-frame (25s @ 24fps) presentation animation
│   └── waste_cube_ui.py         # Blender-native Sidebar UI panel & viewport selection sync
├── renders/
│   ├── waste_cube.png           # High-res Mode A (Research Data) render (1920x1080)
│   ├── waste_cube_demo.png      # High-res Mode B (Simulated Demo) render (1920x1080)
│   ├── 2d_chart.png             # High-res recreated Figure 3 bar chart (1920x1080)
│   └── comparison.png           # High-res side-by-side comparison (2200x1240)
├── animation/
│   └── waste_cube_animation.mp4 # H.264 MP4 animation (1280x720, 24 fps, 600 frames)
└── README.md
```

---

## Coordinate Mapping & Normalization

Traditional RGB unit cube geometry is preserved while reinterpreting the axes:

| Axis | RGB Analog | Waste Cube Meaning | `0.0` Meaning | `1.0` Meaning | Formula |
|---|---|---|---|---|---|
| **X** | Red | **Stock Level** | No stock | Maximum stock | `clamp(Stock / stock_max, 0, 1)` |
| **Y** | Green | **Expiry Safety** | Expired / at expiry | Max remaining shelf life | `clamp(Remaining_days / expiry_max, 0, 1)` |
| **Z** | Blue | **Waste Level** | No waste | Maximum waste | `clamp(Waste / waste_max, 0, 1)` |

Configurable defaults in both JSON files:
- `stock_max = 15.0` units (gives headroom above highest reported stock of `12.80`)
- `expiry_max = 14.0` days (reference shelf-life horizon; unused in Mode A)
- `waste_max = 10.0` units (all reported final-episode waste values = `0.0`)

---

## Data Integrity Policy (Mode A vs Mode B)

### MODE A – Research Data (`data/research_data.json`)
Uses **only** reported final-episode (Episode 499) information from Nigam et al.:

| Product | Stock (units) | Norm X | Discount 25% | Expiry | Waste (units) | Norm Z |
|---|---:|---:|---:|---|---:|---:|
| **Product A** | 7.46 | 0.497 | Not reported | **Unavailable** | 0.00 | 0.000 |
| **Product B** | 12.80 | 0.853 | Not reported | **Unavailable** | 0.00 | 0.000 |
| **Product C** | 2.87 | 0.191 | **5 units** | **Unavailable** | 0.00 | 0.000 |
| **Product D** | 10.23 | 0.682 | Not reported | **Unavailable** | 0.00 | 0.000 |
| **Product E** | 6.79 | 0.453 | Not reported | **Unavailable** | 0.00 | 0.000 |

Because individual expiry measurements for Episode 499 are not provided in the source summary, **Mode A does not fabricate Y coordinates**. Instead, markers sit on a clearly separated **auxiliary `EXPIRY: N/A RAIL` (`Y = -0.26`)** with dashed uncertainty lines spanning the entire `Y ∈ [0, 1]` range at `(S_norm, y, 0.0)`.

### MODE B – Demonstration Data (`data/demonstration_data.json`)
Contains **explicitly labelled SIMULATED / illustrative values** across all three axes (`Stock`, `Expiry`, `Waste`) solely to demonstrate the full 3D coordinate space, drop-lines, and side-by-side comparison. It is **not** experimental research data.

---

## Scenes Inside `WasteCube.blend`

1. **`WasteCube_Main`** — Main interactive 3D Waste Cube with orthographic three-quarter, front-axis, and presentation cameras, SKU markers, dynamic on-scene info board, and legend.
2. **`Chart_2D`** — Recreated Figure 3 (*"Product Status – Episode 499"*) covering all 7 categories (`Present`, `Expired`, `Discount 25%`, `Discount 50%`, `Discount 75%`, `Donated`, `Wasted`). Unavailable bars are rendered as muted grey stubs (`N/A`), never fabricated.
3. **`Comparison_2D_vs_3D`** — Side-by-side comparison pairing the Episode 499 2D bar chart (left) with the 3D Waste Cube in **simulated demo mode** (right), plus a balanced 6-point academic evaluation card.
4. **`Animation_Presentation`** — 7-act animated sequence (600 frames @ 24 fps = 25 seconds):
   - Act 1 (1–75): Introduction & paper reference
   - Act 2 (76–165): Traditional RGB Unit Cube → semantic relabeling (`Red → Stock`, `Green → Expiry`, `Blue → Waste`)
   - Act 3 (166–240): Normalized grid, tick marks & 0.0–1.0 scales
   - Act 4 (241–330): SKU markers animating from origin to normalized coordinates
   - Act 5 (331–435): Individual SKU analysis spotlights (Products A, B, C)
   - Act 6 (436–525): 2D vs 3D side-by-side comparison
   - Act 7 (526–600): Conclusion & main research question

---

## Interactive SKU Controls Inside Blender

1. Open `WasteCube.blend` in **Blender 5.3+**.
2. If prompted to allow scripts, click **Allow Execution** (or open the **Scripting** workspace, select `waste_cube_ui.py`, and press **Run Script**).
3. In the 3D Viewport, press **N** to open the sidebar and select the **Waste Cube** tab.
4. You can:
   - Click any sphere (`WC_SKU_A`–`WC_SKU_E`) directly in the 3D Viewport to update both the sidebar panel and the on-scene 3D info board.
   - Use the **Product** dropdown or **Prev / Next** buttons.
   - Switch between **Mode A: Research** and **Mode B: Demo** to dynamically reposition markers, switch guides (`N/A` spanning bars vs XYZ drop-lines), update the legend, and swap data source badges.

---

## Rebuilding from Scratch (CLI)

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python "C:\Users\riddh\Downloads\WasteCube\main.py"
```

To re-render the MP4 animation directly:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background "C:\Users\riddh\Downloads\WasteCube\WasteCube.blend" --scene Animation_Presentation --render-anim
```

---

## Balanced Evaluation Summary

- **Multidimensional representation:** 2D separates categories into side-by-side bars; 3D integrates Stock, Expiry, and Waste into a single spatial point.
- **SKU identification:** 2D cleanly isolates products along the horizontal axis; 3D groups SKUs spatially by joint inventory state.
- **Visual clarity:** 2D avoids depth clutter; 3D requires careful transparency, restrained color, and drop-lines.
- **Data interpretation:** 2D excels at comparing exact unit counts; 3D supports rapid recognition of joint risk patterns.
- **Occlusion & perspective limits:** 3D markers can hide behind peers or axes from fixed angles (partially mitigated with orthographic projection and interactive selection).
- **Exact coordinate precision:** Reading exact 3D numbers visually is harder than reading bar heights, so drop-lines and the SKU info panel are essential complements.

*Built and tested in Blender 5.3.1 using `BLENDER_EEVEE` (`Standard` view transform).*
