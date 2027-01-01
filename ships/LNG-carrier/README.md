# LNG Carrier — Moss Spherical Tanks

A procedural Python model of a **289.5 m × 49 m** LNG carrier in the
**147,000 m³** cargo-capacity class. Four large spherical Moss tank covers give
it a different silhouette from the repo's crude oil tankers. The model has its
own hull and cargo arrangement, with **27 m moulded hull depth** and an
**11.6 m reference draft**.

All geometry is generated in Python, without downloaded meshes or textures.
The model uses the same Plotly browser viewer and controls as the VLCC and
Suezmax.

## Run

Use Python 3.10 or newer. From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r ships/LNG-carrier/requirements.txt
python ships/LNG-carrier/lng_carrier.py
```

If you already installed the VLCC or Suezmax dependencies in this virtual
environment, you can run the LNG carrier script immediately.

The script generates `ships/LNG-carrier/lng_carrier.html` and opens your default
browser. It uses the shared `shipgen` package in this repository. The
generated HTML embeds its renderer and model data, so it works offline and can be shared as a
single file. An internet connection is only needed for the initial dependency
installation. A browser with WebGL support is required.

## Controls

| Action | Control |
| :--- | :--- |
| Rotate around the ship | Left mouse drag |
| Zoom | Mouse wheel / trackpad scroll, or + / − buttons |
| Pan | Right mouse drag |
| Return to initial view | Reset button or `R` |
| Inspect from a fixed angle | Isometric, Port, Top, Bow, or Stern buttons |
| Show part names | Labels checkbox |
| Show the reference draft | Water plane checkbox |
| Hide the 20 m reference grid | Grid checkbox |

The default inspection view shows the complete underwater hull. The optional
water plane sits at 11.6 m above the keel and is translucent, so you can still
inspect the model beneath it. Lengths retain equal physical scale on all three
axes.

## Save and export

Generate a viewer without opening a browser:

```sh
python ships/LNG-carrier/lng_carrier.py --no-open --output /tmp/my-lng-carrier.html
```

Also export triangulated geometry for Blender or another 3D application:

```sh
python ships/LNG-carrier/lng_carrier.py --export-obj /tmp/lng-carrier.obj
```

The export writes both `lng-carrier.obj` and `lng-carrier.mtl`; keep them together
to preserve the colors. Coordinates are in metres, **+X forward**, **+Y port**,
and **+Z up**, with the keel at Z = 0. Only the ship is exported; the reference
grid and water plane belong to the viewer.

## Model features

- Four separate spherical Moss tank weather covers with raised support skirts.
- A taller cargo silhouette and hull proportions specific to this LNG model.
- Elevated side walkways, cargo pipework and liquid/vapour loading manifolds.
- Gas-handling equipment, compressor house and vent masts.
- Aft accommodation, glazed bridge, funnel, radar mast and lifeboats.
- Forecastle and mooring equipment, bulbous bow, propeller and rudder.

`build_ship()` constructs material-grouped triangle meshes; `make_figure()`
assembles the viewer; `export_obj()` writes reusable geometry. The native LNG
vessel recipe is in `shipgen/models/lng.py`; reusable geometry,
components, exports, and the browser viewer live in the shared `shipgen` package.

This is a visual study of a generic Moss-type LNG carrier. The visible domes
represent the outer weather covers, rather than exposed internal aluminium
cargo tanks. Hull lines and equipment are simplified, and the nominal cargo
capacity is a class reference rather than a calculation from this mesh.

The length, beam, reference draft, four-tank arrangement and cargo-capacity
class follow the published particulars for [MOL's Energy Navigator](https://www.mol.co.jp/en/pr/2008/822.html).
The 27 m moulded hull depth is listed in the [ClassNK register for that vessel](https://www.classnk.or.jp/register/regships/one_dsp.aspx?imo=9355264).
The 11.6 m water plane follows MOL's vessel profile rather than the registry's
summer-load draft. This model does not reproduce the vessel's construction
plans.

## Verify

```sh
python -m unittest discover -s ships/LNG-carrier -v
```

Checks cover hull dimensions, the four distinct tank covers, triangle validity,
waterline placement, and generation of the offline viewer and OBJ/MTL files.

## Procedural variations

The existing script is a small entry point to the shared generation library.
To add repeatable equipment and paint variations:

```sh
python ships/LNG-carrier/lng_carrier.py --seed 42 --detail high
```

A seed selects fittings inside reserved deck and bridge-roof areas. Hull
dimensions and cargo systems stay tied to the vessel profile. See the
[shared generation guide](../../docs/procedural-generation.md) for library use
and batch generation.
