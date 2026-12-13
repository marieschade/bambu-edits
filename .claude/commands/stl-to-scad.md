---
description: Rebuild an existing STL as editable parametric OpenSCAD, verify it, and apply a change.
argument-hint: <path-to-stl> <requested change>
---
Follow the "STL -> SCAD" section of `.github/skills/stl-cad/SKILL.md`.

Request: $ARGUMENTS

Steps: inspect; render the STL; take `section` slices (use `--emit-scad` for flat/extruded outlines, read hole centres/diameters from the report); write `scad/<name>.scad` with named parameters; export to a new STL in `exports/`; `compare` against the original (target < 1-2% difference, or explain deviations); only then apply the requested change in a separate export. Render the result and show the PNG path. Never alter the source STL.
