---
mode: agent
description: Make a measured, non-destructive edit to an existing STL and export a validated result.
---

Follow the `stl-cad` skill and workspace instructions.

Source STL:

${input:source:Workspace-relative or absolute path to the input STL}

Requested change:

${input:change:Describe the feature, dimensions in mm, placement, and constraints}

Inspect the source mesh first. Keep it unchanged, preserve its coordinate frame and all unrequested geometry, and create an editable Python model under `models/` that loads the original and applies the requested change. Export a distinctly named STL under `exports/` with `tools/cad.py`. Run validation and report the source, output path, final dimensions, and any assumptions.
