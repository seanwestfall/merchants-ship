# VLCC — Very Large Crude Carrier

A procedural Python model of a representative **333 m × 60 m** crude oil tanker,
with **30.5 m moulded hull depth**, **21 m design draft**, and proportions typical
of the 300,000 DWT class. All geometry is generated in Python, with no external
model or texture assets. Plotly displays the result in an interactive browser
viewer.

## Run

Use Python 3.10 or newer. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r ships/VLCC/requirements.txt
python ships/VLCC/vlcc.py
```

The script generates `ships/VLCC/vlcc.html` and opens your default browser.
Keep `viewer_template.html` beside the script. The generated HTML embeds its
renderer and model data, so it works offline and can be shared as a single file.
An internet connection is only needed for the initial dependency installation.
A browser with WebGL support is required.

## Controls

| Action | Control |
| :--- | :--- |
| Rotate around the ship | Left mouse drag |
| Zoom | Mouse wheel / trackpad scroll, or + / − buttons |
| Pan | Right mouse drag |
| Return to initial view | Reset button or `R` |
| Inspect from a fixed angle | Isometric, Port, Top, Bow, or Stern buttons |
| Show part names | Labels checkbox |
| Show design draft | Water plane checkbox |
| Hide the 20 m reference grid | Grid checkbox |

The default inspection view shows the complete underwater hull. The optional
water plane is placed at the 21 m design draft and is translucent so you can
still inspect the model beneath it. Lengths retain equal physical scale on all
three axes.

## Save and export

Generate a viewer without opening a browser:

```sh
python ships/VLCC/vlcc.py --no-open --output /tmp/my-vlcc.html
```

Also export triangulated geometry for Blender or another 3D application:

```sh
python ships/VLCC/vlcc.py --export-obj /tmp/vlcc.obj
```

The export writes both `vlcc.obj` and `vlcc.mtl`; keep them together to preserve
the colors. Coordinates are in metres, **+X forward**, **+Y port**, and **+Z up**,
with the keel at Z = 0. Only the ship is exported; the reference grid and water
plane belong to the viewer.

## Model features

- Full midbody, rounded bilges, flat bottom, tapered bow and transom stern.
- Antifouling hull, dark boot topping, cargo deck and bulbous bow.
- Aft accommodation, glazed bridge and bridge wings, funnel and radar mast.
- Cargo pipelines, tank access covers, vent risers, elevated catwalk,
  loading manifolds and hose-handling cranes.
- Lifeboats and davits, guardrails, winches, bollards and stylised anchors.
- Single shaft, five-bladed propeller and rudder.

`build_ship()` constructs material-grouped triangle meshes; `make_figure()`
assembles the viewer; `export_obj()` writes reusable geometry. The vessel
dimensions and mesh construction are in `vlcc.py`; the browser layout and
camera controls are in `viewer_template.html`.

This is a visual study of a generic VLCC. Hull lines and equipment are
simplified rather than reproduced from a particular ship's construction plans.
Representative proportions are based on the published [HHIC VLCC general
arrangement in The Naval Architect, July–August 2008](https://www.rina.org.uk/res/The%20Naval%20Architect%20July-August%202008.pdf#page=33).
[CIMC's 319,000 DWT VLCC](https://www.cimc.com/en/products/6872.html) independently
lists 333 m overall length and 60 m beam; its 22.5 m scantling draft is distinct
from the 21 m design draft shown here.

## Verify

```sh
python -m unittest discover -s ships/VLCC -v
```

Checks cover mesh dimensions and valid triangles, waterline placement, and
generation of the offline viewer and OBJ/MTL files.
