#!/usr/bin/env python3
"""Generate a procedural VLCC and an offline, mouse-controlled 3D viewer.

    python vlcc.py
    python vlcc.py --no-open --output /tmp/vlcc.html --export-obj /tmp/vlcc.obj

Coordinates are metres: +X is forward, +Y is port, +Z is up from the keel.
This is an illustrative generic vessel, not a shipyard hull or engineering model.
All geometry is constructed here; no downloaded meshes or textures are used.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import subprocess
import sys
import webbrowser


Vec3 = tuple[float, float, float]
Triangle = tuple[int, int, int]


@dataclass(frozen=True)
class Vessel:
    """Representative VLCC dimensions; changing these rescales the study model."""

    length: float = 333.0
    beam: float = 60.0
    depth: float = 30.5
    draft: float = 21.0


@dataclass
class Mesh:
    name: str
    color: str
    category: str = "ship"
    vertices: list[Vec3] = field(default_factory=list)
    faces: list[Triangle] = field(default_factory=list)

    def geometry(self, vertices: list[Vec3], faces: list[Triangle]) -> None:
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        for face in faces:
            a, b, c = (vertices[i] for i in face)
            normal = cross(subtract(b, a), subtract(c, a))
            # The stem collapses to a line: discard its zero-area triangles.
            if dot(normal, normal) > 1e-16:
                self.faces.append(tuple(i + offset for i in face))

    def quad(self, a: Vec3, b: Vec3, c: Vec3, d: Vec3) -> None:
        self.geometry([a, b, c, d], [(0, 1, 2), (0, 2, 3)])

    def box(self, center: Vec3, size: Vec3) -> None:
        x, y, z = center
        dx, dy, dz = (v / 2 for v in size)
        p = [(x + a * dx, y + b * dy, z + c * dz)
             for a, b, c in [(-1, -1, -1), (1, -1, -1), (1, 1, -1),
                              (-1, 1, -1), (-1, -1, 1), (1, -1, 1),
                              (1, 1, 1), (-1, 1, 1)]]
        # Separate face vertices keep the corners of buildings crisp.
        for face in [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5),
                     (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
            self.quad(*(p[i] for i in face))

    def cylinder(self, a: Vec3, b: Vec3, radius: float, sides: int = 12) -> None:
        direction = subtract(b, a)
        length = math.sqrt(dot(direction, direction))
        if length < 1e-9:
            raise ValueError("Cylinder endpoints must differ")
        axis = scale(direction, 1 / length)
        reference = (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (0.0, 1.0, 0.0)
        u = cross(axis, reference)
        u = scale(u, 1 / math.sqrt(dot(u, u)))
        v = cross(axis, u)
        vertices = []
        for end in (a, b):
            for i in range(sides):
                angle = 2 * math.pi * i / sides
                vertices.append(tuple(end[k] + radius * (
                    u[k] * math.cos(angle) + v[k] * math.sin(angle)) for k in range(3)))
        faces = []
        for i in range(sides):
            j = (i + 1) % sides
            faces.extend([(i, j, j + sides), (i, j + sides, i + sides)])
        # Dedicated cap vertices avoid smoothing the end caps into the walls.
        for end, reverse in ((a, True), (b, False)):
            start = len(vertices)
            vertices.append(end)
            ring = vertices[:sides] if reverse else vertices[sides:2 * sides]
            vertices.extend(ring)
            for i in range(sides):
                face = (start, start + 1 + i, start + 1 + (i + 1) % sides)
                faces.append(tuple(reversed(face)) if reverse else face)
        self.geometry(vertices, faces)

    def ellipsoid(self, center: Vec3, radii: Vec3, rings: int = 14, sides: int = 28) -> None:
        vertices = [(center[0], center[1], center[2] - radii[2])]
        for j in range(1, rings):
            phi = -math.pi / 2 + math.pi * j / rings
            for i in range(sides):
                theta = 2 * math.pi * i / sides
                vertices.append((center[0] + radii[0] * math.cos(phi) * math.cos(theta),
                                 center[1] + radii[1] * math.cos(phi) * math.sin(theta),
                                 center[2] + radii[2] * math.sin(phi)))
        top = len(vertices)
        vertices.append((center[0], center[1], center[2] + radii[2]))
        faces = [(0, 1 + (i + 1) % sides, 1 + i) for i in range(sides)]
        for j in range(rings - 2):
            for i in range(sides):
                a = 1 + j * sides + i
                b = 1 + j * sides + (i + 1) % sides
                faces.extend([(a, b, b + sides), (a, b + sides, a + sides)])
        last = 1 + (rings - 2) * sides
        faces.extend((last + i, last + (i + 1) % sides, top) for i in range(sides))
        self.geometry(vertices, faces)


def subtract(a: Vec3, b: Vec3) -> Vec3:
    return tuple(x - y for x, y in zip(a, b))


def scale(v: Vec3, factor: float) -> Vec3:
    return tuple(x * factor for x in v)


def dot(a: Vec3, b: Vec3) -> float:
    return sum(x * y for x, y in zip(a, b))


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def breadth(u: float) -> float:
    """Half-breadth fraction with a long parallel midbody and fine entrance."""
    stations = [(0.0, 0.38), (0.025, 0.66), (0.075, 0.89), (0.15, 1.0),
                (0.70, 1.0), (0.80, 0.98), (0.88, 0.85), (0.94, 0.58),
                (0.98, 0.25), (1.0, 0.0)]
    u = max(0.0, min(1.0, u))
    for (a, av), (b, bv) in zip(stations, stations[1:]):
        if a <= u <= b:
            t = (u - a) / (b - a)
            t = t * t * (3 - 2 * t)
            return av + (bv - av) * t
    return 0.0


def build_ship(vessel: Vessel = Vessel()) -> list[Mesh]:
    """Create material-grouped, triangulated ship geometry in metres."""
    v = vessel
    if not all(math.isfinite(d) and d > 0 for d in (v.length, v.beam, v.depth, v.draft)):
        raise ValueError("Vessel dimensions must be finite and positive")
    if v.draft >= v.depth:
        raise ValueError("Draft must be smaller than hull depth")
    # Model equipment in reference-vessel metres, then scale everything together.
    meshes: dict[str, Mesh] = {}

    def material(name: str, color: str, category: str = "ship") -> Mesh:
        mesh = Mesh(name, color, category)
        meshes[name] = mesh
        return mesh

    lower = material("Antifouling / underwater hull", "#a54c3c")
    boot = material("Boot topping / design waterline", "#202f37")
    upper = material("Upper hull", "#354a53")
    deck = material("Cargo deck", "#789181")
    ivory = material("Accommodation and deckhouses", "#eee9da")
    trim = material("Deck edges and platforms", "#d1d1bf")
    glass = material("Bridge glazing and cabin windows", "#294b5d")
    pipes = material("Cargo pipelines", "#c7c6b2")
    tanks = material("Tank access and equipment", "#879b88")
    safety = material("Safety equipment / lifeboats", "#d67738")
    dark = material("Funnel cap and machinery", "#293a3f")
    rails = material("Railings and masts", "#dfdfd0")
    bronze = material("Propeller", "#ba955c")
    yellow = material("Deck markings", "#d6b97b")

    length, half_beam, depth = 333.0, 30.0, 30.5
    # Rings give the hull a broad flat bottom, round bilges, and near-vertical sides.
    base_profiles = [(0, 0.59), (0.45, 0.72), (1.3, 0.83), (2.6, 0.91),
                     (4.2, 0.96), (6.5, 0.985), (10, 0.995), (26, 1.0), (depth, 1.0)]
    design_waterline = v.draft * depth / v.depth
    boot_bottom = design_waterline * (20.5 / 21)
    boot_top = design_waterline + (depth - design_waterline) * (0.8 / 9.5)

    def section_width(z: float) -> float:
        for (a, aw), (b, bw) in zip(base_profiles, base_profiles[1:]):
            if a <= z <= b:
                return aw + (bw - aw) * (z - a) / (b - a)
        return 1.0

    levels = sorted({z for z, _ in base_profiles} | {boot_bottom, boot_top})
    profiles = [(z, section_width(z)) for z in levels]

    def hull_point(u: float, z: float, width: float, side: int) -> Vec3:
        stern_rise = 25 * max(0, 1 - z / 19) ** 1.2
        bow_rake = 18 * max(0, 1 - z / depth) ** 1.35
        x = -length / 2 + stern_rise + u * (length - stern_rise - bow_rake)
        # A fine underbody makes room for the stern gear and bulbous bow.
        entrance = 1 - 0.28 * (1 - z / depth) * max(0, (u - 0.80) / 0.20)
        run = 1 - 0.70 * max(0, 1 - z / 20) * max(0, (0.16 - u) / 0.16)
        y = side * half_beam * breadth(u) * width * entrance * run
        return x, y, z

    steps = 140
    for z0, z1 in zip(profiles, profiles[1:]):
        mesh = lower if z1[0] <= boot_bottom else boot if z1[0] <= boot_top else upper
        for side in (-1, 1):
            vertices = [hull_point(i / steps, z, width, side)
                        for z, width in (z0, z1) for i in range(steps + 1)]
            faces = []
            for i in range(steps):
                a, b = i, i + steps + 1
                pair = [(a, a + 1, b + 1), (a, b + 1, b)]
                faces.extend(pair if side == -1 else [tuple(reversed(f)) for f in pair])
            mesh.geometry(vertices, faces)
        # Close the transom and the stem between the port and starboard surfaces.
        for u in (0.0, 1.0):
            corners = [hull_point(u, z0[0], z0[1], -1),
                       hull_point(u, z0[0], z0[1], 1),
                       hull_point(u, z1[0], z1[1], 1),
                       hull_point(u, z1[0], z1[1], -1)]
            if u == 0:
                corners.reverse()
            mesh.quad(*corners)

    for i in range(steps):
        a, b = i / steps, (i + 1) / steps
        lower.quad(hull_point(a, 0, profiles[0][1], 1),
                   hull_point(b, 0, profiles[0][1], 1),
                   hull_point(b, 0, profiles[0][1], -1),
                   hull_point(a, 0, profiles[0][1], -1))
        deck.quad(hull_point(a, depth, 1, -1), hull_point(b, depth, 1, -1),
                  hull_point(b, depth, 1, 1), hull_point(a, depth, 1, 1))

    # Bulbous bow: deliberately blended into the fine forward underbody.
    lower.ellipsoid((151.3, 0, 6.0), (14.8, 5.4, 4.4), rings=18, sides=36)

    # Single-screw propulsion, shaft boss, five pitched blades, and a rudder.
    lower.cylinder((-143, 0, 6.5), (-156, 0, 6.5), 1.25, 20)
    bronze.ellipsoid((-156.2, 0, 6.5), (1.9, 1.05, 1.05))
    for blade in range(5):
        angle = blade * 2 * math.pi / 5
        points = []
        for axial in (-0.18, 0.18):
            for radius, sweep, pitch in [(0.8, -0.35, -0.15), (2.6, -0.45, -0.5),
                                         (4.9, 0.0, -0.15), (4.6, 0.50, 0.55),
                                         (2.0, 0.55, 0.35)]:
                theta = angle + sweep
                points.append((-156.2 + axial + pitch, radius * math.cos(theta),
                               6.5 + radius * math.sin(theta)))
        faces = [(0, 2, 1), (0, 3, 2), (0, 4, 3),
                 (5, 6, 7), (5, 7, 8), (5, 8, 9)]
        for i in range(5):
            j = (i + 1) % 5
            faces.extend([(i, j, j + 5), (i, j + 5, i + 5)])
        bronze.geometry(points, faces)
    lower.box((-163, 0, 8.5), (3.8, 1.0, 14.0))
    dark.cylinder((-163, 0, 13), (-163, 0, 21), 0.65)

    # Accommodation aft: stepped decks, bridge wings, glazing, funnel, mast.
    ivory.box((-117, 0, 33.1), (40, 43, 5.2))
    for level, (longitudinal, transverse) in enumerate([(30, 34), (29, 33), (28, 32),
                                                       (27, 30), (26, 28)]):
        z = 36.0 + level * 3.25
        x = -116 - level * 0.45
        ivory.box((x, 0, z + 1.48), (longitudinal, transverse, 2.96))
        trim.box((x, 0, z + 3.04), (longitudinal + 1.4, transverse + 1.4, 0.20))
        # Individual dark windows read correctly even at close zoom.
        for window_x in range(-126, -104, 4):
            for side in (-1, 1):
                glass.box((window_x, side * (transverse / 2 + 0.035), z + 1.8),
                          (1.65, 0.09, 0.95))
        for window_y in range(-10, 11, 4):
            glass.box((x + longitudinal / 2 + 0.04, window_y, z + 1.8),
                      (0.09, 1.65, 0.95))

    ivory.box((-117.8, 0, 54.3), (27.0, 47, 2.8))
    glass.box((-104.22, 0, 54.7), (0.12, 44, 1.5))
    for side in (-1, 1):
        glass.box((-117.8, side * 23.56, 54.7), (24.5, 0.12, 1.5))
    trim.box((-117.8, 0, 55.9), (29, 48.5, 0.45))
    ivory.box((-132.0, 0, 56.6), (8.5, 11.0, 8.5))
    dark.box((-132.0, 0, 61.1), (8.7, 11.2, 1.2))
    safety.box((-132.0, -5.56, 57.6), (6.5, 0.12, 1.4))
    for x in (-134, -131, -128):
        dark.cylinder((x, 0, 61.6), (x, 0, 63.6), 0.75)
    rails.cylinder((-111, 0, 56.2), (-111, 0, 68.2), 0.3)
    for z, span in [(60.0, 6), (64.6, 9), (67.3, 5)]:
        rails.cylinder((-111, -span / 2, z), (-111, span / 2, z), 0.15)
    dark.box((-111, 1.5, 67.5), (0.6, 5, 0.35))
    ivory.ellipsoid((-122, 7, 57.4), (1.45, 1.45, 1.6), rings=10, sides=18)
    for side in (-1, 1):
        # Enclosed survival craft and davits outboard of the accommodation.
        safety.ellipsoid((-117, side * 24.1, 37.5), (6.1, 1.8, 1.75))
        ivory.box((-117, side * 24.1, 38.8), (6.4, 2.1, 0.65))
        for x in (-121, -113):
            rails.cylinder((x, side * 20, 34), (x, side * 25.4, 40.2), 0.25)

    # Six pairs of small tank access covers: a tanker has a mostly flush deck.
    for x in (-69, -32, 5, 42, 79, 111):
        for side in (-1, 1):
            y = side * 13.0
            tanks.cylinder((x, y, 30.6), (x, y, 31.5), 2.4, 20)
            trim.cylinder((x, y, 31.5), (x, y, 31.8), 2.55, 20)
            # A short branch joins each tank to the cargo pipe corridor.
            pipes.cylinder((x, side * 3.7, 32.0), (x, y, 32.0), 0.26)
            pipes.cylinder((x, y, 31.8), (x, y, 32.0), 0.26)
            tanks.cylinder((x + 5, side * 20, 30.5), (x + 5, side * 20, 33.3), 0.35)
            dark.cylinder((x + 5, side * 20, 33.3), (x + 5, side * 20, 33.7), 0.65)

    # Multiple longitudinal cargo lines and their support shoes.
    for y in (-4.2, -2.65, -1.1, 1.1, 2.65, 4.2):
        pipes.cylinder((-87, y, 32.0), (123, y, 32.0), 0.46, 12)
    for x in range(-82, 124, 11):
        dark.box((x, 0, 31.05), (0.55, 10.6, 0.9))
    # Elevated centre catwalk with thin handrails, clear of cargo lines.
    trim.box((18, 0, 33.15), (214, 1.45, 0.20))
    for side in (-1, 1):
        rails.cylinder((-89, side * 0.76, 34.25), (125, side * 0.76, 34.25), 0.055, 6)
        for x in range(-88, 126, 7):
            rails.cylinder((x, side * 0.76, 33.2), (x, side * 0.76, 34.3), 0.055, 6)

    # Port and starboard loading manifolds at midships, with cargo hose cranes.
    for side in (-1, 1):
        tanks.box((4, side * 19, 31.1), (20, 14, 1.1))
        for x in (-3, 1.5, 6, 10.5):
            pipes.cylinder((x, side * 4.2, 32.3), (x, side * 26.0, 32.3), 0.56)
            dark.cylinder((x, side * 25.8, 32.3), (x, side * 26.5, 32.3), 0.90)
            pipes.cylinder((x, side * 15.5, 32.3), (x, side * 15.5, 33.6), 0.18)
            safety.cylinder((x, side * 15.5, 33.6), (x, side * 15.5, 33.8), 0.63)
        ivory.cylinder((-12, side * 17, 30.5), (-12, side * 17, 39), 0.85)
        ivory.cylinder((-12, side * 17, 38.5), (2, side * 24, 40.7), 0.38)
        dark.cylinder((2, side * 24, 40.7), (2, side * 24, 35.5), 0.065, 6)
        rails.cylinder((-12, side * 17, 41), (2, side * 24, 40.7), 0.06, 6)

    # Pump-room deckhouse, ventilators, and forward deck stores.
    ivory.box((-84, 0, 33.2), (14, 18, 5.4))
    tanks.box((-84, 0, 36.1), (15, 19, 0.4))
    for y in (-6, 6):
        ivory.cylinder((-84, y, 36.3), (-84, y, 38.8), 0.65)
        dark.cylinder((-84, y, 38.8), (-84, y, 39.2), 0.95)
    ivory.box((132, 0, 32.1), (10, 10, 3.2))
    tanks.box((132, 0, 33.9), (11, 11, 0.35))

    # Forecastle, anchor machinery, mooring winches and bow mast.
    deck.box((143, 0, 31.3), (17, 12, 1.6))
    for x in (143, -149):
        for side in (-1, 1):
            y = side * (7.5 if x > 0 else 8)
            dark.box((x, y, 31.2), (5, 3.8, 1.3))
            trim.cylinder((x, y - 1.8, 32.4), (x, y + 1.8, 32.4), 1.25, 14)
            for dy in (-2, 2):
                dark.cylinder((x, y + dy, 31.9), (x, y + dy, 33), 0.4)
    for side in (-1, 1):
        # Stylised stockless anchors against the forward shell.
        y = side * 11.2
        dark.cylinder((151, y, 27.5), (151.8, y, 24.1), 0.20)
        dark.cylinder((149.7, y, 24.5), (153.5, y, 24.5), 0.20)
        dark.box((149.7, y, 24.7), (0.7, 0.5, 1.1))
        dark.box((153.5, y, 24.7), (0.7, 0.5, 1.1))
        for x in (-154, -143, 138):
            for dx in (-0.8, 0.8):
                dark.cylinder((x + dx, side * 11, 30.6), (x + dx, side * 11, 31.8), 0.3)
    rails.cylinder((153, 0, 32), (153, 0, 44), 0.23)
    rails.cylinder((153, -2, 41), (153, 2, 41), 0.12)

    # Guardrails follow the actual deck perimeter rather than a rectangular box.
    for side in (-1, 1):
        outline = []
        for i in range(85):
            u = 0.007 + i / 84 * 0.976
            x, y, _ = hull_point(u, depth, 1, side)
            outline.append((x, y * 0.984, 31.85))
        for a, b in zip(outline, outline[1:]):
            rails.cylinder(a, b, 0.065, 6)
        for x, y, z in outline[::2]:
            rails.cylinder((x, y, depth + 0.1), (x, y, z), 0.075, 6)
        # Fine deck-edge stripe and outboard pedestrian lane.
        for i in range(0, 80):
            u0, u1 = 0.05 + i * 0.0105, 0.05 + (i + 1) * 0.0105
            p = [hull_point(u, depth + 0.035, 1, side) for u in (u0, u1)]
            yellow.quad((p[0][0], p[0][1] * .93, p[0][2]),
                        (p[1][0], p[1][1] * .93, p[1][2]),
                        (p[1][0], p[1][1] * .935, p[1][2]),
                        (p[0][0], p[0][1] * .935, p[0][2]))

    factors = (v.length / length, v.beam / 60, v.depth / depth)
    for mesh in meshes.values():
        mesh.vertices = [tuple(round(value * factor, 5) for value, factor in zip(p, factors))
                         for p in mesh.vertices]
    return list(meshes.values())


def make_figure(meshes: list[Mesh], vessel: Vessel):
    """Build a Plotly scene with equal physical scale on all three axes."""
    import plotly.graph_objects as go

    traces = []
    for mesh in meshes:
        x, y, z = zip(*mesh.vertices)
        i, j, k = zip(*mesh.faces)
        traces.append(go.Mesh3d(
            x=x, y=y, z=z, i=i, j=j, k=k, name=mesh.name, color=mesh.color,
            flatshading=False, showscale=False, hoverinfo="skip",
            meta={"category": mesh.category},
            lighting=dict(ambient=0.48, diffuse=0.88, specular=0.20,
                          roughness=0.72, fresnel=0.08),
            lightposition=dict(x=80, y=-180, z=250),
        ))
    v = vessel
    water = go.Mesh3d(
        x=[-v.length * .57, v.length * .57, v.length * .57, -v.length * .57],
        y=[-v.beam * .85, -v.beam * .85, v.beam * .85, v.beam * .85],
        z=[v.draft] * 4, i=[0, 0], j=[1, 2], k=[2, 3],
        color="#73aab6", opacity=0.22, visible=False, hoverinfo="skip",
        name="Design water plane", meta={"category": "water"},
        lighting=dict(ambient=1, diffuse=0, specular=0),
    )
    traces.append(water)
    # A subtle reference grid below the keel, with lines spaced 20 metres apart.
    grid_x, grid_y, grid_z = [], [], []
    for x in range(-180, 181, 20):
        grid_x.extend([x, x, None])
        grid_y.extend([-60, 60, None])
        grid_z.extend([-5, -5, None])
    for y in range(-60, 61, 20):
        grid_x.extend([-180, 180, None])
        grid_y.extend([y, y, None])
        grid_z.extend([-5, -5, None])
    traces.append(go.Scatter3d(
        x=grid_x, y=grid_y, z=grid_z, mode="lines", line=dict(color="#d5dcd7", width=1),
        hoverinfo="skip", showlegend=False, meta={"category": "grid"}, name="20 m grid",
    ))
    fig = go.Figure(traces)
    axis = dict(visible=False, showbackground=False, showspikes=False,
                showgrid=False, zeroline=False)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, b=0, t=0), showlegend=False,
        scene=dict(
            xaxis=dict(axis, range=[-v.length * .56, v.length * .56]),
            yaxis=dict(axis, range=[-v.beam, v.beam]),
            zaxis=dict(axis, range=[-v.depth * .33, v.depth * 2.4]),
            aspectmode="data", dragmode="orbit", bgcolor="rgba(0,0,0,0)",
            camera=dict(eye=dict(x=1.25, y=-1.75, z=1.05),
                        center=dict(x=0, y=0, z=-.07),
                        up=dict(x=0, y=0, z=1), projection=dict(type="perspective")),
            annotations=[],
        ),
        uirevision="vlcc-viewer",
    )
    return fig


def annotations(vessel: Vessel) -> list[dict]:
    """Callouts are independently switchable without altering any geometry."""
    labels = [(-117, 0, 57, "Aft bridge", -10, -40),
              (3, -25, 33, "Cargo manifold", -30, -45),
              (68, 0, 33, "Cargo pipelines", 5, -45),
              (159, 0, 7, "Bulbous bow", 30, 25),
              (-156, 0, 6.5, "Single propeller", -35, 30),
              (-163, 0, 17, "Rudder", -30, -35)]
    factors = (vessel.length / 333, vessel.beam / 60, vessel.depth / 30.5)
    return [dict(x=x * factors[0], y=y * factors[1], z=z * factors[2],
                 text=text, ax=ax, ay=ay, showarrow=True, arrowhead=0,
                 arrowcolor="#7b8c8b", arrowwidth=1, bgcolor="#faf9f3",
                 bordercolor="#d7ded8", borderpad=6,
                 font=dict(family="Arial, sans-serif", size=11, color="#243e49"))
            for x, y, z, text, ax, ay in labels]


def export_obj(meshes: list[Mesh], output: Path) -> None:
    """Write real triangulated geometry and diffuse materials for other 3D apps."""
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    material_path = output.with_suffix(".mtl")
    if material_path == output:
        raise ValueError("OBJ output must not have a .mtl extension")
    material_lines = ["# Procedural VLCC materials"]
    # Keep the material reference relative so the pair can be moved together.
    with output.open("w", encoding="utf-8") as obj:
        obj.write(f"# Generic VLCC; metres; +X bow; +Z up\nmtllib {material_path.name}\n")
        offset = 1
        for index, mesh in enumerate(meshes):
            name = f"part_{index:02d}"
            obj.write(f"\n# {mesh.name}\no {name}\nusemtl {name}\n")
            for x, y, z in mesh.vertices:
                obj.write(f"v {x:.5f} {y:.5f} {z:.5f}\n")
            obj.write("s 1\n")
            for a, b, c in mesh.faces:
                obj.write(f"f {a + offset} {b + offset} {c + offset}\n")
            offset += len(mesh.vertices)
            rgb = [int(mesh.color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            material_lines.extend([f"\nnewmtl {name}", "Kd " + " ".join(f"{c:.5f}" for c in rgb),
                                   "Ka 0.25 0.25 0.25", "Ks 0.15 0.15 0.15", "Ns 30"])
    material_path.write_text("\n".join(material_lines) + "\n", encoding="utf-8")


def open_viewer(output: Path) -> bool:
    """Use macOS Launch Services directly; other platforms use webbrowser."""
    try:
        if sys.platform == "darwin":
            return subprocess.run(["open", output.as_uri()], capture_output=True,
                                  check=False).returncode == 0
        return webbrowser.open(output.as_uri(), new=2)
    except (OSError, webbrowser.Error):
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("vlcc.html"),
                        help="HTML output path (default: vlcc.html beside this script)")
    parser.add_argument("--no-open", action="store_true", help="Generate the viewer without opening a browser")
    parser.add_argument("--export-obj", type=Path, metavar="PATH", help="Also export an OBJ mesh and MTL materials")
    args = parser.parse_args()
    try:
        import plotly.io as pio
    except ImportError:
        print("Plotly is required. Install it with:\n"
              f'  "{sys.executable}" -m pip install -r "{Path(__file__).with_name("requirements.txt")}"',
              file=sys.stderr)
        return 1

    vessel = Vessel()
    meshes = build_ship(vessel)
    figure = make_figure(meshes, vessel)
    template_path = Path(__file__).with_name("viewer_template.html")
    try:
        template = template_path.read_text(encoding="utf-8")
        plot = pio.to_html(figure, full_html=False, include_plotlyjs=True, div_id="vlcc-scene",
                           default_width="100%", default_height="100%",
                           config=dict(scrollZoom=True, responsive=True, displayModeBar=False,
                                       displaylogo=False, showTips=False))
        html = template.replace("__PLOT__", plot).replace("__LABELS__", json.dumps(annotations(vessel)))
        output = args.output.expanduser().resolve()
        protected_paths = {Path(__file__).resolve(), template_path.resolve(),
                           Path(__file__).with_name("requirements.txt").resolve()}
        if output in protected_paths:
            parser.error("Choose an HTML output path that does not overwrite a source file")
        if args.export_obj:
            obj_path = args.export_obj.expanduser().resolve()
            if obj_path.suffix.lower() != ".obj":
                parser.error("--export-obj must end in .obj")
            if output in {obj_path, obj_path.with_suffix(".mtl")}:
                parser.error("HTML and OBJ/MTL output paths must differ")
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(html, encoding="utf-8")
        if args.export_obj:
            export_obj(meshes, args.export_obj)
            print(f"OBJ: {args.export_obj.expanduser().resolve()}")
    except OSError as exc:
        print(f"Unable to write the VLCC viewer: {exc}", file=sys.stderr)
        return 1
    print(f"Viewer: {output}")
    print(f"Model: {sum(len(m.vertices) for m in meshes):,} vertices / "
          f"{sum(len(m.faces) for m in meshes):,} triangles")
    print("Drag to rotate, scroll to zoom, right-drag to pan. Use Reset to return home.")
    if not args.no_open and not open_viewer(output):
        print("Open the Viewer path above in a WebGL-capable browser.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
