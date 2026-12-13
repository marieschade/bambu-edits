"""Editable parametric example: a flat plate with two through-holes.

All dimensions are millimeters. Change the parameters and run tools/cad.py export.
"""

import trimesh


plate_length = 80.0
plate_width = 40.0
plate_thickness = 4.0
hole_diameter = 5.0
hole_spacing = 60.0


def build() -> trimesh.Trimesh:
    plate = trimesh.creation.box(
        extents=[plate_length, plate_width, plate_thickness]
    )
    cutter_height = plate_thickness + 2.0
    cutters = []
    for x_position in (-hole_spacing / 2.0, hole_spacing / 2.0):
        cutter = trimesh.creation.cylinder(
            radius=hole_diameter / 2.0,
            height=cutter_height,
            sections=64,
        )
        cutter.apply_translation([x_position, 0.0, 0.0])
        cutters.append(cutter)

    result = trimesh.boolean.difference(
        [plate, *cutters],
        engine="manifold",
    )
    if not isinstance(result, trimesh.Trimesh):
        raise RuntimeError("The manifold boolean operation did not return a mesh.")
    return result
