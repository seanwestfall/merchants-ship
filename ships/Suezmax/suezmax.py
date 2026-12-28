#!/usr/bin/env python3
"""Generate the Suezmax; the implementation lives in the shared shipgen library."""

from pathlib import Path
import sys

# Preserve direct execution from this folder without requiring package installation.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shipgen.geometry import Mesh, Vec3, Triangle, subtract, scale, dot, cross
from shipgen.models.suezmax import Vessel, build_ship, annotations
from shipgen.models.suezmax import breadth
from shipgen.viewer import make_figure
from shipgen.export import export_obj, open_viewer


def main() -> int:
    from shipgen.cli import model_main
    return model_main('suezmax', __file__)


if __name__ == "__main__":
    raise SystemExit(main())
