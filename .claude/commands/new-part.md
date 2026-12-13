---
description: Create a new parametric OpenSCAD part, render it, and export a validated STL.
argument-hint: <part description with dimensions in mm>
---
Follow `.github/skills/stl-cad/SKILL.md`.

Part: $ARGUMENTS

Write `scad/<name>.scad` (parameters at the top with Customizer groups), render it with `cad.py render`, look at the PNG, fix problems, then `cad.py export` to `exports/<name>.stl`. Report dimensions, validation, and assumptions.
