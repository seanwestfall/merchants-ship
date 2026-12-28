# merchant-ship
A repo to keep track of 3D models of merchant ships

## Interactive VLCC model

The [VLCC Python generator](ships/VLCC/vlcc.py) creates a detailed, generic crude
oil tanker and opens an offline 3D viewer in your browser. Drag to rotate, scroll
to zoom, and right-drag to pan.

From the repository root, using Python 3.10 or newer:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r ships/VLCC/requirements.txt
python ships/VLCC/vlcc.py
```

The viewer includes preset camera angles, optional part labels, a water plane,
and a reference grid. You can also export the model as OBJ for other 3D tools.
See the [VLCC instructions](ships/VLCC/README.md) for details.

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

