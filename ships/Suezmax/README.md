# Suezmax — Crude Oil Tanker

A procedural Python model of a representative **274 m × 48 m** Suezmax tanker,
with **23.2 m moulded hull depth** and **16 m design draft**, in the 160,000 DWT
class. It uses the same offline viewer and controls as the VLCC, with smaller
Suezmax proportions and three cargo manifold connections on each side.

All geometry is generated in Python, with no external model or texture assets.
Plotly displays the result in an interactive browser viewer.

## Run

Use Python 3.10 or newer. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r ships/Suezmax/requirements.txt
python ships/Suezmax/suezmax.py
```

If you already installed the VLCC dependencies in this virtual environment,
you can run the Suezmax script immediately.

The script generates `ships/Suezmax/suezmax.html` and opens your default browser.
The script uses the shared `shipgen` package in this repository. The generated HTML embeds its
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
water plane sits at the 16 m design draft and is translucent, so you can still
inspect the model beneath it. Lengths retain equal physical scale on all three
axes.

## Save and export

Generate a viewer without opening a browser:

```sh
python ships/Suezmax/suezmax.py --no-open --output /tmp/my-suezmax.html
```

Also export triangulated geometry for Blender or another 3D application:

```sh
python ships/Suezmax/suezmax.py --export-obj /tmp/suezmax.obj
```

The export writes both `suezmax.obj` and `suezmax.mtl`; keep them together to
preserve the colors. Coordinates are in metres, **+X forward**, **+Y port**, and
**+Z up**, with the keel at Z = 0. Only the ship is exported; the reference grid
and water plane belong to the viewer.

## Model features

- Full midbody, rounded bilges, flat bottom, tapered bow and transom stern.
- Antifouling hull, dark boot topping, cargo deck and bulbous bow.
- Aft accommodation, glazed bridge and bridge wings, funnel and radar mast.
- Six pairs of tank access covers, cargo pipelines, vent risers and an elevated
  catwalk.
- Three cargo manifold connections per side and hose-handling cranes.
- Lifeboats and davits, guardrails, winches, bollards and stylised anchors.
- Single shaft, five-bladed propeller and rudder.

`build_ship()` constructs material-grouped triangle meshes; `make_figure()`
assembles the viewer; `export_obj()` writes reusable geometry. The profile is in `shipgen/models/suezmax.py`, using the common tanker recipe.
Reusable geometry, components, exports, and the viewer live in `shipgen`.

This is a visual study of a generic Suezmax. Hull lines and equipment are
simplified rather than reproduced from a particular ship's construction plans.
It shares a procedural tanker layout with the VLCC and scales that layout to
Suezmax dimensions.

Representative dimensions follow [WinGD's Suezmax vessel particulars](https://oneweb.wingd.com/media/a4wdhxkf/wingd-vessel-type-brochure-2022.pdf),
which distinguish a 16 m design draft from a 17.2 m scantling draft. The 23.2 m
hull depth is consistent with the [DSME-based Suezmax example in Maritime Economics](https://files.pca-cpa.org/pcadocs/2017-06/13.%20Ukraine%20-%20Hearing%20on%20Merits%20-%20Additional%20Exhibits/UA-926.pdf#page=6).
The DWT class describes the vessel category; it is not a calculated displacement
or deadweight result for this mesh.

## Verify

```sh
python -m unittest discover -s ships/Suezmax -v
```

Checks cover mesh dimensions and valid triangles, waterline placement, and
generation of the offline viewer and OBJ/MTL files.

## Procedural variations

The existing script is a small entry point to the shared generation library.
To add repeatable equipment and paint variations:

```sh
python ships/Suezmax/suezmax.py --seed 42 --detail high
```

A seed selects fittings inside reserved deck and bridge-roof areas. Hull
dimensions and cargo systems stay tied to the vessel profile. See the
[shared generation guide](../../docs/procedural-generation.md) for library use
and batch generation.
