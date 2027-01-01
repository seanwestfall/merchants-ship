# Merchant ships

Procedural Python models of merchant ships, with a shared geometry library,
repeatable equipment variations, offline 3D viewers, and OBJ export.

## Models

| Model | Representative dimensions | Generator | Instructions |
| :--- | :--- | :--- | :--- |
| VLCC | 333 × 60 m, 21 m design draft | [vlcc.py](ships/VLCC/vlcc.py) | [VLCC](ships/VLCC/README.md) |
| Suezmax | 274 × 48 m, 16 m design draft | [suezmax.py](ships/Suezmax/suezmax.py) | [Suezmax](ships/Suezmax/README.md) |
| LNG carrier (Moss) | 289.5 × 49 m, 11.6 m reference draft | [lng_carrier.py](ships/LNG-carrier/lng_carrier.py) | [LNG carrier](ships/LNG-carrier/README.md) |

## Run

From the repository root, using Python 3.10 or newer:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m shipgen lng
```

Drag to rotate, scroll to zoom, and right-drag to pan. Each viewer includes
camera presets, part labels, a water plane, and a reference grid. The generated
HTML embeds the renderer and model data, so it can be shared and viewed offline
in a WebGL-capable browser.

The original per-ship commands continue to work:

```sh
python ships/VLCC/vlcc.py
python ships/Suezmax/suezmax.py
python ships/LNG-carrier/lng_carrier.py
```

All three use the same dependency. If it is already installed for an existing
model, no additional setup is needed. To make the `shipgen` command available
outside the repository root, optionally install the package:

```sh
python -m pip install -e .
```

## Generate variations

A supplied seed produces a repeatable variant. The generator keeps the class's
hull and cargo arrangement while varying compatible equipment and paint within
its placement rules:

```sh
python -m shipgen lng --seed 42 --detail high
python -m shipgen suezmax --seed 17
python -m shipgen vlcc --seed 42 --export-obj generated/vlcc-42.obj
```

Omit both options to generate the original reference model. `--detail low`,
`--detail standard`, and `--detail high` control supplemental equipment detail.
Explicit low/high detail without a seed uses seed 0 for the fittings and keeps
the reference paint scheme.

Generate several variants together with their mesh exports:

```sh
python -m shipgen lng --seed 42 --count 4 \
  --output-dir generated/lng-fleet --with-obj --no-open
```

The batch includes an index for review and a manifest of generation choices.
OBJ exports include MTL material files; keep each pair together. Coordinates
are in metres, with +X forward, +Y port, and +Z up from the keel.

A four-palette LNG showcase can be generated with seeds 4–7:

```sh
python -m shipgen lng --seed 4 --detail high --count 4 \
  --output-dir generated/lng/showcase --with-obj
```

## Shared Python library

```python
from shipgen import generate

model = generate("lng", seed=42, detail="high")
print(model.parameters)
print(sum(len(part.faces) for part in model.meshes))
```

The shared library supplies mesh primitives, reusable equipment, seeded detail
generation, rendering, and export. Vessel builders retain their own cargo and
hull arrangements. The LNG carrier has four spherical Moss tank covers,
elevated side walkways, gas manifolds, and tall vent masts.

See [procedural generation](docs/procedural-generation.md) for the design,
reproducibility rules, extension points, and the ideas drawn from
[SpaceshipGenerator](https://github.com/a1studmuffin/SpaceshipGenerator).

## Verify

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s ships/VLCC -v
python -m unittest discover -s ships/Suezmax -v
python -m unittest discover -s ships/LNG-carrier -v
```

Tests cover seeded reproducibility, geometry variation, equipment placement,
shared generation, offline viewers, and OBJ/MTL exports.

# Commercial Vessel Classifications

A reference table and visual breakdown of major commercial ship types.

## Fleet Overview

| Vessel Type | Primary Cargo | Typical Size (DWT) | Key Characteristics |
| :--- | :--- | :--- | :--- |
| **Container Ship** | Intermodal containers (TEUs) | 10,000 – 240,000 | Cellular cargo holds, high service speed |
| **Bulk Carrier** | Unpackaged dry bulk (grain, ore, coal) | 10,000 – 400,000 | Large hydraulic hatch covers, single deck |
| **Crude Oil Tanker** | Unrefined crude oil | 55,000 – 320,000+ | Double hull, pipeline manifolds on deck |
| **LNG Carrier** | Liquefied natural gas | 70,000 – 130,000 | Membrane or Moss spherical containment tanks |
| **Ro-Ro Vessel** | Wheeled cargo (cars, trucks, trailers) | 5,000 – 40,000 | Stern/bow loading ramps, multi-deck garage |

## Vessel Hierarchy (Mermaid Diagram)

```mermaid
graph TD
    A[Merchant Ships] --> B[Dry Cargo]
    A --> C[Liquid & Gas Cargo]
    B --> D[Container Ships]
    B --> E[Bulk Carriers]
    B --> F[Ro-Ro & General Cargo]
    C --> G[Oil Tankers: VLCC / Suezmax]
    C --> H[LNG / LPG Carriers]
```

## Sub-Classifications (Collapsible Section)

<details>
<summary><strong>Click to expand Tanker & Bulk Size Classes</strong></summary>

* **Panamax:** Maximum dimensions able to transit the original Panama Canal locks.
* **Suezmax:** Largest ship measurements capable of transiting the Suez Canal fully laden.
* **Capesize:** Vessels too large for the Suez or Panama canals; must transit Cape Horn or the Cape of Good Hope.
* **VLCC (Very Large Crude Carrier):** Crude tankers between 200,000 and 320,000 DWT.

</details>

> [!NOTE]
> GitHub natively renders tables, `<details>` tags, Mermaid diagrams, and alerts (`[!NOTE]`, `[!TIP]`, `[!WARNING]`) in `.md` files, Issues, and Pull Requests.

