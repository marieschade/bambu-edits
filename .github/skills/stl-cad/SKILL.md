---
name: stl-cad
description: Create parametric 3D parts, make measured edits to existing STL meshes, and export validated printable STL files in this workspace.
---

# STL and parametric CAD workflow

Use this workflow for requests to create, edit, inspect, or export 3D-printable parts.

## Workspace tools

- Python: `.venv\Scripts\python.exe`
- Mesh operations: `trimesh`
- Solid boolean backend: `manifold3d`, selected through `engine="manifold"`
- Export and checks: `tools\cad.py` (inspect, section, render, compare, export, validate)
- OpenSCAD: portable copy in `tools\openscad\` (found automatically; boolean backend Manifold)
- Editable model source: `scad\` (preferred, OpenSCAD) and `models\` (Python)
- Generated deliverables: `exports\`

Do not install or search for alternate libraries unless a required operation cannot be done with this stack. If dependencies are actually missing, run `.\setup.ps1`.

## Before editing

1. Identify the exact source asset and preserve it unchanged.
2. For an existing STL, inspect it first:
   `.\.venv\Scripts\python.exe .\tools\cad.py inspect .\<input>.stl`
3. Use the reported bounds and dimensions to interpret locations. STL has no unit metadata; assume millimeters only as the workspace convention, and do not rescale unless requested.
4. If inspection reports a non-watertight mesh, do not attempt a solid boolean or silently repair it. Report the mesh issue and ask whether the user wants a separate repair/reconstruction step.
5. If the requested feature's position, size, orientation, or fit is materially ambiguous, ask for the missing measurement rather than inventing geometry.

## Create or edit

- Put editable source in `scad\<descriptive_name>.scad` (preferred) or `models\<descriptive_name>.py`.
- OpenSCAD: parameters at the top using Customizer groups (`/* [Group] */`), set `$fn` explicitly, reference STLs with a relative `import("../x.stl")`.
- Python: define `build()` returning one `trimesh.Trimesh` or `trimesh.Scene`.
- Put user-adjustable dimensions in named parameters near the top of the source.
- For edits based on an STL, load it with `trimesh.load(Path(...), force="mesh")`, then operate on the loaded mesh without modifying the original file.
- Prefer exact primitives and boolean operations for measured features. Use `trimesh.boolean.union` or `difference` with `engine="manifold"`; ensure cutter solids extend fully through the target where a through-cut is intended.
- Preserve the original coordinate frame, orientation, and dimensions outside the requested change. Avoid mesh smoothing/remeshing unless specifically requested because it can change fit and dimensions.
- Do not write directly to an STL from model source. The workspace exporter handles validation and safe output.

## Export and verify

1. Export to a new name (do not overwrite the source):
   `.\.venv\Scripts\python.exe .\tools\cad.py export .\scad\<name>.scad .\exports\<name>.stl` (or a `models\<name>.py`)
2. The command must succeed with positive volume, consistent winding, and a watertight mesh. It also reloads and checks the written STL.
3. If checks fail, inspect the error and correct the geometry. Do not silently repair the mesh or weaken validation.
4. Render and look: `cad.py render .\scad\<name>.scad .\exports\<name>_view.png --overwrite`, then read the PNG (iso, top, front, right views). Fix visible problems before reporting.
5. Report the source model, output STL path, final dimensions, validation status, and the render path. Recommend opening the STL in Bambu Studio for final print orientation.

## Prompt behavior

Translate the user's request into named, editable dimensions and coordinate-based operations. State any unavoidable assumptions. Only claim visual inspection if you rendered and viewed a PNG.

## STL -> SCAD (refining an existing STL)

Imported meshes (e.g. converted or scanned) are often non-watertight or made of many overlapping bodies (`inspect` shows "Connected components"). Choose the path that fits:

**A. Quick non-destructive edit** (only if the STL is watertight): in `scad/<name>.scad` use `difference() { import("../x.stl"); <cutters> }` or `union() { import(...); <additions> }`. Keep the original frame. Verify with render + export validation.

**B. Rebuild parametrically** (required for non-watertight meshes, or when dimensions must become editable):
1. `cad.py inspect` and `cad.py render` the STL to understand its shape.
2. `cad.py section <stl> --axis z --at <z1,z2,...> [--output exports/x_sec.png] [--emit-scad 0.1]` at several heights (and `--axis x`/`y` for profiles). The report lists region bounds and hole centres/diameters (circle fit); `--emit-scad` prints a simplified `polygon()` for the largest region. Flat or extruded parts: `linear_extrude(height) polygon(...)`. Prismatic parts: rebuild from cubes/cylinders at the measured positions.
3. Write the SCAD with named parameters, using measured values (round to sensible numbers, note any rounding).
4. `cad.py export` it to a new STL, then `cad.py compare <original.stl> <rebuilt.stl> --tolerance 2`. Iterate until the difference is small or explained (the original STL's own overlap/volume counts can be off if it is not watertight: rely on `render` and bounds as well).
5. Only then apply the requested change as a separate export.
Fine surface detail (engraved text, organic curves) may not reproduce; say so and ask whether to keep it via path A or drop it.
