#!/usr/bin/env python3
"""Generate the Moss-type LNG carrier; the implementation lives in the shared shipgen library."""

from pathlib import Path
import sys

# Preserve direct execution from this folder without requiring package installation.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shipgen.geometry import Mesh, Vec3, Triangle, subtract, scale, dot, cross
from shipgen.models.lng import Vessel, build_ship, annotations
from shipgen.models.lng import TANK_CENTERS, TANK_RADIUS, TANK_CENTER_HEIGHT, hull_breadth
from shipgen.components import pipe_route, circle, sphere_cap
from shipgen.viewer import make_figure
from shipgen.export import export_obj, open_viewer


def main() -> int:
    from shipgen.cli import model_main
    return model_main('lng', __file__)


if __name__ == "__main__":
    raise SystemExit(main())
