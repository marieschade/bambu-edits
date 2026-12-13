---
mode: agent
description: Create or update an editable parametric 3D model and export a checked STL.
---

Follow the `stl-cad` skill and workspace instructions.

Create or update a model for this request:

${input:request:Describe the part, dimensions in mm, and any fit or print requirements}

Put the editable Python source in `models/`, use named parameters for dimensions, and export a new STL under `exports/` with `tools/cad.py`. Do not overwrite or alter any source STL. Run the exporter and report the output path, dimensions, validation results, and any assumptions.
